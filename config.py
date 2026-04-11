import os
from dotenv import load_dotenv

# Load .env file
load_dotenv()

class Config:
    # LLM API Keys
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

    # Redis
    REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))

    # GitHub
    GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
    GITHUB_OWNER = os.getenv("GITHUB_OWNER")
    GITHUB_REPO = os.getenv("GITHUB_REPO")

    # Slack
    SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN")
    SLACK_CHANNEL = os.getenv("SLACK_CHANNEL", "#launches")

    # SendGrid
    SENDGRID_API_KEY = os.getenv("SENDGRID_API_KEY")
    SENDGRID_FROM_EMAIL = os.getenv("SENDGRID_FROM_EMAIL")
    SENDGRID_TO_EMAIL = os.getenv("SENDGRID_TO_EMAIL")

    # Domain Research - Tavily
    TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

    # System
    MAX_REVISIONS = int(os.getenv("MAX_REVISIONS", 3))
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

    @classmethod
    def validate(cls):
        """Simple validation to check for missing critical keys"""
        critical_keys = [
            "GEMINI_API_KEY", "GITHUB_TOKEN", "SLACK_BOT_TOKEN", "SENDGRID_API_KEY"
        ]
        missing = [key for key in critical_keys if not getattr(cls, key)]
        if missing:
            print(f"Warning: Missing environment variables: {', '.join(missing)}")
            return False
        return True
