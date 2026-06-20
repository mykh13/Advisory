Project: Source-Agnostic Advisory Intelligence Platform

ImagineHack 2026 - Track 1 (AAG x ASG)

A compliance-aware intelligence engine for financial advisory organisations. It turns any advisor-client interaction (a live meeting, a text transcript, a chatbot conversation) into structured client memory, human-approved actions, and an org-wide capability that surfaces the right partner and the right learning at the right moment.

The capture method is interchangeable. The intelligence engine is the product.

1. Problem Statement

Track 1: Secure, Scalable, and Sustainable Advisory Platform

AAG and ASG operate in a fast-changing advisory landscape where advisors must manage client relationships, continuous learning, and a broad ecosystem of partners with consistency and care. The challenge is to build a solution that goes beyond one-off productivity tools and instead creates an organisation-wide capability that supports advisors securely, at scale, and over time.

The three expected outcomes

Advisor productivity and client attention. Improve how advisors manage calendars, expenses, client memory, morning briefings, and proactive follow-ups.
Living learning and development library. Organise learning content into a curated, searchable, and personalised knowledge journey with CPD tracking and recognition.
Partnership ecosystem visibility. Surface the right partner at the right moment, track referrals and introductions, and make ecosystem relationships easier to manage.

The domain reality this platform is built on

The platform is designed around how Malaysian financial advisory actually works, which is what makes its reasoning defensible:

Advisors are not "just selling insurance." They span protection (life, medical, general, takaful), wealth (unit trusts, PRS), and planning (estate, retirement, business succession).
An advisor can only sell or execute within the specific licences they hold. The base entry exam (PCEIA for general, PCIL for life) lets them transact at all; risky product classes such as investment-linked plans require an additional module; unit trusts require separate FIMM registration; holistic advice requires a professional designation (RFP or CFP) and Bank Negara Malaysia approval.
No single advisor covers everything. This is the structural reason the partner ecosystem exists.
Advisors can advise across almost the whole spectrum of a client's financial life, but they can only execute within their licences, and they can never execute work reserved to another profession (a will or trust deed must be drawn up by a lawyer or licensed trust company, complex tax by an accountant or tax agent).
CPD is mandatory and regulated (commonly a minimum of 20 hours per year for general insurance agents, plus point requirements to maintain RFP or CFP status), tracked per licence. Missing it can suspend the right to practise.

That gap, between what an advisor can advise on and what they can personally execute, is the space the partner ecosystem fills, and it is the core intelligence this platform encodes.

1. Product Thesis (Core Ideas)

These are the non-negotiable design principles. Every feature serves them.

The conversation is the spine. One advisor-client interaction is the single source from which everything flows: client memory, the action list, package insight, the partner need, and the CPD gap. The three outcomes are not three separate apps. They are connected through the conversation. A client interaction reveals an action to take, a knowledge gap to close, and a partner to bring in. Building three disconnected tabs misses the point. Building one system where data flows between all three is the win.

The capture layer is decoupled from the intelligence layer. Live recording, an uploaded text file, and a chatbot conversation export are all just sources that produce one normalised conversation record. The engine operates on that normalised record regardless of origin. This makes the platform an org-wide layer rather than a point tool ("however your advisors interact with clients, the intelligence is the same"), and it makes the live recording one interchangeable adapter rather than a single point of failure.

Compliance-aware partner routing is the moat. Nothing off-the-shelf reasons about "given this client's need, this advisor's licence portfolio, the compliance requirement, and the history of who has collaborated with whom, surface the right internal colleague or external professional." This exists only because the platform understands advisory licensing. It is the centre of the product, not a side feature.

Memory is longitudinal. Value compounds across many meetings, not one. The system is aware of prior sessions ("this is the third meeting; last time the client mentioned a child starting university, you flagged education planning, here is what has changed and the follow-up you promised but have not done"). This is what makes it institutional memory rather than a fancy transcript.

Human-in-the-loop is a trust decision, not a limitation. Advisors handling regulated client data will not trust an AI that auto-acts. Every AI-generated action is gated behind explicit advisor approval before it takes effect. This is stated openly as a deliberate trust and compliance choice.

The AI prompts, the licensed human decides. AI package insight is framed as areas to explore ("client mentioned a new child and a business, areas to explore: education planning, key-man cover"), never as a product recommendation. Product suitability and recommendation is a regulated act performed by the licensed advisor. The system never gives advice it is not licensed to give.

Consent is built into capture. Any recorded session begins with a visible consent step before audio is captured, framed as consented, compliant capture under PDPA.

1. System Architecture

Three layers, cleanly separated so the engine never depends on the fragile capture path.

+-------------------------------------------------------------+
|  CAPTURE ADAPTERS (interchangeable sources)                 |
|  - Live recording  -> Gemini STT (steered, noise-cancelled) |
|  - Text file upload -> parser                               |
|  - Chatbot export   -> parser                               |
|  All produce the SAME normalised Conversation schema        |
+-----------------------------+-------------------------------+
                              |
                              v
+-------------------------------------------------------------+
|  INTELLIGENCE ENGINE (Python / FastAPI)  <-- the product    |
|  - Normalisation into conversation turns                    |
|  - Summarisation + longitudinal client memory update        |
|  - Action (todo) extraction                                 |
|  - Package-insight generation (exploration prompts)         |
|  - Partner-routing engine (compliance + context + history)  |
|  - CPD gap detection + course suggestion                    |
|  Models: Gemini family via the (already-settled) registry   |
+-----------------------------+-------------------------------+
                              |
                   reads / writes (shared Postgres)
                              |
        +---------------------+----------------------+
        |                                            |
        v                                            v
+-------------------------+              +---------------------------+
|  POSTGRES (source of    |              |  NEXT.JS / REACT / TS     |
|  truth)                 |              |  - Advisor dashboard      |
|  Schema + type-safe     |<-- Drizzle ->|  - Live session view      |
|  access + migrations    |   (schema,   |  - Review / approve UI    |
|  via Drizzle            |   sanitised  |  - Partner + CPD views    |
|                         |   queries)   |                           |
+-------------------------+              +---------------------------+

Responsibility split:

Next.js / React / TypeScript owns all UI: the live session view with real-time chunked visualisation, the human-in-the-loop review and approval screens, the morning-briefing dashboard, and the partner and CPD views.
Drizzle owns the Postgres schema definition, migrations, and type-safe, parameterised (sanitised) query access from the TypeScript side, preventing injection and keeping the schema as a single typed source of truth.
Python FastAPI is the intelligence engine: it receives normalised conversations, runs all Gemini-backed reasoning (summarisation, extraction, insight, routing, CPD gap detection), and reads from and writes to the shared Postgres database.
Postgres is the single source of truth shared by both the TypeScript layer and the FastAPI engine.
Gemini family models are accessed through the existing model registry (already configured, not specified here). Live STT uses Gemini with system-prompt steering to bias recognition toward domain vocabulary (product names, "takaful", "ILP", advisor and client names, Malaysian terms) so the transcript preserves the exact words that matter for downstream extraction.

1. The Four Feature Pillars

Pillar 1: Multi-Source Capture and Real-Time Intelligence

What it does. Ingests an advisor-client interaction from any source and turns it into a normalised conversation record. For live meetings, it transcribes in real time and visualises the conversation in chunks as it happens.

How it works.

Live recording adapter. Audio streams to Gemini STT. Noise cancellation handles the coffee-shop setting. A steering system prompt primes recognition with domain vocabulary and the known advisor and client names so product terms transcribe correctly. The running transcript is chunked and visualised live in the session view so the advisor can glance at structured context instead of holding it all in their head.
Text file adapter. An uploaded transcript is parsed into the same schema.
Chatbot adapter. A conversation exported from another source is parsed into the same schema.
Normalisation. Every source resolves to a common conversation schema (speaker turns, timestamps, content). The engine operates only on this schema. Richer sources (a live face-to-face meeting) yield richer extraction than sparse ones (a short chatbot thread); the platform claims "one engine, many adapters," not that all inputs are equivalent.

Trust guardrail. A live recording session opens with a visible consent step. No audio is captured before consent is acknowledged.

Why it matters for judging. Decoupling capture from intelligence structurally demotes the commodity part (transcription is a crowded category) and shifts gravity to the engine. It also means a live-capture failure on conference wifi never breaks the demo, because the same engine runs on a pre-loaded transcript.

Pillar 2: Post-Meeting Intelligence and Human-in-the-Loop Actions

What it does. After an interaction, the advisor receives the full conversation log, an updated longitudinal client summary, AI-suggested areas to explore, and a proposed action list that the advisor edits and approves before anything is scheduled.

How it works.

Conversation log. The complete, normalised record, retained and searchable.
Longitudinal client memory. The engine updates a persistent client summary that accumulates across every interaction, not a per-meeting note. New facts are merged, changes since the last meeting are highlighted, and promised-but-undone follow-ups are surfaced.
Package insight (exploration prompts). The engine detects life and business events mentioned in the conversation and surfaces areas worth exploring, with a short rationale and the licence that handling each area would require. It never names a specific product as a recommendation. Before surfacing an area, it considers what the advisor is even licensed to discuss.
Action list with human-in-the-loop. The engine extracts action items discussed during the conversation and presents them as suggestions. The advisor edits, adds, removes, or reassigns each item. Only approved actions proceed. Approved actions with a date become calendar events.

Why it matters for judging. Cross-session awareness ("this is the third meeting...") demonstrates the "sustainable, over time" dimension that single-shot notetakers cannot. The approval gate is the visible trust decision these judges reward.

Pillar 3: Advisor Dashboard and AI Morning Briefing

What it does. Gives each advisor a personal-assistant-style daily briefing and a drill-down view of any client, built on the central database.

How it works.

Morning briefing. Each morning the engine assembles a summarised briefing of what the advisor needs to do today and why: follow-ups now due, upcoming renewals, client events (a birthday, a life event flagged in a past conversation), and promised actions not yet completed. It reads like a PA handing over fresh, prioritised context.
Client drill-down. From the briefing, the advisor opens any client to see the full accumulated memory, conversation history, open actions, suggested exploration areas, and any active partner referrals, all sourced from the central database.
Calendar and notifications. Approved actions schedule calendar events. Notifications are advisor-facing by default (the PA briefing the advisor). Client-facing notifications are advisor-approved, never automatic, because some advisory relationships are high-touch and an auto-notification to a client could feel impersonal or breach how the advisor wants to manage that relationship.

Why it matters for judging. This is mostly a presentation-layer aggregation of data the system already holds, so it is high visual impact for relatively low marginal effort once the data model is right. The advisor-facing-by-default notification rule is the same trust principle applied consistently.

Pillar 4: Partner Ecosystem Engine and CPD-Gated Learning

What it does. This is the moat. When a client need arises that the advisor cannot complete alone, the engine surfaces the right person to bring in, reasoning over three factors, and, if the advisor would rather handle it themselves, surfaces the learning that would let them, gated by their CPD record.

How it works. Detailed in Section 5. In summary:

The engine determines what licence or profession a detected need requires, compares it to the advisor's own licence portfolio, and routes one of three ways: the advisor can do it alone, an internally-licensed colleague is needed, or an external profession is needed.
Candidates are filtered by compliance (they must hold the valid capability for the need) and ranked by client-context fit and prior collaboration with this advisor (so the introduction is smoother).
Every suggestion shows a visible rationale. The advisor decides and the referral is logged.
In parallel, if a need keeps being referred out, the engine surfaces the course that would let the advisor handle it next time, with their current CPD status shown.

Why it matters for judging. No generic tool has this, because no generic tool understands that an advisor can advise but not execute a will. This is the part to build deepest and pitch as the climax.

1. The Partner-Routing Engine (Deep Dive)

The single most important and most defensible component. It must be both correct and legible. A black box loses; visible reasoning wins.

Inputs

The detected client need (from the conversation, for example "needs a will", "wants unit-trust investment", "key-man cover for the business").
The advisor's licence portfolio (which products and services this advisor is licensed to execute).
The partner catalogue: internal colleagues with their licences, and external professionals with their profession and capabilities.
Collaboration history: which partners this advisor has worked with before, how often, and with what outcome.
Client context: segment, location, and the specialty the need maps to.

Step 1: Determine the requirement for the need

Map the need to the licence or profession required to execute it. Three outcome classes:

The need is within the advisor's own profession and can be executed with a licence (for example, a protection policy within the advisor's existing life licence).
The need requires a different licence but is still advisory work (for example, unit trusts requiring FIMM registration, or an investment-linked plan requiring the ILP module).
The need requires a different profession entirely (a will or trust deed by a lawyer or licensed trust company, complex tax by an accountant or tax agent, Islamic estate distribution by a Shariah specialist).

Step 2: Three-way routing

detected need N
   |
   v
requirement(N) = licence or profession needed to EXECUTE N
   |
   +-- advisor already holds it, and N is in their profession
   |        -> "You can handle this yourself."
   |           (also: if the relevant CPD is lapsing, flag it)
   |
   +-- N needs a different LICENCE the advisor lacks,
   |   but is still advisory work
   |        -> route to an INTERNAL colleague who holds that licence
   |
   +-- N needs a different PROFESSION (law, accountancy, trust, Shariah)
            -> route to an EXTERNAL partner of that profession

The routing decision is driven by the advisor's own licence portfolio versus the requirement of the need. This is the intelligence: most teams build a flat contact list; this understands the regulatory reason the partner is needed.

Step 3: Filter and rank candidates

For the candidate set (internal colleagues or external partners with the right capability):

Compliance filter (hard). Drop anyone who does not hold a valid capability or licence for the need. Compliance is non-negotiable and comes first.
Rank by three factors:

Client-context fit: specialty match to the need, plus segment and location suitability.
Prior relationship: how often this advisor has collaborated with the candidate, and how recently, so the collaboration and flow are smoother. A trusted prior collaborator ranks above an unknown equal.
Relationship and capability strength: track record and outcomes.

Step 4: Present with visible rationale

Each suggestion carries its reasoning in plain language, for example: "Suggested because they hold the [licence or profession] required for [need], have worked with you [N] times (most recently [date]), and specialise in [area]." Legibility is the feature. The advisor can see exactly why each person was surfaced.

Step 5: Human decides, referral is logged

The advisor selects a partner. The system records the referral (who, for what client, for what need, when) and tracks its status, closing the loop the problem statement asks for ("track referrals and introductions"). Referral economics (reciprocity or revenue split) can be tracked here if AAG and ASG confirm it is in scope.

Step 6: CPD-gated course suggestion (parallel path)

If the advisor would rather handle the need themselves but lacks the licence, the engine cross-references the course catalogue against the licence gap and the advisor's CPD record, and surfaces the course that would unlock the need, showing current CPD status and points. If a need recurs and keeps being referred out, this suggestion is raised proactively. This is the connection back to the learning pillar: the same conversation that surfaced a partner also surfaces the path to professional growth.

Build note for 48 hours

This engine should be a seeded, rules-based system over the Postgres schema, not ML. The need-to-requirement mapping, the three-way routing, the compliance filter, and the three-factor ranking are all deterministic logic over seeded data (a realistic catalogue of advisors, licences, partners, professions, and collaboration history). Rules-based here is a strength: it is legible, it is correct, and the judges can follow the reasoning. The Gemini layer is used to detect the need from the conversation and to phrase the rationale, not to make the routing decision opaque.

1. End-to-End Flow

The narrative the demo follows, capture to org-wide capability.

Consent and capture. An advisor meets a client (at a coffee shop, in the demo). The session opens with a visible consent step. Audio streams to Gemini STT, steered with domain vocabulary and the client's name. The conversation is transcribed and visualised in chunks live in the session view. (Equivalently, a text file or chatbot export is uploaded and produces the same normalised record. This is the built-in fallback if live capture struggles.)
Normalisation. The interaction resolves into the common conversation schema of speaker turns, timestamps, and content.
Post-meeting intelligence. The engine produces the full conversation log, updates the longitudinal client memory (merging new facts, highlighting changes since the last meeting, surfacing any promised-but-undone follow-ups), and generates package insight as areas to explore with the licence each would require.
Human-in-the-loop actions. The engine extracts the action items discussed and presents them as a proposed list. The advisor edits and approves. Approved, dated actions become calendar events. Notifications default to advisor-facing; any client notification is advisor-approved.
Partner routing. For a detected need the advisor cannot complete alone (for example, the client needs a will, or a unit-trust investment outside the advisor's licence), the engine runs the three-way routing, filters by compliance, ranks by client context and prior collaboration, and surfaces a short ranked list with visible rationale. The advisor selects; the referral is logged and tracked.
CPD-gated learning. If the advisor would rather handle the need themselves, the engine surfaces the course that would unlock it, gated by and showing their CPD record and status.
Morning briefing (next day). The advisor opens the dashboard to a PA-style briefing assembled from the central database: today's due follow-ups, upcoming renewals, client events, and outstanding promised actions, with drill-down into any client's full accumulated history.

The same single conversation has driven an action, updated institutional memory, surfaced a compliance-correct partner, and surfaced a professional-development path. That chain, capture to implication to org-wide capability, is the "organisation-wide capability, not one-off tool" the brief asks for.3