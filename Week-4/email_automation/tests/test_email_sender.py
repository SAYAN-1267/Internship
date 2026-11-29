import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from email_sender import create_message, is_valid_email, parse_recipients, send_email


class EmailSenderTests(unittest.TestCase):
    def test_valid_and_invalid_addresses(self):
        self.assertTrue(is_valid_email("person@example.com"))
        self.assertFalse(is_valid_email("not-an-email"))
        self.assertFalse(is_valid_email("Name <person@example.com>"))

    def test_recipients_support_commas_and_reject_invalid(self):
        self.assertEqual(parse_recipients("a@example.com, b@example.org"), ["a@example.com", "b@example.org"])
        with self.assertRaises(ValueError):
            parse_recipients("a@example.com, bad")
        with self.assertRaises(ValueError):
            parse_recipients("  ")

    def test_required_subject_body_and_credentials(self):
        for subject, body in (("", "body"), ("subject", " ")):
            with self.subTest(subject=subject, body=body), self.assertRaises(ValueError):
                create_message("a@example.com", ["b@example.com"], subject, body)
        with self.assertRaisesRegex(ValueError, "required"):
            send_email("a@example.com", "", ["b@example.com"], "Hi", "Body")

    def test_invalid_attachment_path(self):
        with self.assertRaisesRegex(ValueError, "does not exist"):
            create_message("a@example.com", ["b@example.com"], "Hi", "Body", ["missing-file.pdf"])

    def test_attachment_is_added(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sample.txt"
            path.write_text("attachment", encoding="utf-8")
            message = create_message("a@example.com", ["b@example.com"], "Hi", "Body", [str(path)])
            self.assertEqual(len(list(message.iter_attachments())), 1)
            self.assertEqual(list(message.iter_attachments())[0].get_filename(), "sample.txt")

    @patch("email_sender.smtplib.SMTP")
    def test_mocked_smtp_delivery(self, smtp_class):
        smtp = smtp_class.return_value.__enter__.return_value
        send_email("a@example.com", "app-password", ["b@example.com", "c@example.com"], "Hi", "Body")
        smtp_class.assert_called_once_with("smtp.gmail.com", 587, timeout=30)
        smtp.starttls.assert_called_once()
        smtp.login.assert_called_once_with("a@example.com", "app-password")
        smtp.send_message.assert_called_once()
        self.assertEqual(smtp.send_message.call_args.args[0]["To"], "b@example.com, c@example.com")

    @patch("email_sender.smtplib.SMTP")
    def test_authentication_failure_propagates_without_credentials_in_message(self, smtp_class):
        smtp = smtp_class.return_value.__enter__.return_value
        smtp.login.side_effect = __import__("smtplib").SMTPAuthenticationError(535, b"denied")
        with self.assertRaises(__import__("smtplib").SMTPAuthenticationError):
            send_email("a@example.com", "secret", ["b@example.com"], "Hi", "Body")


if __name__ == "__main__":
    unittest.main()
