import requests
from config import Config
from utils import retry
import logging

logger = logging.getLogger(__name__)

class EmailTool:
    def __init__(self, api_key=None, from_email=None):
        # Priority: SendGrid > Resend
        self.use_sendgrid = False
        self.use_resend = False
        
        # Try SendGrid first
        if Config.SENDGRID_API_KEY:
            self.api_key = Config.SENDGRID_API_KEY
            self.from_email = Config.SENDGRID_FROM_EMAIL
            self.use_sendgrid = True
            self.enabled = True
            logger.info("✓ Using SendGrid for email")
        # Fall back to Resend
        elif Config.RESEND_API_KEY:
            self.api_key = Config.RESEND_API_KEY
            self.from_email = Config.RESEND_FROM_EMAIL
            self.use_resend = True
            self.enabled = True
            logger.info("✓ Using Resend for email")
        else:
            self.api_key = None
            self.from_email = None
            self.enabled = False
            logger.warning("⚠️  No email provider configured (SendGrid or Resend). Email sends will be skipped.")

    @retry(max_attempts=3)
    def send_email(self, to_email: str, subject: str, content_html: str) -> bool:
        """Sends an HTML email via SendGrid or Resend"""
        if not self.enabled or not self.api_key or not self.from_email:
            logger.warning(f"Skipping email send to {to_email}: No email provider configured.")
            return False
        
        if not to_email:
            logger.warning("Skipping email send: No recipient email provided.")
            return False

        if self.use_sendgrid:
            return self._send_via_sendgrid(to_email, subject, content_html)
        elif self.use_resend:
            return self._send_via_resend(to_email, subject, content_html)
        else:
            logger.error("No email provider available")
            return False

    def _send_via_sendgrid(self, to_email: str, subject: str, content_html: str) -> bool:
        """Send email via SendGrid API"""
        url = "https://api.sendgrid.com/v3/mail/send"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "personalizations": [{"to": [{"email": to_email}]}],
            "from": {"email": self.from_email},
            "subject": subject,
            "content": [{"type": "text/html", "value": content_html}]
        }

        try:
            response = requests.post(url, headers=headers, json=data)
            if response.status_code in [200, 201, 202]:
                logger.info(f"✓ Email sent via SendGrid to {to_email}")
                return True
            else:
                logger.error(f"SendGrid error ({response.status_code}): {response.text}")
                return False
        except requests.RequestException as e:
            logger.error(f"Failed to send email via SendGrid to {to_email}: {e}")
            return False

    def _send_via_resend(self, to_email: str, subject: str, content_html: str) -> bool:
        """Send email via Resend API"""
        url = "https://api.resend.com/v3/mail/send"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "personalizations": [{"to": [{"email": to_email}]}],
            "from": {"email": self.from_email},
            "subject": subject,
            "content": [{"type": "text/html", "value": content_html}]
        }

        try:
            response = requests.post(url, headers=headers, json=data)
            if response.status_code in [200, 201, 202]:
                logger.info(f"✓ Email sent via Resend to {to_email}")
                return True
            else:
                logger.error(f"Resend error ({response.status_code}): {response.text}")
                return False
        except requests.RequestException as e:
            logger.error(f"Failed to send email via Resend to {to_email}: {e}")
            return False
