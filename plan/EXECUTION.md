# EXECUTION.md

## Technical Execution and Progress Tracking
### Companion to agents.md - Source-Agnostic Advisory Intelligence Platform

agents.md (in `plan/`) defines what the system is and why. This document defines how it is built on the actual repository: the concrete stack, how each existing module is scoped, the contracts between parts, the order to build them, and a checklist to track progress. Read agents.md first for the business logic; this assumes that context.

Confirmed stack and division: Next.js, React, TypeScript on the frontend, using Drizzle over Postgres for short, light processes through SSR. Python and FastAPI for long, heavy processes, chiefly the agent ReAct loop. The frontend connects to FastAPI by API for anything heavy. Gemini family models via the existing per-module model registries (already configured, not re-specified here).

---

## 1. The Module Map (what each existing folder is)

The repository is Python-first at the root (`pyproject.toml`), with each AI concern as its own importable package carrying its own model registry and environment.

| Module | Role | Notes |
|---|---|---|
| `agent/` | The ReAct reasoning and orchestration engine (the brain) | The ReAct loop and its tools: memory, extraction, need detection, partner routing, course suggestion, briefing. Has its own `model_registry` and `.env` |
| `asr/` | Capture: real-time speech to text | Gemini Live streaming wrapper and audio handling. Produces the normalised conversation. Has its own `model_registry` and `.env` |
| `backend/` | The FastAPI application backend | Exposes HTTP and WebSocket APIs, runs the asyncpg pool, orchestrates `agent`, `asr`, and `RAG`. The only thing the frontend's heavy calls talk to |
| `RAG/` | Retrieval | Powers the searchable learning library (Outcome 2) and is exposed as a tool the agent can call. Fit where suitable |
| `frontend/` | Next.js, React, TypeScript | UI plus Drizzle over Postgres for short processes via SSR. Calls FastAPI for heavy work |
| `tests/` | Tests | Engine and contract tests |
| `plan/agents.md` | The business-logic spec | The what and why |
| `pyproject.toml` | Root Python project | Makes `agent`, `asr`, `RAG`, `backend` importable packages |

The mental model: `asr` captures, `agent` reasons and acts, `RAG` retrieves, `backend` exposes and orchestrates, `frontend` presents and handles light CRUD itself.

---

## 2. Stack at a Glance

| Concern | Choice | Where |
|---|---|---|
| Frontend framework | Next.js (App Router), React, TypeScript | `frontend/` |
| Styling and components | Tailwind CSS, shadcn/ui | `frontend/` |
| Frontend server state | TanStack Query | `frontend/` |
| Frontend client state | Zustand (light, live session only) | `frontend/` |
| Short, light processes | Next.js SSR plus Drizzle | `frontend/` server actions and route handlers |
| Audio capture | getUserMedia plus AudioWorklet (PCM16 mono 16 kHz) | `frontend/` |
| Real-time transport | One WebSocket per live session | `frontend/` to `backend/` |
| Heavy processes and API | Python, FastAPI, Uvicorn | `backend/` |
| Reasoning and orchestration | ReAct agent loop and tools | `agent/` |
| Capture and STT | Gemini Live wrapper | `asr/` |
| Retrieval | RAG pipeline and vector store | `RAG/` |
| Backend validation | Pydantic v2 | `backend/` and `agent/` |
| Model SDK | google-genai (unified Gen AI SDK) | per-module `model_registry` |
| Database | PostgreSQL | shared by frontend and backend |
| Schema and migrations | Drizzle (drizzle-kit), the DDL authority | `frontend/` |
| Engine DB access | asyncpg | `backend/` and `agent/` tools |

Division of database responsibility: Drizzle in `frontend/` is the schema authority and owns migrations. The frontend uses Drizzle through SSR for short processes (dashboard reads and user-driven mutations such as approving an action or selecting a partner). The backend and the agent use asyncpg for heavy work (writing conversation turns, client memory, extraction outputs, routing results, and running the rules engine and briefing aggregation). The two sides coordinate only through the shared schema and the API contract, never by calling each other's database code.

---

## 3. Repository Structure (fitted to the current tree)

What exists, and where the new pieces land inside it.

```
/fintech                         # root, pyproject.toml makes all packages importable
  /agent                         # the ReAct reasoning engine (the brain)
    /model_registry              # exists
    /loop                        # NEW: the ReAct loop (reason, act, observe)
    /tools                       # NEW: agent tools (see Section 5)
      memory.py                  #   longitudinal client memory merge
      extraction.py              #   action and insight extraction (structured output)
      needs.py                   #   client-need detection
      routing.py                 #   DETERMINISTIC partner routing (the moat)
      learning.py                #   CPD-gated course suggestion
      briefing.py                #   morning-briefing assembly
      retrieve.py                #   thin wrapper over RAG for the learning library
    /models                      # NEW: agent-internal Pydantic models
    __init__.py                  # exists
    .env / .env.example          # exists
  /asr                           # capture and streaming STT
    /model_registry              # exists
    live.py                      # NEW: Gemini Live session wrapper (steered)
    audio.py                     # NEW: audio frame handling and format checks
    __init__.py                  # exists
    .env.example                 # exists
  /backend                       # FastAPI application backend (exists, to be built out)
    /app
      /routers                   # NEW: HTTP and WebSocket endpoints (Section 6)
      /db                        # NEW: asyncpg pool and typed queries
      /schemas                   # NEW: shared API and conversation contracts (Section 4)
      main.py                    # NEW: FastAPI entrypoint, pool startup, router mount
  /frontend                      # Next.js / React / TS (exists, to be built out)
    /app                         # App Router routes (Section 8)
    /lib/db                      # Drizzle client, schema (DDL authority), migrations
    /lib/realtime                # WebSocket client and audio capture worklet
    /lib/api                     # typed fetch wrappers to FastAPI
  /RAG                           # retrieval (exists); learning-library index and search
  /plan
    agents.md                    # the business-logic spec
    EXECUTION.md                 # this document
  /tests                         # exists
  pyproject.toml                 # exists
```

The shared conversation contract (Section 4) lives in `backend/app/schemas` because the backend is the orchestration layer that both `asr` (producer) and `agent` (consumer) sit behind. Both import it from there, keeping one definition.

---

## 4. The Core Data Contract: the Normalised Conversation

Every capture path produces this one shape. The agent only ever consumes this shape. This is the contract that makes the platform source-agnostic, and it is the first thing to build.

Defined once in `backend/app/schemas`, imported by `asr` and `agent`:

```python
from pydantic import BaseModel
from datetime import datetime
from enum import Enum

class SourceType(str, Enum):
    recording = "recording"
    text = "text"
    chatbot = "chatbot"

class Speaker(str, Enum):
    advisor = "advisor"
    client = "client"

class ConversationTurn(BaseModel):
    speaker: Speaker
    content: str
    ts: float  # seconds offset from session start

class Conversation(BaseModel):
    client_id: str
    advisor_id: str
    source_type: SourceType
    occurred_at: datetime
    turns: list[ConversationTurn]
```

Drizzle (in `frontend/lib/db`) mirrors this into `conversation` and `conversation_turn` tables (agents.md Section 7). The contract is the single convergence point for the recording, text, and chatbot paths, so build it before any capture path.

---

## 5. The Agent: ReAct Loop and Tools (the brain)

`agent/` is a ReAct loop. The model reasons about what to do and calls tools; the tools do the work and return observations. This is the advisor-facing intelligence: the chatbot orchestrates the whole engine conversationally, and the same tools serve the batch post-meeting processing.

The loop lives in `agent/loop`. The tools live in `agent/tools`:

- `memory.search(client_id)` and `memory.update(...)` - read and merge longitudinal client memory.
- `extraction.extract(conversation)` - action items and package insight via Gemini structured output.
- `needs.detect(conversation)` - identify client need codes from the conversation.
- `routing.route(need_code, advisor_id)` - the partner-routing engine. Deterministic rules over Postgres. Returns ranked candidates with rationale and the routing class.
- `learning.suggest(advisor_id, need_code)` - CPD-gated course suggestion. Deterministic over the course catalogue and CPD records.
- `briefing.assemble(advisor_id)` - aggregate the morning briefing.
- `retrieve.search(query)` - RAG over the learning library for the searchable knowledge journey.

### The reconciliation that matters: ReAct orchestrates, routing stays deterministic

The single most important boundary in this architecture. The ReAct loop lets the model decide which tools to call and when. It does not let the model decide the partner. When an advisor says "I met Mr Tan, he wants to invest and set up a will for his kids," the loop reasons, calls `needs.detect`, gets back need codes (for example unit-trust investment and will), and for each calls `routing.route`. The routing tool runs the deterministic three-way routing, the compliance filter, and the three-factor ranking over the database, and returns the answer. The model then phrases the response.

So the model orchestrates (decides to ask the routing tool) but never computes the routing decision (who the right partner is). This is how the ReAct architecture and the "routing must be deterministic and legible" moat coexist. In Q&A you can say: the agent decided to route; the rules decided to whom, and here is the visible reasoning. Keep any model strictly out of the `routing.route` decision path; it may only phrase the rationale string.

This unification has a bonus: the morning briefing, partner routing, and course suggestions are all reachable conversationally through the agent, in addition to their dedicated UI views.

---

## 6. Backend (FastAPI) Structure

`backend/` is the application shell. It exposes the API, holds the asyncpg pool, and orchestrates `asr`, `agent`, and `RAG`. It contains no business reasoning of its own; that lives in `agent`.

Routers (`backend/app/routers`):
- `live.py` - the WebSocket endpoint for a live capture session. Bridges browser audio to `asr.live` (Gemini Live) and streams transcription back.
- `ingest.py` - HTTP endpoints to ingest a text-file or chatbot conversation and to finalise a recording session into a stored `Conversation`.
- `agent.py` - HTTP (and optionally WebSocket) endpoint for the chatbot. Forwards advisor turns into the `agent` ReAct loop and returns the response, including any tool results surfaced (routed partners, suggestions).
- `process.py` - HTTP endpoint to run post-meeting processing on a stored conversation (memory merge, extraction, insight) by invoking the relevant agent tools.
- `briefing.py` - HTTP endpoint to return an advisor's morning briefing.

Database (`backend/app/db`): the asyncpg pool created at startup, plus a thin typed query module so SQL lives in one place and rows map to Pydantic models on the way out. The agent's tools call into this same query layer for their DB reads and writes.

Schemas (`backend/app/schemas`): the normalised `Conversation` contract and all API request and response models, imported by `asr` and `agent`.

---

## 7. The Real-Time Pipeline (the hard part, build it isolated)

The most failure-prone path, so it is built behind the spine and kept swappable with a stored transcript. Audio capture is in the frontend, the Live session lives in `asr`, and `backend` bridges them.

```
Browser mic
  -> getUserMedia
  -> AudioWorklet: PCM16, mono, 16 kHz, little-endian   (frontend/lib/realtime)
  -> WebSocket (binary frames) ----------> backend /live WS  (backend/app/routers/live.py)
                                              |
                                              |  forwards audio frames
                                              v
                                           asr.live: Gemini Live session
                                           (steered system prompt:
                                            domain vocab + known names)
                                              |
                                              |  emits input transcription
                                              v
backend receives transcription chunks  <------+
  -> normalises into partial turns
  -> sends chunk events back on the SAME WebSocket
Browser
  <- WebSocket (JSON chunk events)
  -> renders chunked live visualisation                 (frontend/app/session)
```

Implementation notes:

- One WebSocket per session, bidirectional. Audio up as binary frames; transcription chunk events down as JSON. Avoids juggling two transports.
- The model key stays server-side in `asr`. The browser never talks to Gemini directly; `backend` proxies. Security and control.
- Audio format matters. Gemini Live input expects 16-bit PCM, mono, 16 kHz, little-endian. The AudioWorklet does this conversion in the browser. Mismatched sample rate is the most common reason live STT produces garbage, so `asr/audio.py` should assert the format and it should be verified first.
- Steering goes in the Live session system instruction inside `asr.live`: product vocabulary (takaful, ILP, PRS, the relevant product names), the advisor and client names for the session, and Malaysian terms, so the transcript preserves the exact words downstream extraction depends on.
- On session end, the assembled turns are persisted as a `Conversation` with `source_type = recording`, and the same post-meeting processing runs. From there the recording path and the text path are identical.

Sketch of the backend bridge (conceptual):

```python
@router.websocket("/live/{session_id}")
async def live_session(ws: WebSocket, session_id: str):
    await ws.accept()
    async with asr_live_session(system_instruction=steer_prompt(session_id)) as live:
        async def pump_audio():
            async for frame in ws.iter_bytes():
                await live.send_audio(frame)  # PCM16 16kHz
        async def pump_text():
            async for event in live.receive():
                if event.transcription:
                    await ws.send_json({"type": "chunk", "text": event.transcription})
        await asyncio.gather(pump_audio(), pump_text())
```

---

## 8. Gemini Integration Points

Three distinct uses, each through the registry of the module that owns it. Keep them separate so each can be tuned.

1. **Streaming STT (Live API), in `asr`.** Real-time transcription during a capture session, steered as above. Used only by the recording path.
2. **Structured extraction (generate_content with a response schema), in `agent/tools/extraction.py`.** Action-item extraction and package-insight generation, constrained to JSON that maps directly to `action_item` and `package_insight` rows. Reliability matters most here, so use a strict response schema and validate with Pydantic before writing.
3. **Summarisation and rationale phrasing (generate_content), in `agent`.** The longitudinal memory merge prose, the briefing narrative, and the plain-language rationale string attached to each partner suggestion. The model phrases; it does not decide routing.

Critical boundary (restated): the partner-routing decision is never made by a model. `needs.detect` finds the need (extraction), `routing.route` decides the partner (deterministic rules), and the model only phrases the rationale. This keeps the moat correct and explainable.

Example structured-extraction contract (conceptual, in `agent/models`):

```python
class ExtractedAction(BaseModel):
    description: str
    suggested_due_date: str | None
    assignee_hint: str | None  # advisor | client

class ExtractedInsight(BaseModel):
    exploration_area: str
    rationale: str
    required_licence_code: str | None  # mapped, not a product name

class MeetingExtraction(BaseModel):
    actions: list[ExtractedAction]
    insights: list[ExtractedInsight]
    detected_needs: list[str]  # need codes for the routing tool
```

---

## 9. Frontend (Next.js) Structure

Routes map to pillars. The short-versus-heavy split is explicit: SSR with Drizzle handles light CRUD and reads itself; anything heavy calls FastAPI.

- `/(dashboard)` - the morning briefing and client drill-down. The list and drill-down reads can be SSR with Drizzle; the assembled briefing narrative comes from the `backend` briefing endpoint.
- `/session` - the live capture view. Client component holding the audio worklet, the WebSocket client, and the chunked transcription visualisation. Opens with the consent step before any audio is captured.
- `/review` - human-in-the-loop. Lists extracted actions (status suggested), supports edit, add, remove, reassign, and approve. These are short processes: handle them in Next.js with Drizzle. Approving a dated action creates a `calendar_event`.
- `/chat` - the advisor chatbot. Sends turns to the `backend` agent endpoint and renders the ReAct agent's responses, including surfaced partner routes and course suggestions.
- `/partners` - the ecosystem view. Calls the routing path (through the agent or the process endpoint) and renders ranked candidates with visible rationale. Selecting one logs a referral (short process, Drizzle).
- `/learning` - CPD and courses. Shows CPD status per licence and the gated suggestions; library search hits `RAG` through the backend.

Process-split rule of thumb: if it is a read or a simple row mutation, do it in Next.js with Drizzle through SSR. If it invokes the ReAct loop, extraction, routing, retrieval, or live capture, call FastAPI. State discipline: keep domain data in server state via TanStack Query; the only client-local state is the live session in a small Zustand store. Never use HTML form tags inside React components; use explicit button onClick and input onChange handlers.

---

## 10. API Contract (Frontend to Backend)

The surface between `frontend` and `backend`. Keep it small and typed in `frontend/lib/api`. Only heavy work crosses this boundary; light CRUD stays in Next.js with Drizzle.

- `WS  /live/{session_id}` - bidirectional. Up: binary PCM16 audio frames. Down: `{type: "chunk", text}` transcription events, then `{type: "done"}`.
- `POST /ingest/text` - raw transcript plus client and advisor ids. Returns a stored conversation id.
- `POST /ingest/chatbot` - chatbot export plus ids. Returns a stored conversation id.
- `POST /conversations/{id}/process` - runs memory merge, extraction, and insight via agent tools. Returns the extraction result and the updated memory summary.
- `POST /chat` - an advisor turn plus context ids. Returns the agent's response and any surfaced tool results (routed partners, suggestions).
- `GET  /briefing/{advisor_id}` - the assembled morning briefing.

User-driven mutations (approve action, create calendar event, select partner and log referral, approve a client notification) do not cross to FastAPI. They are short processes handled in Next.js with Drizzle.

---

## 11. Per-Pillar Technical Mapping

Each pillar mapped to the exact modules, endpoints, and tables.

**Pillar 1: Multi-source capture and real-time intelligence.**
- Modules: `frontend/app/session`, `frontend/lib/realtime` (worklet, WS client); `backend/app/routers/live.py` and `ingest.py`; `asr/live.py` and `asr/audio.py`.
- Tables written: `conversation`, `conversation_turn`.
- Contract: all paths emit the normalised `Conversation`.

**Pillar 2: Post-meeting intelligence and human-in-the-loop.**
- Modules: `backend/app/routers/process.py`; `agent/tools/memory.py`, `extraction.py`, `needs.py`; `frontend/app/review` with Drizzle mutations.
- Tables: reads `conversation*` and `client_memory`; writes `client_memory`, `action_item`, `package_insight`; approval creates `calendar_event`.

**Pillar 3: Advisor dashboard and morning briefing.**
- Modules: `backend/app/routers/briefing.py`; `agent/tools/briefing.py`; `frontend/app/(dashboard)`.
- Tables: aggregation over `action_item`, `calendar_event`, `client_memory`, `referral`.

**Pillar 4: Partner ecosystem engine and CPD-gated learning.**
- Modules: `agent/tools/routing.py` and `learning.py` and `retrieve.py`; `RAG/` for library search; `backend/app/routers/agent.py` (conversational surfacing); `frontend/app/partners`, `/learning`, `/chat`.
- Tables read: `need_requirement`, `advisor_licence`, `partner`, `partner_capability`, `collaboration_history`, `course`, `cpd_record`. Written: `referral`, `course_suggestion`.

---

## 12. Build Phases and Progress Tracking

Dependency-ordered so each phase produces working, integrated functionality and isolates the fragile parts. Not an MVP cut line: it is the order that keeps a working system at every step. Track with the checkboxes.

### Phase 0: Foundation (fit to existing modules)
- [ ] `pyproject.toml` set up so `agent`, `asr`, `RAG`, `backend` import cleanly
- [ ] Postgres running (docker-compose in repo or local)
- [ ] Drizzle schema in `frontend/lib/db` for all agents.md Section 7 tables; first migration applied
- [ ] `backend/app/main.py` FastAPI entrypoint with asyncpg pool on startup
- [ ] `frontend` Next.js skeleton with Tailwind, shadcn/ui, Drizzle client wired
- [ ] `agent` and `asr` model registries confirmed working with a connectivity test
- [ ] Normalised `Conversation` contract in `backend/app/schemas`, mirrored to TS in `frontend/lib/api`
- [ ] Each module `.env` and `.env.example` populated (Section 13)

### Phase 1: The Spine (capture to memory to action, no audio)
- [ ] `POST /ingest/text` stores a conversation and turns
- [ ] `agent/tools/extraction.py` produces actions and insight via structured output; validated and written
- [ ] `agent/tools/memory.py` merges into longitudinal `client_memory`
- [ ] `frontend/app/review` lists suggested actions; edit, approve, reassign via Drizzle
- [ ] Approving a dated action creates a `calendar_event`
- [ ] End-to-end works from a pasted transcript with zero audio dependency

### Phase 2: The ReAct agent and chatbot
- [ ] `agent/loop` ReAct loop calling tools and returning observations
- [ ] Tools registered: memory, extraction, needs, routing (stub ok here), learning (stub ok here), retrieve
- [ ] `POST /chat` forwards advisor turns into the loop and returns responses plus surfaced tool results
- [ ] `frontend/app/chat` renders the conversation and any surfaced partner routes or suggestions
- [ ] Boundary enforced: the loop calls tools; no model is in the routing decision path

### Phase 3: Real-time capture (the audio pipeline)
- [ ] `frontend/lib/realtime` AudioWorklet produces PCM16 mono 16 kHz
- [ ] `backend/app/routers/live.py` bridges audio to `asr.live` (steered Gemini Live)
- [ ] `asr/audio.py` asserts audio format; transcription chunks render in `frontend/app/session`
- [ ] Consent step gates audio capture
- [ ] Session finalises into a stored `Conversation` and reuses the Phase 1 processing path
- [ ] Verified fallback: switching input to a stored transcript runs the full downstream engine

### Phase 4: Partner-routing engine (the moat)
- [ ] Seed `need_requirement`, `advisor_licence`, `partner`, `partner_capability`, `collaboration_history`
- [ ] `agent/tools/routing.py` implements requirement lookup, three-way routing, compliance filter, three-factor ranking (deterministic)
- [ ] Rationale string generated per candidate (model phrases, rules decide)
- [ ] Routing reachable both conversationally (via `/chat`) and directly (via `frontend/app/partners`)
- [ ] Selecting a candidate logs a `referral`

### Phase 5: CPD-gated learning and RAG library
- [ ] `RAG/` indexes the learning library; `agent/tools/retrieve.py` searches it
- [ ] Seed `course` and `cpd_record`
- [ ] `agent/tools/learning.py` detects licence gaps and matches courses with CPD status
- [ ] `frontend/app/learning` shows CPD status per licence, gated suggestions, and library search

### Phase 6: Morning briefing and dashboard
- [ ] `agent/tools/briefing.py` aggregates due follow-ups, renewals, client events, outstanding actions
- [ ] `GET /briefing/{advisor_id}` returns the assembled briefing
- [ ] `frontend/app/(dashboard)` renders the PA-style briefing and client drill-down

### Phase 7: Longitudinal memory and demo data
- [ ] Memory merge verified to accumulate and diff across sessions
- [ ] Seed a multi-session client so the third-meeting beat is real ("last time the client mentioned...")

### Phase 8: Compliance surfacing and demo hardening
- [ ] Consent modal, advisor-facing notifications by default, client notification approval flow
- [ ] Role-aware access and basic audit on engine writes
- [ ] Pre-loaded transcript fallback rehearsed
- [ ] Demo arc rehearsed end to end with novelty rising to the partner-engine climax

---

## 13. Environment and Configuration

- `agent/.env` - its model registry configuration and any loop settings.
- `asr/.env` - its model registry configuration and audio-format constants.
- `backend` - `DATABASE_URL` (Postgres) and the locations of the `agent`, `asr`, and `RAG` packages it orchestrates.
- `frontend` - `DATABASE_URL` for Drizzle, the FastAPI base URL, and the WebSocket URL.
- Model keys stay server-side in the Python modules. The browser never receives a model key; all model access is proxied through `backend`.
- Keep every variable documented in each module's `.env.example`.

---

## 14. Local Development and Run Order

1. Start Postgres.
2. Apply Drizzle migrations from `frontend/lib/db`, then run the seed script.
3. Start `backend` (Uvicorn) with the asyncpg pool, importing `agent`, `asr`, `RAG`.
4. Start `frontend`, pointed at Postgres (Drizzle) and the FastAPI base and WebSocket URLs.
5. Smoke test the spine with a pasted transcript before touching the agent loop or audio.

---

## 15. Technical Risk Register

The specific places this breaks, with the mitigation built into the architecture.

- **Live STT fails on conference wifi or noisy audio.** Mitigation: the recording path in `asr` is one interchangeable path. The same downstream engine runs on a stored transcript. Rehearse the swap. Never let the demo depend on a live model call.
- **Wrong audio sample rate produces garbage transcription.** Mitigation: convert to PCM16 16 kHz in the worklet and assert it in `asr/audio.py`, verified before anything downstream of capture.
- **Structured extraction returns malformed or unmapped output.** Mitigation: strict response schema plus Pydantic validation before any database write. Reject and retry rather than store bad rows.
- **A model leaks into the routing decision through the ReAct loop.** Mitigation: enforce the boundary. The loop may call `routing.route`; the model may only phrase the rationale. The routing decision is deterministic rules a judge can follow.
- **Schema drift between Drizzle and the Python asyncpg queries.** Mitigation: Drizzle in `frontend` is the sole DDL authority; update the Pydantic model and the query in the same commit as any schema change.
- **Heavy work leaks into the frontend or light CRUD leaks into FastAPI.** Mitigation: apply the process-split rule. Reads and simple mutations stay in Next.js with Drizzle; ReAct loop, extraction, routing, retrieval, and live capture go to FastAPI.
- **Scope spreads thin across four pillars.** Mitigation: build the spine (Phase 1) to a finished state first so there is always a complete, demoable system; add limbs in dependency order.
- **A domain judge probes a compliance gap.** Mitigation: consent, human-in-the-loop, the prompt-not-recommend boundary on insight, and compliance-first partner filtering are all built and visible, each defensible as a deliberate decision.
