

```
                ┌─────────────────────┐
                │   API Layer         │
                │ (idempotent POST)  │
                └─────────┬───────────┘
                          │
                ┌─────────▼───────────┐
                │  Posting Engine     │
                │ (validation + rules)│
                └─────────┬───────────┘
                          │
        ┌─────────────────▼─────────────────┐
        │         Ledger Storage            │
        │  - transactions                  │
        │  - entries (append-only)         │
        │  - accounts                     │
        └─────────────────┬─────────────────┘
                          │
                ┌─────────▼───────────┐
                │  Balance Cache      │
                │ (optional, derived) │
                └─────────┬───────────┘
                          │
                ┌─────────▼───────────┐
                │ Reconciliation      │
                │ (external systems)  │
                └─────────────────────┘
```