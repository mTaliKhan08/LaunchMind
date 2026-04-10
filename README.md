# 🚀 LaunchMind: Multi-Agent Startup Incubator

LaunchMind is a real Multi-Agent System (MAS) that autonomously runs a micro-startup. From a single idea, it generates a product specification, builds a polished landing page, opens a GitHub PR, sends outreach emails, and posts to Slack — all while maintaining human-like reasoning and feedback loops.

## 🏗️ Architecture
This system utilizes a custom agentic architecture built on **Redis Pub/Sub** for real-time messaging and **Mixed LLM Providers** (Gemini, Groq, OpenAI) for specialized reasoning.

### Agent Roles:
1. **CEO (Orchestrator):** The brain. Decomposes ideas into tasks and reviews all outputs.
2. **Product Agent:** Generates the product spec (value prop, personas, features, user stories).
3. **Engineer Agent:** Builds a polished, modern index.html and manages the GitHub PR.
4. **Marketing Agent:** Handles Slack launches and SendGrid email outreach.
5. **QA Agent:** Reviews code and marketing copy, providing inline GitHub comments.

## 🛠️ Setup Instructions

### 1. Prerequisites
- Python 3.9+
- Redis (Running on `localhost:6379`)
- GitHub Personal Access Token (with `repo` permissions)
- Slack Bot Token (with `chat:write` permissions)
- SendGrid API Key (verified sender required)

### 2. Installation
```bash
pip install -r requirements.txt
```

### 3. Configuration
Copy `.env.example` to `.env` and fill in your API keys:
```env
GEMINI_API_KEY=...
GROQ_API_KEY=...
GITHUB_TOKEN=...
SLACK_BOT_TOKEN=...
SENDGRID_API_KEY=...
```

### 4. Running the System
```bash
python main.py --idea "A tool for freelancers to track unpaid invoices"
```

## 📊 Features
- **Real Platform Integration:** No mocks. Real GitHub commits, real Slack messages, real emails.
- **Dynamic Feedback Loops:** The CEO uses LLM reasoning to accept or reject agent outputs.
- **Full Traceability:** Every message is logged to `message_log.json` with a unique ID and parent ID.
- **Mixed LLM Strategy:** Uses the best model for each task (e.g., Groq for fast coding, Gemini Pro for complex reasoning).

## 📄 Submission Checklist
- [ ] Public GitHub repository
- [ ] `agents/` folder with 5 separate agent files
- [ ] `message_bus.py` with Redis implementation
- [ ] `main.py` entry point
- [ ] `message_log.json` generated after a run
- [ ] 8-10 minute demo video
