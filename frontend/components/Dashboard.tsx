"use client";

import { useState } from "react";
import { useApp } from "./AppProvider";
import CompositionChart from "./CompositionChart";
import InsightsOverlay from "./InsightsOverlay";

const SPARK = (
  <svg viewBox="0 0 24 24" fill="none">
    <path d="M12 3l1.5 4.5L18 9l-4.5 1.5L12 15l-1.5-4.5L6 9l4.5-1.5L12 3z" stroke="currentColor" strokeWidth="1.4" strokeLinejoin="round" />
  </svg>
);

const MEETINGS = [
  { time: "10:00 AM", name: "Tan Wei Han", topic: "Protection Review" },
  { time: "11:30 AM", name: "Lim Hui Ying", topic: "Retirement Planning" },
  { time: "02:00 PM", name: "Goh Family", topic: "Education Review" },
  { time: "03:30 PM", name: "Syed Razak", topic: "Succession Review" },
];

const INSIGHTS: string[] = [
  "Bank Negara held the OPR at 3.00% this week. A short note could reassure clients weighing fixed deposits against <b>PRS</b>.",
  "No housing package fits the <b>Goh family</b>'s budget and area yet. I'm scanning new launches daily and will flag a match the moment one appears.",
  "<b>Lim Hui Ying</b> is about 16 months from her target retirement date. A projection refresh would be timely.",
  "A new FIMM-accredited <b>CPD</b> module on estate planning opens next week, worth 4 hours. Relevant to two of your cases.",
];

const DTASKS = [
  { title: "Send follow-up email to Tan Wei Han", due: "Due today" },
  { title: "Review portfolio for Lim Hui Ying", due: "Due tomorrow" },
  { title: "Prepare meeting summary, Goh family", due: "Due tomorrow" },
];

const RANKS = [
  { no: 1, color: "#7C8CF8", name: "Mass market", val: "49", pct: "38%" },
  { no: 2, color: "#F25C7A", name: "Mass affluent", val: "35", pct: "27%" },
  { no: 3, color: "#16B5C4", name: "HNW", val: "18", pct: "14%" },
  { no: 4, color: "#8B7CF0", name: "SME owners", val: "16", pct: "13%" },
  { no: 5, color: "#F2B544", name: "Corporate", val: "10", pct: "8%" },
];

const FEED = [
  {
    icon: (
      <svg viewBox="0 0 24 24" fill="none">
        <path d="M6 3h9l4 4v14H6V3z" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
        <path d="M14 3v4h4M9 13h6M9 16h4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
      </svg>
    ),
    html: "Meeting summary generated for <b>Tan Wei Han</b>",
    time: "2h ago",
  },
  {
    icon: SPARK,
    html: "New opportunity detected for <b>Lim Hui Ying</b>",
    time: "4h ago",
  },
  {
    icon: (
      <svg viewBox="0 0 24 24" fill="none">
        <path d="M5 13l4 4L19 7" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    ),
    html: "Reminder set: welcome email to <b>Goh family</b>",
    time: "1d ago",
  },
];

export default function Dashboard() {
  const { go } = useApp();
  const [done, setDone] = useState<boolean[]>(DTASKS.map(() => false));
  const [insOpen, setInsOpen] = useState(false);

  return (
    <div className="dash">
      <div className="dash-inner">
        <div className="dash-greet">
          <div>
            <h1>
              Good morning, Alex <span className="wave">👋</span>
            </h1>
            <p>Here&#39;s what&#39;s happening with your clients today.</p>
          </div>
          <div className="greet-actions">
            <button className="top-btn solid" onClick={() => go("session")}>
              <svg viewBox="0 0 24 24" fill="none">
                <path d="M12 5v14M5 12h14" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
              </svg>
              New meeting
            </button>
            <button className="icon-btn bell" aria-label="Notifications">
              <svg viewBox="0 0 24 24" fill="none">
                <path d="M6 9a6 6 0 0 1 12 0c0 5 2 6 2 6H4s2-1 2-6M10 20a2 2 0 0 0 4 0" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
              <span className="dot"></span>
            </button>
            <button className="icon-btn" aria-label="Security">
              <svg viewBox="0 0 24 24" fill="none">
                <path d="M12 3l7 3v5c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6l7-3z" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" />
              </svg>
            </button>
          </div>
        </div>

        <div className="kpi-row">
          <div className="kpi kpi-ico">
            <div className="kpi-text">
              <div className="k-label">Clients</div>
              <div className="k-val">128</div>
              <div className="k-delta up">+12 this month</div>
            </div>
            <span className="kpi-badge purple">
              <svg viewBox="0 0 24 24" fill="none">
                <circle cx="9" cy="8" r="3.2" stroke="currentColor" strokeWidth="1.7" />
                <path d="M3.5 19a5.5 5.5 0 0 1 11 0M16 6a3 3 0 0 1 0 6m4.5 7a4.8 4.8 0 0 0-3-4.4" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
              </svg>
            </span>
          </div>
          <div className="kpi kpi-ico">
            <div className="kpi-text">
              <div className="k-label">Meetings</div>
              <div className="k-val">24</div>
              <div className="k-delta up">+8 this week</div>
            </div>
            <span className="kpi-badge blue">
              <svg viewBox="0 0 24 24" fill="none">
                <rect x="3.5" y="5" width="17" height="16" rx="2.5" stroke="currentColor" strokeWidth="1.7" />
                <path d="M3.5 9.5h17M8 3v4M16 3v4" stroke="currentColor" strokeWidth="1.7" />
              </svg>
            </span>
          </div>
          <div className="kpi kpi-ico">
            <div className="kpi-text">
              <div className="k-label">Tasks</div>
              <div className="k-val">16</div>
              <div className="k-delta flat">Due this week</div>
            </div>
            <span className="kpi-badge green">
              <svg viewBox="0 0 24 24" fill="none">
                <path d="M9 11l3 3L22 4M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            </span>
          </div>
          <div className="kpi kpi-ico">
            <div className="kpi-text">
              <div className="k-label">Opportunities</div>
              <div className="k-val">7</div>
              <div className="k-delta flat">New insights</div>
            </div>
            <span className="kpi-badge amber">
              <svg viewBox="0 0 24 24" fill="none">
                <path d="M9 18h6M10 21h4M12 3a6 6 0 0 1 4 10.5c-.6.5-1 1.2-1 2H9c0-.8-.4-1.5-1-2A6 6 0 0 1 12 3z" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            </span>
          </div>
        </div>

        <div className="dash-3col">
          <div className="chart-card panel-card">
            <div className="pc-head">
              <h3>Upcoming Meetings</h3>
            </div>
            <div className="mtg-list">
              {MEETINGS.map((m) => (
                <div className="mtg-item" key={m.name}>
                  <span className="mtg-time">{m.time}</span>
                  <span className="mtg-main">
                    <span className="mtg-name">{m.name}</span>
                    <span className="mtg-topic">{m.topic}</span>
                  </span>
                </div>
              ))}
            </div>
            <a className="pc-link" onClick={() => go("tasks")}>
              View all
            </a>
          </div>

          <div className="chart-card panel-card">
            <div className="pc-head">
              <h3>AI Insights</h3>
              <span className="pc-badge">
                <svg viewBox="0 0 24 24" fill="none">
                  <path d="M12 3l1.7 5L19 9.7 14 11.3 12 16l-1.7-5L5 9.7 10 8 12 3z" stroke="currentColor" strokeWidth="1.4" strokeLinejoin="round" />
                </svg>
                Daily brief
              </span>
            </div>
            <div className="insight-list">
              {INSIGHTS.map((t, i) => (
                <div className="insight" key={i}>
                  <span className="insight-ic">{SPARK}</span>
                  <span className="insight-text" dangerouslySetInnerHTML={{ __html: t }} />
                </div>
              ))}
            </div>
            <a className="pc-link" onClick={() => setInsOpen(true)}>
              View all insights
            </a>
          </div>

          <div className="chart-card panel-card">
            <div className="pc-head">
              <h3>Tasks Due</h3>
            </div>
            <div className="dtask-list">
              {DTASKS.map((t, i) => (
                <div className={"dtask" + (done[i] ? " done" : "")} key={i}>
                  <span
                    className="dtask-check"
                    onClick={() => setDone((d) => d.map((v, j) => (j === i ? !v : v)))}
                  >
                    <svg viewBox="0 0 12 12">
                      <path d="M1.5 6.5L4.5 9.5L10.5 2.5" />
                    </svg>
                  </span>
                  <span className="dtask-main">
                    <span className="dtask-title">{t.title}</span>
                    <span className="dtask-due">{t.due}</span>
                  </span>
                </div>
              ))}
            </div>
            <a className="pc-link" onClick={() => go("tasks")}>
              View all tasks
            </a>
          </div>
        </div>

        <div className="dash-2col">
          <div className="chart-card">
            <div className="pc-head">
              <h3>Client Composition</h3>
              <span className="pc-badge" style={{ color: "var(--text-2)", background: "var(--bg-sunken)" }}>
                By segment
              </span>
            </div>
            <div className="opp-row">
              <div className="opp-donut">
                <CompositionChart />
                <div className="opp-center">
                  <div className="opp-num">128</div>
                  <div className="opp-lbl">Clients</div>
                </div>
              </div>
              <div className="rank-list">
                {RANKS.map((r) => (
                  <div className="rank-item" key={r.no}>
                    <span className="rank-no">{r.no}</span>
                    <span className="dot" style={{ background: r.color }}></span>
                    <span className="rank-name">{r.name}</span>
                    <span className="rank-val">
                      {r.val}
                      <span className="rank-pct">{r.pct}</span>
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="chart-card panel-card">
            <div className="pc-head">
              <h3>Activity Feed</h3>
            </div>
            <div className="feed-list">
              {FEED.map((f, i) => (
                <div className="feed-item" key={i}>
                  <span className="feed-ic">{f.icon}</span>
                  <span className="feed-text" dangerouslySetInnerHTML={{ __html: f.html }} />
                  <span className="feed-time">{f.time}</span>
                </div>
              ))}
            </div>
            <a className="pc-link">View all activity</a>
          </div>
        </div>
      </div>

      <InsightsOverlay open={insOpen} onClose={() => setInsOpen(false)} />
    </div>
  );
}
