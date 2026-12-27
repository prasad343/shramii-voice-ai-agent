# Prasad's 20-minute technical review guide

Use this to understand, not memorize. Run the project from scratch before the interview.

## 0–3 min — problem and demo
I built a simulation for a repair service with ten bookings, three technicians and four waiting customers. The main goal is reliable confirmation without unsafe or duplicate dispatch. Show Run all 10, results, human handoffs and released slots.

## 3–7 min — LangGraph
Open repair_agent/graph.py. State is a TypedDict (scenario, visit, transcript, details, call response, FAQ source IDs, path and decision). StateGraph adds five nodes plus START/END. Calling routes 1/3 to detail; otherwise decision. Decision routes human-required cases to an explicit human_handoff node, then persistence. Waitlist runs after batch; this prevents filling a slot before all original visits' decisions are known.

## 7–10 min — LangChain and RAG
Open extraction.py and models.py. Explain ChatPromptTemplate, the Pydantic Details schema and optional ChatOpenAI.with_structured_output. The deterministic mode is a test double, not actual LLM inference. In the review environment it makes tests repeatable without an API key. The lexical FAQ retriever returns a Document with source ID and exact verified answer. No arbitrary repair cost. Guardrails override model flags and avoid inference for vague times.

## 10–14 min — databases
Show data/schema.sql. PostgreSQL uses normalization and transactions. The schedule primary key is (technician_id, service_date, slot), and visit ID is unique. Date-scoped advisory lock serializes schedule updates within an isolated run, unique constraints catch races. Reschedule only updates the current row if a free target exists. If occupied it holds the original seat. MongoDB stores nested transcripts and extracted JSON; upsert by visit ID. Show database_verification.json: real PG duplicate rejection, MongoDB query matched eight human cases.

## 14–17 min — edge cases
Explain V01 invalid key is recorded, V02 null answer, V03 later unavailability supersedes confirm, V04 vague time is null, V05 target full, V06 burning smell urgent, V07 repair quote missing in FAQ, V08 DNC suppression. Two released originally scheduled slots assigned FIFO to W01/W02. HOLD is capacity reserved, not dispatch-ready. Show Hindi V10 JSON.

## 17–20 min — observability and production plan
Show success and controlled failure trace after you create LangSmith links. The graph failure is injected intentionally as a simulated provider timeout to demonstrate error observability. Caller catches it, holds visit, creates human audit record. Show integration plan: signed webhook, idempotency key, version check, transaction, SQL outbox, retry/dead-letter and human escalation. Clarify which parts are design-only.

## Questions to practice
**Why LangGraph, not one chain?** Explicit state, conditional branches, deterministic policy vs extraction, and inspectable handoff.
**How do you prevent double booking?** Transaction, serialized date-scoped writes, unique capacity key, UNIQUE visit ID; full target doesn't delete old reservation. Test directly attempted duplicate insertion and verified rollback.
**Why not store everything in Mongo?** Relational constraints fit bookings; document shape fits conversation turns. Cross-store atomicity needs an outbox in production.
**How is RAG grounded?** Small authored FAQ with exact phrase retrieval; returns answer and source only when a passage matches. The ₹299 mock inspection fee is not a repair cost. Unknown goes to human.
**What did you fine-tune?** Nothing; ten labelled JSONL examples are training-ready samples.
**Does it make calls?** No, the allowed text simulation imitates key presses and speech text. Optional browser speech is browser-dependent.
**Why does opt-out not cancel a visit?** Consent to calls and booking status are different. DNC is persisted and the slot held for human review, no automated calls.
**What if LLM is wrong?** Validate schema; null uncertain details; local safety, opt-out and ambiguity guards trump model. Scheduling is deterministic and transactional.
**Can a failure leave SQL and Mongo inconsistent?** Demo sequential writes; a real app needs transactional SQL outbox, retry/idempotency and reconciliation. No claim of distributed atomicity.
**Was live LLM tested?** No external model key was available; implemented optional model route and verified mock path. Hosted traces require your own LangSmith credentials.
**What would you improve next?** Durable workflow checkpointing, real telephony webhook, richer multilingual extraction/evaluation, operator UI, authentication/PII protection, policy-aware retries.
