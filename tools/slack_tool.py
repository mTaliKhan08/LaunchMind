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
        data = {"channel": self.channel, "text": text}
        if blocks:
            data["blocks"] = blocks
            
        response = requests.post(self.url, headers=self.headers, json=data)
        res_json = response.json()
        
        if res_json.get("ok"):
            logger.info(f"Slack message posted to {self.channel}")
            return True
        else:
            logger.error(f"Failed to post Slack message: {res_json.get('error')}")
            return False

    def post_launch_announcement(self, tagline: str, description: str, pr_url: str):
        """Pre-formatted Block Kit announcement for the Marketing agent"""
        blocks = [
            {
                "type": "header",
                "text": {"type": "plain_text", "text": "🚀 New Project Launched!"}
            },
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": f"*{tagline}*\n{description}"}
            },
            {
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "text": {"type": "plain_text", "text": "View Pull Request"},
                        "url": pr_url
                    }
                ]
            }
        ]
        return self.post_message(text=f"New Launch: {tagline}", blocks=blocks)
