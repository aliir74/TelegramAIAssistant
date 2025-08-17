# Telegram AI Assistant

A minimal Python tool to collect, index, and summarize Telegram group messages using your personal account.

## Setup

1. Install dependencies:
```bash
uv sync
```

2. Get Telegram API credentials from https://my.telegram.org/apps

3. Create `.env` file:
```bash
cp .env.example .env
# Edit .env with your credentials
```

## Usage

**Collect messages from all groups (last 7 days):**
```bash
uv run python main.py collect
```

**Collect from specific group:**
```bash
uv run python main.py collect --group "Group Name"
```

**Generate summaries:**
```bash
uv run python main.py summary
```

**Search messages:**
```bash
uv run python main.py search "keyword"
```

**List available groups:**
```bash
uv run python main.py groups
```

## Files

- `main.py` - CLI interface
- `telegram_client.py` - Telegram message collection
- `summarizer.py` - AI summarization using OpenRouter
- `messages.db` - SQLite database (auto-created)