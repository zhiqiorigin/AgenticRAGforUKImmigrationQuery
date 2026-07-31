# Policy Graph Completeness And Hierarchy Fix

Date: 2026-07-30

## Problem

The WebGL graph previously called BFF `GET /policy/graph`, which rebuilt a
two-level category/page placeholder from only the first 100 documents. The
active PostgreSQL corpus contained 479 documents, so 379 pages could never
reach Graphology. Stored navigation metadata was also not used, while the
frontend intentionally hid page nodes until a category was focused.

## Implemented contract

Python now owns `GET /api/policy-graph/bootstrap`.

The response contains:

- active knowledge-base ID and corpus version;
- total document count;
- all topic and page nodes;
- stable source-document IDs;
- one `parent_id` per page;
- `child_count` and `depth`;
- complete `contains` edges.

The BFF keeps its frontend route at `GET /policy/graph`, but now proxies and
normalizes the Python bootstrap instead of paging documents and inferring a
placeholder graph.

## Existing-data safety

The active corpus contains historical topic corrections that flattened some
stored paths. The graph builder does not trust those relationships blindly.
A level-3 parent is accepted only when:

- the category ID resolves to exactly one document;
- the parent is level 2;
- parent and child belong to the same product topic.

If any condition fails, the page is attached to the topic node. This keeps the
current database usable without destructive re-import while preventing
cross-topic or ambiguous edges.

Future extraction now replaces only the polluted top-level topic in a path. It
preserves the remaining navigation suffix and updates `parent_category_id` and
`category_level` consistently.

## Frontend behavior

- The complete bootstrap is indexed in Graphology.
- Root and 12 topics remain the initial lightweight view.
- Selecting a topic reveals its direct page children.
- Selecting a branch page reveals its direct child pages.
- Leaf selection continues to open the policy document drawer.
- The graph reports the number of indexed GOV.UK pages so hidden nodes are not
  mistaken for missing data.

## Verification

Real active-corpus verification:

```text
total documents: 479
page nodes: 479
topic nodes: 12
contains edges: 479
depth 2 pages: 133
depth 3 pages: 346
invalid edge endpoints: 0
multiple parents: 0
unparented pages: 0
```

Automated and visual verification:

- Python: 493 tests passed.
- Focused Ruff: passed.
- BFF: build passed; 18 suites and 53 tests passed.
- Frontend: production build passed.
- Browser: graph reached ready state, rendered Sigma canvases, reported
  `479 GOV.UK pages indexed`, and expanded the Work in the UK topic.

The existing frontend chunk-size advisory remains unrelated to this change.
