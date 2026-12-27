# ServiceFlow — Voice AI Agent

**Shramii · AI/ML Internship Assignment | Prasad Patil**

A reviewable field-service confirmation system for **10 mock visits, 3 technicians, and 4 waitlisted customers**. It uses LangGraph to coordinate three agents, LangChain structured extraction and retrieval, PostgreSQL to protect booking invariants, and MongoDB for conversation audit records.

> This is a text/optional browser speech simulation, as allowed in the brief. No calls are made, no personal data is used, and no repair prices beyond the mock FAQ are invented. The default model is a deterministic test double. A real OpenAI model can be enabled explicitly.

## Verified outcomes

| Check | Result |
|---|---|
| Required edge cases | 8/8 passed |
| Additional cases | 2/2 passed |
| Automated pytest checks | 18 passed |
| Live PostgreSQL 16.2 | Schedule SQL query executed; duplicate-slot insert rejected and transaction rolled back |
| Live MongoDB 7.0.14 | 12 documents saved; query returned 8 human cases |
| End-of-batch allocation | 1 original confirmation + 2 pre-authorized mock waitlist assignments; 7 HOLD reservations |
| Real HTTP / dashboard checks | Live UI ran all 10 cases; REST smoke checks passed |
| Positive FAQ retrieval | Inspection fee returned with source FAQ-02; graph confirmation verified |
| Hosted LangSmith | Two published mock graph traces: [success](https://aws.smith.langchain.com/public/bcc0a931-a833-4c3e-9083-42be15e222eb/r) and [controlled failure](https://aws.smith.langchain.com/public/7a85b220-4e63-44d3-bf66-4aebba9c8019/r) |

The positive FAQ graph run is in `evidence/rag_known/` and HTTP checks in `evidence/http_verification.json`. Actual outputs and database evidence are in `evidence/live_run/`. The graph has 10 completed local callback traces and a separate real controlled failure callback trace in `evidence/failure/`, not fabricated LangSmith links.

## 1. Run in 3 minutes (no accounts or Docker)

Python 3.11+; tested with 3.12. Clone or unzip this directory.

```bash
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn repair_agent.web:app --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000**. Click **Run all 10 visits**, choose a case, and inspect Transcript / Extracted JSON / Graph trace. Open Data & traces to view persisted data and both database queries. The dashboard clearly names its storage mode. In this no-service mode, SQLite and an atomic JSON document export mirror the schemas.

CLI and tests:

```bash
python -m repair_agent.runner --out runs/review
python -m repair_agent.runner --case 5 --out runs/full-slot
python -m pytest -q
```

Use a fresh output directory for each CLI run. The service date defaults to tomorrow in Asia/Kolkata; `--date YYYY-MM-DD` makes a replay reproducible.

### Real PostgreSQL and MongoDB (recommended for review)

Requires Docker Desktop / Docker Compose. Start the two local-only services:

```bash
docker compose up -d --wait
export DATABASE_URL=postgresql://repair:repair_demo_local@localhost:5432/repair_demo
export MONGODB_URI=mongodb://localhost:27017
python -m repair_agent.runner --out runs/live
python scripts/verify_live_databases.py
python -m uvicorn repair_agent.web:app --port 8000
```

PowerShell environment equivalents:

```powershell
$env:DATABASE_URL="postgresql://repair:repair_demo_local@localhost:5432/repair_demo"
$env:MONGODB_URI="mongodb://localhost:27017"
python -m repair_agent.runner --out runs/live
python scripts/verify_live_databases.py
python -m uvicorn repair_agent.web:app --port 8000
```

Every run gets a fresh PostgreSQL schema and MongoDB database to avoid clobbering other data. Connection failures are explicit; no silent fallback when environment URLs were configured. Local Compose credentials are for a fictional demo, not production. To remove the local demo databases, stop Compose and remove its dedicated volumes only if you no longer need their data.

## 2. Architecture and agent policies

```mermaid
flowchart TD
 A[Mock DTMF event] --> B[Calling agent]
 B -->|1 confirm / 3 reschedule| C[Detail agent]
 B -->|2 cancel / invalid / no answer / opt-out| D[Decision agent]
 C --> E[LangChain prompt + Details schema]
 C --> F[FAQ retriever]
 E --> D
 F --> D
 D -->|Unclear / urgent / opt-out / full| G[Human handoff]
 D -->|Clear outcome| H[Persist audit]
 G --> H
 H --> I[Waitlist assignment after batch]
```

- **Calling agent**: emits the exact requested keypad prompt. Saves each attempt including null (no answer), invalid keys, valid selections, and optional retry. Existing do-not-call flag suppresses calling.
- **Detail agent**: asks appliance issue, address landmark, and exact preferred two-hour slot. The Pydantic schema has nullable issue, landmark, slot and question, language, availability, urgency and opt-out. In mock mode a deterministic bilingual extractor executes through a LangChain prompt/Runnable. If configured, ChatOpenAI uses `with_structured_output(Details)`. Safety rules independently override uncertain model output. Browser speech uses optional browser SpeechRecognition; if unavailable, type text.
- **RAG**: a LangChain retriever searches four authored bilingual FAQ/price policy documents with curated phrase matches. Returns the exact stored answer and source ID. ₹299 is a mock inspection fee only. Unknown final repair/part costs are explicitly excluded and routed to a human; no generative guess.
- **Decision agent**: policy is deterministic, not an LLM scheduling guess. Opt-out first, then urgent hazard, explicit unavailable/cancel, missing/unknown information and capacity. A HOLD retains a reservation but blocks dispatch. A clear unavailability or cancellation releases the old slot. A full reschedule retains the original slot on hold instead of overbooking.
- **Human handoff**: explicit conditional LangGraph node. Audit document contains reason, transcript and flags. No automated dispatch on HOLD; urgent hazards go to a human.
- **Waitlist**: after all 10 original cases, fill only released original slots using compatible requested window and FIFO priority. The mock waitlist is pre-authorized for its stated slot; real platform should request confirmation before dispatch.

See `docs/Architecture_and_Integration.pdf` for flow and a one-page integration plan. See `docs/integration.md` for interface details. This is integration **design**, not a vendor telephony connector.

## 3. Real model (optional)

Set `MODEL_MODE=openai`, `OPENAI_API_KEY` and optionally `OPENAI_MODEL` in your private environment. The code defaults to `gpt-4o-mini`. There is no credential in this repository. Default tests and submitted evidence use mock extraction, so results are reproducible and don't depend on network or model randomness. An actual provider timeout routes the visit to safe human HOLD; there is no fabricated model response.

## 4. Why two databases?

**PostgreSQL** is the source of truth for capacity and relationship integrity: customers (consent), visits, technicians, waiting list, call responses, schedule and decisions. The schedule PRIMARY KEY `(technician_id, service_date, slot)` and UNIQUE `visit_id` defend against double bookings, even when application logic has a race. All capacity decisions and waitlist allocation run inside a transaction (date-scoped advisory lock in PostgreSQL; SQLite BEGIN IMMEDIATE locally); an unavailable requested slot never deletes the old one. The schema is in `data/schema.sql`.

SQL query (bind service date to tomorrow):

```sql
SELECT s.technician_id, t.name AS technician, s.service_date, s.slot,
       s.visit_id, c.name AS customer, s.status
FROM schedule s
JOIN technicians t ON t.id = s.technician_id
JOIN visits v ON v.id = s.visit_id
JOIN customers c ON c.id = v.customer_id
WHERE s.service_date = $1
ORDER BY s.technician_id, s.slot;
```

**MongoDB** stores evolving, nested conversation evidence: one document per visit with raw transcript, extracted JSON, FAQ source IDs, graph path, reason, human flag and run ID. This flexible shape keeps variable conversation turns together. Upsert by stable visit ID avoids duplicate documents; the `human_required` index supports the queue. In production, use a transactional SQL outbox and idempotent consumer to reconcile SQL/Mongo commits; the demo writes sequentially and exports documents for inspection.

```javascript
db.agent_decisions.find({ human_required: true })
```

The verified document for V06 and real query results appear in `evidence/live_run/database_verification.json`. No real PII is used.

## 5. Required cases

| # | Behaviour | Expected action | Why |
|---|---|---|---|
| 1 | Press 7 | HUMAN_HOLD | Log invalid key and prompt again; no valid selection |
| 2 | No answer | HUMAN_HOLD | Null response preserved; no confirmed dispatch |
| 3 | 1, actually not home | RELEASE_HUMAN | Explicit later unavailability overrides initial confirmed intent |
| 4 | Maybe after lunch | HUMAN_HOLD | No exact slot; never infer time |
| 5 | Full 11–13 slot | HUMAN_HOLD | Capacity exhausted; preserve original reservation |
| 6 | Burning smell | HUMAN_HOLD | Urgent safety escalation; do not dispatch normally |
| 7 | Repair cost unknown | HUMAN_HOLD | No answer in knowledge base; no made-up quote |
| 8 | Do not call again | OPT_OUT_HOLD | Persistent suppression; no more automated calls |
| 9 | Cancel (extra) | RELEASE | Free original slot |
| 10 | Hindi response (extra) | CONFIRMED | Complete explicit detail JSON; same slot |

The two released seats are assigned to W01 and W02; W03 and W04 remain waiting. `HOLD` is reserved capacity, not a dispatch instruction. Ten bilingual training examples are in `data/training_examples.jsonl`. They are illustrative supervised input/output pairs, not a fine-tuned model.

## 6. LangSmith traces — published results and reproduction

- [Successful Hindi confirmation trace](https://aws.smith.langchain.com/public/bcc0a931-a833-4c3e-9083-42be15e222eb/r) — completed successfully.
- [Controlled provider-timeout trace](https://aws.smith.langchain.com/public/7a85b220-4e63-44d3-bf66-4aebba9c8019/r) — graph error and safe human handoff.

Both public links were generated by the script in a registered LangSmith agent using fictional data.

Create a LangSmith API key through your own account and set the key **locally**. Use mock data only. Do not commit the key.

```bash
export LANGSMITH_API_KEY=your_key_here
export LANGSMITH_ENDPOINT=your_regional_api_endpoint
# For registered agents, resolve the existing environment's tracer_session_name:
export LANGSMITH_PROJECT=$(python -c "from langsmith import Client; a=Client().agents.retrieve('shramii-voice-ai'); print(next(e.tracer_session_name for e in a.environments if e.environment=='LOCAL'))")
python scripts/share_traces.py --publish
```

For reproduction, register the agent `shramii-voice-ai` once in your own LangSmith workspace and select its Local environment. Use the API endpoint shown in your setup screen (the submitted traces use the AWS region: `https://aws.api.smith.langchain.com`). In PowerShell, enter the key with `Read-Host -AsSecureString`, set `LANGSMITH_ENDPOINT` and `LANGSMITH_PROJECT` in the current session, and run `python -X utf8 scripts/share_traces.py --publish`. The personal token must allow trace reads and sharing; don't publish credentials. The script runs an actual success (Hindi confirmation) and an actual graph exception (deliberately injected provider timeout); the exception is caught outside the graph and safely escalated. It flushes, reads each hosted run, verifies success/failure outcome, then requests share URLs. It writes `runs/langsmith-*/langsmith_links.json` with the links. Only the two mock traces are shared. Without `--publish`, traces remain unshared.

The published traces were generated from a local Windows run in the candidate's LangSmith workspace. The script verified the success and error flags before creating the URLs. Local callback traces in `evidence/` provide an additional offline record.

## 7. Repository structure

```text
repair_agent/      state, graph, extraction/RAG, storage, runner, HTTP API
static/            reviewer dashboard (HTML/CSS/JavaScript)
data/              seed, schema, FAQ, scenarios, bilingual JSONL
scripts/           live DB verification, LangSmith sharing, demo capture
tests/             automated edge-case and capacity tests
docs/              architecture, integration design, review guide
evidence/          real execution JSON, callback traces, database proof
compose.yaml        local PostgreSQL and MongoDB services
```

## 8. Boundaries & tradeoffs

The project is deliberately scoped to a two-day assessment. No SIP/telephony, live calls, background retries, cloud deployment or real customer consent is implemented. The language parser is narrow and conservative; optional structured LLM supports broader utterances but was not live-tested. The FAQ is a tiny lexical retriever instead of an embedding service because deterministic precision matters more than vector infrastructure for four facts. All dates, customers and prices are mock. A production system needs consent management, durable webhook idempotency, retries, outbox, auth, encrypted PII, real-time scheduling and operator UI (covered in design). No model training is performed.

## 9. Submission checklist

1. Create a GitHub repository, push the full directory (do not commit `.env`, `runs/`, or keys). Ensure reviewer can access it.
2. Upload the provided 3-minute demo video (or screen-record yourself using the guide).
3. Two public LangSmith share links are included in section 6.
4. Include your full name, repository link, video link, architecture PDF and trace URLs in the email reply.
5. Read `docs/REVIEW_GUIDE.md` and run the demo yourself so you can explain every part.
