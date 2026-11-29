"""Email creation, validation, and Gmail SMTP delivery helpers."""

from email.message import EmailMessage
from email.utils import parseaddr
import mimetypes
import os
from pathlib import Path
import re
import smtplib
import ssl

SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
_EMAIL_RE = re.compile(r"^[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+$")


def is_valid_email(address: str) -> bool:
    """Return whether address looks like a single email address."""
    if not isinstance(address, str):
        return False
    address = address.strip()
    parsed_name, parsed_address = parseaddr(address)
    return not parsed_name and parsed_address == address and bool(_EMAIL_RE.fullmatch(address))


def parse_recipients(value: str) -> list[str]:
    """Split comma-separated recipients and reject empty/invalid entries."""
    recipients = [item.strip() for item in value.split(",") if item.strip()]
    if not recipients:
        raise ValueError("Enter at least one recipient email address.")
    invalid = [item for item in recipients if not is_valid_email(item)]
    if invalid:
        raise ValueError("Invalid recipient email address: " + ", ".join(invalid))
    return recipients


def create_message(sender: str, recipients: list[str], subject: str, body: str,
                   attachment_paths: list[str] | None = None) -> EmailMessage:
    """Build a plain-text EmailMessage and add any selected files."""
    if not is_valid_email(sender):
        raise ValueError("Enter a valid sender email address.")
    if not recipients or any(not is_valid_email(item) for item in recipients):
        raise ValueError("Enter one or more valid recipient email addresses.")
    if not subject.strip():
        raise ValueError("Subject cannot be empty.")
    if not body.strip():
        raise ValueError("Message body cannot be empty.")

    message = EmailMessage()
    message["From"] = sender.strip()
    message["To"] = ", ".join(recipients)
    message["Subject"] = subject.strip()
    message.set_content(body)

    for raw_path in attachment_paths or []:
        path = Path(raw_path)
        if not path.is_file():
            raise ValueError(f"Attachment file does not exist: {path}")
        content_type, _ = mimetypes.guess_type(path.name)
        if content_type is None:
            content_type = "application/octet-stream"
        maintype, subtype = content_type.split("/", 1)
        with path.open("rb") as attachment:
            message.add_attachment(attachment.read(), maintype=maintype,
                                  subtype=subtype, filename=path.name)
    return message


def send_email(sender: str, app_password: str, recipients: list[str], subject: str,
               body: str, attachment_paths: list[str] | None = None) -> None:
    """Send through Gmail SMTP with STARTTLS; never log or return credentials."""
    if not sender.strip() or not app_password.strip():
        raise ValueError("Sender email and Google App Password are required.")
    message = create_message(sender, recipients, subject, body, attachment_paths)
    context = ssl.create_default_context()
    with smtplib.SMTP(SMTP_SERVER, SMTP_PORT, timeout=30) as smtp:
        smtp.ehlo()
        smtp.starttls(context=context)
        smtp.ehlo()
        smtp.login(sender.strip(), app_password.strip())
        smtp.send_message(message)

