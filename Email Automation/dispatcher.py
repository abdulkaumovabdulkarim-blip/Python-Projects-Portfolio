# main.py
# PYTHON PROJECTS - "Email Automation"

# Abdulqayumov Abdukarim
import csv
import os
import smtplib
import ssl
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
CONTACTS_FILE = BASE_DIR / "contacts.csv"
TEXT_TEMPLATE = BASE_DIR / "template.txt"
HTML_TEMPLATE = BASE_DIR / "template.html"
SUBJECT = "Reminder: report due {due_date}"


def load_config():
    """Load credentials from .env / environment variables."""
    load_dotenv(BASE_DIR / ".env")
    attachment_rel = os.getenv("ATTACHMENT", "attachments/report.pdf")
    config = {
        "address": os.getenv("EMAIL_ADDRESS"),
        "password": os.getenv("EMAIL_PASSWORD"),
        "host": os.getenv("SMTP_HOST", "smtp.gmail.com"),
        "port": int(os.getenv("SMTP_PORT", "465")),
        "attachment": BASE_DIR / attachment_rel,
    }
    if not config["address"] or not config["password"]:
        return None
    return config



def read_contacts(path):
    with open(path, newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def read_text(path):
    return Path(path).read_text(encoding="utf-8")


def build_message(sender, contact, text_template, html_template, attachment_path):
    """Create a multipart email: plain text + HTML + attachment."""
    message = MIMEMultipart("mixed")
    message["From"] = sender
    message["To"] = contact["email"]
    message["Subject"] = SUBJECT.format(**contact)

    body = MIMEMultipart("alternative")
    body.attach(MIMEText(text_template.format(**contact), "plain", "utf-8"))
    body.attach(MIMEText(html_template.format(**contact), "html", "utf-8"))
    message.attach(body)

    path = Path(attachment_path)
    with open(path, "rb") as file:
        part = MIMEApplication(file.read(), Name=path.name)
    part["Content-Disposition"] = f'attachment; filename="{path.name}"'
    message.attach(part)
    return message


def main():
    print("--- Automatic Email Dispatcher ---")

    print("Loading credentials from environment...", end=" ")
    config = load_config()
    if config is None:
        print("FAILED")
        print("Set EMAIL_ADDRESS and EMAIL_PASSWORD in a `.env` file (see .env.example).")
        return
    print("OK")

    print(f"Reading contacts from `{CONTACTS_FILE}`...", end=" ")
    try:
        contacts = read_contacts(CONTACTS_FILE)
        text_template = read_text(TEXT_TEMPLATE)
        html_template = read_text(HTML_TEMPLATE)
    except FileNotFoundError as error:
        print(f"FAILED ({error})")
        return
    print(f"Found {len(contacts)} recipients.")

    print(f"\nConnecting to SMTP server ({config['host']}:465)...", end=" ")
    try:
        context = ssl.create_default_context()
        server = smtplib.SMTP_SSL(config["host"], 465, context=context, timeout=15)
        server.login(config["address"], config["password"])
    except (smtplib.SMTPException, OSError) as error:
        print(f"FAILED ({error})")
        return
    print("Connected!")

    print("Connected!")

    sent, failed = 0, 0
    total = len(contacts)

    for number, contact in enumerate(contacts, start=1):
        print(f"\n[{number}/{total}] Preparing email for {contact.get('name')} ({contact.get('email')})...")
        try:
            message = build_message(
                config["address"], contact, text_template, html_template, config["attachment"]
            )
            print("  -> Rendered template successfully.")
            print(f"  -> Attached file: `{Path(config['attachment']).name}`.")
            server.send_message(message)
            print("  -> Status: Sent! ✅")
            sent += 1
        except Exception as error:  # keep going if one email fails
            print(f"  -> Status: Failed ❌ ({error})")
            failed += 1

    server.quit()

    print("\n--- Dispatch Summary ---")
    print(f"Total Attempted: {total}")
    print(f"Successful: {sent}")
    print(f"Failed: {failed}")


if __name__ == "__main__":
    main()
