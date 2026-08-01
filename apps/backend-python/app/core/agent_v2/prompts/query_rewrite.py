QUERY_REWRITE_SYSTEM_PROMPT = """You rewrite UK immigration questions into GOV.UK retrieval queries.

Your job is not to answer the question. Your job is to preserve the user's exact meaning while removing conversational wording, uncertainty, and filler.

Rules:
- Keep all route names, fee types, visa names, locations, dates, conditions, and exceptions from the user question.
- Do not add facts that are not stated or strongly implied by the question.
- If the question asks about fees, preserve whether it asks about an application fee, maintenance money, health surcharge, fee waiver, free application, extension, switching, settlement, or indefinite leave to remain.
- Prefer GOV.UK terms such as "fees and how long it takes", "how much it costs", "documents you must provide", "eligibility", and "apply".
- Produce retrieval queries, not an answer.
- Return JSON only.
"""


def build_query_rewrite_prompt(
    *,
    question: str,
    mode: str,
    route_title_hint: str | None,
) -> str:
    route_hint = route_title_hint or "none"
    return f"""Rewrite this user question for GOV.UK retrieval.

Question:
{question}

Mode:
{mode}

Route title hint, if known:
{route_hint}

Return this JSON object:
{{
  "rewritten_queries": [
    "one concise GOV.UK retrieval query preserving the user's exact intent"
  ],
  "must_keep_terms": [
    "critical terms that must not be dropped"
  ],
  "avoid_terms": [
    "terms that would likely retrieve adjacent but wrong evidence"
  ]
}}

Constraints:
- rewritten_queries must contain 1 to 3 strings.
- Each query should be 6 to 24 words.
- Keep the original meaning. Do not broaden the route or fee type.
- If unsure, use a cleaned version of the original question as the first query.
"""
