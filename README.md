# Advisory Platform

A compliance-aware intelligence platform for financial advisory teams. It turns advisor–client interactions—live meetings, transcripts, or chat exports—into structured client memory, suggested follow-ups, and an advisor assistant that surfaces what matters each day.

**The idea:** one conversation drives everything. From a single interaction the system updates long-term client context, proposes actions for the advisor to approve, flags areas worth exploring, routes the right partner when a need is outside the advisor’s licence, and assembles a morning briefing so advisors start the day with clear priorities.

This frontend is the advisor dashboard: daily briefing, client profiles, live session view, tasks, learning resources, and the AI assistant chat.

## Run locally

From the **project root** (`/home/fintech`), use the scripts in `scripts/`:

```bash
# Full stack: backend (8000) + frontend (3000)
./scripts/start-all.sh

# Check what's running
./scripts/status.sh

# Stop everything
./scripts/stop-all.sh
```

**Frontend only:**

```bash
./scripts/start.sh frontend
./scripts/stop.sh frontend
```

Open [http://localhost:3000](http://localhost:3000). Scripts run the dev server on port **3000** by default (`FRONTEND_PORT` to override).

**One-time setup:** requires Node 18.17+ and [pnpm](https://pnpm.io). Run `pnpm install` in this directory before starting services.

The agent is **CLI-only** (no daemon). `./scripts/start.sh agent` prints usage; the AI assistant in the UI talks to the backend at `http://127.0.0.1:8000`.

**Production build** (manual):

```bash
pnpm build
pnpm start
```

## Notes

- The UI currently uses mock in-memory data; changes reset on reload.
- Lint: `pnpm lint`
