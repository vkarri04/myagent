"""Chatbot interface - conversational CLI for the job application assistant."""

import os
import sys

from config import SUPPORTED_RESUME_FORMATS
from resume_parser import parse_resume
from job_search import search_jobs, match_jobs_to_resume
from job_applier import apply_to_job, get_application_history


class JobApplicationChatbot:
    """Interactive CLI chatbot that guides users through job searching and applying."""

    def __init__(self):
        self.resume_data = None
        self.resume_path = None
        self.jobs = []
        self.location = ""
        self.running = True

    def run(self):
        """Main conversation loop."""
        self._print_welcome()
        while self.running:
            try:
                user_input = input("\nYou: ").strip()
            except (EOFError, KeyboardInterrupt):
                self._print_bot("\nGoodbye! Good luck with your job search!")
                break

            if not user_input:
                continue

            self._handle_input(user_input)

    def _handle_input(self, text: str):
        """Route user input to the appropriate handler."""
        lower = text.lower()

        if lower in ("quit", "exit", "bye", "q"):
            self._print_bot("Goodbye! Good luck with your job search!")
            self.running = False
        elif lower in ("help", "h", "?"):
            self._print_help()
        elif lower.startswith("resume") or lower.startswith("upload"):
            self._handle_resume(text)
        elif lower.startswith("search") or lower.startswith("find"):
            self._handle_search(text)
        elif lower.startswith("apply"):
            self._handle_apply(text)
        elif lower in ("jobs", "list", "results"):
            self._show_jobs()
        elif lower in ("profile", "info", "me"):
            self._show_profile()
        elif lower in ("history", "applications"):
            self._show_history()
        elif lower.startswith("location") or lower.startswith("loc "):
            self._handle_location(text)
        else:
            self._handle_freeform(text)

    # ── Resume handling ──────────────────────────────────────────────

    def _handle_resume(self, text: str):
        """Parse and load a resume file."""
        # Try to extract a file path from the input
        path = self._extract_path(text)
        if not path:
            self._print_bot(
                "Please provide the path to your resume file.\n"
                f"Supported formats: {', '.join(SUPPORTED_RESUME_FORMATS)}\n"
                "Example: resume /path/to/my_resume.pdf"
            )
            return

        path = os.path.expanduser(path)
        if not os.path.isfile(path):
            self._print_bot(f"File not found: {path}\nPlease check the path and try again.")
            return

        ext = os.path.splitext(path)[1].lower()
        if ext not in SUPPORTED_RESUME_FORMATS:
            self._print_bot(
                f"Unsupported format: {ext}\n"
                f"Supported formats: {', '.join(SUPPORTED_RESUME_FORMATS)}"
            )
            return

        try:
            self._print_bot("Parsing your resume...")
            self.resume_data = parse_resume(path)
            self.resume_path = path
            self._print_bot("Resume loaded successfully! Here's what I found:\n")
            self._show_profile()
            self._print_bot(
                "\nWhat would you like to do next?\n"
                "  - Type 'search' to find matching jobs\n"
                "  - Type 'search <keywords>' to search for specific roles\n"
                "  - Type 'location <city>' to set your preferred location"
            )
        except Exception as e:
            self._print_bot(f"Error parsing resume: {e}")

    # ── Job search ───────────────────────────────────────────────────

    def _handle_search(self, text: str):
        """Search for jobs based on resume or custom keywords."""
        parts = text.split(maxsplit=1)
        custom_keywords = parts[1] if len(parts) > 1 else ""

        if custom_keywords:
            keywords = [k.strip() for k in custom_keywords.replace(",", " ").split()]
            self._print_bot(f"Searching for jobs matching: {', '.join(keywords)}...")
            self.jobs = search_jobs(keywords, self.location)
        elif self.resume_data:
            self._print_bot("Searching for jobs matching your resume profile...")
            self.jobs = match_jobs_to_resume(self.resume_data, self.location)
        else:
            self._print_bot(
                "No resume loaded yet. You can either:\n"
                "  - Load your resume first: resume /path/to/resume.pdf\n"
                "  - Search with keywords: search python developer"
            )
            return

        if self.jobs:
            self._print_bot(f"Found {len(self.jobs)} job(s):\n")
            self._show_jobs()
            self._print_bot(
                "\nTo apply, type 'apply <number>' (e.g., 'apply 1')\n"
                "To apply to all, type 'apply all'"
            )
        else:
            self._print_bot("No jobs found. Try different keywords or adjust your location.")

    # ── Job application ──────────────────────────────────────────────

    def _handle_apply(self, text: str):
        """Apply to one or more jobs."""
        if not self.resume_data:
            self._print_bot("Please load your resume first: resume /path/to/resume.pdf")
            return

        if not self.jobs:
            self._print_bot("No jobs to apply to. Run a search first: search <keywords>")
            return

        parts = text.split(maxsplit=1)
        target = parts[1].strip() if len(parts) > 1 else ""

        if target.lower() == "all":
            indices = list(range(len(self.jobs)))
        else:
            try:
                idx = int(target) - 1
                if idx < 0 or idx >= len(self.jobs):
                    self._print_bot(f"Invalid job number. Choose 1-{len(self.jobs)}.")
                    return
                indices = [idx]
            except ValueError:
                self._print_bot("Usage: apply <number> or apply all")
                return

        for idx in indices:
            job = self.jobs[idx]
            self._print_bot(f"\nPreparing application for: {job['title']} at {job['company']}...")
            result = apply_to_job(self.resume_data, job)
            self._print_bot(f"  Status: {result['status']}")
            self._print_bot(f"  Cover letter: {result['cover_letter_path']}")
            if result.get("apply_url"):
                self._print_bot(f"  Apply here: {result['apply_url']}")

        self._print_bot(
            "\nApplication materials have been saved to the 'applications/' folder.\n"
            "Open the URLs above to complete your applications on the job board."
        )

    # ── Location ─────────────────────────────────────────────────────

    def _handle_location(self, text: str):
        """Set preferred job location."""
        parts = text.split(maxsplit=1)
        if len(parts) > 1:
            self.location = parts[1].strip()
            self._print_bot(f"Location set to: {self.location}")
        else:
            self._print_bot("Usage: location <city, state> (e.g., 'location San Francisco, CA')")

    # ── Freeform input ───────────────────────────────────────────────

    def _handle_freeform(self, text: str):
        """Handle unrecognized input with contextual guidance."""
        if not self.resume_data:
            self._print_bot(
                "I'm your job application assistant. To get started, "
                "load your resume:\n"
                "  resume /path/to/your_resume.pdf\n\n"
                "Type 'help' for all available commands."
            )
        else:
            self._print_bot(
                "I didn't quite understand that. Here's what I can do:\n"
                "  - search          Find jobs matching your resume\n"
                "  - search <query>  Search for specific roles\n"
                "  - apply <number>  Apply to a specific job\n"
                "  - apply all       Apply to all listed jobs\n"
                "  - profile         View your parsed resume info\n"
                "  - history         View past applications\n"
                "  - help            Show all commands"
            )

    # ── Display helpers ──────────────────────────────────────────────

    def _show_jobs(self):
        """Display the current job listings."""
        if not self.jobs:
            self._print_bot("No jobs found yet. Try running a search first.")
            return

        for i, job in enumerate(self.jobs, 1):
            self._print_bot(
                f"  [{i}] {job['title']}\n"
                f"      Company:  {job['company']}\n"
                f"      Location: {job['location']}\n"
                f"      Source:   {job.get('source', 'N/A')}\n"
                f"      URL:      {job.get('url', 'N/A')}"
            )
            if job.get("summary"):
                self._print_bot(f"      Summary:  {job['summary']}")

    def _show_profile(self):
        """Display parsed resume information."""
        if not self.resume_data:
            self._print_bot("No resume loaded yet. Use: resume /path/to/resume.pdf")
            return

        d = self.resume_data
        self._print_bot(f"  Name:      {d.get('name', 'N/A')}")
        self._print_bot(f"  Email:     {d.get('email', 'N/A')}")
        self._print_bot(f"  Phone:     {d.get('phone', 'N/A')}")
        skills = d.get("skills", [])
        self._print_bot(f"  Skills:    {', '.join(skills) if skills else 'N/A'}")
        edu = d.get("education", "")
        if edu:
            self._print_bot(f"  Education: {edu[:120]}...")
        exp = d.get("experience", "")
        if exp:
            self._print_bot(f"  Experience: {exp[:120]}...")

    def _show_history(self):
        """Display past application history."""
        history = get_application_history()
        if not history:
            self._print_bot("No applications on record yet.")
            return

        self._print_bot(f"You have {len(history)} past application(s):\n")
        for i, app in enumerate(history, 1):
            self._print_bot(
                f"  [{i}] {app.get('job_title', 'Unknown')} at {app.get('company', 'Unknown')}\n"
                f"      Applied: {app.get('applied_date', 'N/A')}\n"
                f"      Status:  {app.get('status', 'N/A')}"
            )

    def _print_welcome(self):
        """Print the welcome message."""
        self._print_bot(
            "Welcome to the Job Application Chatbot!\n"
            "I'll help you find and apply to jobs based on your resume.\n\n"
            "To get started, load your resume:\n"
            "  resume /path/to/your_resume.pdf\n\n"
            "Type 'help' for all available commands."
        )

    def _print_help(self):
        """Print all available commands."""
        self._print_bot(
            "Available commands:\n"
            "  resume <path>       Load and parse your resume (PDF, DOCX, TXT)\n"
            "  location <city>     Set your preferred job location\n"
            "  search              Search for jobs matching your resume\n"
            "  search <keywords>   Search for jobs with specific keywords\n"
            "  jobs                Show current job listings\n"
            "  apply <number>      Apply to a specific job from the list\n"
            "  apply all           Apply to all listed jobs\n"
            "  profile             Show your parsed resume information\n"
            "  history             View your application history\n"
            "  help                Show this help message\n"
            "  quit                Exit the chatbot"
        )

    # ── Utilities ────────────────────────────────────────────────────

    @staticmethod
    def _extract_path(text: str) -> str:
        """Extract a file path from user input."""
        parts = text.split(maxsplit=1)
        return parts[1].strip() if len(parts) > 1 else ""

    @staticmethod
    def _print_bot(message: str):
        """Print a bot message."""
        for line in message.split("\n"):
            print(f"Bot: {line}")
