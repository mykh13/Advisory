"use client";

import { useState } from "react";
import { getSession, getClient } from "@/lib/data";

const RISK = ["Conservative", "Balanced", "Aggressive"];

const XBtn = (
  <svg viewBox="0 0 24 24" fill="none">
    <path d="M6 6l12 12M18 6L6 18" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" />
  </svg>
);

const CHECK = (
  <svg viewBox="0 0 24 24" fill="none">
    <path d="M5 13l4 4L19 7" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

interface FieldDef {
  key: string;
  label: string;
  value: string;
  sug?: boolean;
}

export default function CrmCard({ id }: { id: string }) {
  const s = getSession(id);
  const c = getClient(id);

  const initial: FieldDef[] = [
    { key: "name", label: "Name", value: s.title },
    { key: "role", label: "Role", value: c.title },
    { key: "email", label: "Email", value: c.email },
    { key: "location", label: "Location", value: c.location },
    { key: "company", label: "Company", value: c.company },
    { key: "nextreview", label: "Next review", value: c.nextReview, sug: true },
  ];

  const [fields, setFields] = useState<FieldDef[]>(initial);
  const [labels, setLabels] = useState<string[]>(c.labels);
  const [riskIdx, setRiskIdx] = useState<number>(c.riskIdx);
  const [applied, setApplied] = useState(false);

  const setField = (key: string, value: string) =>
    setFields((fs) => fs.map((f) => (f.key === key ? { ...f, value } : f)));

  return (
    <div className="crm-card" data-client={id}>
      <div className="crm-head">
        <span className="crm-title">
          <svg viewBox="0 0 24 24" fill="none">
            <path d="M4 20h4l10-10-4-4L4 16v4z" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" />
            <path d="M13.5 6.5l4 4" stroke="currentColor" strokeWidth="1.7" />
          </svg>
          Update client record
        </span>
        <span className="crm-aibadge">
          <svg viewBox="0 0 24 24" fill="none">
            <path d="M12 3l1.7 5L19 9.7 14 11.3 12 16l-1.7-5L5 9.7 10 8 12 3z" stroke="currentColor" strokeWidth="1.4" strokeLinejoin="round" />
          </svg>
          AI draft
        </span>
      </div>
      <div className="crm-sub">Drafted from your conversation. Edit anything, then apply it to {s.title}&#39;s record.</div>
      <div className="crm-grid">
        {fields.map((f) => (
          <div className={"crm-field" + (f.sug ? " sug" : "")} key={f.key}>
            <label>
              {f.label}
              {f.sug && <span className="sug-badge">Suggested</span>}
            </label>
            <input value={f.value} onChange={(e) => setField(f.key, e.target.value)} />
          </div>
        ))}
      </div>
      <div className="crm-field full">
        <label>Labels</label>
        <div className="crm-labels">
          {labels.map((l, i) => (
            <span className="crm-label" key={i}>
              <span className="lab-text" contentEditable suppressContentEditableWarning>
                {l}
              </span>
              <span className="x" onClick={() => setLabels((ls) => ls.filter((_, j) => j !== i))}>
                {XBtn}
              </span>
            </span>
          ))}
          <button className="crm-addlabel" onClick={() => setLabels((ls) => [...ls, "New"])}>
            <svg viewBox="0 0 24 24" fill="none">
              <path d="M12 5v14M5 12h14" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
            </svg>
            Label
          </button>
        </div>
      </div>
      <div className="crm-field full">
        <label>Risk profile</label>
        <div className="crm-risk">
          {RISK.map((n, i) => (
            <button key={i} className={"crm-seg" + (i === riskIdx ? " on" : "")} onClick={() => setRiskIdx(i)}>
              {n}
            </button>
          ))}
        </div>
      </div>
      <div className="crm-foot">
        <button className="btn-primary" onClick={() => setApplied(true)}>
          <svg viewBox="0 0 24 24" fill="none">
            <path d="M5 13l4 4L19 7" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          Apply to record
        </button>
        <button className="crm-discard">Discard</button>
        <span className={"crm-note" + (applied ? " show" : "")}>
          {CHECK}
          Record updated
        </span>
      </div>
    </div>
  );
}
