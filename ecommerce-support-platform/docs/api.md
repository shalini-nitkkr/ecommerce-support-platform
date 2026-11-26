# API

Interactive docs: **http://localhost:8000/docs** (Swagger UI; click *Authorize* and paste the `access_token`).
Machine-readable spec: `docs/openapi.json` (import into Postman/Insomnia) or `http://localhost:8000/openapi.json`.

All errors share one shape: `{"error": {"code": "...", "message": "...", "details": [...]}}`.

| Method | Path | Who | Notes |
|---|---|---|---|
| POST | `/api/auth/register` | public | Always creates a CUSTOMER. 201 / 409 / 422 |
| POST | `/api/auth/login` | public | Returns JWT + user. 401 on bad credentials |
| POST | `/api/auth/staff-login` | public | Same, but 403 for customers |
| POST | `/api/auth/logout` | any | Audit event; client drops token |
| GET | `/api/auth/me` | any | Current user |
| GET | `/api/orders` | customer (own) / staff (all) | |
| GET | `/api/orders/{id}` | owner / staff | 404 for others' orders |
| GET | `/api/orders/{id}/refunds` | owner / staff | |
| POST | `/api/tickets` | customer | Description becomes first message |
| GET | `/api/tickets` | customer (own) / staff (all) | `q,status,priority,category,page,page_size` |
| GET | `/api/tickets/{id}` | owner / staff | Staff also get notes, escalations, customer |
| PATCH | `/api/tickets/{id}` | staff; customer may only set `CLOSED` | |
| GET/POST | `/api/tickets/{id}/messages` | owner / staff | Staff posts as SUPPORT_AGENT |
| POST | `/api/tickets/{id}/chat` | customer | AI agent turn: reply, tool trace, policy excerpt |
| POST | `/api/tickets/{id}/notes` | staff | Internal note |
| POST | `/api/refunds` | customer | `Idempotency-Key` header or body field. 201 processed, 202 escalated, 200 duplicate, 404/409/422 rejected |
| GET | `/api/refunds`, `/api/refunds/{id}` | owner / staff | |
| PATCH | `/api/refunds/{id}/review` | staff | Approve/reject a `PENDING_REVIEW` refund |
| GET | `/api/escalations`, `/api/escalations/{id}` | staff | |
| PATCH | `/api/escalations/{id}` | staff | `APPROVED` / `REJECTED` / `MORE_INFO_REQUESTED` |
| GET | `/api/admin/dashboard` | staff | Counters + recent tickets |
| GET | `/api/admin/tickets`, `/api/admin/refunds` | staff | Search/filter/paginate |
| GET | `/api/admin/customers` | staff | |
| GET | `/api/admin/audit-logs` | admin only | |
| GET | `/api/health` | public | DB check |

## Example

```bash
TOKEN=$(curl -s localhost:8000/api/auth/login -H 'Content-Type: application/json' \
  -d '{"email":"aarav@example.com","password":"Customer@123"}' | python -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')

curl -s localhost:8000/api/refunds -H "Authorization: Bearer $TOKEN" -H 'Idempotency-Key: demo-key-0001' \
  -H 'Content-Type: application/json' -d '{"order_id":1,"reason":"Earbud stopped charging"}'
# Repeat the same call: HTTP 200, "duplicate": true, still exactly one refund.
```
