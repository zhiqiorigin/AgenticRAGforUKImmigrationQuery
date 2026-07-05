# Agentic Routing Terminology Unification Analysis

## Problem

The router used several names for related concepts:

- `category` meant the GOV.UK topic slug.
- `namespace` sometimes meant the physical retrieval namespace.
- `route_namespace` suggested a route slug could be a database namespace, even
  though the current index is scoped by GOV.UK topic.
- `route_id` meant the concrete route/page identity.

This made it hard to reason about whether values such as `graduate-visa` were
top-level topics or route pages.

## Decision

Use a two-layer model:

- GOV.UK topic layer: the fixed 12 official topics.
- Route/page layer: concrete pages under those topics.

The physical retrieval namespace remains topic-scoped. Route ids are used for
query rewriting, route-title boosts, evidence checks, and diagnostics.
