"""Tkinter desktop interface for the Email Automation System."""

import os
import queue
import smtplib
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from dotenv import load_dotenv

from email_sender import is_valid_email, parse_recipients, send_email


class EmailAutomationApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Email Automation System")
        self.root.geometry("720x700")
        self.root.minsize(620, 600)
        self.root.configure(bg="#f3f6fb")
        self.attachments: list[str] = []
        self.result_queue: queue.Queue[tuple[bool, str]] = queue.Queue()
        self._build_ui()
        self.root.after(100, self._check_send_result)

    def _build_ui(self) -> None:
        style = ttk.Style()
        style.configure("TLabel", background="#f3f6fb", foreground="#243247", font=("Segoe UI", 10))
        style.configure("Header.TLabel", font=("Segoe UI", 20, "bold"), foreground="#183153")
        style.configure("Hint.TLabel", foreground="#607086", font=("Segoe UI", 9))
        style.configure("TButton", font=("Segoe UI", 10), padding=(12, 7))
        style.configure("Send.TButton", background="#1769aa", foreground="white", font=("Segoe UI", 10, "bold"))

        outer = ttk.Frame(self.root, padding=24)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="Email Automation System", style="Header.TLabel").pack(anchor="w")
        ttk.Label(outer, text="Compose and send email securely through Gmail SMTP.", style="Hint.TLabel").pack(anchor="w", pady=(2, 18))

        form = ttk.Frame(outer)
        form.pack(fill="both", expand=True)
        form.columnconfigure(1, weight=1)
        self.sender_var = tk.StringVar(value=os.getenv("EMAIL_SENDER", ""))
        self.password_var = tk.StringVar(value=os.getenv("EMAIL_APP_PASSWORD", ""))
        self.recipient_var = tk.StringVar()
        self.subject_var = tk.StringVar()
        self._field(form, 0, "Sender email", ttk.Entry(form, textvariable=self.sender_var))
        self._field(form, 1, "Google App Password", ttk.Entry(form, textvariable=self.password_var, show="•"))
        self._field(form, 2, "Recipient(s)", ttk.Entry(form, textvariable=self.recipient_var))
        ttk.Label(form, text="Separate multiple addresses with commas.", style="Hint.TLabel").grid(row=3, column=1, sticky="w", pady=(0, 9))
        self._field(form, 4, "Subject", ttk.Entry(form, textvariable=self.subject_var))

        ttk.Label(form, text="Message").grid(row=5, column=0, sticky="nw", padx=(0, 14), pady=(8, 6))
        self.body = tk.Text(form, height=12, wrap="word", font=("Segoe UI", 10), relief="solid", bd=1,
                            padx=9, pady=8, bg="white", fg="#243247", undo=True)
        self.body.grid(row=5, column=1, sticky="nsew", pady=(8, 12))
        form.rowconfigure(5, weight=1)

        attach_row = ttk.Frame(form)
        attach_row.grid(row=6, column=1, sticky="ew", pady=(2, 10))
        ttk.Button(attach_row, text="Attach File…", command=self._choose_attachment).pack(side="left")
        ttk.Button(attach_row, text="Reset attachment", command=self._reset_attachment).pack(side="left", padx=(8, 10))
        self.attachment_label = ttk.Label(attach_row, text="No attachments", style="Hint.TLabel")
        self.attachment_label.pack(side="left", fill="x", expand=True)

        self.status_var = tk.StringVar(value="Ready")
        ttk.Label(outer, textvariable=self.status_var, style="Hint.TLabel").pack(anchor="w", pady=(4, 10))
        buttons = ttk.Frame(outer)
        buttons.pack(fill="x")
        self.send_button = ttk.Button(buttons, text="Send Email", style="Send.TButton", command=self._send)
        self.send_button.pack(side="right")
        ttk.Button(buttons, text="Clear Form", command=self._clear).pack(side="right", padx=(0, 8))

    @staticmethod
    def _field(parent: ttk.Frame, row: int, label: str, widget: ttk.Widget) -> None:
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=(0, 14), pady=6)
        widget.grid(row=row, column=1, sticky="ew", pady=6, ipady=4)

    def _choose_attachment(self) -> None:
        paths = filedialog.askopenfilenames(
            title="Select attachment(s)",
            filetypes=[("Common documents and images", "*.pdf *.docx *.txt *.jpg *.jpeg *.png"), ("All files", "*.*")],
        )
        if paths:
            self.attachments = list(paths)
            names = [os.path.basename(path) for path in self.attachments]
            self.attachment_label.configure(text=", ".join(names))

    def _reset_attachment(self) -> None:
        self.attachments.clear()
        self.attachment_label.configure(text="No attachments")

    def _clear(self) -> None:
        self.sender_var.set("")
        self.password_var.set("")
        self.recipient_var.set("")
        self.subject_var.set("")
        self.body.delete("1.0", "end")
        self._reset_attachment()
        self.status_var.set("Form cleared")

    def _send(self) -> None:
        sender = self.sender_var.get().strip()
        password = self.password_var.get().strip()
        recipient_text = self.recipient_var.get().strip()
        subject = self.subject_var.get()
        body = self.body.get("1.0", "end-1c")
        if not sender:
            messagebox.showerror("Missing sender", "Enter the sender email address.", parent=self.root)
            return
        if not is_valid_email(sender):
            messagebox.showerror("Invalid sender", "Enter a valid sender email address.", parent=self.root)
            return
        if not recipient_text:
            messagebox.showerror("Missing recipient", "Enter at least one recipient email address.", parent=self.root)
            return
        try:
            recipients = parse_recipients(recipient_text)
        except ValueError as exc:
            messagebox.showerror("Invalid recipient", str(exc), parent=self.root)
            return
        if not subject.strip():
            messagebox.showerror("Missing subject", "Enter a subject.", parent=self.root)
            return
        if not body.strip():
            messagebox.showerror("Missing message", "Enter a message body.", parent=self.root)
            return
        if not password:
            messagebox.showerror("Missing credentials", "Enter your Google App Password. Do not use your normal Gmail password.", parent=self.root)
            return
        for path in self.attachments:
            if not os.path.isfile(path):
                messagebox.showerror("Invalid attachment", f"The selected file is no longer available:\n{path}", parent=self.root)
                return

        self.send_button.configure(state="disabled")
        self.status_var.set("Sending email…")
        args = (sender, password, recipients, subject, body, list(self.attachments))
        threading.Thread(target=self._send_worker, args=args, daemon=True).start()

    def _send_worker(self, *args: object) -> None:
        try:
            send_email(*args)  # type: ignore[arg-type]
            self.result_queue.put((True, "Email sent successfully."))
        except smtplib.SMTPAuthenticationError:
            self.result_queue.put((False, "Gmail rejected authentication. Check the sender address and Google App Password."))
        except smtplib.SMTPServerDisconnected:
            self.result_queue.put((False, "Gmail closed the SMTP connection before completing the send. Check VPN or antivirus email/SSL scanning, then retry. If it continues, run the SMTP handshake check in README.md."))
        except smtplib.SMTPConnectError:
            self.result_queue.put((False, "Could not establish a Gmail SMTP session. Check your network and retry."))
        except (ValueError, OSError) as exc:
            self.result_queue.put((False, "The SMTP connection failed before sending. Check VPN or antivirus email/SSL scanning and retry. Details: " + str(exc)))
        except Exception:
            # Avoid showing raw SMTP diagnostics, which may contain private details.
            self.result_queue.put((False, "Email could not be sent. Check your connection and Gmail SMTP settings."))

    def _check_send_result(self) -> None:
        try:
            success, text = self.result_queue.get_nowait()
        except queue.Empty:
            pass
        else:
            self.send_button.configure(state="normal")
            self.status_var.set(text)
            if success:
                messagebox.showinfo("Email sent", text, parent=self.root)
            else:
                messagebox.showerror("Send failed", text, parent=self.root)
        self.root.after(100, self._check_send_result)

def main() -> None:
    load_dotenv()
    root = tk.Tk()
    EmailAutomationApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
