#!/usr/bin/env python3
import asyncio
import argparse
from telegram_client import TelegramMessageCollector
from summarizer import MessageSummarizer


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
                if group_name.lower() in group['name'].lower():
                    target_group = group
                    break

            if not target_group:
                print(f"Group '{group_name}' not found")
                return

            msg = f"Collecting messages from '{target_group['name']}'..."
            print(msg)
            messages = await collector.collect_messages(
                target_group['entity'], days, limit)
            collector.save_messages(messages)
            print(f"Collected {len(messages)} messages")
        else:
            # Collect from all groups
            groups = await collector.get_groups()
            print(f"Found {len(groups)} groups:")

            all_messages = []
            # Limit to first 5 groups for MVP
            for group in groups[:5]:
                print(f"Collecting from '{group['name']}'...")
                messages = await collector.collect_messages(
                    group['entity'], days, limit//len(groups))
                all_messages.extend(messages)

            collector.save_messages(all_messages)
            print(f"Total collected: {len(all_messages)} messages")

    finally:
        await collector.disconnect()


def summarize_messages(group_name=None, days=7):
    """Generate summary of collected messages"""
    summarizer = MessageSummarizer()

    try:
        if group_name:
            messages = summarizer.get_messages(group_name, days)
            if messages:
                msg = f"--- Summary for '{group_name}' (last {days} days) ---"
                print(f"\n{msg}")
                summary = summarizer.summarize_messages(messages, group_name)
                print(summary)
            else:
                print(f"No messages found for group '{group_name}'")
        else:
            groups = summarizer.get_group_names()
            if not groups:
                print("No messages found. Run 'collect' first.")
                return

            for group in groups:
                messages = summarizer.get_messages(group, days)
                if messages:
                    msg = f"--- Summary for '{group}' (last {days} days) ---"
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
            print(f"\n--- Search results for '{query}' ---")
            for result in results:
                msg = f"[{result[0]}] {result[1]}: {result[2][:100]}..."
                print(msg)
        else:
            print(f"No messages found containing '{query}'")

    finally:
        summarizer.close()


def list_groups():
    """List available groups"""
    summarizer = MessageSummarizer()

    try:
        groups = summarizer.get_group_names()
        if groups:
            print("Available groups:")
            for group in groups:
                print(f"  - {group}")
        else:
            print("No groups found. Run 'collect' first.")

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
            print("No groups found!")
            return

        print("\nAvailable groups:")
        for i, group in enumerate(groups, 1):
            print(f"{i}. {group['name']}")

        # Get user selection
        while True:
            try:
                prompt = f"\nSelect a group (1-{len(groups)}): "
                choice = input(prompt).strip()
                group_index = int(choice) - 1
                if 0 <= group_index < len(groups):
                    selected_group = groups[group_index]
                    break
                else:
                    msg = f"Please enter a number between 1 and {len(groups)}"
                    print(msg)
            except ValueError:
                print("Please enter a valid number")

        # Get number of messages
        while True:
            try:
                prompt = "How many messages to analyze? (default: 50): "
                message_count = input(prompt).strip()
                if not message_count:
                    message_count = 50
                else:
                    message_count = int(message_count)
                if message_count > 0:
                    break
                else:
                    print("Please enter a positive number")
            except ValueError:
                print("Please enter a valid number")

        group_name = selected_group['name']
        msg = f"\nCollecting {message_count} messages from '{group_name}'..."
        print(msg)

        # Collect messages
        messages = await collector.collect_messages(
            selected_group['entity'], days_back=30, limit=message_count)
        collector.save_messages(messages)

        print(f"Collected {len(messages)} messages")

        # Summarize
        print("\nGenerating summary...")
        summarizer = MessageSummarizer()
        try:
            summary = summarizer.summarize_messages(
                messages, selected_group['name'])
            print(f"\n--- Summary for '{group_name}' ---")
            print(summary)
        finally:
            summarizer.close()

    finally:
        await collector.disconnect()


def main():
    parser = argparse.ArgumentParser(
        description='Telegram Group Message Summarizer')
    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # Interactive command
    subparsers.add_parser(
        'analyze', 
        help='Interactive analysis: select group and summarize messages')

    # Collect command
    collect_parser = subparsers.add_parser(
        'collect', help='Collect messages from groups')
    collect_parser.add_argument(
        '--group', help='Specific group name to collect from')
    collect_parser.add_argument(
        '--days', type=int, default=7, 
        help='Days back to collect (default: 7)')
    collect_parser.add_argument(
        '--limit', type=int, default=100,
        help='Max messages per group (default: 100)')

    # Summarize command
    summary_parser = subparsers.add_parser(
        'summary', help='Generate summary of messages')
    summary_parser.add_argument(
        '--group', help='Specific group name to summarize')
    summary_parser.add_argument(
        '--days', type=int, default=7,
        help='Days back to summarize (default: 7)')

    # Search command
    search_parser = subparsers.add_parser('search', help='Search messages')
    search_parser.add_argument('query', help='Text to search for')

    # List command
    subparsers.add_parser('groups', help='List available groups')

    args = parser.parse_args()

    if args.command == 'analyze':
        asyncio.run(interactive_analyze())
    elif args.command == 'collect':
        asyncio.run(collect_messages(args.group, args.days, args.limit))
    elif args.command == 'summary':
        summarize_messages(args.group, args.days)
    elif args.command == 'search':
        search_messages(args.query)
    elif args.command == 'groups':
        list_groups()
    else:
        parser.print_help()


if __name__ == '__main__':
    main()