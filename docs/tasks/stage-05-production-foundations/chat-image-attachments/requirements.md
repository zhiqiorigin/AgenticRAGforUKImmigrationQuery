# Chat image attachments requirements

- A user can select PNG, JPEG, or WebP images from the chat composer.
- The composer shows previews before sending and allows individual removal.
- A turn may contain text and images, or images only.
- Sent images render in the user message and remain visible after conversation reload.
- The BFF validates attachment count, media type, base64 encoding, and decoded size.
- The Python Agent supplies images as multimodal content to the configured chat model.
- Image-only questions do not trigger irrelevant GOV.UK evidence warnings or forced policy search.
- Attachment payloads must not be written to request logs.
- Limits: four images per turn, 4 MiB per processed image, 12 MiB request body.

