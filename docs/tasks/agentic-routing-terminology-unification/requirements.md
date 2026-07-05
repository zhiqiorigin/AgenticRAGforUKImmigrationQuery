# Agentic Routing Terminology Unification Requirements

## Goal

Clarify route-planning terminology so Agentic RAG consistently distinguishes
official GOV.UK topics from concrete visa route pages and physical retrieval
namespaces.

## Required Vocabulary

- `topic_slug`: one of the 12 official GOV.UK `Visas and immigration` topic
  slugs, such as `work-visas` or `student-visas`.
- `route_id`: a concrete GOV.UK route/page identity under a topic, such as
  `graduate-visa` or `skilled-worker-visa`.
- `retrieval_namespace`: the physical retrieval boundary used by the current
  index. In this project it normally equals a GOV.UK `topic_slug`.

## Compatibility

Existing `category`, `namespace`, and `route_namespace` fields are retained as
compatibility storage fields for API responses, tests, and evaluation artifacts.
New code should prefer `topic_slug`, `route_id`, and `retrieval_namespace`.
