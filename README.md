# Telegram AI Assistant

[![GitHub Sponsors](https://img.shields.io/badge/sponsor-30363D?style=for-the-badge&logo=GitHub-Sponsors&logoColor=#EA4AAA)](https://github.com/sponsors/aliir74)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-ffdd00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black)](https://www.buymeacoffee.com/aliir74)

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

## Support This Project

If you find this project useful, consider supporting its development:

- Star this repo
- Report bugs and submit PRs
- [Sponsor on GitHub](https://github.com/sponsors/aliir74) or [Buy me a coffee](https://www.buymeacoffee.com/aliir74)
