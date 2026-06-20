"use client";

import { useEffect, useState } from "react";
import { INS_DATES, INSIGHTS_BY_DAY } from "@/lib/data";

function groupCls(name: string): string {
  if (/market/i.test(name)) return "blue";
  if (/opportun/i.test(name)) return "green";
  if (/watch/i.test(name)) return "amber";
  return "purple";
}

export default function InsightsOverlay({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}) {
  const [idx, setIdx] = useState(0);

  // Reset to today each time the overlay opens.
  useEffect(() => {
    if (open) setIdx(0);
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  const day = INSIGHTS_BY_DAY[INS_DATES[idx]];

  return (
    <div className={"ins-overlay" + (open ? " open" : "")} id="insOverlay" aria-hidden={!open}>
      <div className="ins-backdrop" onClick={onClose}></div>
      <div className="ins-modal" role="dialog" aria-label="Daily insights brief">
        <div className="ins-head">
          <div className="ins-title">
            <span className="ins-spark">
              <svg viewBox="0 0 24 24" fill="none">
                <path d="M12 3l1.7 5L19 9.7 14 11.3 12 16l-1.7-5L5 9.7 10 8 12 3z" stroke="currentColor" strokeWidth="1.4" strokeLinejoin="round" />
              </svg>
            </span>
            Daily insights brief
          </div>
          <div className="ins-head-right">
            <div className="ins-date-toggle">
              <button
                className="ins-nav"
                aria-label="Previous day"
                disabled={idx === INS_DATES.length - 1}
                onClick={() => setIdx((i) => Math.min(INS_DATES.length - 1, i + 1))}
              >
                <svg viewBox="0 0 24 24" fill="none">
                  <path d="M15 6l-6 6 6 6" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </button>
              <span className="ins-date">{day.label}</span>
              <button
                className="ins-nav"
                aria-label="Next day"
                disabled={idx === 0}
                onClick={() => setIdx((i) => Math.max(0, i - 1))}
              >
                <svg viewBox="0 0 24 24" fill="none">
                  <path d="M9 6l6 6-6 6" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </button>
            </div>
            <button className="ins-close" aria-label="Close" onClick={onClose}>
              <svg viewBox="0 0 24 24" fill="none">
                <path d="M6 6l12 12M18 6L6 18" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
              </svg>
            </button>
          </div>
        </div>
        <div className="ins-sub">Everything the assistant gathered for you on this day, grouped by theme.</div>
        <div className="ins-body" id="insBody">
          {day.groups.map((g) => (
            <div className="ins-group" key={g.name}>
              <div className="ins-glabel">
                <span className={"ins-gdot " + groupCls(g.name)}></span>
                {g.name}
              </div>
              {g.items.map((t, i) => (
                <div className="ins-item" key={i}>
                  <span className="ins-bullet"></span>
                  <span className="ins-text" dangerouslySetInnerHTML={{ __html: t }} />
                </div>
              ))}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
