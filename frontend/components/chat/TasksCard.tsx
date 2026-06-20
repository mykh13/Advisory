"use client";

import { useState } from "react";
import { Calendar, TaskList } from "../Calendar";
import { ISO_TODAY, tasksOn, fmtSelLabel } from "@/lib/data";

export default function TasksCard() {
  const [cal, setCal] = useState({ y: 2026, m: 5, sel: ISO_TODAY });
  const tasks = tasksOn(cal.sel);

  const prev = () =>
    setCal((c) => (c.m === 0 ? { ...c, m: 11, y: c.y - 1 } : { ...c, m: c.m - 1 }));
  const next = () =>
    setCal((c) => (c.m === 11 ? { ...c, m: 0, y: c.y + 1 } : { ...c, m: c.m + 1 }));

  return (
    <div className="tasks-card">
      <div className="tasks-card-head">
        <svg viewBox="0 0 24 24" fill="none">
          <rect x="3.5" y="5" width="17" height="16" rx="2.5" stroke="currentColor" strokeWidth="1.6" />
          <path d="M3.5 9.5h17M8 3v4M16 3v4" stroke="currentColor" strokeWidth="1.6" />
        </svg>
        Scheduled tasks<span className="tc-badge">Calendar</span>
      </div>
      <div className="tc-cal">
        <Calendar
          y={cal.y}
          m={cal.m}
          sel={cal.sel}
          onPrev={prev}
          onNext={next}
          onSelect={(iso) => setCal((c) => ({ ...c, sel: iso }))}
        />
      </div>
      <div className="tc-list-head">
        {fmtSelLabel(cal.sel)}
        {tasks.length ? "  \u00b7  " + tasks.length + " scheduled" : "  \u00b7  nothing scheduled"}
      </div>
      <div className="tc-list">
        <TaskList tasks={tasks} />
      </div>
    </div>
  );
}
