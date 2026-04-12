import os
from dotenv import load_dotenv

# Load .env file
load_dotenv()

class Config:
    # LLM API Keys
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    GROQ_API_KEY_CEO = os.getenv("GROQ_API_KEY_CEO")
    GROQ_API_KEY_QA = os.getenv("GROQ_API_KEY_QA")
    GROQ_API_KEY_PM = os.getenv("GROQ_API_KEY_PM")
    GROQ_API_KEY_ENGINEER = os.getenv("GROQ_API_KEY_ENGINEER")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

    # Groq model routing by agent role
    GROQ_MODEL_CEO = os.getenv("GROQ_MODEL_CEO", "llama-3.3-70b-versatile")
    GROQ_MODEL_QA = os.getenv("GROQ_MODEL_QA", "llama-3.3-70b-versatile")
    GROQ_MODEL_PM = os.getenv("GROQ_MODEL_PM", "llama-3.1-8b-instant")
    GROQ_MODEL_ENGINEER = os.getenv("GROQ_MODEL_ENGINEER", "llama-3.3-70b-versatile")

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

    # RESEND
    RESEND_API_KEY = os.getenv("RESEND_API_KEY")
    RESEND_FROM_EMAIL = os.getenv("RESEND_FROM_EMAIL")
    RESEND_TO_EMAIL = os.getenv("RESEND_TO_EMAIL")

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
            "GITHUB_TOKEN", "SLACK_BOT_TOKEN"
        ]
        missing = [key for key in critical_keys if not getattr(cls, key)]

        # Require at least one LLM credential path.
        has_any_llm = any([
            cls.GROQ_API_KEY,
            cls.GROQ_API_KEY_CEO,
            cls.GROQ_API_KEY_QA,
            cls.GROQ_API_KEY_PM,
            cls.GROQ_API_KEY_ENGINEER,
            cls.GEMINI_API_KEY,
            cls.OPENAI_API_KEY,
        ])
        if not has_any_llm:
            missing.append("Any LLM API key (Groq/Gemini/OpenAI)")

        if missing:
            print(f"Warning: Missing environment variables: {', '.join(missing)}")
            return False
        return True
