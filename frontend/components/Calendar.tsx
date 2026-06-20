"use client";

import { useApp } from "./AppProvider";
import { isoOf, ISO_TODAY, TASKS, MONTHS, typeClass, clientLabel } from "@/lib/data";
import type { TaskItem } from "@/lib/types";

interface Cell {
  iso: string;
  label: number;
  outside: boolean;
}

function buildCells(y: number, m: number): Cell[] {
  const first = new Date(y, m, 1).getDay();
  const dim = new Date(y, m + 1, 0).getDate();
  const cells: Cell[] = [];
  const push = (dt: Date, outside: boolean) =>
    cells.push({ iso: isoOf(dt.getFullYear(), dt.getMonth(), dt.getDate()), label: dt.getDate(), outside });
  for (let i = 0; i < first; i++) push(new Date(y, m, i - first + 1), true);
  for (let d = 1; d <= dim; d++) push(new Date(y, m, d), false);
  const trail = (7 - ((first + dim) % 7)) % 7;
  for (let t = 1; t <= trail; t++) push(new Date(y, m, dim + t), true);
  return cells;
}

const WD = ["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"];

export function Calendar({
  y,
  m,
  sel,
  onPrev,
  onNext,
  onSelect,
}: {
  y: number;
  m: number;
  sel: string;
  onPrev: () => void;
  onNext: () => void;
  onSelect: (iso: string) => void;
}) {
  const cells = buildCells(y, m);
  return (
    <div className="cal">
      <div className="cal-cap">
        <button className="cal-nav" aria-label="Previous month" onClick={onPrev}>
          &#8249;
        </button>
        <span className="cal-title">
          {MONTHS[m]} {y}
        </span>
        <button className="cal-nav" aria-label="Next month" onClick={onNext}>
          &#8250;
        </button>
      </div>
      <div className="cal-grid cal-wds">
        {WD.map((w, i) => (
          <div className="cal-wd" key={i}>
            {w}
          </div>
        ))}
      </div>
      <div className="cal-grid cal-days">
        {cells.map((c, i) => {
          const has = TASKS.some((t) => t.date === c.iso);
          let cls = "cal-day";
          if (c.outside) cls += " out";
          if (c.iso === ISO_TODAY) cls += " today";
          if (c.iso === sel) cls += " sel";
          return (
            <button key={i} className={cls} onClick={() => onSelect(c.iso)}>
              {c.label}
              {has && <span className="cal-dot"></span>}
            </button>
          );
        })}
      </div>
    </div>
  );
}

export function TaskList({ tasks }: { tasks: TaskItem[] }) {
  const { taskStatus, toggleTask } = useApp();
  if (!tasks.length) return <div className="tl-empty">Nothing scheduled for this day.</div>;
  return (
    <>
      {tasks.map((t) => {
        const who = clientLabel(t);
        const eff = taskStatus[t.id] ?? t.status;
        return (
          <div className={"tl-item" + (eff === "done" ? " done" : "")} key={t.id}>
            <span className="tl-check" onClick={() => toggleTask(t.id)}>
              <svg viewBox="0 0 12 12">
                <path d="M1.5 6.5L4.5 9.5L10.5 2.5" />
              </svg>
            </span>
            <span className="tl-time">{t.time}</span>
            <span className="tl-main">
              <span className="tl-title">{t.title}</span>
              {who && <span className="tl-client">{who}</span>}
            </span>
            <span className={"chip " + typeClass(t.type)}>{t.type}</span>
          </div>
        );
      })}
    </>
  );
}
