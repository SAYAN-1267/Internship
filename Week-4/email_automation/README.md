# Email Automation System Using Python

A beginner-friendly Tkinter desktop application for composing and sending plain-text emails through Gmail SMTP. It supports multiple recipients and file attachments. It does not send any email until the user presses **Send Email**.

## Objectives and features

- Practice Python GUI programming, input validation, MIME email construction, and SMTP.
- Compose messages with sender, Google App Password, recipients, subject, and body.
- Send to multiple comma-separated recipients.
- Attach PDF, DOCX, TXT, JPG/JPEG, PNG, or another file type.
- Validate sender/recipient addresses, required fields, credentials, and attachment paths.
- Keep the GUI responsive by sending on a background thread and disable Send while delivery is in progress.
- Show a status and success/failure notification; clear the form or reset attachments.
- Keep credentials out of source code and logs; `.env` is ignored by Git.

## Technologies

- Python 3 and Tkinter: desktop interface (Tkinter is included with most Windows Python installations).
- `smtplib`: Gmail SMTP connection, STARTTLS, authentication, and message delivery.
- `email.message.EmailMessage`: standards-compliant message headers, body, and MIME attachments.
- `python-dotenv`: optional local `.env` defaults.
- `os`, `pathlib`, `re`, `mimetypes`, `ssl`, `threading`, and `queue`: paths, address checks, MIME types, TLS, and responsive UI.

## Project structure

```text
email_automation/
├── main.py
├── email_sender.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
└── attachments/       # place example files here if desired
```

## How SMTP works here

SMTP (Simple Mail Transfer Protocol) is used to submit outgoing mail to a mail server. `smtplib` is Python's standard-library SMTP client. The app connects to `smtp.gmail.com` on port `587`, negotiates TLS with STARTTLS, authenticates using the sender address and a Google App Password, and calls `send_message()` with an `EmailMessage`. The message and attachments are created separately from the GUI in `email_sender.py`.

## Gmail configuration

This app uses a Google **App Password**, never your normal Google account password. Google requires 2-Step Verification before an App Password can be created. In your Google Account, open **Security & sign-in**, enable **2-Step Verification**, then open **App passwords** (search for it in Google Account settings if needed) and create a password for this app. Copy the generated password into the masked password field. Google may hide App Passwords for some managed accounts, accounts using only security keys for 2-Step Verification, or accounts enrolled in Advanced Protection; an administrator may control work or school accounts. Google can revoke app passwords after the account password changes. See [Google's App Password help](https://support.google.com/accounts/answer/185833) and [2-Step Verification help](https://support.google.com/accounts/answer/185839).

Google recommends “Sign in with Google” when an app supports it. This educational example follows the requested SMTP/App Password approach.

## Install on Windows

Open PowerShell in this project folder:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, either allow it for the current terminal per your organization's policy or run the venv interpreter directly: `\.venv\Scripts\python.exe -m pip install -r requirements.txt`.

Optional: copy `.env.example` to `.env` and set `EMAIL_SENDER`. Avoid storing `EMAIL_APP_PASSWORD` in `.env` on shared machines. `.env` is in `.gitignore`.

## Run

```powershell
python main.py
```

Enter the sender Gmail address and App Password, recipient address(es), subject, and message. Click **Attach File…** if needed, then **Send Email**. You need an internet connection. A successful SMTP submission means Gmail accepted the message; final delivery can still depend on recipient mail systems.

## Tests

Run the local test suite without sending real email:

```powershell
python -m unittest discover -s tests -v
```

The suite checks validation, required values, multiple recipients, attachment handling, mocked SMTP delivery, and authentication failure. The GUI should be launched on a desktop with Tk support; a headless environment may not provide a display.

### Diagnose “Connection unexpectedly closed”

In PowerShell, run this handshake check from the project folder. It does not log in or send an email:

```powershell
python -c "import smtplib, ssl; s=smtplib.SMTP('smtp.gmail.com', 587, timeout=15); print('SMTP greeting:', s.noop()); print('STARTTLS:', s.starttls(context=ssl.create_default_context())[0]); s.quit()"
```

If it fails before printing `STARTTLS: 220`, check VPN/proxy settings and antivirus email or encrypted-connection scanning; then retry on another trusted network. `Test-NetConnection` only confirms that a TCP connection to the port opens, while this check also verifies Gmail's SMTP greeting and TLS upgrade. If the handshake passes but sending fails, verify the sender address and App Password and check whether Gmail is temporarily limiting the account. Never enable SMTP debug logging while entering credentials, because protocol logs can expose authentication data.

## Future improvements

- Add address book/contact groups and HTML templates.
- Add a send preview and confirmation for large recipient lists.
- Add OAuth-based Gmail authorization instead of App Password authentication.
- Add delivery history without recording credentials or message contents.
