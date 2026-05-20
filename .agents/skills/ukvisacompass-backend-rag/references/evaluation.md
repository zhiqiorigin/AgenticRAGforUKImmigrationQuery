# Backend RAG Evaluation

Prefer the narrowest useful verification.

## Common Commands

```powershell
cd apps/backend-python
python -m pytest
python -m app.evaluation.run_agentic_rag_eval
```

## Run Evaluation When Touching

- router intent/category detection;
- namespace selection;
- retrieval ranking or filters;
- fee/rule lookup;
- citation extraction or formatting;
- answer generation prompts;
- clarification behavior.

If evaluation cannot run, report why and describe the behavioral risk.

