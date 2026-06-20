"use client";

import { useState } from "react";
import { getSession, getClient } from "@/lib/data";

const CHECK = (
  <svg viewBox="0 0 24 24" fill="none">
    <path d="M5 13l4 4L19 7" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

export default function EmailCard({ id }: { id: string }) {
  const s = getSession(id);
  const c = getClient(id);
  const firstName = s.title.split(" ")[0];

  const [subject, setSubject] = useState("Following up on our meeting");
  const [body, setBody] = useState(
    "Hi " +
      firstName +
      ",\n\nThank you for taking the time to meet. As discussed, I will prepare the items we covered and send the illustrations shortly, and arrange the introductions we talked about.\n\nPlease let me know if any questions come up in the meantime.\n\nBest regards,"
  );
  const [note, setNote] = useState<string | null>(null);
  const [sent, setSent] = useState(false);

  return (
    <div className="crm-card email-card" data-client={id}>
      <div className="crm-head">
        <span className="crm-title">
          <svg viewBox="0 0 24 24" fill="none">
            <rect x="3" y="5" width="18" height="14" rx="2" stroke="currentColor" strokeWidth="1.6" />
            <path d="M4 7l8 6 8-6" stroke="currentColor" strokeWidth="1.6" />
          </svg>
          Draft email
        </span>
        <span className="crm-aibadge">
          <svg viewBox="0 0 24 24" fill="none">
            <path d="M12 3l1.7 5L19 9.7 14 11.3 12 16l-1.7-5L5 9.7 10 8 12 3z" stroke="currentColor" strokeWidth="1.4" strokeLinejoin="round" />
          </svg>
          AI draft
        </span>
      </div>
      <div className="em-to">
        To: <b>{s.title}</b> &lt;{c.email}&gt;
      </div>
      <div className="crm-field full" style={{ paddingTop: 0 }}>
        <label>Subject</label>
        <input value={subject} onChange={(e) => setSubject(e.target.value)} />
      </div>
      <div className="crm-field full">
        <label>Message</label>
        <textarea value={body} onChange={(e) => setBody(e.target.value)} />
      </div>
      <div className="crm-foot">
        <button
          className="btn-primary"
          disabled={sent}
          style={sent ? { opacity: 0.85 } : undefined}
          onClick={() => {
            setSent(true);
            setNote("Sent");
          }}
        >
          <svg viewBox="0 0 24 24" fill="none">
            <path d="M12 19V5M12 5l-6 6M12 5l6 6" stroke="currentColor" strokeWidth="2.1" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          Send
        </button>
        <button
          className="crm-discard"
          onClick={() => {
            try {
              navigator.clipboard.writeText(body);
            } catch {
              /* clipboard unavailable */
            }
            setNote("Copied to clipboard");
          }}
        >
          Copy
        </button>
        <span className={"crm-note" + (note ? " show" : "")}>
          {CHECK}
          {note ?? "Done"}
        </span>
      </div>
    </div>
  );
}
