"""Configuration for the job application chatbot."""

import os

# Job search settings
DEFAULT_SEARCH_RESULTS = 10
SUPPORTED_RESUME_FORMATS = [".pdf", ".docx", ".txt"]

# Job board base URLs (for search result links)
JOB_BOARDS = {
    "indeed": "https://www.indeed.com/jobs",
    "linkedin": "https://www.linkedin.com/jobs/search",
    "glassdoor": "https://www.glassdoor.com/Job",
}

# Application output directory
APPLICATIONS_DIR = os.path.join(os.path.dirname(__file__), "applications")
