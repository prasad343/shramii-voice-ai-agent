# Three-minute narrated demo
Captured from live mock UI using PostgreSQL and MongoDB. Narration is synthesized; no actual customer phone audio.

## 00:00 - Voice AI Agent

Service Flow is a voice AI agent simulation for a repair service. Ten bookings, three technicians and four waitlisted customers are handled by a stateful agent graph. All data is fictional.

## 00:12 - The dispatch result

I run all ten visits using the real PostgreSQL and MongoDB adapters. Three slots are ready for dispatch: one original confirmation and two compatible waiting list assignments. Seven reserved slots remain on human hold; they are not dispatched. Two initially empty slots remain available.

## 00:31 - 01 · Invalid key

The calling agent saves every attempt. Pressing seven triggers a retry prompt. With no valid selection the case is held for human review, rather than assuming confirmation.

## 00:43 - 02 · No answer

An unanswered call is a recorded null response, not a confirmation. The technician reservation remains on hold, so no automated dispatch happens.

## 00:54 - 03 · Changed intent

The customer first presses one, then says they will not be home. Later explicit availability overrides the original keypad choice. The seat is released, and a human handles the rescheduling follow up.

## 01:08 - 04 · Ambiguous time

For vague timing, the detail agent keeps the preferred slot null. The system does not infer a two hour window from the words after lunch, maybe.

## 01:20 - 05 · Capacity conflict

The requested eleven to thirteen window is occupied for all three technicians. The decision agent checks capacity in a database transaction, keeps the old reservation, and routes the conflict to human review.

## 01:34 - 06 · Urgent hazard

A burning smell is detected as an urgent hazard. The agent advises stopping use, escalates the case to a human, and prevents an ordinary automated dispatch.

## 01:47 - 07 · Unknown cost

The retrieval agent consults a short source tagged FAQ and price list. The final repair price is absent, so it refuses to invent an answer and sends the case to a human.

## 02:00 - 08 · Do not call

Opt out is separate from cancellation. The customer consent flag is persisted in PostgreSQL and further automated calls are suppressed. The visit is held for appropriate human review.

## 02:13 - Bilingual structured data

The detail agent accepts Hindi and English. This Hindi example extracts the appliance issue, landmark and exact preferred slot into a validated schema. The original appointment is confirmed. Ten bilingual training samples are included, with no model training.

## 02:29 - Database evidence

PostgreSQL holds customers, visits, capacity, and responses. A unique technician, date and slot key rejected a deliberate duplicate insert. MongoDB stores twelve nested audit documents. The human required query returned eight matches in the live database.

## 02:45 - Graph & next steps

The graph conditionally connects calling, detail, decision, human handoff and persistence. Eighteen automated tests pass. The integration design covers signed webhooks and safe retries. Local trace evidence is included; hosted Lang Smith sharing requires an account key.
