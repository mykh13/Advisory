"use client";

import { useEffect, useRef, useState } from "react";
import { useApp } from "./AppProvider";
import { TURNS, CLIENT_ALIASES, CTX_TRIGGERS, getSession, CRM } from "@/lib/data";
import type { Turn, CtxTrigger } from "@/lib/types";

const ARROW = (
  <svg viewBox="0 0 24 24" fill="none">
    <path d="M5 12h14M13 6l6 6-6 6" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

interface CtxCard {
  kind: string;
  label: string;
  title: string;
  text: string;
  act?: { t: string; label: string };
}

const two = (n: number) => (n < 10 ? "0" : "") + n;
const fmt = (s: number) => two(Math.floor(s / 60)) + ":" + two(s % 60);

export default function LiveSession() {
  const { go, openClient, loadSession } = useApp();

  const [nodes, setNodes] = useState<Turn[]>([]);
  const [live, setLive] = useState(false);
  const [secs, setSecs] = useState(0);
  const [footShow, setFootShow] = useState(false);
  const [ended, setEnded] = useState(false);

  const [participantId, setParticipantId] = useState<string | null>(null);
  const [participantManual, setParticipantManual] = useState(false);
  const [searching, setSearching] = useState<"none" | "finding" | "confirming">("none");

  const [ctxCards, setCtxCards] = useState<CtxCard[]>([]);

  const idxRef = useRef(0);
  const liveRef = useRef(false);
  const pendingRef = useRef<string | null>(null);
  const firedRef = useRef<Record<string, boolean>>({});
  const sTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const tTimer = useRef<ReturnType<typeof setInterval> | null>(null);
  const mTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const reduce = useRef(false);

  const flowRef = useRef<HTMLDivElement>(null);
  const ctxRef = useRef<HTMLDivElement>(null);

  // refs mirroring participant state for use inside timers
  const pidRef = useRef<string | null>(null);
  const manualRef = useRef(false);
  useEffect(() => {
    pidRef.current = participantId;
  }, [participantId]);
  useEffect(() => {
    manualRef.current = participantManual;
  }, [participantManual]);

  useEffect(() => {
    reduce.current = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    return () => {
      if (sTimer.current) clearTimeout(sTimer.current);
      if (tTimer.current) clearInterval(tTimer.current);
      if (mTimer.current) clearTimeout(mTimer.current);
    };
  }, []);

  useEffect(() => {
    if (flowRef.current) flowRef.current.scrollTop = flowRef.current.scrollHeight;
  }, [nodes]);
  useEffect(() => {
    if (ctxRef.current) ctxRef.current.scrollTop = ctxRef.current.scrollHeight;
  }, [ctxCards]);

  const detectParticipant = (text: string) => {
    if (pidRef.current || manualRef.current || pendingRef.current) return;
    for (const a of CLIENT_ALIASES) {
      for (const re of a.res) {
        if (re.test(text)) {
          pendingRef.current = a.id;
          setSearching("confirming");
          mTimer.current = setTimeout(() => {
            if (pidRef.current || manualRef.current) {
              pendingRef.current = null;
              return;
            }
            setParticipantId(pendingRef.current);
            pendingRef.current = null;
            setSearching("none");
          }, 1100);
          return;
        }
      }
    }
  };

  const scanCtx = (text: string) => {
    CTX_TRIGGERS.forEach((c: CtxTrigger) => {
      if (!firedRef.current[c.id] && c.re.test(text)) {
        firedRef.current[c.id] = true;
        setCtxCards((cards) => [
          ...cards,
          { kind: c.kind, label: c.label, title: c.title, text: c.text, act: c.act },
        ]);
      }
    });
  };

  const pushNext = () => {
    if (idxRef.current >= TURNS.length) {
      stopRec();
      return;
    }
    const t = TURNS[idxRef.current++];
    setNodes((n) => [...n, t]);
    detectParticipant(t.text);
    scanCtx(t.text);
    sTimer.current = setTimeout(pushNext, 1600 + Math.random() * 900);
  };

  const startRec = () => {
    setLive(true);
    liveRef.current = true;
    setEnded(false);
    if (!pidRef.current && !manualRef.current) setSearching("finding");
    tTimer.current = setInterval(() => setSecs((s) => s + 1), 1000);
    sTimer.current = setTimeout(pushNext, idxRef.current === 0 ? 1800 : 600);
  };

  const stopRec = () => {
    setLive(false);
    liveRef.current = false;
    if (idxRef.current >= TURNS.length) setEnded(true);
    if (sTimer.current) clearTimeout(sTimer.current);
    if (tTimer.current) clearInterval(tTimer.current);
    if (mTimer.current) clearTimeout(mTimer.current);
    if (!pidRef.current && !manualRef.current) {
      pendingRef.current = null;
      setSearching("none");
    }
    if (idxRef.current > 0) setFootShow(true);
  };

  const ctxActClick = (t: string) => {
    if (t === "profile" && participantId) openClient(participantId);
    else if (t === "resource") go("resources");
    else if (t === "task") go("tasks");
  };

  const recLabel = live ? "Stop" : ended ? "Session ended" : idxRef.current > 0 ? "Resume" : "Start session";

  return (
    <div className="live-wrap">
      <div className="live-main">
        <div className="session-bar">
          <div>
            <h1>Live session</h1>
            <div className="session-meta">
              <span>20 Jun 2026</span>
              <span className="sep"></span>
              <span>Kuching</span>
            </div>
          </div>
          <button
            id="recBtn"
            className={"rec-btn" + (live ? " live" : "")}
            aria-pressed={live}
            onClick={() => (live ? stopRec() : startRec())}
          >
            <span className="rec-dot"></span>
            <span id="recLabel">{recLabel}</span>
            <span id="recTime" className="rec-time" hidden={!live && secs === 0}>
              {fmt(secs)}
            </span>
          </button>
        </div>
        <div className="flow" id="flow" ref={flowRef}>
          {nodes.length === 0 && (
            <div className="flow-empty" id="tEmpty">
              {live ? (
                <div>Listening for the conversation…</div>
              ) : (
                <div>
                  <span className="ic">
                    <svg viewBox="0 0 24 24" fill="none">
                      <path d="M12 3a3 3 0 0 1 3 3v5a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3z" stroke="currentColor" strokeWidth="1.6" />
                      <path d="M5 11a7 7 0 0 0 14 0M12 18v3" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
                    </svg>
                  </span>
                  <br />
                  Press start to capture the conversation.
                </div>
              )}
            </div>
          )}
          {nodes.map((t, i) => (
            <div className={"node " + t.side + " in"} key={i}>
              <div className="av">{t.av}</div>
              <div className="node-card">
                <div className="node-meta">
                  <span className="node-name">{t.name}</span>
                  <span className="node-at">{t.at}</span>
                </div>
                <div className="node-text">{t.text}</div>
              </div>
            </div>
          ))}
        </div>
        <div className={"session-foot" + (footShow ? " show" : "")} id="sessionFoot">
          <button
            className="btn-primary"
            onClick={() => {
              loadSession("tan");
              go("assistant");
            }}
          >
            {ARROW}
            View summary
          </button>
          <span className="ghost-note">The agent has structured this meeting into the panel.</span>
        </div>
      </div>

      <aside className="live-rail">
        <div className="rail-card" id="partCard">
          <ParticipantCard
            participantId={participantId}
            participantManual={participantManual}
            searching={searching}
            onManual={(id) => {
              setParticipantId(id);
              setParticipantManual(true);
              setSearching("none");
            }}
            onOpen={(id) => openClient(id)}
            onReset={() => {
              setParticipantId(null);
              setParticipantManual(false);
              pendingRef.current = null;
              setSearching("none");
            }}
          />
        </div>
        <div className="ctx-block">
          <div className="ctx-head">
            <span className="ctx-h-title">
              <svg viewBox="0 0 24 24" fill="none">
                <path d="M12 3l1.7 5L19 9.7 14 11.3 12 16l-1.7-5L5 9.7 10 8 12 3z" stroke="currentColor" strokeWidth="1.4" strokeLinejoin="round" />
              </svg>
              Live context
            </span>
            <span className={"ctx-live" + (live ? " on" : "")} id="ctxLive">
              {live ? "live" : "idle"}
            </span>
          </div>
          <div className="ctx-list" id="ctxList" ref={ctxRef}>
            {ctxCards.length === 0 && (
              <div className="ctx-empty" id="ctxEmpty">
                Related records and suggestions appear here as the conversation goes deeper.
              </div>
            )}
            {ctxCards.map((c, i) => (
              <div className="ctx-card" key={i}>
                <span className={"ctx-label " + c.kind}>{c.label}</span>
                <div className="ctx-title">{c.title}</div>
                <div className="ctx-text">{c.text}</div>
                {c.act && (
                  <div className="ctx-act" onClick={() => ctxActClick(c.act!.t)}>
                    {ARROW}
                    {c.act.label}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      </aside>
    </div>
  );
}

function ParticipantCard({
  participantId,
  participantManual,
  searching,
  onManual,
  onOpen,
  onReset,
}: {
  participantId: string | null;
  participantManual: boolean;
  searching: "none" | "finding" | "confirming";
  onManual: (id: string) => void;
  onOpen: (id: string) => void;
  onReset: () => void;
}) {
  if (participantId) {
    const nm = getSession(participantId).title;
    const c = CRM[participantId];
    return (
      <>
        <div className="pm-top">
          <span className="pm-av" style={{ background: c.avColor }}>
            {nm.charAt(0)}
          </span>
          <div>
            <span className="pm-name">{nm}</span>
            <span className="pm-role">{c.title}</span>
          </div>
        </div>
        <div className="pm-badge">
          <svg viewBox="0 0 24 24" fill="none">
            <path d="M5 13l4 4L19 7" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          {participantManual ? "Set by you" : "Matched from your client list"}
        </div>
        <div className="pm-facts">
          <div>
            <span>AUM</span>
            <b>{c.aum}</b>
          </div>
          <div>
            <span>Next review</span>
            <b>{c.nextReview || "--"}</b>
          </div>
        </div>
        <div className="pm-actions">
          <a className="pm-open" onClick={() => onOpen(participantId)}>
            Open profile
          </a>
          <button className="pm-change" onClick={onReset}>
            Change
          </button>
        </div>
      </>
    );
  }

  if (searching !== "none") {
    return (
      <div className="part-search">
        <div className="ps-top">
          <span className="skel ps-av"></span>
          <div className="ps-lines">
            <span className="skel" style={{ width: "62%" }}></span>
            <span className="skel" style={{ width: "40%" }}></span>
          </div>
        </div>
        <div className="ps-status">
          <span className="ps-spin"></span>
          {searching === "confirming" ? "Match found, confirming…" : "Finding client in your list…"}
        </div>
        <div className="ps-facts">
          <span className="skel"></span>
          <span className="skel"></span>
        </div>
      </div>
    );
  }

  return (
    <>
      <div className="part-row">
        <span className="part-pulse"></span>
        <span className="part-status">Auto-detect participant</span>
      </div>
      <p className="part-note">I will match the client from your list when their name comes up. Or set it manually:</p>
      <select className="part-select" value="" onChange={(e) => e.target.value && onManual(e.target.value)}>
        <option value="">Auto-detect</option>
        {getSession("tan") &&
          ["tan", "lim", "goh", "syed"].map((id) => (
            <option value={id} key={id}>
              {getSession(id).title}
            </option>
          ))}
      </select>
    </>
  );
}
