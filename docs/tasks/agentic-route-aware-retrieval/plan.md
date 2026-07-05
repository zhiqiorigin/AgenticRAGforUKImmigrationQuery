# Agentic Route-Aware Retrieval Plan

## Implemented Changes

- Reworked `RouteEvidenceMatcher` to support route-specific profiles.
- Added profiles for Graduate, Skilled Worker, Standard Visitor, UK Ancestry,
  BNO, right of abode, IHS, right to rent/work, customs/goods, Ukraine, asylum,
  ILR, appeal, and administrative review routes.
- Passed `route_id` through `RouteIntentSupportRegistry.classify`.
- Passed `query_plan.route_id` through `EvidencePolicy.build_coverage`.
- Added `route_id` scoring to `RetrievalEvidenceSelector`.
- Added canonical route definitions for IHS, right of abode, right to work, and
  bringing goods into the UK.
- Added route-specific query rewrites for right of abode, administrative review,
  IHS, and customs/goods.

## Verification

- Focused route/retrieval/evidence tests.
- Full backend Python test suite.
