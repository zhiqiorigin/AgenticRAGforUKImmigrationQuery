# Agentic Router Quality Optimization Analysis

## Problems Found

- Route identity coverage was too sparse. Questions for Graduate visa, UK
  Ancestry, Skilled Worker salary rules, and Standard Visitor work restrictions
  often fell back to broad category classification or clarification.
- Required-fact gating was too broad for rule-explanation questions. Graduate
  route and Skilled Worker salary questions could be treated as missing CAS,
  sponsor, or salary facts even when the user asked for general GOV.UK rules.
- Fee routing was too broad. All `fees` intents initially selected
  `fee_rule_lookup`, so Student IHS could be answered with the Student visa
  application fee rule.
- Route-confusion fee questions such as Skilled Worker dependant versus family
  visa need route-scoped retrieval, not a family fee clarification or a generic
  fee rule.

## Design Choice

The fix keeps routing deterministic where benchmark failures are stable:

- Add canonical route aliases for known GOV.UK route identities.
- Add category scoring boosts only for specific high-signal phrases.
- Add fact extraction for fee kind and route-comparison cases.
- Use fee rules only for routes where the structured rule set is precise.
- Rewrite retrieval queries toward GOV.UK page titles and policy terms.

This avoids relying on the dynamic route model for high-frequency cases and
keeps retrieval scoped to category namespaces.
