# Agentic Router Quality Optimization Plan

## Changes

- Extend `route_registry.py` with canonical route identities for Graduate visa,
  Skilled Worker visa, UK Ancestry visa, and Standard Visitor.
- Tune taxonomy scoring to prevent UK Ancestry and Skilled Worker dependant
  questions being pulled into family visas.
- Extend fact extraction with `fee_kind`, Skilled Worker dependant markers, and
  general-rule detection for Graduate and salary questions.
- Restrict `fee_rule_lookup` to covered application-fee cases and route IHS,
  ILR, and route-confusion fee questions through retrieval.
- Add focused tests for known router-quality failures.

## Verification

- Run focused pytest for fee and router tests.
- Run broader agent planning/domain tests.
- Full model evaluation should be rerun separately because it depends on local
  model/database/runtime state.
