"use client";

import { useState } from "react";
import { Calendar, TaskList } from "./Calendar";
import { ISO_TODAY, tasksOn, fmtSelLabel } from "@/lib/data";

export default function TasksPage() {
  const [cal, setCal] = useState({ y: 2026, m: 5, sel: ISO_TODAY });
  const tasks = tasksOn(cal.sel);

  const prev = () =>
    setCal((c) => (c.m === 0 ? { ...c, m: 11, y: c.y - 1 } : { ...c, m: c.m - 1 }));
  const next = () =>
    setCal((c) => (c.m === 11 ? { ...c, m: 0, y: c.y + 1 } : { ...c, m: c.m + 1 }));

  return (
    <div className="tasks-wrap">
      <div className="tasks-inner">
        <div className="tasks-head">
          <h1>Tasks</h1>
          <span className="ch-spacer"></span>
          <button className="top-btn solid">
            <svg viewBox="0 0 24 24" fill="none">
              <path d="M12 5v14M5 12h14" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
            </svg>
            Add task
          </button>
        </div>
        <div className="tasks-cols">
          <div className="tasks-cal-card">
            <Calendar
              y={cal.y}
              m={cal.m}
              sel={cal.sel}
              onPrev={prev}
              onNext={next}
              onSelect={(iso) => setCal((c) => ({ ...c, sel: iso }))}
            />
          </div>
          <div className="tasks-list-card">
            <div className="tasks-list-head" id="tasksListHead">
              <div>
                <div className="tlh-title">{fmtSelLabel(cal.sel)}</div>
                <div className="tlh-sub">{tasks.length ? tasks.length + " scheduled" : "Nothing scheduled"}</div>
              </div>
              <span className="tlh-count">{tasks.length}</span>
            </div>
            <div id="tasksList">
              <TaskList tasks={tasks} />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
