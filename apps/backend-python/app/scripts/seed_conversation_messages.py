"""Populate one existing conversation with repeated messages for local UI stress tests."""

from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import datetime, timedelta
from itertools import cycle, islice
from uuid import UUID

from app.database import SessionLocal
from app.models.conversation import Conversation
from app.models.message import Message


DEFAULT_TARGET_COUNT = 5_001
DEFAULT_BATCH_SIZE = 500


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Repeat the existing messages in one conversation for local load testing."
    )
    parser.add_argument(
        "--conversation-id",
        required=True,
        help="UUID of the existing conversation to populate.",
    )
    parser.add_argument(
        "--target-count",
        type=int,
        default=DEFAULT_TARGET_COUNT,
        help=f"Total message count to reach (default: {DEFAULT_TARGET_COUNT}).",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=DEFAULT_BATCH_SIZE,
        help=f"Messages written per database flush (default: {DEFAULT_BATCH_SIZE}).",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Write the copied messages. Without this flag, only print the planned change.",
    )
    return parser.parse_args()


def validate_args(args: argparse.Namespace) -> UUID:
    try:
        conversation_id = UUID(args.conversation_id)
    except ValueError as exc:
        raise ValueError("--conversation-id must be a valid UUID") from exc
    if args.target_count < 1:
        raise ValueError("--target-count must be at least 1")
    if args.batch_size < 1:
        raise ValueError("--batch-size must be at least 1")
    return conversation_id


def source_messages_for(conversation_id: UUID, db) -> list[Message]:
    return (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id)
        .filter(Message.role.in_(("user", "assistant")))
        .order_by(Message.created_at.asc(), Message.id.asc())
        .all()
    )


def append_repeated_messages(
    *,
    conversation: Conversation,
    source_messages: list[Message],
    target_count: int,
    batch_size: int,
    db,
) -> int:
    """Copy the source turn sequence until the conversation reaches target_count."""

    current_count = (
        db.query(Message)
        .filter(Message.conversation_id == conversation.id)
        .count()
    )
    to_create = target_count - current_count
    if to_create <= 0:
        return 0

    latest_created_at = max(
        (message.created_at for message in source_messages if message.created_at),
        default=datetime.utcnow(),
    ).replace(tzinfo=None)
    copied_messages: list[Message] = []
    for offset, source in enumerate(islice(cycle(source_messages), to_create), start=1):
        copied_messages.append(
            Message(
                conversation_id=conversation.id,
                role=source.role,
                content=source.content,
                citations=deepcopy(source.citations),
                agent_state=deepcopy(source.agent_state),
                created_at=latest_created_at + timedelta(microseconds=offset),
            )
        )
        if len(copied_messages) == batch_size:
            db.add_all(copied_messages)
            db.flush()
            copied_messages.clear()

    if copied_messages:
        db.add_all(copied_messages)
        db.flush()

    conversation.updated_at = latest_created_at + timedelta(microseconds=to_create)
    return to_create


def main() -> None:
    args = parse_args()
    conversation_id = validate_args(args)
    db = SessionLocal()
    try:
        conversation = db.get(Conversation, conversation_id)
        if conversation is None:
            raise ValueError(f"Conversation {conversation_id} was not found")

        current_count = db.query(Message).filter(Message.conversation_id == conversation.id).count()
        source_messages = source_messages_for(conversation.id, db)
        if not source_messages:
            raise ValueError("The conversation has no user or assistant messages to copy")

        to_create = max(0, args.target_count - current_count)
        print(
            f"Conversation {conversation.id}: {current_count} existing messages; "
            f"{to_create} copies needed to reach {args.target_count}."
        )
        if not args.apply:
            print("Dry run only. Add --apply to write these copied messages.")
            return

        created = append_repeated_messages(
            conversation=conversation,
            source_messages=source_messages,
            target_count=args.target_count,
            batch_size=args.batch_size,
            db=db,
        )
        db.commit()
        print(f"Created {created} messages. Conversation now has {current_count + created} messages.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
