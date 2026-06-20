# Fintech backend (POC) — chat + Google Docs canvas artifacts

FastAPI backend for the "chatbot generates a document → render in canvas →
save to the user's Google Drive" flow. Server-side Google OAuth (refresh-token,
durable), Gemini-written content, native Google Doc creation. All Google/HTTP
calls use stdlib `urllib` — no `google-api-python-client`, no `httpx`.

## Run (from the repo root `/home/fintech`)

```bash
cp backend/.env.example backend/.env   # fill in GOOGLE_CLIENT_ID / SECRET
.venv/bin/python -m uvicorn backend.app.main:app --reload --port 8000
# open http://localhost:8000/docs  ·  health at /health
```

The agent package is imported from the repo root, so always launch from there.

## Google setup (one-time)

1. Google Cloud Console → enable **Google Drive API**.
2. OAuth consent screen → add yourself as a **Test user**.
3. Create an **OAuth client ID** (Web application) → set redirect URI to
   `http://localhost:8000/auth/google/callback` → copy client id/secret into
   `backend/.env`.
4. Scope stays `drive.file` (only files this app creates).

## API contract (for wiring the frontend)

| Method | Path | Body / Query | Returns |
|---|---|---|---|
| GET | `/auth/google/login` | `?user_id=demo` | 302 → Google consent |
| GET | `/auth/google/callback` | `?code&state` | 302 → `FRONTEND_URL/chat?drive_connected=1` |
| GET | `/auth/google/status` | `?user_id=demo` | `{connected, user_id, scopes, google_configured}` |
| POST | `/auth/google/disconnect` | `?user_id=demo` | `{connected:false,…}` |
| POST | `/documents/generate` | `{prompt, client_id?, advisor_id?, title_hint?}` | `{artifact:{id,title,format,content}}` |
| POST | `/documents/save` | `{title, content, format, user_id?, folder_id?}` | `{file_id, name, web_view_link, mime_type}` |
| POST | `/chat` | `{message, advisor_id?, client_id?, tool_mode?, max_steps?}` | `{status, answer, summary, events[]}` |

### The canvas flow the frontend implements

1. **Connect**: button → `GET /auth/google/login`. After consent the user lands
   back on `FRONTEND_URL/chat?drive_connected=1`. Poll `GET /auth/google/status`
   to show connected state.
2. **Generate**: advisor asks for a doc → `POST /documents/generate` → render the
   returned `artifact.content` (Markdown) in the canvas panel.
3. **Save**: advisor clicks "Save to Google Drive" → `POST /documents/save` with
   the artifact's `title` + `content` → show the returned `web_view_link`.

`/chat` is the conversational agent (reasoning + tools); the document flow is its
own pair of endpoints so "review in canvas, then save" stays an explicit,
human-approved step.

## Notes / production deltas

- **Token storage is in-memory** (`services/google_oauth.py:TokenStore`) keyed by
  `user_id` — single-process POC. Swap for a Postgres-backed store (Drizzle owns
  the table) with the same method surface.
- **Save is gated by design**: generation never auto-persists; the advisor must
  click save (the human-in-the-loop trust gate, applied to Drive writes too).
- **Compliance**: `drive.file` scope only; generated docs frame "areas to
  explore", never product recommendations; log saves (who/what/when) when you
  add the DB.
- Markdown → HTML uses a tiny built-in converter; Drive converts the HTML into a
  native Google Doc on upload.
