import smtplib
from email.message import EmailMessage
from app.core.config import settings

def send_reset_password_email(to_email: str, token: str):
    reset_url = f"{settings.FRONTEND_URL}/forgot-password?token={token}"
    msg = EmailMessage()
    msg.set_content(f"Hi,\n\nPlease reset your password by clicking on the link below:\n\n{reset_url}\n\nThanks,\nLekkerei Team")
    
    msg["Subject"] = "Password Reset"
    msg["From"] = settings.SMTP_FROM
    msg["To"] = to_email

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            if settings.SMTP_USER and settings.SMTP_PASSWORD:
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
        print(f"Password reset email sent to {to_email}")
    except Exception as e:
        print(f"Failed to send email to {to_email}: {e}")
