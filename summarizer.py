import os
import sqlite3
from datetime import datetime, timedelta

import requests
from dotenv import load_dotenv

load_dotenv()


class MessageSummarizer:
    def __init__(self):
        self.api_key = os.getenv("OPENROUTER_API_KEY")
        self.conn = sqlite3.connect("messages.db")

    def get_messages(self, group_name=None, days_back=7):
        """Get messages from database"""
        cursor = self.conn.cursor()
        since_date = datetime.now() - timedelta(days=days_back)

        if group_name:
            cursor.execute(
                """
                SELECT sender, message, timestamp FROM messages 
                WHERE group_name = ? AND timestamp > ?
                ORDER BY timestamp DESC
            """,
                (group_name, since_date),
            )
        else:
            cursor.execute(
                """
                SELECT group_name, sender, message, timestamp FROM messages 
                WHERE timestamp > ?
                ORDER BY timestamp DESC
            """,
                (since_date,),
            )

        return cursor.fetchall()

    def summarize_messages(self, messages, group_name=None):
        """Summarize messages using OpenAI"""
        if not messages:
            return "No messages found."

        # Format messages for summarization
        text_content = ""
        for msg in messages:
            # Handle both dict (from collect_messages) and tuple (from database) formats
            if isinstance(msg, dict):
                # Dictionary format from collect_messages
                sender = msg.get("sender", "Unknown")
                message = msg.get("message", "")
                group = msg.get("group_name", "")
                if group_name:
                    text_content += f"{sender}: {message}\n"
                else:
                    text_content += f"[{group}] {sender}: {message}\n"
            else:
                # Tuple format from database queries
                if group_name:
                    text_content += f"{msg[0]}: {msg[1]}\n"
                else:
                    text_content += f"[{msg[0]}] {msg[1]}: {msg[2]}\n"

        # Limit text length to avoid token limits
        if len(text_content) > 8000:
            text_content = text_content[:8000] + "..."

        prompt = f"""
        Please provide a concise summary of these Telegram group messages:
        
        {text_content}
        
        Focus on:
        1. Main topics discussed
        2. Key decisions or announcements
        3. Important questions or issues raised
        
        Keep it under 200 words.
        """

        try:
            response = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "meta-llama/llama-3.2-3b-instruct:free",
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 300,
                },
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
        except Exception as e:
            return f"Error generating summary: {str(e)}"

    def get_group_names(self):
        """Get list of available groups"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT DISTINCT group_name FROM messages")
        return [row[0] for row in cursor.fetchall()]

    def search_messages(self, query):
        """Search messages containing specific text"""
        cursor = self.conn.cursor()
        cursor.execute(
            """
            SELECT group_name, sender, message, timestamp FROM messages 
            WHERE message LIKE ?
            ORDER BY timestamp DESC
            LIMIT 20
        """,
            (f"%{query}%",),
        )
        return cursor.fetchall()

    def close(self):
        """Close database connection"""
        self.conn.close()
