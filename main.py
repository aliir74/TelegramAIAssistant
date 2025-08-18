#!/usr/bin/env python3
import argparse
import asyncio

from summarizer import MessageSummarizer
from telegram_client import TelegramMessageCollector


async def collect_messages(group_name=None, days=7, limit=100):
    """Collect messages from Telegram groups"""
    collector = TelegramMessageCollector()

    try:
        await collector.start()

        if group_name:
            # Find specific group
            groups = await collector.get_groups()
            target_group = None
            for group in groups:
                if group_name.lower() in group["name"].lower():
                    target_group = group
                    break

            if not target_group:
                print(f"گروه '{group_name}' یافت نشد")
                return

            msg = f"جمع‌آوری پیام‌ها از '{target_group['name']}'..."
            print(msg)
            messages = await collector.collect_messages(
                target_group["entity"], days, limit
            )
            collector.save_messages(messages)
            print(f"{len(messages)} پیام جمع‌آوری شد")
        else:
            # Collect from all groups
            groups = await collector.get_groups()
            print(f"{len(groups)} گروه یافت شد:")

            all_messages = []
            # Limit to first 5 groups for MVP
            for group in groups[:5]:
                print(f"جمع‌آوری از '{group['name']}'...")
                messages = await collector.collect_messages(
                    group["entity"], days, limit // len(groups)
                )
                all_messages.extend(messages)

            collector.save_messages(all_messages)
            print(f"مجموع جمع‌آوری شده: {len(all_messages)} پیام")

    finally:
        await collector.disconnect()


def summarize_messages(group_name=None, days=7):
    """Generate summary of collected messages"""
    summarizer = MessageSummarizer()

    try:
        if group_name:
            messages = summarizer.get_messages(group_name, days)
            if messages:
                msg = f"--- خلاصه برای '{group_name}' ({days} روز گذشته) ---"
                print(f"\n{msg}")
                summary = summarizer.summarize_messages(messages, group_name)
                print(summary)
            else:
                print(f"هیچ پیامی برای گروه '{group_name}' یافت نشد")
        else:
            groups = summarizer.get_group_names()
            if not groups:
                print("هیچ پیامی یافت نشد. ابتدا دستور 'collect' را اجرا کنید.")
                return

            for group in groups:
                messages = summarizer.get_messages(group, days)
                if messages:
                    msg = f"--- خلاصه برای '{group}' ({days} روز گذشته) ---"
                    print(f"\n{msg}")
                    summary = summarizer.summarize_messages(messages, group)
                    print(summary)

    finally:
        summarizer.close()


def search_messages(query):
    """Search for messages containing specific text"""
    summarizer = MessageSummarizer()

    try:
        results = summarizer.search_messages(query)
        if results:
            print(f"\n--- نتایج جستجو برای '{query}' ---")
            for result in results:
                msg = f"[{result[0]}] {result[1]}: {result[2][:100]}..."
                print(msg)
        else:
            print(f"هیچ پیامی حاوی '{query}' یافت نشد")

    finally:
        summarizer.close()


def list_groups():
    """List available groups"""
    summarizer = MessageSummarizer()

    try:
        groups = summarizer.get_group_names()
        if groups:
            print("گروه‌های موجود:")
            for group in groups:
                print(f"  - {group}")
        else:
            print("هیچ گروهی یافت نشد. ابتدا دستور 'collect' را اجرا کنید.")

    finally:
        summarizer.close()


async def interactive_analyze():
    """Interactive mode: select group and analyze messages"""
    collector = TelegramMessageCollector()

    try:
        await collector.start()

        # Get and display groups
        groups = await collector.get_groups()
        if not groups:
            print("هیچ گروهی یافت نشد!")
            return

        print("\nگروه‌های موجود:")
        for i, group in enumerate(groups, 1):
            print(f"{i}. {group['name']}")

        # Get user selection
        while True:
            try:
                prompt = f"\nیک گروه انتخاب کنید (1-{len(groups)}): "
                choice = input(prompt).strip()
                group_index = int(choice) - 1
                if 0 <= group_index < len(groups):
                    selected_group = groups[group_index]
                    break
                else:
                    msg = f"لطفاً عددی بین 1 تا {len(groups)} وارد کنید"
                    print(msg)
            except ValueError:
                print("لطفاً عدد معتبری وارد کنید")

        # Get number of messages
        while True:
            try:
                prompt = "چند پیام برای تحلیل؟ (پیش‌فرض: 50): "
                message_count = input(prompt).strip()
                if not message_count:
                    message_count = 50
                else:
                    message_count = int(message_count)
                if message_count > 0:
                    break
                else:
                    print("لطفاً عدد مثبتی وارد کنید")
            except ValueError:
                print("لطفاً عدد معتبری وارد کنید")

        group_name = selected_group["name"]
        msg = f"\nجمع‌آوری {message_count} پیام از '{group_name}'..."
        print(msg)

        # Collect messages
        messages = await collector.collect_messages(
            selected_group["entity"], days_back=30, limit=message_count
        )
        collector.save_messages(messages)

        print(f"{len(messages)} پیام جمع‌آوری شد")

        # Summarize
        print("\nتولید خلاصه...")
        summarizer = MessageSummarizer()
        try:
            summary = summarizer.summarize_messages(messages, selected_group["name"])
            print(f"\n--- خلاصه برای '{group_name}' ---")
            print(summary)
        finally:
            summarizer.close()

    finally:
        await collector.disconnect()


def interactive_qa(group_name=None, days=7):
    """Interactive Q&A mode - ask questions about messages"""
    summarizer = MessageSummarizer()

    try:
        # Display available groups if no group specified
        if not group_name:
            groups = summarizer.get_group_names()
            if not groups:
                print("هیچ گروهی یافت نشد. ابتدا دستور 'collect' را اجرا کنید.")
                return

            print("\nگروه‌های موجود:")
            for i, group in enumerate(groups, 1):
                print(f"{i}. {group}")

            # Get user selection
            while True:
                try:
                    prompt = f"\nیک گروه انتخاب کنید (1-{len(groups)}): "
                    choice = input(prompt).strip()
                    group_index = int(choice) - 1
                    if 0 <= group_index < len(groups):
                        group_name = groups[group_index]
                        break
                    else:
                        print(f"لطفاً عددی بین 1 تا {len(groups)} وارد کنید")
                except ValueError:
                    print("لطفاً عدد معتبری وارد کنید")

        # Get messages for the selected group
        messages = summarizer.get_messages(group_name, days, limit=5000)
        if not messages:
            print(f"هیچ پیامی برای گروه '{group_name}' یافت نشد.")
            print("ممکن است پیام‌ها قدیمی‌تر از بازه زمانی انتخابی باشند.")
            return

        print(f"\n--- حالت پرسش و پاسخ برای گروه '{group_name}' ---")
        print(f"تعداد پیام‌های بارگذاری شده: {len(messages)}")
        if days < 30:
            print(
                f"توجه: اگر پیام‌های قدیمی‌تری می‌خواهید، از --days {days*2} یا بیشتر استفاده کنید"
            )
        print("سوالات خود را بپرسید (برای خروج 'خروج' یا 'exit' تایپ کنید)")

        # Interactive Q&A loop
        while True:
            try:
                question = input("\nسوال شما: ").strip()

                if question.lower() in ["خروج", "exit", "quit", "q"]:
                    print("خروج از حالت پرسش و پاسخ...")
                    break

                if not question:
                    print("لطفاً سوالی بپرسید یا 'خروج' تایپ کنید.")
                    continue

                print("\nدر حال پردازش...")
                answer = summarizer.ask_question(question, messages, group_name)
                print(f"\nپاسخ:\n{answer}")

            except KeyboardInterrupt:
                print("\n\nخروج از حالت پرسش و پاسخ...")
                break
            except Exception as e:
                print(f"خطا: {str(e)}")

    finally:
        summarizer.close()


def main():
    parser = argparse.ArgumentParser(description="Telegram Group Message Summarizer")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Interactive command
    subparsers.add_parser(
        "analyze", help="Interactive analysis: select group and summarize messages"
    )

    # Collect command
    collect_parser = subparsers.add_parser(
        "collect", help="Collect messages from groups"
    )
    collect_parser.add_argument("--group", help="Specific group name to collect from")
    collect_parser.add_argument(
        "--days", type=int, default=7, help="Days back to collect (default: 7)"
    )
    collect_parser.add_argument(
        "--limit", type=int, default=100, help="Max messages per group (default: 100)"
    )

    # Summarize command
    summary_parser = subparsers.add_parser(
        "summary", help="Generate summary of messages"
    )
    summary_parser.add_argument("--group", help="Specific group name to summarize")
    summary_parser.add_argument(
        "--days", type=int, default=7, help="Days back to summarize (default: 7)"
    )

    # Search command
    search_parser = subparsers.add_parser("search", help="Search messages")
    search_parser.add_argument("query", help="Text to search for")

    # List command
    subparsers.add_parser("groups", help="List available groups")

    # Interactive Q&A command
    qa_parser = subparsers.add_parser(
        "qa", help="Interactive Q&A mode - ask questions about messages"
    )
    qa_parser.add_argument("--group", help="Specific group to ask questions about")
    qa_parser.add_argument(
        "--days", type=int, default=7, help="Days back to include messages (default: 7)"
    )

    args = parser.parse_args()

    if args.command == "analyze":
        asyncio.run(interactive_analyze())
    elif args.command == "collect":
        asyncio.run(collect_messages(args.group, args.days, args.limit))
    elif args.command == "summary":
        summarize_messages(args.group, args.days)
    elif args.command == "search":
        search_messages(args.query)
    elif args.command == "groups":
        list_groups()
    elif args.command == "qa":
        interactive_qa(args.group, args.days)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
