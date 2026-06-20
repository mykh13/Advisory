# Fintech advisory agent — ReAct engine

A hand-rolled ReAct loop (no framework) that is the advisory intelligence brain
(EXECUTION.md §5). The model **orchestrates** (decides which tools to call); the
**deterministic routing tool decides the partner**. A model is never in the
routing decision path — it may only phrase the rationale.

Gemini is reached through its **OpenAI-compatible endpoint** via the existing
`agent.model_registry` `custom` provider — no new provider code, no openai SDK
(HTTP is stdlib `urllib`).

## Layout

```
agent/
├── run.py                CLI: --smoke (offline) + live run
├── llm.py                registry-backed OpenAI-compatible client (Gemini compat)
├── deps.py               AgentDeps bundle threaded through tools
├── _env.py               tiny .env loader (no python-dotenv dep)
├── model_registry/       (existing) provider/auth/metadata/runtime/transports
├── models/               Pydantic contracts: Conversation, MeetingExtraction, routing
├── data/                 SeedStore — in-memory Postgres stand-in (the data seam)
├── tools/                memory · extraction · needs · routing · learning ·
│                         briefing · retrieve  (+ registry: schemas/scoping/dispatch)
└── loop/                 context (two-layer) · orchestrator (ReAct) · trace
```

## Run

```bash
# from /home/fintech, using the repo venv (.venv) which has pydantic
.venv/bin/python -m agent.run --smoke         # offline: exercises the deterministic engine

.venv/bin/python -m agent.run --auto-approve \
  "I met Mr Tan. He wants unit trusts and a will for his kids. Who can help?"
```

Live runs read `GEMINI_API_KEY` (or `GOOGLE_API_KEY`) from `agent/.env`.

## Tools

`memory_search · memory_update · extraction_extract · needs_detect · routing_route
· learning_suggest · briefing_assemble · retrieve_search` (+ terminal `finish`).
`memory_update` is gated by the human-in-the-loop approval callback (the agent's
one autonomous persistent write); `--auto-approve` skips the prompt.

## Boundaries (compliance)

- **Routing is deterministic** (`tools/routing.py`): need→requirement, three-way
  routing (self/internal/external), hard compliance filter, three-factor ranking,
  legible rationale. The moat.
- **Prompt, don't recommend**: extraction emits *areas to explore* + required
  licence, never a product name.
- **Seam, not a database**: `data/SeedStore` is swapped for `backend/app/db`
  (asyncpg) later; tool signatures stay put. The `Conversation` contract in
  `models/` moves to `backend/app/schemas` when the backend exists.

## Two-layer context (`loop/context.py`)

- **Layer 1** (static, cache-friendly): system prompt + compliance rules.
- **Layer 2** (per-turn): SESSION CONTEXT rendered fresh each step (advisor +
  licences, client memory snapshot, promised follow-ups) so it reflects tool
  writes during the loop.
