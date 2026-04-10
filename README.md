# 🚀 LaunchMind: Multi-Agent Startup Incubator

LaunchMind is a real Multi-Agent System (MAS) that autonomously runs a micro-startup. From a single idea, it generates a product specification, builds a polished landing page, opens a GitHub PR, sends outreach emails, and posts to Slack — all while maintaining human-like reasoning and feedback loops.

## 💡 Startup Idea
**InvoTrack:** A tool that helps freelancers track unpaid invoices and auto-send reminders. It bridges the gap between completed work and timely payments by providing a single platform to manage client billing and automated follow-ups.

## 🏗️ Architecture
This system utilizes a custom agentic architecture built on **Redis Pub/Sub** for real-time messaging and **Mixed LLM Providers** (Gemini, Groq, OpenAI) for specialized reasoning.

```mermaid
graph TD
    CEO[CEO Agent] -->|Task| Product[Product Agent]
    Product -->|Result| CEO
    CEO -->|Task| Engineer[Engineer Agent]
    CEO -->|Task| Marketing[Marketing Agent]
    Engineer -->|Result| CEO
    Marketing -->|Result| CEO
    CEO -->|Task| QA[QA Agent]
    QA -->|Result| CEO
    CEO -->|Final Summary| Slack((Slack))
    Engineer -->|PR/Code| GitHub((GitHub))
    Marketing -->|Email| SendGrid((SendGrid))
    Marketing -->|Announcement| Slack
```

### Agent Roles:
1. **CEO (Orchestrator):** The brain. Decomposes ideas into tasks and reviews all outputs.
2. **Product Agent:** Generates the product spec (value prop, personas, features, user stories).
3. **Engineer Agent:** Builds a polished, modern index.html and manages the GitHub PR.
4. **Marketing Agent:** Handles Slack launches and SendGrid email outreach.
5. **QA Agent:** Reviews code and marketing copy, providing inline GitHub comments.

## 🌐 Platform Interactions
| Platform | Agent | Action |
|----------|-------|--------|
| **GitHub** | Engineer | Creates branch, commits code, opens Pull Request. |
| **GitHub** | QA | Reviews PR and posts inline audit comments. |
| **Slack** | Marketing | Posts launch announcement with PR link (Block Kit). |
| **Slack** | CEO | Posts final project completion summary. |
| **SendGrid** | Marketing | Sends cold outreach email to potential users. |

## 🛠️ Setup Instructions

### 1. Prerequisites
- Python 3.9+
- Redis (Running on `localhost:6379`)
- GitHub Personal Access Token (with `repo` permissions)
- Slack Bot Token (with `chat:write`, `channels:read` permissions)
- SendGrid API Key (verified sender required)

### 2. Installation
```bash
git clone https://github.com/your-username/launchmind.git
cd launchmind
pip install -r requirements.txt
```

### 3. Configuration
Copy `.env.example` to `.env` and fill in your API keys:
```env
GEMINI_API_KEY=...
GROQ_API_KEY=...
GITHUB_TOKEN=...
GITHUB_OWNER=...
GITHUB_REPO=...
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
- [x] Public GitHub repository: [Link Here]
- [x] `agents/` folder with 5 separate agent files
- [x] `message_bus.py` with Redis implementation
- [x] `main.py` entry point
- [x] `message_log.json` generated after a run
- [x] 8-10 minute demo video: [Link Here]
