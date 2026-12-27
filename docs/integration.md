# One-page integration design — booking platform

See page 2 of Architecture_and_Integration.pdf for the visual design.

**Inbound contracts (proposed, not implemented in this simulation):**
- GET /visits?service_date=YYYY-MM-DD&status=booked -> booking IDs, consent status, time windows; never dial opted-out numbers.
- POST /calls {visit_id, idempotency_key, locale} -> provider call ID.
- POST /webhooks/call-events (signature validated) -> DTMF, answered/no-answer, speech transcript events; authenticate provider signature, persist provider_event_id unique, return 2xx quickly and queue processing.
- GET /availability?service_date=&slot= -> capacity snapshot; final reservation is a transaction, not a cached result.
- POST /visits/{id}/decision {action, slot, reason, expected_version, idempotency_key} -> compare-and-swap + DB constraint. 409 -> retain original reservation, escalate, refresh capacity.
- POST /human-cases {visit_id, reason, severity, trace_id} -> ticket; urgent flagged immediately.
- POST /notifications {visit_id, status, event_key} -> consent-aware confirmation or waitlist invitation.

**Relational database:** customers, visits, technicians, waiting_list, call_responses, schedule, decisions; unique technician/date/slot and visit ID. Add webhook_events (unique provider event ID), outbox (unique decision event ID), audit for retries and versioning.

**MongoDB:** agent_decisions nested transcript, extracted_json, source IDs, decision, reason, graph path; TTL/retention according to approved policy; redact/limit real PII.

**Failure handling:** retries exponential backoff only for transient errors, timeouts/circuit breaker, no repeated calls after opt-out, dead-letter and human queue, signature/idempotency, transactional update and unique constraint, SQL outbox + idempotent Mongo consumer, reconcile mismatch; no automated dispatch on ambiguity or safety escalation.
