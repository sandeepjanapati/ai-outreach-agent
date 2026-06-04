"""
Email Sender — Gmail SMTP using Python smtplib
"""

import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


class EmailSender:
    def __init__(self):
        self.host = os.getenv("SMTP_HOST", "smtp.gmail.com")
        self.port = int(os.getenv("SMTP_PORT", 587))
        self.username = os.getenv("SMTP_USERNAME", "")
        self.password = os.getenv("SMTP_PASSWORD", "")
        self.sender_name = os.getenv("SENDER_NAME", "Sandeep Janapati")
        self.sender_title = os.getenv("SENDER_TITLE", "Business Development, Xoxoday | Loyalife")

    def _clean_body(self, body: str) -> str:
        """Clean up the email body before sending."""
        clean = body

        # Remove SUBJECT line if Gemini included it in body
        lines = clean.split("\n")
        cleaned_lines = []
        for line in lines:
            if line.strip().upper().startswith("SUBJECT:"):
                continue  # skip subject line
            cleaned_lines.append(line)
        clean = "\n".join(cleaned_lines)

        # Replace [Your Name] placeholder with actual sender name
        clean = clean.replace("[Your Name]", self.sender_name)
        clean = clean.replace("[your name]", self.sender_name)
        clean = clean.replace("[Name]", self.sender_name)
        clean = clean.replace("[name]", self.sender_name)

        # Remove leading/trailing blank lines
        clean = clean.strip()

        return clean

    def send_email(self, to: str, subject: str, body: str) -> dict:
        """Send email via Gmail SMTP."""

        if not to or to == "nan" or "@" not in str(to):
            print(f"  ⚠️ No valid email for this contact. Skipping send.")
            return {"success": False, "message": "No valid email address", "dry_run": True}

        # Clean the body
        clean_body = self._clean_body(body)

        # Also clean subject — remove "SUBJECT:" prefix if present
        clean_subject = subject
        if clean_subject.upper().startswith("SUBJECT:"):
            clean_subject = clean_subject[8:].strip()

        if not self.username or not self.password:
            print(f"  📧 [DRY RUN] To: {to}")
            print(f"     Subject: {clean_subject}")
            print(f"     Body:\n{clean_body[:200]}...")
            return {"success": True, "message": "Dry run — no SMTP credentials", "dry_run": True}

        try:
            msg = MIMEMultipart()
            msg["From"] = f"{self.sender_name} <{self.username}>"
            msg["To"] = to
            msg["Subject"] = clean_subject

            # Send body as-is — no extra signature (Gemini already includes sign-off)
            msg.attach(MIMEText(clean_body, "plain"))

            with smtplib.SMTP(self.host, self.port) as server:
                server.starttls()
                server.login(self.username, self.password)
                server.sendmail(self.username, [to], msg.as_string())

            print(f"  ✅ Email SENT to {to}")
            return {"success": True, "message": f"Sent to {to}"}

        except Exception as e:
            print(f"  ❌ Email FAILED to {to}: {e}")
            return {"success": False, "message": str(e)}