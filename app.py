"""Flask web server for the Job Application Chatbot."""

import os
import uuid
from datetime import datetime

from flask import Flask, request, jsonify, send_from_directory, session
from werkzeug.utils import secure_filename

from config import SUPPORTED_RESUME_FORMATS, APPLICATIONS_DIR
from resume_parser import parse_resume
from job_search import search_jobs, match_jobs_to_resume
from job_applier import apply_to_job, get_application_history

app = Flask(__name__, static_folder="static")
app.secret_key = os.environ.get("SECRET_KEY", os.urandom(32))

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(APPLICATIONS_DIR, exist_ok=True)

# In-memory session store for chat state (per-session)
_sessions: dict[str, dict] = {}


def _get_session(sid: str) -> dict:
    if sid not in _sessions:
        _sessions[sid] = {
            "resume_data": None,
            "resume_path": None,
            "jobs": [],
            "location": "",
        }
    return _sessions[sid]


# ── Frontend ─────────────────────────────────────────────────────

@app.route("/")
def index():
    return send_from_directory("static", "index.html")


@app.route("/<path:path>")
def static_files(path):
    return send_from_directory("static", path)


# ── Chat API ─────────────────────────────────────────────────────

@app.route("/api/session", methods=["POST"])
def create_session():
    """Create a new chat session and return its ID."""
    sid = str(uuid.uuid4())
    _get_session(sid)
    return jsonify({"session_id": sid, "message": _welcome_message()})


@app.route("/api/chat", methods=["POST"])
def chat():
    """Handle a chat message."""
    data = request.get_json()
    sid = data.get("session_id", "")
    text = data.get("message", "").strip()

    if not sid or not text:
        return jsonify({"error": "session_id and message are required"}), 400

    state = _get_session(sid)
    response = _handle_input(state, text)
    return jsonify({"response": response})


@app.route("/api/upload", methods=["POST"])
def upload_resume():
    """Upload a resume file and parse it."""
    sid = request.form.get("session_id", "")
    if not sid:
        return jsonify({"error": "session_id is required"}), 400

    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]
    if not file.filename:
        return jsonify({"error": "Empty filename"}), 400

    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in SUPPORTED_RESUME_FORMATS:
        return jsonify({
            "error": f"Unsupported format: {ext}. Use {', '.join(SUPPORTED_RESUME_FORMATS)}"
        }), 400

    filename = secure_filename(f"{sid}_{file.filename}")
    filepath = os.path.join(UPLOAD_DIR, filename)
    file.save(filepath)

    try:
        state = _get_session(sid)
        state["resume_data"] = parse_resume(filepath)
        state["resume_path"] = filepath

        profile = _format_profile(state["resume_data"])
        return jsonify({
            "response": f"Resume loaded successfully! Here's what I found:\n\n{profile}\n\n"
                        "What would you like to do next?\n"
                        "- Type **search** to find matching jobs\n"
                        "- Type **search [keywords]** to search for specific roles\n"
                        "- Type **location [city]** to set your preferred location"
        })
    except Exception as e:
        return jsonify({"error": f"Error parsing resume: {e}"}), 500


# ── Chat logic (adapted from chatbot.py) ─────────────────────────

def _handle_input(state: dict, text: str) -> str:
    lower = text.lower()

    if lower in ("help", "h", "?"):
        return _help_message()
    elif lower.startswith("search") or lower.startswith("find"):
        return _handle_search(state, text)
    elif lower.startswith("apply"):
        return _handle_apply(state, text)
    elif lower in ("jobs", "list", "results"):
        return _format_jobs(state["jobs"])
    elif lower in ("profile", "info", "me"):
        return _format_profile(state["resume_data"]) if state["resume_data"] else \
            "No resume loaded yet. Upload your resume using the button above."
    elif lower in ("history", "applications"):
        return _format_history()
    elif lower.startswith("location") or lower.startswith("loc "):
        return _handle_location(state, text)
    else:
        return _handle_freeform(state)


def _handle_search(state: dict, text: str) -> str:
    parts = text.split(maxsplit=1)
    custom_keywords = parts[1] if len(parts) > 1 else ""

    if custom_keywords:
        keywords = [k.strip() for k in custom_keywords.replace(",", " ").split()]
        state["jobs"] = search_jobs(keywords, state["location"])
        prefix = f"Searching for jobs matching: {', '.join(keywords)}..."
    elif state["resume_data"]:
        state["jobs"] = match_jobs_to_resume(state["resume_data"], state["location"])
        prefix = "Searching for jobs matching your resume profile..."
    else:
        return ("No resume loaded yet. You can either:\n"
                "- Upload your resume using the button above\n"
                "- Search with keywords: **search python developer**")

    if state["jobs"]:
        jobs_text = _format_jobs(state["jobs"])
        return f"{prefix}\n\nFound {len(state['jobs'])} job(s):\n\n{jobs_text}\n\n" \
               "To apply, type **apply [number]** (e.g., 'apply 1') or **apply all**"
    else:
        return f"{prefix}\n\nNo jobs found. Try different keywords or adjust your location."


def _handle_apply(state: dict, text: str) -> str:
    if not state["resume_data"]:
        return "Please upload your resume first using the button above."
    if not state["jobs"]:
        return "No jobs to apply to. Run a search first: **search [keywords]**"

    parts = text.split(maxsplit=1)
    target = parts[1].strip() if len(parts) > 1 else ""

    if target.lower() == "all":
        indices = list(range(len(state["jobs"])))
    else:
        try:
            idx = int(target) - 1
            if idx < 0 or idx >= len(state["jobs"]):
                return f"Invalid job number. Choose 1-{len(state['jobs'])}."
            indices = [idx]
        except ValueError:
            return "Usage: **apply [number]** or **apply all**"

    results = []
    for idx in indices:
        job = state["jobs"][idx]
        result = apply_to_job(state["resume_data"], job)
        entry = f"**{job['title']}** at {job['company']}\n  Status: {result['status']}"
        if result.get("apply_url"):
            entry += f"\n  [Apply Here]({result['apply_url']})"
        results.append(entry)

    return "Application materials prepared:\n\n" + "\n\n".join(results) + \
           "\n\nCover letters and application info have been saved."


def _handle_location(state: dict, text: str) -> str:
    parts = text.split(maxsplit=1)
    if len(parts) > 1:
        state["location"] = parts[1].strip()
        return f"Location set to: **{state['location']}**"
    return "Usage: **location [city, state]** (e.g., 'location San Francisco, CA')"


def _handle_freeform(state: dict) -> str:
    if not state["resume_data"]:
        return ("I'm your job application assistant! To get started, "
                "upload your resume using the button above.\n\n"
                "Type **help** for all available commands.")
    return ("I didn't quite understand that. Here's what I can do:\n"
            "- **search** - Find jobs matching your resume\n"
            "- **search [query]** - Search for specific roles\n"
            "- **apply [number]** - Apply to a specific job\n"
            "- **apply all** - Apply to all listed jobs\n"
            "- **profile** - View your parsed resume info\n"
            "- **history** - View past applications\n"
            "- **help** - Show all commands")


# ── Formatting helpers ───────────────────────────────────────────

def _welcome_message() -> str:
    return ("Welcome to the **Job Application Chatbot**!\n\n"
            "I'll help you find and apply to jobs based on your resume.\n\n"
            "To get started, upload your resume using the button above, "
            "or type **help** for all commands.")


def _help_message() -> str:
    return ("**Available Commands:**\n\n"
            "| Command | Description |\n"
            "|---------|-------------|\n"
            "| **search** | Search for jobs matching your resume |\n"
            "| **search [keywords]** | Search with specific keywords |\n"
            "| **location [city]** | Set your preferred job location |\n"
            "| **jobs** | Show current job listings |\n"
            "| **apply [number]** | Apply to a specific job |\n"
            "| **apply all** | Apply to all listed jobs |\n"
            "| **profile** | Show your parsed resume info |\n"
            "| **history** | View application history |\n"
            "| **help** | Show this help message |")


def _format_jobs(jobs: list[dict]) -> str:
    if not jobs:
        return "No jobs found yet. Try running a search first."
    lines = []
    for i, job in enumerate(jobs, 1):
        entry = (f"**[{i}] {job['title']}**\n"
                 f"  Company: {job['company']}\n"
                 f"  Location: {job['location']}\n"
                 f"  Source: {job.get('source', 'N/A')}")
        if job.get("url"):
            entry += f"\n  [View Job]({job['url']})"
        if job.get("summary"):
            entry += f"\n  {job['summary']}"
        lines.append(entry)
    return "\n\n".join(lines)


def _format_profile(data: dict) -> str:
    if not data:
        return "No resume loaded."
    skills = ", ".join(data.get("skills", [])) or "N/A"
    edu = data.get("education", "")
    exp = data.get("experience", "")
    return (f"**Name:** {data.get('name', 'N/A')}\n"
            f"**Email:** {data.get('email', 'N/A')}\n"
            f"**Phone:** {data.get('phone', 'N/A')}\n"
            f"**Skills:** {skills}\n"
            f"**Education:** {edu[:150] + '...' if len(edu) > 150 else edu or 'N/A'}\n"
            f"**Experience:** {exp[:150] + '...' if len(exp) > 150 else exp or 'N/A'}")


def _format_history() -> str:
    history = get_application_history()
    if not history:
        return "No applications on record yet."
    lines = [f"You have **{len(history)}** past application(s):\n"]
    for i, app in enumerate(history, 1):
        lines.append(
            f"**[{i}]** {app.get('job_title', 'Unknown')} at {app.get('company', 'Unknown')}\n"
            f"  Applied: {app.get('applied_date', 'N/A')}\n"
            f"  Status: {app.get('status', 'N/A')}"
        )
    return "\n\n".join(lines)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("FLASK_DEBUG", "0") == "1")
