from __future__ import annotations

import argparse
import asyncio
import json
import os
from typing import Any

from sqlalchemy.orm import Session

from app.config import settings
from app.core.agent_v2.service import get_agent_v2_service
from app.schemas.chat import RAGQueryResponse


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Run the Agentic RAG service directly from Python. "
            "This does not start FastAPI and does not call HTTP endpoints."
        )
    )
    parser.add_argument("--question", "-q", help="Run one question and exit.")
    parser.add_argument("--top-k", type=int, default=settings.default_top_k)
    parser.add_argument("--knowledge-base-id", default=None)
    parser.add_argument("--category", default=None)
    parser.add_argument("--prior-intent", default=None)
    parser.add_argument(
        "--known-facts",
        default=None,
        help='Optional JSON object, for example: {"relationship":"spouse"}.',
    )
    parser.add_argument(
        "--conversation-id",
        default=None,
        help="Reuse an existing persisted conversation ID for a single question.",
    )
    parser.add_argument(
        "--no-db",
        action="store_true",
        help=(
            "Run without database persistence. Useful for deterministic fee-rule "
            "or clarification checks, but vector retrieval and multi-turn memory need a database."
        ),
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the full response as JSON instead of a readable summary.",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Keep DEBUG=True from the environment and show verbose database/provider logs.",
    )
    return parser.parse_args()


async def main_async() -> None:
    args = parse_args()
    if not args.debug:
        os.environ["DEBUG"] = "False"

    known_facts = parse_known_facts(args.known_facts)

    db: Session | None = None
    if not args.no_db:
        from app.database import SessionLocal, init_db

        init_db()
        db = SessionLocal()

    try:
        if args.question:
            response = await run_question(
                db=db,
                question=args.question,
                top_k=args.top_k,
                knowledge_base_id=args.knowledge_base_id,
                conversation_id=args.conversation_id,
                category=args.category,
                known_facts=known_facts,
                prior_intent=args.prior_intent,
            )
            if db:
                db.commit()
            print_response(response, as_json=args.json)
            return

        await run_interactive(
            db=db,
            top_k=args.top_k,
            knowledge_base_id=args.knowledge_base_id,
            category=args.category,
            known_facts=known_facts,
            prior_intent=args.prior_intent,
            as_json=args.json,
        )
    except Exception:
        if db:
            db.rollback()
        raise
    finally:
        if db:
            db.close()


async def run_interactive(
    *,
    db: Session | None,
    top_k: int,
    knowledge_base_id: str | None,
    category: str | None,
    known_facts: dict[str, Any],
    prior_intent: str | None,
    as_json: bool,
) -> None:
    print("Agentic RAG direct chat. Type 'exit' or 'quit' to stop.")
    if db is None:
        print("Running with --no-db: conversation memory and vector retrieval are limited.")

    conversation_id: str | None = None
    current_category = category
    current_known_facts = dict(known_facts)
    current_prior_intent = prior_intent

    while True:
        question = input("\nYou: ").strip()
        if question.lower() in {"exit", "quit"}:
            return
        if not question:
            continue

        try:
            response = await run_question(
                db=db,
                question=question,
                top_k=top_k,
                knowledge_base_id=knowledge_base_id,
                conversation_id=conversation_id,
                category=current_category,
                known_facts=current_known_facts,
                prior_intent=current_prior_intent,
            )
            if db:
                db.commit()
            conversation_id = response.conversation_id
            current_category = None
            current_known_facts = {}
            current_prior_intent = None
            print_response(response, as_json=as_json)
        except Exception as exc:  # noqa: BLE001 - CLI should keep the loop usable.
            if db:
                db.rollback()
            print(f"\nError: {exc!r}")


async def run_question(
    *,
    db: Session | None,
    question: str,
    top_k: int,
    knowledge_base_id: str | None,
    conversation_id: str | None,
    category: str | None,
    known_facts: dict[str, Any],
    prior_intent: str | None,
) -> RAGQueryResponse:
    return await get_agent_v2_service().query(
        db=db,
        question=question,
        top_k=top_k,
        knowledge_base_id=knowledge_base_id,
        conversation_id=conversation_id,
        category=category,
        known_facts=known_facts,
        prior_intent=prior_intent,
    )


def parse_known_facts(raw: str | None) -> dict[str, Any]:
    if not raw:
        return {}
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError("--known-facts must be a JSON object")
    return value


def print_response(response: RAGQueryResponse, *, as_json: bool) -> None:
    payload = response.model_dump(mode="json")
    if as_json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return

    state = payload["agent_state"]
    print("\nAssistant:")
    print(payload["answer"])

    if state.get("next_question"):
        print(f"\nNext question: {state['next_question']}")

    print("\nAgent state:")
    print(f"- conversation_id: {payload.get('conversation_id')}")
    print(f"- selected_tool: {state.get('selected_tool')}")
    print(f"- intent: {state.get('intent')}")
    print(f"- selected_categories: {state.get('selected_categories')}")
    print(f"- selected_namespace: {state.get('selected_namespace')}")
    print(f"- needs_clarification: {state.get('needs_clarification')}")
    print(f"- matched_rule_id: {state.get('matched_rule_id')}")
    print(f"- verification_status: {state.get('verification_status')}")
    print(f"- unsupported_claims: {state.get('unsupported_claims')}")
    print(f"- extracted_facts: {json.dumps(state.get('extracted_facts') or {}, ensure_ascii=False)}")

    citations = payload.get("citations") or []
    print(f"\nCitations: {len(citations)}")
    for index, citation in enumerate(citations, start=1):
        print(f"{index}. {citation.get('title')} - {citation.get('url')}")


def main() -> None:
    asyncio.run(main_async())


if __name__ == "__main__":
    main()
