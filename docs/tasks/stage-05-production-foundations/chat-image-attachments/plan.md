# Implementation plan

1. Add a shared-shaped image attachment contract to frontend, BFF, and Python schemas.
2. Add client preprocessing, selection, preview, removal, image-only submission, and message rendering.
3. Validate attachments in the BFF, redact them from logs, persist them in conversation messages,
   and forward them to Python.
4. Build LangChain multimodal human messages and add a visual-answer branch to the bounded ReAct flow.
5. Add migration and focused tests, then run frontend, BFF, Python, and browser verification.

