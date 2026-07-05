# Agentic Routing Terminology Unification Plan

## Implemented Scope

- Add `GOVUK_TOPICS`, `detect_topic`, `ranked_topic_candidates`, and
  `retrieval_namespace_for_topic` to the immigration taxonomy.
- Keep `VISA_CATEGORIES`, `detect_category`, and `vector_namespace_for_category`
  as compatibility aliases.
- Add read-only aliases on route/query/retrieval contracts.
- Update dynamic route-planning prompt and tool schema terminology.
- Update retrieval namespace comments and tool descriptions.
- Add regression coverage for the topic terminology aliases.

## Deferred Scope

Renaming public dataclass fields and serialized API keys is intentionally
deferred because it would affect frontend/BFF contracts and historical
evaluation artifacts.
