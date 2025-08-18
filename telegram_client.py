import os
import sqlite3
from datetime import datetime, timedelta

from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.tl.types import Channel, Chat

load_dotenv()


class TelegramMessageCollector:
    def __init__(self):
        self.api_id = os.getenv("TELEGRAM_API_ID")
        self.api_hash = os.getenv("TELEGRAM_API_HASH")
        self.client = TelegramClient("session", self.api_id, self.api_hash)
        self.init_db()

    def init_db(self):
        """Initialize SQLite database"""
        self.conn = sqlite3.connect("messages.db")
        cursor = self.conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY,
                group_name TEXT,
                sender TEXT,
                message TEXT,
                timestamp DATETIME,
                message_id INTEGER
            )
        """
        )
        self.conn.commit()

    async def get_groups(self):
        """Get list of groups user is in"""
        groups = []
        async for dialog in self.client.iter_dialogs():
            if isinstance(dialog.entity, Channel) and dialog.entity.megagroup:
                groups.append(
                    {
                        "name": dialog.title,
                        "id": dialog.entity.id,
                        "entity": dialog.entity,
                    }
                )
            elif isinstance(dialog.entity, Chat):
                groups.append(
                    {
                        "name": dialog.title,
                        "id": dialog.entity.id,
                        "entity": dialog.entity,
                    }
                )
        return groups

    async def collect_messages(self, group_entity, days_back=7, limit=100):
        """Collect messages from a specific group"""
        since_date = datetime.now() - timedelta(days=days_back)
        messages = []

        async for message in self.client.iter_messages(
            group_entity, offset_date=since_date, limit=limit
        ):
            if message.text:
                sender_name = "Unknown"
                if message.sender:
                    if hasattr(message.sender, "first_name"):
                        sender_name = message.sender.first_name or "Unknown"
                    elif hasattr(message.sender, "title"):
                        sender_name = message.sender.title or "Unknown"

                messages.append(
                    {
                        "group_name": group_entity.title,
                        "sender": sender_name,
                        "message": message.text,
                        "timestamp": message.date,
                        "message_id": message.id,
                    }
                )

        return messages

    def save_messages(self, messages):
        """Save messages to database"""
        cursor = self.conn.cursor()
        for msg in messages:
            cursor.execute(
                """
                INSERT OR REPLACE INTO messages 
                (group_name, sender, message, timestamp, message_id)
                VALUES (?, ?, ?, ?, ?)
            """,
                (
                    msg["group_name"],
                    msg["sender"],
                    msg["message"],
                    msg["timestamp"],
                    msg["message_id"],
                ),
            )
        self.conn.commit()

    async def start(self):
        """Start the client"""
        await self.client.start()
        print("اتصال به تلگرام برقرار شد")

    async def disconnect(self):
        """Disconnect the client"""
        await self.client.disconnect()
        self.conn.close()
