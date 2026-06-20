"use client";

import { useState, useEffect } from "react";
import { useApp } from "./AppProvider";
import { getSession, getClient } from "@/lib/data";
import type { ActivityItem } from "@/lib/types";

const IC = {
  aa: (
    <svg viewBox="0 0 24 24" fill="none">
      <path d="M4 18l4-10 4 10M5.6 14h4.8M14 18V8h3.4a3 3 0 0 1 0 6H14" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
  at: (
    <svg viewBox="0 0 24 24" fill="none">
      <circle cx="12" cy="12" r="4" stroke="currentColor" strokeWidth="1.6" />
      <path d="M16 12v1.5a2.5 2.5 0 0 0 5 0V12a9 9 0 1 0-3.6 7.1" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
    </svg>
  ),
  pin: (
    <svg viewBox="0 0 24 24" fill="none">
      <path d="M12 21s7-5.7 7-11a7 7 0 1 0-14 0c0 5.3 7 11 7 11z" stroke="currentColor" strokeWidth="1.6" />
      <circle cx="12" cy="10" r="2.4" stroke="currentColor" strokeWidth="1.6" />
    </svg>
  ),
  clock: (
    <svg viewBox="0 0 24 24" fill="none">
      <circle cx="12" cy="12" r="9" stroke="currentColor" strokeWidth="1.6" />
      <path d="M12 7.5v5l3 2" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
    </svg>
  ),
  box: (
    <svg viewBox="0 0 24 24" fill="none">
      <rect x="4" y="4" width="16" height="16" rx="2" stroke="currentColor" strokeWidth="1.6" />
      <path d="M4 9h16" stroke="currentColor" strokeWidth="1.6" />
    </svg>
  ),
};

const CHECK = (
  <svg viewBox="0 0 24 24" fill="none">
    <path d="M5 13l4 4L19 7" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const XBtn = (
  <svg viewBox="0 0 24 24" fill="none">
    <path d="M6 6l12 12M18 6L6 18" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" />
  </svg>
);

function Field({ label, icon, value, link }: { label: string; icon: JSX.Element; value: string; link?: boolean }) {
  return (
    <div className="pf-field">
      <span className="f-label">
        {icon}
        {label}
      </span>
      {link ? (
        <a className="f-val link" contentEditable suppressContentEditableWarning>
          {value}
        </a>
      ) : (
        <span className="f-val" contentEditable suppressContentEditableWarning>
          {value}
        </span>
      )}
    </div>
  );
}

function actIcon(name: string): JSX.Element {
  const p: Record<string, JSX.Element> = {
    mic: (
      <>
        <path d="M12 3a3 3 0 0 1 3 3v5a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3z" stroke="currentColor" strokeWidth="1.6" />
        <path d="M5 11a7 7 0 0 0 14 0M12 18v3" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
      </>
    ),
    mail: (
      <>
        <rect x="3" y="5" width="18" height="14" rx="2" stroke="currentColor" strokeWidth="1.6" />
        <path d="M4 7l8 6 8-6" stroke="currentColor" strokeWidth="1.6" />
      </>
    ),
    doc: (
      <>
        <path d="M6 3h9l4 4v14H6V3z" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
        <path d="M14 3v4h4" stroke="currentColor" strokeWidth="1.6" />
      </>
    ),
    event: (
      <>
        <rect x="3.5" y="5" width="17" height="16" rx="2.5" stroke="currentColor" strokeWidth="1.6" />
        <path d="M3.5 9.5h17M8 3v4M16 3v4" stroke="currentColor" strokeWidth="1.6" />
      </>
    ),
    call: (
      <path d="M5 4h3l2 5-2.5 1.5a11 11 0 0 0 5 5L16 13l5 2v3a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
    ),
  };
  return <svg viewBox="0 0 24 24" fill="none">{p[name] || p.doc}</svg>;
}

export default function ClientProfile() {
  const { profileId, go, loadSession } = useApp();
  const s = getSession(profileId);
  const c = getClient(profileId);

  const [labels, setLabels] = useState<string[]>(c.labels);
  const [detailsOpen, setDetailsOpen] = useState(true);

  // Reset labels when switching client.
  useEffect(() => {
    setLabels(getClient(profileId).labels);
    setDetailsOpen(true);
  }, [profileId]);

  const seg = (n: number) =>
    Array.from({ length: n }, (_, i) => i);

  return (
    <div className="profile">
      <div className="pf-rail" id="pfRail">
        <div className="pf-avatar" style={{ background: c.avColor }}>
          {s.title.charAt(0)}
        </div>
        <div className="pf-name" contentEditable suppressContentEditableWarning>
          {s.title}
        </div>
        <div className="pf-title" contentEditable suppressContentEditableWarning>
          {c.title}
        </div>
        <div className="pf-labels" id="pfLabels">
          {labels.map((l, i) => (
            <span className="pf-label" key={l + i}>
              {l}
              <span className="x" onClick={() => setLabels((ls) => ls.filter((_, j) => j !== i))}>
                {XBtn}
              </span>
            </span>
          ))}
          <button className="pf-addlabel" onClick={() => setLabels((ls) => [...ls, "New"])}>
            <svg viewBox="0 0 24 24" fill="none">
              <path d="M12 5v14M5 12h14" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
            </svg>
            Label
          </button>
        </div>
        <div className="pf-actions">
          <button className="pf-compose">
            <svg viewBox="0 0 24 24" fill="none">
              <rect x="3" y="5" width="18" height="14" rx="2" stroke="currentColor" strokeWidth="1.6" />
              <path d="M4 7l8 6 8-6" stroke="currentColor" strokeWidth="1.6" />
            </svg>
            Compose email
          </button>
          <button className="pf-iconbtn" title="Note">
            <svg viewBox="0 0 24 24" fill="none">
              <path d="M6 3h9l4 4v14H6V3z" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
              <path d="M14 3v4h4M9 12h6M9 16h4" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
            </svg>
          </button>
          <button className="pf-iconbtn" title="Add to list">
            <svg viewBox="0 0 24 24" fill="none">
              <rect x="3" y="3" width="8" height="8" rx="1.6" stroke="currentColor" strokeWidth="1.6" />
              <path d="M7 15v6M4 18h6M14 6h7M14 12h7M14 18h7" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
            </svg>
          </button>
          <button className="pf-iconbtn" title="New task">
            <svg viewBox="0 0 24 24" fill="none">
              <rect x="4" y="4" width="16" height="16" rx="2.5" stroke="currentColor" strokeWidth="1.6" />
              <path d="M8 12l3 3 5-6" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </button>
        </div>
        <div className={"pf-details" + (detailsOpen ? "" : " collapsed")} id="pfDetails">
          <button className="pf-details-head" onClick={() => setDetailsOpen((v) => !v)}>
            <svg viewBox="0 0 24 24" fill="none">
              <path d="M9 6l6 6-6 6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
            Details
          </button>
          <div className="pf-fields" id="pfFields" style={detailsOpen ? { height: "auto" } : { height: 0 }}>
            <Field label="Name" icon={IC.aa} value={s.title} />
            <Field label="Description" icon={IC.aa} value={c.title} />
            <Field label="Email" icon={IC.at} value={c.email} link />
            <Field label="Location" icon={IC.pin} value={c.location} />
            <div className="pf-field">
              <span className="f-label">
                {IC.box}Company
              </span>
              <span className="f-val company">
                <span className="f-comp-ic">
                  <svg viewBox="0 0 24 24" fill="none">
                    <path d="M12 3c3 2 5 5 5 9a5 5 0 0 1-10 0c0-1.6.5-2.9 1.3-3.9" stroke="#fff" strokeWidth="1.7" strokeLinecap="round" />
                  </svg>
                </span>
                <span contentEditable suppressContentEditableWarning>{c.company}</span>
              </span>
            </div>
            <Field label="Last seen" icon={IC.clock} value={c.last} />
          </div>
        </div>
      </div>

      <div className="pf-main" id="pfMain">
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 16 }}>
          <div className="hl-section">
            <svg viewBox="0 0 24 24" fill="none">
              <rect x="3" y="3" width="8" height="8" rx="1.6" stroke="currentColor" strokeWidth="1.7" />
              <rect x="13" y="3" width="8" height="8" rx="1.6" stroke="currentColor" strokeWidth="1.7" />
              <rect x="3" y="13" width="8" height="8" rx="1.6" stroke="currentColor" strokeWidth="1.7" />
              <rect x="13" y="13" width="8" height="8" rx="1.6" stroke="currentColor" strokeWidth="1.7" />
            </svg>
            <h2>Highlights</h2>
          </div>
          <button
            className="pf-link"
            onClick={() => {
              loadSession(profileId);
              go("assistant");
            }}
          >
            <svg viewBox="0 0 24 24" fill="none">
              <path d="M8 10h8M8 14h5M7 18l-3 3V6a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H7z" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
            Open conversation
          </button>
        </div>

        <div className="hl-grid">
          <div className="hl-card wide">
            <div className="hl-head">
              <span className="lbl">Summary</span>
              <svg className="sparkle" viewBox="0 0 24 24" fill="none">
                <path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3z" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round" />
              </svg>
            </div>
            <div className="hl-summary">{c.summary}</div>
          </div>

          <div className="hl-card">
            <div className="hl-head">
              <span className="lbl">Risk profile</span>
              <svg viewBox="0 0 24 24" fill="none">
                <path d="M3.5 13a8.5 8.5 0 0 1 17 0" stroke="currentColor" strokeWidth="1.6" />
                <path d="M12 13l4-2.5" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
              </svg>
            </div>
            <div className="risk-level">{c.risk}</div>
            <div className="risk-bar">
              {seg(3).map((i) => (
                <span className={"risk-seg" + (i <= c.riskIdx ? " on" : "")} key={i}></span>
              ))}
            </div>
          </div>

          <div className="hl-card">
            <div className="hl-head">
              <span className="lbl">Next review</span>
              <svg viewBox="0 0 24 24" fill="none">
                <rect x="3.5" y="5" width="17" height="16" rx="2.5" stroke="currentColor" strokeWidth="1.6" />
                <path d="M3.5 9.5h17M8 3v4M16 3v4" stroke="currentColor" strokeWidth="1.6" />
              </svg>
            </div>
            <div className="hl-row">
              <div>
                <div className="hl-big">{c.nextReview}</div>
                <div className="hl-sub">scheduled</div>
              </div>
              <div className="date-chip">
                <div className="dc-top">{c.nextDate.m}</div>
                <div className="dc-day">{c.nextDate.d}</div>
              </div>
            </div>
          </div>

          <div className="hl-card">
            <div className="hl-head">
              <span className="lbl">Source</span>
              <svg viewBox="0 0 24 24" fill="none">
                <path d="M4 7c0-1.6 3.6-3 8-3s8 1.4 8 3-3.6 3-8 3-8-1.4-8-3zM4 7v10c0 1.6 3.6 3 8 3s8-1.4 8-3V7" stroke="currentColor" strokeWidth="1.6" />
              </svg>
            </div>
            <div className="hl-big" style={{ marginBottom: 10 }}>
              Where this came from
            </div>
            <div className="src-chips">
              {c.sources.map((x) => (
                <span className="chip" key={x}>
                  {x}
                </span>
              ))}
            </div>
          </div>

          <div className="hl-card">
            <div className="hl-head">
              <span className="lbl">Outreach</span>
              <svg viewBox="0 0 24 24" fill="none">
                <path d="M5 12l14-7-7 14-2-5-5-2z" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
              </svg>
            </div>
            <div className="hl-big">{c.outreach}</div>
            <div className="outreach-bar">
              {seg(5).map((i) => (
                <span className={"ob-seg" + (i < c.outreachIdx ? " on" : "")} key={i}></span>
              ))}
            </div>
          </div>

          <div className="hl-card full note">
            <div className="hl-head">
              <span className="lbl">Relationships</span>
              <svg viewBox="0 0 24 24" fill="none">
                <path d="M9 17H7A5 5 0 0 1 7 7h2m6 0h2a5 5 0 0 1 0 10h-2m-7-5h8" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
              </svg>
            </div>
            <div className="note-text">{c.relationships}</div>
          </div>
        </div>

        <div className="activity">
          <div className="act-head">
            <svg viewBox="0 0 24 24" fill="none">
              <path d="M3 12h4l2 6 4-14 2 8h6" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
            <h2>Activity</h2>
            <svg className="chev" viewBox="0 0 24 24" fill="none">
              <path d="M9 6l6 6-6 6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </div>
          <div className="act-list">
            {c.activity.map((a: ActivityItem, i) => (
              <div className="act-item" key={i}>
                <span className={"act-ic " + (a.icc || "")}>{actIcon(a.ic)}</span>
                <span className={"act-av " + (a.avc || "")}>{a.av}</span>
                <span className="act-text">
                  <b>{a.who}</b> {a.verb} <u>{a.obj}</u>
                </span>
                <span className="act-time">{a.time}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
