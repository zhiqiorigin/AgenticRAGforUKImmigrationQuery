# Stage 02 Upload Notes

## Recommended Branch

`stage-02-backend-rebuild`

## Recommended Commit Message

`docs(stage): plan backend-python stage 02`

## Suggested PR Title

`Stage 02: Backend Python planning checkpoint`

## Suggested PR Summary

- Add Stage 02 backend-python planning documents.
- Define kickoff and checkpoint workflow skills.
- Reframe execution skills as frontend, BFF, backend-python RAG, and
  verification experts.
- Record later-stage direction for BFF/frontend integration, user workspace,
  and production hardening.

## Verification

Minimum:

```powershell
python C:\Users\Ziky\.codex\skills\.system\skill-creator\scripts\quick_validate.py .agents\skills\ukvisacompass-stage-kickoff
python C:\Users\Ziky\.codex\skills\.system\skill-creator\scripts\quick_validate.py .agents\skills\ukvisacompass-stage-checkpoint
```

Baseline already recorded for backend-python planning:

```powershell
cd apps/backend-python
python -m pytest
```

## Known Follow-Up

- Stage 03 should connect frontend and BFF to the stable backend contract.
- Streaming can move to Stage 03 if Stage 02 only locks the non-streaming
  contract.
- Browser QA should wait until real backend responses are wired through the UI.
