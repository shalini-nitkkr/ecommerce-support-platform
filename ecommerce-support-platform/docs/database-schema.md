# Database schema

PostgreSQL, managed by Alembic (`backend/alembic/versions/0001_initial_schema.py`). `alembic check` confirms the migration matches the models.

```mermaid
erDiagram
    USERS ||--o{ ORDERS : places
    USERS ||--o{ TICKETS : opens
    USERS ||--o{ INTERNAL_NOTES : writes
    USERS ||--o{ REFUNDS : "requested_by / reviewed_by"
    USERS ||--o{ ESCALATIONS : "assigned_to"
    USERS ||--o{ AUDIT_LOGS : "actor"
    ORDERS ||--o{ TICKETS : "optional link"
    ORDERS ||--o{ REFUNDS : has
    TICKETS ||--o{ MESSAGES : contains
    TICKETS ||--o{ INTERNAL_NOTES : has
    TICKETS ||--o{ REFUNDS : "refund requested on"
    TICKETS ||--o{ ESCALATIONS : escalated
    REFUNDS ||--o| ESCALATIONS : "needs review"

    USERS { int id PK string name string email UK string password_hash string role datetime created_at }
    ORDERS { int id PK int customer_id FK string status date delivery_date numeric total_amount string item_name string category numeric item_price text details datetime created_at }
    TICKETS { int id PK int customer_id FK int order_id FK string subject text description string category string status string priority datetime created_at datetime updated_at }
    MESSAGES { int id PK int ticket_id FK string sender_type text content datetime created_at }
    REFUNDS { int id PK int order_id FK int ticket_id FK numeric amount text reason string status int requested_by FK int reviewed_by FK string idempotency_key UK string transaction_ref datetime created_at datetime updated_at }
    ESCALATIONS { int id PK int ticket_id FK int refund_id FK text summary text reason text context string priority int assigned_to FK string decision text internal_note datetime created_at datetime updated_at }
    INTERNAL_NOTES { int id PK int ticket_id FK int author_id FK text content datetime created_at }
    AUDIT_LOGS { int id PK int actor_id FK string action string entity_type int entity_id json details datetime created_at }
```

## Design notes

* **Idempotency:** `refunds.idempotency_key` is `UNIQUE`, so the database enforces one refund per key even under races. A second rule in `refund_service` allows one active refund per order (the order row is locked with `SELECT ... FOR UPDATE`).
* **Indexes:** every foreign key, plus filter/search columns: `tickets(status, priority, category, created_at)`, composite `tickets(status, priority)`, `orders(status, category)`, `refunds(status)`, `escalations(decision, priority)`, `audit_logs(action, created_at)`, unique `users(email)`.
* **Extras beyond the minimum:** `internal_notes` (staff-only), `audit_logs`, `escalations.refund_id/reason/context`, `refunds.transaction_ref` (simulated).
* **Enumerations** are strings validated by Pydantic (portable, easy to migrate). **Money** is `NUMERIC(10,2)`.
