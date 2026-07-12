# UKImmigrationCompass Documentation

This directory is the canonical home for project documentation.

## Structure

- `project/` - project overview, roadmap, resume notes, and task tracking.
- `architecture/` - cross-project architecture and shared module design.
- `frontend/` - frontend architecture, implementation notes, plans, and UI design assets.
- `backend-python/` - Python backend, Agentic RAG, GOV.UK extraction, evaluation, and quickstart docs.
- `backend-bff/` - Node/BFF backend notes.
- `research/` - papers, references, and source material used by the project.

## Rules

- Put project-wide documents in `docs/`.
- Put app-specific documentation under `docs/frontend/`, `docs/backend-python/`, or `docs/backend-bff/`.
- Keep package-level `README.md` files next to the code when they explain how to run or use that package.
- Keep large reference files, PDFs, and research material under `docs/research/`.
- Avoid creating new `doc/` or `document/` folders under apps unless the content must live beside generated artifacts.
