"use client";

import { useEffect, useRef, useState } from "react";
import { useApp } from "./AppProvider";
import { getSession, SESSIONS, ARTIFACT_SRC } from "@/lib/data";
import { DOCS, docPageHTML, uploadedPageHTML } from "@/lib/docs";
import type { Topic, Todo, EcoPartner, ThreadItem } from "@/lib/types";
import CrmCard from "./chat/CrmCard";
import EmailCard from "./chat/EmailCard";
import TasksCard from "./chat/TasksCard";
import ResourcesCard from "./chat/ResourcesCard";

const CHECK = (
  <svg viewBox="0 0 24 24" fill="none">
    <path d="M5 13l4 4L19 7" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);
const CAL = (
  <svg viewBox="0 0 24 24" fill="none">
    <rect x="3.5" y="5" width="17" height="16" rx="2.5" stroke="currentColor" strokeWidth="1.6" />
    <path d="M3.5 9.5h17M8 3v4M16 3v4" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
  </svg>
);

type Card = "crm" | "email" | "tasks" | "resources";
type Extra =
  | { kind: "user"; text: string }
  | { kind: "bot"; html: string; card?: Card; cardId?: string };

function BotCard({ card, id }: { card?: Card; id: string }) {
  if (card === "crm") return <CrmCard id={id} />;
  if (card === "email") return <EmailCard id={id} />;
  if (card === "tasks") return <TasksCard />;
  if (card === "resources") return <ResourcesCard />;
  return null;
}

function Artifact({ title }: { title: string }) {
  return (
    <div className="artifact">
      <div className="artifact-head">
        <span className="title">
          <svg viewBox="0 0 24 24" fill="none">
            <path d="M4 19V5M4 19h16M8 16v-5M12 16V8M16 16v-7" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          {title}
        </span>
        <span className="acts">
          <button className="icon-btn" aria-label="Refresh">
            <svg viewBox="0 0 24 24" fill="none">
              <path d="M20 11a8 8 0 1 0-.5 4M20 5v6h-6" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </button>
          <button className="icon-btn" aria-label="Open">
            <svg viewBox="0 0 24 24" fill="none">
              <path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </button>
        </span>
      </div>
      <iframe title="Interactive view" srcDoc={ARTIFACT_SRC} />
    </div>
  );
}

function BaseMessage({ m, id }: { m: ThreadItem; id: string }) {
  if (m.role === "user") {
    return (
      <div className="msg user">
        <div className="bubble">{m.text}</div>
      </div>
    );
  }
  return (
    <div className="msg bot">
      {m.thought && (
        <div className="thought">
          <svg viewBox="0 0 24 24" fill="none">
            <path d="M9 18h6M10 21h4M12 3a6 6 0 0 1 4 10.5c-.6.5-1 1.2-1 2H9c0-.8-.4-1.5-1-2A6 6 0 0 1 12 3z" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          Thought process
        </div>
      )}
      <div className="bot-text">
        <div style={{ display: "contents" }} dangerouslySetInnerHTML={{ __html: m.html || "" }} />
        {m.artifact && <Artifact title={m.artifact.title} />}
        {m.crm && <CrmCard id={id} />}
        {m.tasks && <TasksCard />}
      </div>
    </div>
  );
}

function TopicItem({ t }: { t: Topic }) {
  const [open, setOpen] = useState(false);
  return (
    <div className={"s-topic" + (open ? " open" : "")}>
      <button className="s-topic-head" aria-expanded={open} onClick={() => setOpen((v) => !v)}>
        <span className={"dot " + t.dot}></span>
        <span className="s-topic-title" contentEditable suppressContentEditableWarning onClick={(e) => e.stopPropagation()}>
          {t.title}
        </span>
        <span className={"s-tag " + t.tagc}>{t.tag}</span>
        <svg className="s-caret" viewBox="0 0 24 24" fill="none">
          <path d="M6 9l6 6 6-6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </button>
      <div className="s-topic-detail" style={{ height: open ? "auto" : 0, overflow: "hidden" }}>
        <div className="s-topic-detail-inner">
          <p className="s-detail-text">{t.detail}</p>
          <div className="s-explore">
            <div className="lbl">Areas to explore</div>
            <div className="items">{t.items}</div>
            <div className={"s-gate " + t.gatec}>
              {CHECK}
              <span dangerouslySetInnerHTML={{ __html: t.gate }} />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function TodoItem({ t }: { t: Todo }) {
  const [done, setDone] = useState(false);
  return (
    <div className={"s-todo" + (done ? " done" : "")}>
      <button className="s-check" aria-label="Done" onClick={() => setDone((v) => !v)}>
        <svg viewBox="0 0 12 12">
          <path d="M1.5 6.5L4.5 9.5L10.5 2.5" />
        </svg>
      </button>
      <div className="s-todo-main">
        <div className="s-todo-text" contentEditable suppressContentEditableWarning>
          {t.text}
        </div>
        <span className="s-due">
          {CAL}
          <input type="text" defaultValue={t.due} aria-label="Due" />
        </span>
      </div>
    </div>
  );
}

function PersonItem({ p }: { p: EcoPartner }) {
  const [requested, setRequested] = useState(false);
  return (
    <div className="s-person">
      <div className={"s-av " + p.avc}>{p.av}</div>
      <div className="s-person-main">
        <div className="s-person-top">
          <span className="s-person-name">{p.name}</span>
          <span className={"s-role " + p.rolec}>{p.role}</span>
        </div>
        <div className="s-why">
          {p.why.map((w, i) => (
            <span className="s-why-line" key={i}>
              {CHECK}
              {w}
            </span>
          ))}
        </div>
        <button
          className={"s-person-act" + (requested ? " done" : "")}
          disabled={requested}
          onClick={() => setRequested(true)}
        >
          {requested ? "Requested" : p.act}
        </button>
      </div>
    </div>
  );
}

function SideCard({
  title,
  icon,
  count,
  open,
  onToggle,
  children,
}: {
  title: string;
  icon: JSX.Element;
  count: number;
  open: boolean;
  onToggle: () => void;
  children: React.ReactNode;
}) {
  return (
    <div className={"side-card" + (open ? " open" : "")}>
      <button className="side-card-head" aria-expanded={open} onClick={onToggle}>
        <span className="scard-title">
          {icon}
          {title}
        </span>
        <span className="scard-right">
          <span className="scard-count">{count}</span>
          <svg className="scard-chev" viewBox="0 0 24 24" fill="none">
            <path d="M9 6l6 6-6 6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </span>
      </button>
      <div className="side-card-body" style={{ height: open ? "auto" : 0, overflow: "hidden" }}>
        <div className="side-card-body-inner">{children}</div>
      </div>
    </div>
  );
}

export default function Assistant() {
  const { activeId, openClient } = useApp();
  const isNew = !SESSIONS.some((s) => s.id === activeId);
  const session = getSession(activeId);
  // For a brand-new conversation there is no bound client; fall back to a valid
  // record only so client-scoped cards/actions never receive an empty id.
  const ctxId = isNew ? SESSIONS[0].id : activeId;

  const [extras, setExtras] = useState<Extra[]>([]);
  const [input, setInput] = useState("");
  const [cards, setCards] = useState({ topics: true, todos: false, eco: false });
  const [confirmNote, setConfirmNote] = useState(false);

  // Canvas
  const [canvas, setCanvas] = useState({ open: false, name: "Document", source: "", html: "" });
  const [canvasSel, setCanvasSel] = useState("proposal");
  const [connectMsg, setConnectMsg] = useState(false);

  const scrollRef = useRef<HTMLDivElement>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  // Reset transient chat + side state when switching client.
  useEffect(() => {
    setExtras([]);
    setCards({ topics: true, todos: false, eco: false });
    setCanvas({ open: false, name: "Document", source: "", html: "" });
    if (scrollRef.current) scrollRef.current.scrollTop = 0;
  }, [activeId]);

  useEffect(() => {
    if (scrollRef.current) scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
  }, [extras]);

  const appendBot = (html: string, card?: Card, cardId?: string) =>
    setExtras((e) => [...e, { kind: "bot", html, card, cardId }]);

  const send = () => {
    const v = input.trim();
    if (!v) return;
    setExtras((e) => [...e, { kind: "user", text: v }]);
    setInput("");
    const res = /\b(resource|resources|video|videos|youtube|course|courses|certification|cpd|learn|training|upskill)\b/i.test(v);
    const tasks = /\b(task|tasks|schedule|calendar|agenda|upcoming|appointment|due)\b/i.test(v);
    const crm = /\b(update|record|crm|profile|details|label|draft)\b/i.test(v);
    setTimeout(() => {
      if (res) {
        appendBot("<p>Here are videos and CPD-eligible courses matched to your focus areas. Open any to go deeper.</p>", "resources");
      } else if (tasks) {
        appendBot("<p>Here is your schedule. The calendar marks days with tasks; tap a day to see what is on.</p>", "tasks");
      } else if (crm) {
        appendBot(`<p>Here is a draft update for ${session.title}&#39;s record. Edit anything, then apply it.</p>`, "crm", ctxId);
      } else {
        appendBot("<p>Working on it. I will pull the details from this client&#39;s record and update the panel.</p>");
      }
    }, 500);
  };

  const showCanvasDoc = () => {
    const doc = DOCS[canvasSel] || DOCS.proposal;
    setCanvas({ open: true, name: doc.file, source: "Google Drive", html: docPageHTML(canvasSel, activeId) });
  };

  const onUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files && e.target.files[0];
    if (!f) return;
    setCanvas({ open: true, name: f.name, source: "Uploaded", html: uploadedPageHTML(f.name) });
    e.target.value = "";
  };

  const driveIc = (
    <svg viewBox="0 0 24 24" fill="none">
      <path d="M7 18a4 4 0 0 1-.5-7.97A5.5 5.5 0 0 1 17 9.5a3.5 3.5 0 0 1 .5 6.96" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
    </svg>
  );

  return (
    <div className={"app" + (canvas.open ? " canvas-open" : "")} id="appGrid">
      <div className="main">
        <div className="chat-scroll" id="chatScroll" ref={scrollRef}>
          <div className="thread" id="thread">
            {isNew ? (
              extras.length === 0 && (
                <div className="chat-empty">
                  <div className="chat-empty-icon">
                    <svg viewBox="0 0 24 24" fill="none">
                      <path d="M8 10h8M8 14h5M7 18l-3 3V6a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H7z" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
                    </svg>
                  </div>
                  <h2 className="chat-empty-title">Start a new conversation</h2>
                  <p className="chat-empty-sub">Ask about a client, draft a follow-up, or request a view to begin.</p>
                </div>
              )
            ) : (
              session.thread.map((m, i) => (
                <BaseMessage key={"b" + i} m={m} id={activeId} />
              ))
            )}
            {extras.map((m, i) =>
              m.kind === "user" ? (
                <div className="msg user" key={"e" + i}>
                  <div className="bubble">{m.text}</div>
                </div>
              ) : (
                <div className="msg bot" key={"e" + i}>
                  <div className="bot-text">
                    <div style={{ display: "contents" }} dangerouslySetInnerHTML={{ __html: m.html }} />
                    <BotCard card={m.card} id={m.cardId ?? ctxId} />
                  </div>
                </div>
              )
            )}
          </div>
        </div>
        <div className="composer-dock">
          <div className="composer">
            <textarea
              id="composerInput"
              placeholder="Ask about this client, draft a follow-up, or request a view..."
              rows={1}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  send();
                }
              }}
            />
            <div className="composer-bar">
              <button className="cb-btn" aria-label="Attach">
                <svg viewBox="0 0 24 24" fill="none">
                  <path d="M12 5v14M5 12h14" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
                </svg>
              </button>
              <button className="cb-btn pill">
                <svg viewBox="0 0 24 24" fill="none">
                  <path d="M5 7l5 5-5 5M13 17h6" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
                Act
              </button>
              <span className="cb-spacer"></span>
              <span className="cb-model">
                Advisory agent{" "}
                <svg viewBox="0 0 24 24" fill="none">
                  <path d="M6 9l6 6 6-6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </span>
              <button className="cb-btn" aria-label="Voice">
                <svg viewBox="0 0 24 24" fill="none">
                  <path d="M12 3a3 3 0 0 1 3 3v5a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3z" stroke="currentColor" strokeWidth="1.7" />
                  <path d="M5 11a7 7 0 0 0 14 0M12 18v3" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
                </svg>
              </button>
              <button className="send" aria-label="Send" onClick={send}>
                <svg viewBox="0 0 24 24" fill="none">
                  <path d="M12 19V5M12 5l-6 6M12 5l6 6" stroke="currentColor" strokeWidth="2.1" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </button>
            </div>
          </div>
        </div>
      </div>

      <aside className="side" id="sidePanel">
        <div className="side-inner">
          <div className="qa-card">
            <div className="qa-head">
              <span className="qa-title">
                <svg viewBox="0 0 24 24" fill="none">
                  <path d="M13 2L4.5 12.5h6L9 22l9-11.5h-6L13 2z" fill="currentColor" />
                </svg>
                Quick actions
              </span>
              <span className="qa-client">{isNew ? "New conversation" : session.title}</span>
            </div>
            <div className="qa-grid">
              <button className="qa-btn" onClick={() => appendBot(`<p>Here is a draft update for ${session.title}&#39;s record. Edit anything, then apply it.</p>`, "crm", ctxId)}>
                <svg viewBox="0 0 24 24" fill="none">
                  <path d="M4 20h4l10-10-4-4L4 16v4z" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" />
                  <path d="M13.5 6.5l4 4" stroke="currentColor" strokeWidth="1.7" />
                </svg>
                Update record
              </button>
              <button className="qa-btn" onClick={() => appendBot(`<p>Here is a draft email to ${session.title}. Edit it, then copy or send.</p>`, "email", ctxId)}>
                <svg viewBox="0 0 24 24" fill="none">
                  <rect x="3" y="5" width="18" height="14" rx="2" stroke="currentColor" strokeWidth="1.7" />
                  <path d="M4 7l8 6 8-6" stroke="currentColor" strokeWidth="1.7" />
                </svg>
                Compose email
              </button>
              <button className="qa-btn" onClick={() => appendBot("<p>Here is your schedule. Tap a day to see what is on.</p>", "tasks")}>
                <svg viewBox="0 0 24 24" fill="none">
                  <rect x="3.5" y="5" width="17" height="16" rx="2.5" stroke="currentColor" strokeWidth="1.7" />
                  <path d="M3.5 9.5h17M8 3v4M16 3v4" stroke="currentColor" strokeWidth="1.7" />
                </svg>
                Schedule
              </button>
              <button className="qa-btn" onClick={() => openClient(ctxId)}>
                <svg viewBox="0 0 24 24" fill="none">
                  <circle cx="12" cy="8" r="3.2" stroke="currentColor" strokeWidth="1.7" />
                  <path d="M5.5 20a6.5 6.5 0 0 1 13 0" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
                </svg>
                Open profile
              </button>
            </div>
          </div>

          <div className="canvas-card">
            <div className="cv-head">
              <span className="cv-title">
                <svg viewBox="0 0 24 24" fill="none">
                  <rect x="4" y="3" width="16" height="18" rx="2" stroke="currentColor" strokeWidth="1.7" />
                  <path d="M8 8h8M8 12h8M8 16h5" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
                </svg>
                Canvas
              </span>
              <span className="cv-source">{driveIc}Google Drive</span>
            </div>
            <div className="cv-row">
              <select className="cv-select" value={canvasSel} onChange={(e) => setCanvasSel(e.target.value)}>
                <option value="proposal">Advisory Proposal.docx</option>
                <option value="factfind">Fact-find form.docx</option>
                <option value="gap">Protection Gap Analysis.docx</option>
                <option value="education">Education Plan Illustration.docx</option>
              </select>
            </div>
            <div className="cv-actions">
              <button className="btn-primary cv-load" onClick={showCanvasDoc}>
                <svg viewBox="0 0 24 24" fill="none">
                  <path d="M5 12h14M13 6l6 6-6 6" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
                Load to canvas
              </button>
              <label className="cv-upload" title="Upload a .docx file">
                <input type="file" accept=".docx" ref={fileRef} onChange={onUpload} />
                <svg viewBox="0 0 24 24" fill="none">
                  <path d="M12 16V4M7 9l5-5 5 5M5 20h14" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
                Upload
              </label>
            </div>
            <div className="cv-hint" onClick={() => { setConnectMsg(true); setTimeout(() => setConnectMsg(false), 2400); }}>
              <svg viewBox="0 0 24 24" fill="none">
                <path d="M9 12h6M10 8H7a4 4 0 0 0 0 8h3m4-8h3a4 4 0 0 1 0 8h-3" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
              </svg>
              {connectMsg ? "Google Drive integration is coming soon" : "Connect Google Drive to sync your files"}
            </div>
          </div>

          <div className="side-head">
            <span className="ctx" onClick={() => openClient(ctxId)} dangerouslySetInnerHTML={{ __html: "Meeting with <b>" + session.title + "</b>" }} />
            <span className="date">{session.date}</span>
          </div>

          <SideCard
            title="Topics"
            count={session.topics.length}
            open={cards.topics}
            onToggle={() => setCards((c) => ({ ...c, topics: !c.topics }))}
            icon={
              <svg viewBox="0 0 24 24" fill="none">
                <path d="M8 6h12M8 12h12M8 18h12M4 6h.01M4 12h.01M4 18h.01" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
              </svg>
            }
          >
            {session.topics.map((t, i) => (
              <TopicItem t={t} key={i} />
            ))}
          </SideCard>

          <SideCard
            title="To-dos"
            count={session.todos.length}
            open={cards.todos}
            onToggle={() => setCards((c) => ({ ...c, todos: !c.todos }))}
            icon={
              <svg viewBox="0 0 24 24" fill="none">
                <path d="M9 11l3 3L22 4M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            }
          >
            {session.todos.map((t, i) => (
              <TodoItem t={t} key={i} />
            ))}
            <div className="s-confirm">
              <button className="btn-primary" onClick={() => { setConfirmNote(true); setTimeout(() => setConfirmNote(false), 2400); }}>
                <svg viewBox="0 0 24 24" fill="none">
                  <rect x="3.5" y="5" width="17" height="16" rx="2.5" stroke="currentColor" strokeWidth="1.7" />
                  <path d="M3.5 9.5h17M8 3v4M16 3v4M9 14l2 2 4-4" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
                Confirm and schedule
              </button>
              <span className={"confirm-note" + (confirmNote ? " show" : "")}>
                {CHECK}
                Added
              </span>
            </div>
          </SideCard>

          <SideCard
            title="Ecosystem"
            count={session.eco.length}
            open={cards.eco}
            onToggle={() => setCards((c) => ({ ...c, eco: !c.eco }))}
            icon={
              <svg viewBox="0 0 24 24" fill="none">
                <circle cx="9" cy="8" r="3" stroke="currentColor" strokeWidth="1.7" />
                <path d="M4 19a5 5 0 0 1 10 0M16 6a3 3 0 0 1 0 6m4 7a4.5 4.5 0 0 0-3-4.2" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
              </svg>
            }
          >
            {session.eco.map((p, i) => (
              <PersonItem p={p} key={i} />
            ))}
          </SideCard>
        </div>
      </aside>

      <aside className="canvas-panel" id="canvasPanel">
        <div className="cp-head">
          <span className="dc-file">
            <svg viewBox="0 0 24 24" fill="none">
              <path d="M6 3h9l4 4v14H6V3z" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
              <path d="M14 3v4h4M8.5 13l1.4 4 1.6-4 1.6 4 1.4-4" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
            <span className="dc-name">{canvas.name}</span>
          </span>
          <span className="dc-drive">
            {canvas.source && (
              <>
                {driveIc}
                {canvas.source}
              </>
            )}
          </span>
          <span className="cp-acts">
            <button className="icon-btn" title="Download">
              <svg viewBox="0 0 24 24" fill="none">
                <path d="M12 4v12M7 11l5 5 5-5M5 20h14" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            </button>
            <button className="icon-btn" title="Open in Drive">
              <svg viewBox="0 0 24 24" fill="none">
                <path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            </button>
            <button className="icon-btn cp-close" title="Close canvas" onClick={() => setCanvas((c) => ({ ...c, open: false }))}>
              <svg viewBox="0 0 24 24" fill="none">
                <path d="M6 6l12 12M18 6L6 18" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
              </svg>
            </button>
          </span>
        </div>
        <div className="cp-body" dangerouslySetInnerHTML={{ __html: canvas.html }} />
      </aside>
    </div>
  );
}
