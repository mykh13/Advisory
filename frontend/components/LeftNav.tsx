"use client";

import { useState } from "react";
import { useApp } from "./AppProvider";
import { SESSIONS } from "@/lib/data";
import type { ScreenName } from "@/lib/types";

const NAV: { id: ScreenName; label: string; icon: JSX.Element }[] = [
  {
    id: "dashboard",
    label: "Dashboard",
    icon: (
      <svg viewBox="0 0 24 24" fill="none">
        <rect x="3" y="3" width="8" height="9" rx="1.6" stroke="currentColor" strokeWidth="1.7" />
        <rect x="13" y="3" width="8" height="6" rx="1.6" stroke="currentColor" strokeWidth="1.7" />
        <rect x="3" y="14" width="8" height="7" rx="1.6" stroke="currentColor" strokeWidth="1.7" />
        <rect x="13" y="11" width="8" height="10" rx="1.6" stroke="currentColor" strokeWidth="1.7" />
      </svg>
    ),
  },
  {
    id: "clients",
    label: "Clients",
    icon: (
      <svg viewBox="0 0 24 24" fill="none">
        <circle cx="9" cy="8" r="3" stroke="currentColor" strokeWidth="1.7" />
        <path d="M4 19a5 5 0 0 1 10 0M16 6a3 3 0 0 1 0 6m4 7a4.5 4.5 0 0 0-3-4.2" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
      </svg>
    ),
  },
  {
    id: "assistant",
    label: "Assistant",
    icon: (
      <svg viewBox="0 0 24 24" fill="none">
        <path d="M8 10h8M8 14h5M7 18l-3 3V6a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H7z" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    ),
  },
  {
    id: "tasks",
    label: "Tasks",
    icon: (
      <svg viewBox="0 0 24 24" fill="none">
        <rect x="3.5" y="5" width="17" height="16" rx="2.5" stroke="currentColor" strokeWidth="1.7" />
        <path d="M3.5 9.5h17M8 3v4M16 3v4M9 15l2 2 4-4" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    ),
  },
  {
    id: "resources",
    label: "Resources",
    icon: (
      <svg viewBox="0 0 24 24" fill="none">
        <path d="M3 9l9-4 9 4-9 4-9-4z" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" />
        <path d="M7 11v4c0 1.1 2.2 2 5 2s5-.9 5-2v-4M21 9v5" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
      </svg>
    ),
  },
  {
    id: "session",
    label: "Live session",
    icon: (
      <svg viewBox="0 0 24 24" fill="none">
        <path d="M12 3a3 3 0 0 1 3 3v5a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3z" stroke="currentColor" strokeWidth="1.7" />
        <path d="M5 11a7 7 0 0 0 14 0M12 18v3" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
      </svg>
    ),
  },
];

export default function LeftNav() {
  const { screen, go, activeId, loadSession, navMini } = useApp();
  const [histCollapsed, setHistCollapsed] = useState(false);
  const activeNav: ScreenName = screen === "client" ? "clients" : screen;

  return (
    <nav className={"leftnav" + (navMini ? " mini" : "")} id="leftnav">
      <div className="ln-brand">
        <span className="ln-logo">
          <svg viewBox="0 0 24 24" fill="none">
            <path d="M4 7l8-4 8 4-8 4-8-4z" fill="currentColor" />
            <path d="M4 12l8 4 8-4M4 17l8 4 8-4" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
          </svg>
        </span>
        <span className="ln-name">
          Advisory{" "}
          <svg viewBox="0 0 24 24" fill="none">
            <path d="M6 9l6 6 6-6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </span>
      </div>

      <div className="ln-search">
        <button className="ln-qa">
          <svg viewBox="0 0 24 24" fill="none">
            <path d="M13 2L4.5 12.5h6L9 22l9-11.5h-6L13 2z" fill="currentColor" />
          </svg>
          Quick Actions<span className="kbd">&#8984;K</span>
        </button>
        <button className="ln-srch" aria-label="Settings">
          <svg viewBox="0 0 24 24" fill="none">
            <circle cx="12" cy="12" r="3.2" stroke="currentColor" strokeWidth="1.8" />
            <path
              d="M12 2.5l1.4 2.6 2.9-.6.7 2.9 2.6 1.4-1 2.8 1 2.8-2.6 1.4-.7 2.9-2.9-.6L12 21.5l-1.4-2.6-2.9.6-.7-2.9L4.4 15.2l1-2.8-1-2.8 2.6-1.4.7-2.9 2.9.6L12 2.5z"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinejoin="round"
            />
          </svg>
        </button>
      </div>

      <div className="ln-scroll">
        {NAV.map((n) => (
          <button
            key={n.id}
            className={"ln-item" + (activeNav === n.id ? " active" : "")}
            onClick={() => go(n.id)}
          >
            {n.icon}
            <span className="lbl">{n.label}</span>
          </button>
        ))}

        <button className="ln-new" onClick={() => { loadSession(""); go("assistant"); }}>
          <svg viewBox="0 0 24 24" fill="none">
            <path d="M12 5v14M5 12h14" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
          </svg>
          <span className="lbl">New conversation</span>
        </button>

        <div className={"ln-group" + (histCollapsed ? " collapsed" : "")} id="histGroup">
          <button className="ln-group-head" onClick={() => setHistCollapsed((v) => !v)}>
            <svg viewBox="0 0 24 24" fill="none">
              <path d="M9 6l6 6-6 6" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
            <span className="ln-group-label">Chat history</span>
          </button>
          <div
            className="ln-sessions"
            id="sessionList"
            style={histCollapsed ? { height: 0 } : undefined}
          >
            {SESSIONS.map((s) => (
              <button
                key={s.id}
                className={"ln-session" + (s.id === activeId ? " active" : "")}
                onClick={() => {
                  loadSession(s.id);
                  go("assistant");
                }}
              >
                <span className="ses-dot"></span>
                <span className="ses-meta">
                  <span className="ses-title">{s.title}</span>
                  <span className="ses-sub">{s.sub}</span>
                </span>
              </button>
            ))}
          </div>
        </div>
      </div>
    </nav>
  );
}
