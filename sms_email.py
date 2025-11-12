# sms_email.py
import os
from dotenv import load_dotenv
load_dotenv()

# SMS via Twilio
def send_sms_twilio(to_number, message):
    try:
        from twilio.rest import Client
        sid = os.getenv("TWILIO_ACCOUNT_SID")
        token = os.getenv("TWILIO_AUTH_TOKEN")
        sender = os.getenv("TWILIO_FROM_NUMBER")
        if not sid or not token or not sender:
            print("Twilio not configured; message not sent.")
            return False
        client = Client(sid, token)
        client.messages.create(body=message, from_=sender, to=to_number)
        print(f"SMS sent to {to_number}")
        return True
    except Exception as e:
        print("Twilio SMS error:", e)
        return False

# Email via SMTP
def send_email_smtp(to_email, subject, body):
    try:
        import smtplib
        from email.mime.text import MIMEText
        host = os.getenv("SMTP_HOST")
        port = int(os.getenv("SMTP_PORT", "587"))
        user = os.getenv("SMTP_USER")
        password = os.getenv("SMTP_PASSWORD")
        if not host or not user or not password:
            print("SMTP not configured; email not sent.")
            return False
        msg = MIMEText(body)
        msg['Subject'] = subject
        msg['From'] = user
        msg['To'] = to_email
        s = smtplib.SMTP(host, port)
        s.starttls()
        s.login(user, password)
        s.sendmail(user, [to_email], msg.as_string())
        s.quit()
        print(f"Email sent to {to_email}")
        return True
    except Exception as e:
        print("SMTP email error:", e)
        return False