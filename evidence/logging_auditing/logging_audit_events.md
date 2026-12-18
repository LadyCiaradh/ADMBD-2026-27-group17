# Logging and auditing test evidence

| Timestamp | DBMS | Actor | Operation | Resource | Outcome |
|---|---|---|---|---|---|
| 2026-12-18T21:55:56.781+00:00 | PostgreSQL | tvde_app | UPDATE payment.status | payment/1 | SUCCESS |
| 2026-12-18T21:55:56.896+00:00 | PostgreSQL | tvde_app | DELETE FROM audit_records | audit_records | DENIED |
| 2026-12-18T21:55:57.003+00:00 | MongoDB | tvde_app | UPDATE notifications.status | notifications/6b1d81f8d69b28f9e5a522d0 | SUCCESS |
| 2026-12-18T21:55:57.006+00:00 | MongoDB | tvde_app | DELETE audit_records | audit_records | DENIED |
