# Job Application Chatbot

A CLI chatbot that helps you find and apply to jobs based on your resume. It parses your resume, searches job boards for matching positions, generates tailored cover letters, and prepares application materials.

## Features

- **Resume Parsing** - Extracts name, email, phone, skills, experience, and education from PDF, DOCX, or TXT resumes
- **Job Search** - Searches Indeed, LinkedIn, and Glassdoor for matching positions
- **Cover Letter Generation** - Creates tailored cover letters for each application
- **Application Tracking** - Saves application history and materials locally

## Setup

```bash
pip install -r requirements.txt
```

## Usage

### Interactive mode

```bash
python main.py
```

### With a pre-loaded resume

```bash
python main.py --resume /path/to/resume.pdf --location "San Francisco, CA"
```

## Chatbot Commands

| Command | Description |
|---|---|
| `resume <path>` | Load and parse your resume (PDF, DOCX, TXT) |
| `location <city>` | Set your preferred job location |
| `search` | Search for jobs matching your resume |
| `search <keywords>` | Search for jobs with specific keywords |
| `jobs` | Show current job listings |
| `apply <number>` | Apply to a specific job from the list |
| `apply all` | Apply to all listed jobs |
| `profile` | Show your parsed resume information |
| `history` | View your application history |
| `help` | Show all commands |
| `quit` | Exit the chatbot |

## Project Structure

```
myagent/
  main.py           - Entry point with CLI argument support
  chatbot.py         - Conversational interface and command routing
  resume_parser.py   - Resume file parsing (PDF, DOCX, TXT)
  job_search.py      - Job search across multiple boards
  job_applier.py     - Cover letter generation and application prep
  config.py          - Configuration settings
  requirements.txt   - Python dependencies
  applications/      - Generated cover letters and application records
```