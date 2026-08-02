# Current flow analysis

The frontend currently sends text-only JSON through the BFF SSE endpoint. The BFF persists the
canonical user and assistant messages in `bff_conversation_messages`, then forwards a normalized
request to the Python Agent. The Python Agent uses LangChain chat providers and the configured
Ollama model `qwen3.5:9b`, which supports text and image input.

Images therefore need one typed attachment contract across all three applications. Processed data
URLs are retained with the BFF message so conversation history can render them. They are forwarded
only for the active turn and are never copied into prompts as plain text or logged. Client-side
resizing bounds normal payloads; server-side decoded-byte validation remains authoritative.

The existing basic ReAct path forces policy retrieval whenever GOV.UK evidence is absent. A visual
question is a different evidence mode, so the handler must allow a direct multimodal answer while
continuing to require GOV.UK retrieval for policy claims.

