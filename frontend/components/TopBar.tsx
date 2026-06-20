"use client";

import { useApp } from "./AppProvider";
import { getSession } from "@/lib/data";
import type { ScreenName } from "@/lib/types";

function Crumb({ screen, profileId }: { screen: ScreenName; profileId: string }) {
  const cal = (
    <svg viewBox="0 0 24 24" fill="none">
      <rect x="3.5" y="5" width="17" height="16" rx="2.5" stroke="currentColor" strokeWidth="1.6" />
      <path d="M3.5 9.5h17M8 3v4M16 3v4" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
    </svg>
  );
  switch (screen) {
    case "dashboard":
      return (
        <>
          <svg viewBox="0 0 24 24" fill="none">
            <rect x="3" y="3" width="8" height="9" rx="1.6" stroke="currentColor" strokeWidth="1.7" />
            <rect x="13" y="3" width="8" height="6" rx="1.6" stroke="currentColor" strokeWidth="1.7" />
            <rect x="3" y="14" width="8" height="7" rx="1.6" stroke="currentColor" strokeWidth="1.7" />
            <rect x="13" y="11" width="8" height="10" rx="1.6" stroke="currentColor" strokeWidth="1.7" />
          </svg>
          <b>Dashboard</b>
        </>
      );
    case "clients":
      return (
        <>
          <svg viewBox="0 0 24 24" fill="none">
            <circle cx="9" cy="8" r="3" stroke="currentColor" strokeWidth="1.7" />
            <path d="M4 19a5 5 0 0 1 10 0M16 6a3 3 0 0 1 0 6m4 7a4.5 4.5 0 0 0-3-4.2" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
          </svg>
          <b>Clients</b>
        </>
      );
    case "client":
      return <b>{getSession(profileId).title}</b>;
    case "tasks":
      return (
        <>
          {cal}
          <b>Tasks</b>
        </>
      );
    case "resources":
      return (
        <>
          <svg viewBox="0 0 24 24" fill="none">
            <path d="M3 9l9-4 9 4-9 4-9-4z" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" />
            <path d="M7 11v4c0 1.1 2.2 2 5 2s5-.9 5-2v-4M21 9v5" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
          </svg>
          <b>Resources</b>
        </>
      );
    case "assistant":
      return (
        <>
          <svg viewBox="0 0 24 24" fill="none">
            <path d="M8 10h8M8 14h5M7 18l-3 3V6a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H7z" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          <b>Assistant</b>
        </>
      );
    default:
      return <b>Live session</b>;
  }
}

export default function TopBar() {
  const { screen, profileId, navMini, toggleNav } = useApp();

  return (
    <header className="topbar">
      <button className={"icon-btn" + (navMini ? "" : " on")} id="navToggle" aria-label="Toggle navigation" onClick={toggleNav}>
        <svg viewBox="0 0 24 24" fill="none">
          <rect x="3" y="4" width="18" height="16" rx="2" stroke="currentColor" strokeWidth="1.7" />
          <path d="M9 4v16" stroke="currentColor" strokeWidth="1.7" />
        </svg>
      </button>
      <div className="crumb" id="crumb">
        <Crumb screen={screen} profileId={profileId} />
      </div>
      <div className="topbar-right">
        <div className="top-actions" id="dashActions">
          <button className="top-btn">
            <svg viewBox="0 0 24 24" fill="none">
              <path d="M20 11a8 8 0 1 0-.5 4M20 5v6h-6" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
            Refresh data
          </button>
          <button className="top-btn solid">
            <svg viewBox="0 0 24 24" fill="none">
              <path d="M12 5v14M5 12h14" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
            </svg>
            Add report
          </button>
        </div>
        <button className="top-btn">
          <svg viewBox="0 0 24 24" fill="none">
            <circle cx="12" cy="12" r="9" stroke="currentColor" strokeWidth="1.6" />
            <path d="M9.5 9.5a2.5 2.5 0 0 1 4.5 1.5c0 1.7-2.5 2-2.5 3.5M12 17.5h.01" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
          </svg>
          Help
        </button>
      </div>
    </header>
  );
}
