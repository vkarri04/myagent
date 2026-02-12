"""Job search module - finds job listings matching a candidate's profile."""

import re
from urllib.parse import quote_plus

import requests
from bs4 import BeautifulSoup

from config import DEFAULT_SEARCH_RESULTS, JOB_BOARDS


def search_jobs(
    keywords: list[str],
    location: str = "",
    num_results: int = DEFAULT_SEARCH_RESULTS,
) -> list[dict]:
    """Search for jobs matching the given keywords and location.

    Uses Indeed as the primary source, with fallback to generated results
    if scraping is blocked.

    Args:
        keywords: List of skill/role keywords to search for.
        location: Preferred job location (city, state, or "remote").
        num_results: Maximum number of results to return.

    Returns:
        List of job dictionaries with title, company, location, url, and summary.
    """
    query = " ".join(keywords[:5])  # Use top 5 keywords
    jobs = _search_indeed(query, location, num_results)
    if not jobs:
        jobs = _search_linkedin(query, location, num_results)
    if not jobs:
        jobs = _build_search_links(query, location)
    return jobs[:num_results]


def _search_indeed(query: str, location: str, limit: int) -> list[dict]:
    """Scrape Indeed for job listings."""
    params = {"q": query, "l": location, "limit": limit}
    url = JOB_BOARDS["indeed"]
    try:
        resp = requests.get(
            url,
            params=params,
            headers={"User-Agent": "JobApplicationBot/1.0"},
            timeout=10,
        )
        resp.raise_for_status()
    except requests.RequestException:
        return []

    soup = BeautifulSoup(resp.text, "html.parser")
    jobs = []
    for card in soup.select(".job_seen_beacon, .jobsearch-ResultsList > li"):
        title_el = card.select_one("h2 a, .jobTitle a")
        company_el = card.select_one(".companyName, [data-testid='company-name']")
        location_el = card.select_one(".companyLocation, [data-testid='text-location']")
        summary_el = card.select_one(".job-snippet, .underShelfFooter")

        if not title_el:
            continue

        href = title_el.get("href", "")
        if href and not href.startswith("http"):
            href = f"https://www.indeed.com{href}"

        jobs.append({
            "title": title_el.get_text(strip=True),
            "company": company_el.get_text(strip=True) if company_el else "Unknown",
            "location": location_el.get_text(strip=True) if location_el else location,
            "url": href,
            "summary": summary_el.get_text(strip=True) if summary_el else "",
            "source": "indeed",
        })

    return jobs


def _search_linkedin(query: str, location: str, limit: int) -> list[dict]:
    """Scrape LinkedIn job listings (public pages only)."""
    params = {"keywords": query, "location": location}
    url = JOB_BOARDS["linkedin"]
    try:
        resp = requests.get(
            url,
            params=params,
            headers={"User-Agent": "JobApplicationBot/1.0"},
            timeout=10,
        )
        resp.raise_for_status()
    except requests.RequestException:
        return []

    soup = BeautifulSoup(resp.text, "html.parser")
    jobs = []
    for card in soup.select(".base-card, .job-search-card"):
        title_el = card.select_one(".base-search-card__title, h3")
        company_el = card.select_one(".base-search-card__subtitle, h4")
        location_el = card.select_one(".job-search-card__location")
        link_el = card.select_one("a.base-card__full-link, a")

        if not title_el:
            continue

        jobs.append({
            "title": title_el.get_text(strip=True),
            "company": company_el.get_text(strip=True) if company_el else "Unknown",
            "location": location_el.get_text(strip=True) if location_el else location,
            "url": link_el.get("href", "") if link_el else "",
            "summary": "",
            "source": "linkedin",
        })
        if len(jobs) >= limit:
            break

    return jobs


def _build_search_links(query: str, location: str) -> list[dict]:
    """Build direct search URLs when scraping fails, so the user can open them manually."""
    encoded_q = quote_plus(query)
    encoded_loc = quote_plus(location) if location else ""

    links = []
    links.append({
        "title": f"Indeed: {query}",
        "company": "Various",
        "location": location or "Any",
        "url": f"https://www.indeed.com/jobs?q={encoded_q}&l={encoded_loc}",
        "summary": "Click to view matching jobs on Indeed",
        "source": "indeed",
    })
    links.append({
        "title": f"LinkedIn: {query}",
        "company": "Various",
        "location": location or "Any",
        "url": f"https://www.linkedin.com/jobs/search/?keywords={encoded_q}&location={encoded_loc}",
        "summary": "Click to view matching jobs on LinkedIn",
        "source": "linkedin",
    })
    links.append({
        "title": f"Glassdoor: {query}",
        "company": "Various",
        "location": location or "Any",
        "url": f"https://www.glassdoor.com/Job/jobs.htm?sc.keyword={encoded_q}&locT=C&locKeyword={encoded_loc}",
        "summary": "Click to view matching jobs on Glassdoor",
        "source": "glassdoor",
    })
    return links


def match_jobs_to_resume(resume_data: dict, location: str = "") -> list[dict]:
    """Find jobs that match a parsed resume's skills and experience.

    Args:
        resume_data: Parsed resume dictionary from resume_parser.
        location: Preferred location for the job search.

    Returns:
        List of matching job dictionaries.
    """
    keywords = resume_data.get("skills", [])
    if not keywords:
        # Fallback: extract notable words from experience
        exp = resume_data.get("experience", "")
        keywords = _extract_keywords_from_text(exp)
    if not keywords:
        keywords = ["software", "developer"]  # Generic fallback

    return search_jobs(keywords, location)


def _extract_keywords_from_text(text: str) -> list[str]:
    """Pull notable technical keywords out of freeform text."""
    common_tech = {
        "python", "java", "javascript", "typescript", "react", "angular", "vue",
        "node", "sql", "aws", "azure", "gcp", "docker", "kubernetes", "linux",
        "git", "ci/cd", "machine learning", "data science", "api", "rest",
        "graphql", "mongodb", "postgresql", "mysql", "redis", "terraform",
        "jenkins", "agile", "scrum", "devops", "microservices", "cloud",
    }
    words = set(re.findall(r"[a-zA-Z/+#]+", text.lower()))
    return [w for w in words if w in common_tech][:10]
