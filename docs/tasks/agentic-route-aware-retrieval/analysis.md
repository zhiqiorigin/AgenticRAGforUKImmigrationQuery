# Agentic Route-Aware Retrieval Analysis

## Problem

The system already carried `route_id` through the retrieval plan, but route
identity was mostly used for route-title and URL candidate discovery. Evidence
coverage still depended primarily on topic/category and question text.

This allowed same-topic adjacent pages to be treated as support. For example,
evidence from a BNO page could overlap enough with a UK Ancestry question to
look relevant because both live under the Commonwealth topic.

## Approach

- Extend route support profiles with optional `route_id`.
- Check exact route identity through GOV.UK URL slugs and route title markers.
- Pass `query_plan.route_id` into evidence classification.
- Boost exact route matches in final evidence selection so they survive the
  evidence budget.

## Risk

Route support markers are deterministic and conservative. Overly broad support
markers can admit adjacent evidence; overly narrow markers can increase
partial/no-evidence outcomes. The tests added here guard the most important
failure mode: adjacent route evidence being counted as support.
