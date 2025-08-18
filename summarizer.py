import os
import sqlite3
from datetime import datetime, timedelta

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()


class MessageSummarizer:
    def __init__(self):
        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.language = os.getenv("AI_RESPONSE_LANGUAGE", "fa")  # Default to Farsi
        self.model = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")  # Default model
        self.conn = sqlite3.connect("messages.db")

    def get_messages(self, group_name=None, days_back=7, limit=None):
        """Get messages from database"""
        cursor = self.conn.cursor()
        since_date = datetime.now() - timedelta(days=days_back)

        if group_name:
            # First try with date filter
            cursor.execute(
                """
                SELECT sender, message, timestamp FROM messages 
                WHERE group_name = ? AND timestamp > ?
                ORDER BY timestamp DESC
            """,
                (group_name, since_date),
            )
            messages = cursor.fetchall()

            # If no messages found with date filter, get recent messages without date filter
            if not messages:
                limit_clause = f"LIMIT {limit}" if limit else "LIMIT 100"
                cursor.execute(
                    f"""
                    SELECT sender, message, timestamp FROM messages 
                    WHERE group_name = ?
                    ORDER BY timestamp DESC
                    {limit_clause}
                """,
                    (group_name,),
                )
                messages = cursor.fetchall()
        else:
            # First try with date filter
            cursor.execute(
                """
                SELECT group_name, sender, message, timestamp FROM messages 
                WHERE timestamp > ?
                ORDER BY timestamp DESC
            """,
                (since_date,),
            )
            messages = cursor.fetchall()

            # If no messages found with date filter, get recent messages without date filter
            if not messages:
                limit_clause = f"LIMIT {limit}" if limit else "LIMIT 500"
                cursor.execute(
                    f"""
                    SELECT group_name, sender, message, timestamp FROM messages 
                    ORDER BY timestamp DESC
                    {limit_clause}
                """
                )
                messages = cursor.fetchall()

        return messages

    def summarize_messages(self, messages, group_name=None):
        """Summarize messages using OpenAI"""
        if not messages:
            if self.language == "fa":
                return "هیچ پیامی یافت نشد."
            else:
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

        if self.language == "fa":
            prompt = f"""
            لطفاً خلاصه‌ای مختصر از این پیام‌های گروه تلگرام به زبان فارسی ارائه دهید:
            
            {text_content}
            
            تمرکز روی:
            ۱. موضوعات اصلی بحث شده
            ۲. تصمیمات کلیدی یا اعلامیه‌ها
            ۳. سوالات یا مسائل مهم مطرح شده
            
            خلاصه را در حدود ۲۰۰ کلمه نگه دارید.
            
            IMPORTANT: Please respond in Persian/Farsi language only.
            """
        else:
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
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=300,
                temperature=0.7,
            )
            return response.choices[0].message.content
        except Exception as e:
            if self.language == "fa":
                return f"خطا در تولید خلاصه: {str(e)}"
            else:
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

    def ask_question(self, question, messages=None, group_name=None):
        """Ask a question about the messages using AI"""
        if not messages:
            # Get recent messages if none provided
            messages = self.get_messages(group_name, days_back=7)

        if not messages:
            if self.language == "fa":
                return "هیچ پیامی برای پاسخ به سوال شما یافت نشد."
            else:
                return "No messages found to answer your question."

        # Filter relevant messages based on question keywords
        relevant_messages = self._filter_relevant_messages(question, messages)

        # If no relevant messages found, use all messages
        if not relevant_messages:
            relevant_messages = messages

        # Format messages for context
        context = ""
        for msg in relevant_messages:
            if isinstance(msg, dict):
                sender = msg.get("sender", "Unknown")
                message = msg.get("message", "")
                context += f"{sender}: {message}\n"
            else:
                # Tuple format from database queries
                if len(msg) >= 3:
                    context += f"{msg[0]}: {msg[1]}\n"
                elif len(msg) >= 2:
                    context += f"{msg[0]}: {msg[1]}\n"

        # Limit context length
        if len(context) > 6000:
            context = context[:6000] + "..."

        if self.language == "fa":
            prompt = f"""
            با توجه به این پیام‌های گروه تلگرام، لطفاً به سوال زیر به زبان فارسی پاسخ دهید:

            سوال: {question}

            پیام‌های گروه:
            {context}

            لطفاً پاسخ خود را مفصل و دقیق ارائه دهید. اگر اطلاعات کافی برای پاسخ وجود ندارد، این موضوع را اعلام کنید.
            
            IMPORTANT: Please respond in Persian/Farsi language only.
            """
        else:
            prompt = f"""
            Based on these Telegram group messages, please answer the following question:

            Question: {question}

            Group Messages:
            {context}

            Please provide a detailed and accurate answer. If there isn't enough information to answer the question, please mention that.
            """

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=500,
                temperature=0.7,
            )
            return response.choices[0].message.content
        except Exception as e:
            if self.language == "fa":
                return f"خطا در تولید پاسخ: {str(e)}"
            else:
                return f"Error generating response: {str(e)}"

    def _filter_relevant_messages(self, question, messages, max_messages=50):
        """Filter messages that might be relevant to the question"""
        # Extract keywords from question (simple approach)
        import re

        # Remove common Persian stop words and English stop words
        persian_stop_words = {
            "و",
            "در",
            "به",
            "از",
            "که",
            "این",
            "آن",
            "با",
            "را",
            "تا",
            "بر",
            "برای",
        }
        english_stop_words = {
            "the",
            "is",
            "at",
            "which",
            "on",
            "and",
            "or",
            "in",
            "to",
            "for",
            "of",
            "a",
            "an",
        }

        # Extract words from question
        words = re.findall(r"\b\w+\b", question.lower())
        keywords = [
            word
            for word in words
            if word not in persian_stop_words
            and word not in english_stop_words
            and len(word) > 2
        ]

        if not keywords:
            return messages[:max_messages]  # Return recent messages if no keywords

        # Score messages based on keyword matches
        scored_messages = []
        for msg in messages:
            score = 0
            message_text = ""

            if isinstance(msg, dict):
                message_text = msg.get("message", "").lower()
            else:
                # Tuple format from database queries
                if len(msg) >= 3:
                    message_text = msg[1].lower()  # message content
                elif len(msg) >= 2:
                    message_text = msg[1].lower()

            # Count keyword matches
            for keyword in keywords:
                if keyword in message_text:
                    score += 1

            if score > 0:
                scored_messages.append((score, msg))

        # Sort by relevance score (descending) and return top messages
        scored_messages.sort(key=lambda x: x[0], reverse=True)
        relevant_messages = [msg for _, msg in scored_messages[:max_messages]]

        # If we have fewer relevant messages than desired, fill with recent messages
        if len(relevant_messages) < min(max_messages, len(messages)):
            remaining_count = min(max_messages - len(relevant_messages), len(messages))
            recent_messages = [msg for msg in messages if msg not in relevant_messages][
                :remaining_count
            ]
            relevant_messages.extend(recent_messages)

        return relevant_messages

    def close(self):
        """Close database connection"""
        self.conn.close()
