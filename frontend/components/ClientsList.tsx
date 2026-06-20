"use client";

import { useState } from "react";
import { useApp } from "./AppProvider";
import { SESSIONS, CRM } from "@/lib/data";

export default function ClientsList() {
  const { openClient } = useApp();
  const [q, setQ] = useState("");

  const rows = SESSIONS.filter((s) => {
    const c = CRM[s.id];
    return (s.title + " " + c.title + " " + c.labels.join(" ")).toLowerCase().includes(q.toLowerCase());
  });

  return (
    <div className="clients-wrap">
      <div className="clients-inner">
        <div className="clients-head">
          <h1>Clients</h1>
          <span className="ch-count">{rows.length}</span>
          <span className="ch-spacer"></span>
          <div className="cl-search">
            <svg viewBox="0 0 24 24" fill="none">
              <circle cx="11" cy="11" r="7" stroke="currentColor" strokeWidth="1.8" />
              <path d="M21 21l-4-4" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
            </svg>
            <input placeholder="Search clients" value={q} onChange={(e) => setQ(e.target.value)} />
          </div>
          <button className="top-btn solid">
            <svg viewBox="0 0 24 24" fill="none">
              <path d="M12 5v14M5 12h14" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
            </svg>
            Add client
          </button>
        </div>
        <div className="clients-table">
          <div className="ct-head">
            <span>Client</span>
            <span>Labels</span>
            <span>Last meeting</span>
            <span>Next meeting</span>
            <span className="ct-right">AUM</span>
          </div>
          <div id="clientRows">
            {rows.map((s) => {
              const c = CRM[s.id];
              const labs = c.labels.slice(0, 2);
              const extra = c.labels.length - 2;
              return (
                <div className="ct-row" key={s.id} onClick={() => openClient(s.id)}>
                  <div className="ct-client">
                    <div className="ct-av" style={{ background: c.avColor }}>
                      {s.title.charAt(0)}
                    </div>
                    <div className="ct-namewrap">
                      <div className="ct-name">{s.title}</div>
                      <div className="ct-sub">{c.title}</div>
                    </div>
                  </div>
                  <div className="ct-labels">
                    {labs.map((l) => (
                      <span className="chip accent" key={l}>
                        {l}
                      </span>
                    ))}
                    {extra > 0 && <span className="chip">+{extra}</span>}
                  </div>
                  <div className="ct-cell">{c.lastMeeting}</div>
                  <div className="ct-cell">
                    {c.nextMeeting ? c.nextMeeting : <span className="ct-dash">&mdash;</span>}
                  </div>
                  <div className="ct-cell ct-right ct-aum">{c.aum}</div>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}
