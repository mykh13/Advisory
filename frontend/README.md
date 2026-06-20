# Advisory Platform

A Next.js + TypeScript port of the single-file advisory platform prototype. The
original `advisory-app.html` (one file of vanilla HTML/CSS/JS) has been split
into a typed App Router project: the design system is preserved verbatim, all
data lives in typed modules, and every screen is its own React component.

## Run

```bash
npm install
npm run dev
```

Then open http://localhost:3000.

```bash
npm run build && npm start   # production build
```

Requires Node 18.17+.

## Structure

```
app/
  globals.css        Design system + all component styles (verbatim from the prototype)
  layout.tsx         Root layout, loads Inter
  page.tsx           App shell: mounts the nav and all seven screens
lib/
  types.ts           All domain interfaces
  data.ts            Sessions, CRM records, tasks, videos, courses, insights,
                     live-session turns, context triggers, and helpers
  docs.ts            Canvas document templates
components/
  AppProvider.tsx    Navigation + shared task state (React context)
  LeftNav.tsx        Sidebar nav + chat history
  TopBar.tsx         Breadcrumb + actions
  Dashboard.tsx      KPIs, insights, tasks, composition chart, activity
  InsightsOverlay.tsx  Daily-brief modal with date toggle
  ClientsList.tsx    Searchable client table
  ClientProfile.tsx  Rail + highlights + activity timeline
  TasksPage.tsx      Calendar + scheduled list
  ResourcesPage.tsx  Videos + courses with search
  Assistant.tsx      Chat thread, composer, sidebar, canvas
  LiveSession.tsx    Streaming transcript, participant detection, live context
  Calendar.tsx       Shared calendar widget + task list
  CompositionChart.tsx  Chart.js doughnut
  chat/              In-chat cards: CrmCard, EmailCard, TasksCard, ResourcesCard
```

## How the port works

- **Styling is unchanged.** `app/globals.css` is the prototype's stylesheet copied
  as-is, so the visual result is identical. Components render the same class names.
- **State replaces imperative DOM code.** The original mutated the DOM directly
  (`innerHTML`, `addEventListener`, manual class toggles). Here that logic is React
  state and effects: screen routing, the live-session stream and participant
  detection, the insights modal, calendar selection, chat intent detection, and the
  editable in-chat cards.
- **All seven screens stay mounted** and toggle an `active` class (like the
  original), so chat and live-session state survive navigation.
- **Data is typed.** Everything the UI reads comes from `lib/data.ts` against the
  interfaces in `lib/types.ts`. Trusted markup fields (chat HTML, topic gates,
  insight items) are rendered with `dangerouslySetInnerHTML`; all other strings are
  plain text. This is where you would swap mock data for your real API.

## Notes

- Data is mock and in-memory, so edits (record updates, label changes, checked
  tasks, sent emails) reset on reload. This matches the prototype.
- A few height-animated collapses in the prototype (side cards, topic details,
  profile details) are implemented as functional open/closed toggles rather than
  reproducing the exact pixel-height transition.
- The Chart.js doughnut uses the `chart.js` npm package in a client component
  instead of the CDN script.
- Inter is loaded from Google Fonts in `app/layout.tsx`.
