#!/usr/bin/env python3
"""Job Application Chatbot - main entry point.

Usage:
    python main.py                   Start the interactive chatbot
    python main.py --resume FILE     Start with a pre-loaded resume
    python main.py --help            Show usage information
"""

import argparse
import sys

from chatbot import JobApplicationChatbot


def main():
    parser = argparse.ArgumentParser(
        description="Job Application Chatbot - find and apply to jobs using your resume"
    )
    parser.add_argument(
        "--resume", "-r",
        type=str,
        help="Path to your resume file (PDF, DOCX, or TXT)",
    )
    parser.add_argument(
        "--location", "-l",
        type=str,
        default="",
        help="Preferred job location (e.g., 'San Francisco, CA' or 'remote')",
    )
    args = parser.parse_args()

    bot = JobApplicationChatbot()

    # Pre-load resume if provided via CLI
    if args.resume:
        bot._handle_resume(f"resume {args.resume}")

    if args.location:
        bot.location = args.location
        print(f"Bot: Location set to: {args.location}")

    bot.run()


if __name__ == "__main__":
    main()
