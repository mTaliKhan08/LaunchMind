import requests
from config import Config
from utils import retry
import logging
import resend


logger = logging.getLogger(__name__)

class EmailTool:
    def __init__(self, api_key=Config.RESEND_API_KEY, from_email=Config.RESEND_FROM_EMAIL):
        self.api_key = api_key
        self.from_email = from_email
        self.url = "https://api.RESEND.com/v3/mail/send"
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

    @retry(max_attempts=3)
    def send_email(self, to_email: str, subject: str, content_html: str) -> bool:
        """Sends an HTML email via RESEND API"""
        data = {
            "personalizations": [{"to": [{"email": to_email}]}],
            "from": {"email": self.from_email},
            "subject": subject,
            "content": [{"type": "text/html", "value": content_html}]
        }
        
        response = requests.post(self.url, headers=self.headers, json=data)
        
        if response.status_code in [200, 201, 202]:
            logger.info(f"Email sent to {to_email}")
            return True
        else:
            logger.error(f"Failed to send email: {response.text}")
            return False
