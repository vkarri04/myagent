# Job Application Chatbot

A chatbot that helps you find and apply to jobs based on your resume. It parses your resume, searches job boards for matching positions, generates tailored cover letters, and prepares application materials.

Available as both a CLI tool and a web app deployed at **karrigroup.com**.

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

## Web App

### Run locally

```bash
pip install -r requirements.txt
python app.py
```

Then open http://localhost:5000 in your browser.

### Deploy to a server (karrigroup.com)

#### Prerequisites
- A Linux server (Ubuntu 22.04+ recommended) with Docker and Docker Compose installed
- Your domain (karrigroup.com) DNS pointed to your server's IP address

#### 1. Set up DNS on Namecheap

Log in to Namecheap and go to **Domain List > karrigroup.com > Manage > Advanced DNS**. Set these records:

| Type | Host | Value | TTL |
|------|------|-------|-----|
| A Record | @ | `YOUR_SERVER_IP` | Automatic |
| A Record | www | `YOUR_SERVER_IP` | Automatic |

Delete any default parking page records. DNS propagation can vary, so wait for the records to take effect before proceeding.

#### 2. Clone and deploy

```bash
ssh root@YOUR_SERVER_IP

git clone https://github.com/vkarri04/myagent.git
cd myagent

# Set a random secret key
echo "SECRET_KEY=$(openssl rand -hex 32)" > .env

# First-time setup with SSL
./setup-ssl.sh your-email@example.com
```

#### 3. Verify

Open https://karrigroup.com in your browser. You should see the chatbot interface.

#### 4. Manage

```bash
# View logs
docker compose logs -f chatbot

# Restart services
docker compose restart

# Update code
git pull && docker compose up -d --build
```

## Project Structure

```
myagent/
  main.py            - CLI entry point
  app.py             - Flask web server
  chatbot.py         - Conversational interface and command routing
  resume_parser.py   - Resume file parsing (PDF, DOCX, TXT)
  job_search.py      - Job search across multiple boards
  job_applier.py     - Cover letter generation and application prep
  config.py          - Configuration settings
  requirements.txt   - Python dependencies
  static/            - Frontend (HTML, CSS, JS)
  nginx/             - Nginx reverse proxy config
  Dockerfile         - Container build
  docker-compose.yml - Multi-container orchestration
  setup-ssl.sh       - First-time SSL setup script
  applications/      - Generated cover letters and application records
```