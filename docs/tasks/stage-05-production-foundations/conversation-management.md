# Conversation Management

Status: completed on 2026-08-01 as part of Stage 05 Round 1 interface reliability.

## Behaviour

- Recent conversations can be reordered by dragging a conversation card.
- Reordering is optimistic in the client and persisted through
  `PATCH /conversations/order`; the previous order is restored if persistence
  fails.
- Conversations can be permanently deleted through
  `DELETE /conversations/:id` after an inline confirmation.
- Deletion and reordering are owner-scoped in the BFF.
- Deleting the open conversation selects the next available conversation, or
  returns to the empty Assistant route when none remain.
- The active conversation cannot be dragged or deleted while its response is
  streaming.

## Persistence

Migration `1785680400000-AddConversationManagement` adds `sort_order` to
`bff_conversations`, backfills the existing `updated_at` order, and adds an
owner/status/order index. Conversation messages are removed by the existing
cascade; proposal and action-receipt references retain their existing
`ON DELETE SET NULL` behaviour.

## Verification

- Frontend production build passed.
- BFF production build passed.
- Conversation service and migration tests passed (10 tests).
- Desktop and 390 px conversation drawer layouts were checked in the local app.

