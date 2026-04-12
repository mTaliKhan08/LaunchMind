import requests
import logging
from config import Config
from utils import retry

logger = logging.getLogger(__name__)

class SlackTool:
    def __init__(self, token=Config.SLACK_BOT_TOKEN, channel=Config.SLACK_CHANNEL):
        self.token = token
        self.channel = channel
        self.url = "https://slack.com/api/chat.postMessage"
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

    @retry(max_attempts=3)
    def post_message(self, text: str, blocks: list = None) -> bool:
        """Posts a message (plain text or Block Kit) to the Slack channel"""
        data = {
            "channel": self.channel,
            "text": text
        }
            
        response = requests.post(self.url, headers=self.headers, json=data)
        res_json = response.json()
        
        if res_json.get("ok"):
            logger.info(f"Slack message posted to {self.channel}")
            return True
        else:
            logger.error(f"Failed to post Slack message: {res_json.get('error')}")
            return False

    def post_launch_announcement(self, tagline: str, description: str, pr_url: str):
        message = f"""
    🚀 New Project Launched!

    {tagline}

    {description}

    Pull Request: {pr_url if pr_url else "Not available"}
    """
        return self.post_message(text=message)