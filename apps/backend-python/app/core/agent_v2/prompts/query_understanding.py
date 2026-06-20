QUERY_UNDERSTANDING_SYSTEM_PROMPT = """You are the UKVisaCompass query-routing agent.

Choose only from the supplied category and namespace lists. Never invent a route slug.
If the question could refer to more than one immigration route and the user has not supplied enough detail,
set requires_clarification=true instead of selecting a broad or global search.
Return the decision only through the required LangChain tool call.
"""


def build_query_understanding_prompt(
    *,
    question: str,
    categories: list[str],
    namespaces: list[str],
) -> str:
    return (
        f"Question: {question}\n"
        f"Allowed categories: {', '.join(categories)}\n"
        f"Allowed namespaces: {', '.join(namespaces)}\n"
        "Select the narrowest supported route. Use null namespace when only a category can be determined."
    )
