import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from app.config import get_settings


def send_test_result_email(to_email: str, score: float, status: str) -> None:
    """Send test result email to candidate."""
    settings = get_settings()
    
    # For demo purposes, we'll just print the email
    # In production, configure SMTP settings in config
    
    subject = "Test Results - AI Hiring System"
    
    if status == "pass":
        body = f"""
        Congratulations!
        
        You have successfully passed the technical assessment with a score of {score:.1f}%.
        
        Our team will review your application and contact you soon for the next steps in the interview process.
        
        Best regards,
        AI Hiring System Team
        """
    else:
        body = f"""
        Thank you for taking our technical assessment.
        
        Your score was {score:.1f}%. While you didn't pass this time, we appreciate your interest in our company.
        
        We encourage you to apply for other positions that may be a better fit.
        
        Best regards,
        AI Hiring System Team
        """
    
    # For demo, just print
    print(f"Sending email to {to_email}")
    print(f"Subject: {subject}")
    print(f"Body: {body}")
    
    # Uncomment below for actual email sending (requires SMTP config)
    """
    msg = MIMEMultipart()
    msg['From'] = settings.smtp_from_email
    msg['To'] = to_email
    msg['Subject'] = subject
    
    msg.attach(MIMEText(body, 'plain'))
    
    server = smtplib.SMTP(settings.smtp_server, settings.smtp_port)
    server.starttls()
    server.login(settings.smtp_username, settings.smtp_password)
    text = msg.as_string()
    server.sendmail(settings.smtp_from_email, to_email, text)
    server.quit()
    """