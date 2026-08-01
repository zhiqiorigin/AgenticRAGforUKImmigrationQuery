# Application Guided Workflow

Date: 2026-07-21

## Goal

Replace the fragmented application information, steps, and materials experience
with one ordered, task-oriented workflow. Each stage shows the information to
complete and the evidence to provide in the same place.

## Status

Active implementation on `stage/03-ai-chat-integration`.

## Pilot

The first template is the Student visa route. A reusable JSON contract controls
step order, field placement, material placement, completion rules, and actions.
Other routes can later add another JSON template without creating another page.

## Boundary

The first material picker records a local filename and readiness state. Binary
upload, malware scanning, OCR, and durable file storage require a later BFF
upload contract and are not claimed by this slice.
