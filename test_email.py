import os
import smtplib
from email.message import EmailMessage
from dotenv import load_dotenv

load_dotenv()

smtp_server = os.getenv("MAIL_SERVER")
smtp_port = int(os.getenv("MAIL_PORT", "587"))
smtp_username = os.getenv("MAIL_USERNAME")
smtp_password = os.getenv("MAIL_PASSWORD")
sender = os.getenv("MAIL_DEFAULT_SENDER")

recipient = "johnrusselnakila@gmail.com"

required_settings = {
    "MAIL_SERVER": smtp_server,
    "MAIL_USERNAME": smtp_username,
    "MAIL_PASSWORD": smtp_password,
    "MAIL_DEFAULT_SENDER": sender,
}

missing = [name for name, value in required_settings.items() if not value]

if missing:
    raise RuntimeError(
        "Missing .env settings: " + ", ".join(missing)
    )

message = EmailMessage()
message["Subject"] = "RepairHub - SMTP Test"
message["From"] = sender
message["To"] = recipient
message.set_content(
    "Hello!\n\n"
    "This is a test email from RepairHub.\n"
    "Your Brevo SMTP connection is working.\n\n"
    "RepairHub Development Team"
)

try:
    with smtplib.SMTP(smtp_server, smtp_port, timeout=30) as server:
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(smtp_username, smtp_password)
        server.send_message(message)

    print("SUCCESS: Test email sent successfully!")
    print("Recipient:", recipient)

except Exception as error:
    print("FAILED: Unable to send test email.")
    print("Error:", type(error).__name__, str(error))
