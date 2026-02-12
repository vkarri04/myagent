"""Job application module - generates cover letters and prepares application materials."""

import os
import json
from datetime import datetime

from config import APPLICATIONS_DIR


def generate_cover_letter(resume_data: dict, job: dict) -> str:
    """Generate a tailored cover letter for a specific job listing.

    Args:
        resume_data: Parsed resume dictionary.
        job: Job listing dictionary with title, company, summary.

    Returns:
        A cover letter string.
    """
    name = resume_data.get("name", "Applicant")
    email = resume_data.get("email", "")
    phone = resume_data.get("phone", "")
    skills = resume_data.get("skills", [])
    experience = resume_data.get("experience", "")

    today = datetime.now().strftime("%B %d, %Y")
    skills_text = ", ".join(skills[:8]) if skills else "various relevant technologies"

    # Build a brief experience highlight
    exp_lines = [line.strip() for line in experience.split("\n") if line.strip()]
    exp_highlight = exp_lines[0] if exp_lines else "a strong professional background"

    letter = f"""{name}
{email}
{phone}
{today}

Hiring Manager
{job.get('company', 'Company')}
Re: {job.get('title', 'Open Position')}

Dear Hiring Manager,

I am writing to express my strong interest in the {job.get('title', 'open position')} role at {job.get('company', 'your company')}. With my expertise in {skills_text}, I am confident I can make a meaningful contribution to your team.

In my professional experience, I have {exp_highlight.lower() if not exp_highlight[0].isupper() else exp_highlight.lower()}. This background has equipped me with the practical skills and problem-solving mindset needed to excel in this role.

I am particularly drawn to this opportunity because it aligns with my skills in {skills_text.split(',')[0].strip() if skills else 'technology'}. I am eager to bring my experience to {job.get('company', 'your organization')} and contribute to your continued success.

I would welcome the opportunity to discuss how my qualifications align with your needs. Thank you for considering my application.

Sincerely,
{name}
"""
    return letter


def prepare_application(resume_data: dict, job: dict) -> dict:
    """Prepare a complete application package for a job.

    Args:
        resume_data: Parsed resume dictionary.
        job: Job listing dictionary.

    Returns:
        Dictionary with application details and file paths.
    """
    os.makedirs(APPLICATIONS_DIR, exist_ok=True)

    # Create a safe filename from company and title
    safe_name = _safe_filename(f"{job.get('company', 'unknown')}_{job.get('title', 'job')}")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base_name = f"{safe_name}_{timestamp}"

    # Generate cover letter
    cover_letter = generate_cover_letter(resume_data, job)
    cover_letter_path = os.path.join(APPLICATIONS_DIR, f"{base_name}_cover_letter.txt")
    with open(cover_letter_path, "w", encoding="utf-8") as f:
        f.write(cover_letter)

    # Save application metadata
    application_info = {
        "job_title": job.get("title", ""),
        "company": job.get("company", ""),
        "location": job.get("location", ""),
        "job_url": job.get("url", ""),
        "source": job.get("source", ""),
        "applicant_name": resume_data.get("name", ""),
        "applicant_email": resume_data.get("email", ""),
        "applied_date": datetime.now().isoformat(),
        "cover_letter_file": cover_letter_path,
        "status": "prepared",
    }

    info_path = os.path.join(APPLICATIONS_DIR, f"{base_name}_info.json")
    with open(info_path, "w", encoding="utf-8") as f:
        json.dump(application_info, f, indent=2)

    return {
        "application_info": application_info,
        "cover_letter_path": cover_letter_path,
        "info_path": info_path,
        "cover_letter": cover_letter,
    }


def apply_to_job(resume_data: dict, job: dict) -> dict:
    """Apply to a job: prepare materials and provide the application link.

    Note: Actual form submission to job boards requires browser automation
    (e.g., Selenium) and is board-specific. This function prepares all
    materials and returns the application URL for the user to complete.

    Args:
        resume_data: Parsed resume dictionary.
        job: Job listing dictionary.

    Returns:
        Dictionary with application status and details.
    """
    result = prepare_application(resume_data, job)

    return {
        "status": "ready",
        "message": (
            f"Application materials prepared for {job.get('title')} at {job.get('company')}. "
            f"Cover letter saved to: {result['cover_letter_path']}"
        ),
        "apply_url": job.get("url", ""),
        "cover_letter_path": result["cover_letter_path"],
        "info_path": result["info_path"],
    }


def get_application_history() -> list[dict]:
    """Load all previous application records.

    Returns:
        List of application info dictionaries.
    """
    if not os.path.isdir(APPLICATIONS_DIR):
        return []

    history = []
    for filename in sorted(os.listdir(APPLICATIONS_DIR)):
        if filename.endswith("_info.json"):
            path = os.path.join(APPLICATIONS_DIR, filename)
            with open(path, "r", encoding="utf-8") as f:
                history.append(json.load(f))
    return history


def _safe_filename(name: str) -> str:
    """Convert a string to a safe filename."""
    safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in name)
    return safe[:80].strip("_")
