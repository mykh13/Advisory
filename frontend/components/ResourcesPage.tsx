"use client";

import { useState } from "react";
import { VIDEOS, COURSES, youtubeSearchUrl } from "@/lib/data";

const PLAY = (
  <svg viewBox="0 0 24 24" fill="currentColor">
    <path d="M7 5l12 7-12 7V5z" />
  </svg>
);

export default function ResourcesPage() {
  const [yt, setYt] = useState("");
  const [courseQ, setCourseQ] = useState("");

  const ytGo = () =>
    window.open(youtubeSearchUrl(yt.trim() || "financial planning Malaysia"), "_blank", "noopener");

  const courses = COURSES.filter((c) =>
    (c.title + " " + c.provider + " " + c.note + " " + c.kind + " " + c.match)
      .toLowerCase()
      .includes(courseQ.toLowerCase())
  );

  return (
    <div className="res-wrap">
      <div className="res-inner">
        <div className="res-head">
          <div>
            <h1>Resources</h1>
            <p>Curated for your market: SME owners, pre-retirees, young families, and business succession.</p>
          </div>
          <div className="cpd-chip">
            <span className="cpd-lbl">CPD this year</span>
            <span className="cpd-val">12 / 20 hrs</span>
            <div className="cpd-bar">
              <span style={{ width: "60%" }}></span>
            </div>
          </div>
        </div>

        <div className="focus-row">
          <span className="focus-lbl">Focus areas</span>
          <span className="chip accent">Estate &amp; succession</span>
          <span className="chip accent">Retirement &amp; EPF</span>
          <span className="chip accent">Education planning</span>
          <span className="chip accent">Takaful</span>
          <span className="chip accent">SME protection</span>
        </div>

        <div className="res-section">
          <div className="rs-head">
            <h2>
              <svg className="yt-ic" viewBox="0 0 24 24" fill="currentColor">
                <path d="M23 7.5a3 3 0 0 0-2.1-2.1C19 5 12 5 12 5s-7 0-8.9.4A3 3 0 0 0 1 7.5 31 31 0 0 0 .6 12 31 31 0 0 0 1 16.5a3 3 0 0 0 2.1 2.1C5 19 12 19 12 19s7 0 8.9-.4a3 3 0 0 0 2.1-2.1A31 31 0 0 0 23.4 12 31 31 0 0 0 23 7.5zM9.8 15.3V8.7l5.7 3.3-5.7 3.3z" />
              </svg>
              Learn on YouTube
            </h2>
            <span className="rs-sub">Videos the assistant surfaced for your focus areas</span>
          </div>
          <div className="res-srch">
            <svg viewBox="0 0 24 24" fill="none">
              <circle cx="11" cy="11" r="7" stroke="currentColor" strokeWidth="1.8" />
              <path d="M21 21l-4-4" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
            </svg>
            <input
              placeholder="Search YouTube for a topic, e.g. estate planning in Malaysia"
              value={yt}
              onChange={(e) => setYt(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") ytGo();
              }}
            />
            <button className="yt-btn" onClick={ytGo}>
              Search
            </button>
          </div>
          <div className="vid-grid">
            {VIDEOS.map((v) => (
              <a className="vid-card" href={youtubeSearchUrl(v.title)} target="_blank" rel="noopener" key={v.title}>
                <div className="vid-thumb" style={{ background: `linear-gradient(135deg,${v.c1},${v.c2})` }}>
                  <span className="vid-play">{PLAY}</span>
                  <span className="vid-dur">{v.dur}</span>
                </div>
                <div className="vid-meta">
                  <div className="vid-title">{v.title}</div>
                  <div className="vid-chan">
                    {v.channel} &middot; {v.views} views
                  </div>
                </div>
              </a>
            ))}
          </div>
        </div>

        <div className="res-section">
          <div className="rs-head">
            <h2>
              <svg className="cap-ic" viewBox="0 0 24 24" fill="none">
                <path d="M3 9l9-4 9 4-9 4-9-4z" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" />
                <path d="M7 11v4c0 1.1 2.2 2 5 2s5-.9 5-2v-4M21 9v5" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
              </svg>
              Courses &amp; certifications
            </h2>
            <span className="rs-sub">CPD-eligible programmes matched to your practice</span>
          </div>
          <div className="res-srch">
            <svg viewBox="0 0 24 24" fill="none">
              <circle cx="11" cy="11" r="7" stroke="currentColor" strokeWidth="1.8" />
              <path d="M21 21l-4-4" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
            </svg>
            <input
              placeholder="Search courses and certifications"
              value={courseQ}
              onChange={(e) => setCourseQ(e.target.value)}
            />
          </div>
          <div className="course-grid">
            {courses.length ? (
              courses.map((c) => (
                <a className="course-card" href={c.url} target="_blank" rel="noopener" key={c.title}>
                  <div className="cc-top">
                    <span className={"cc-provider " + c.provClass}>{c.provider}</span>
                    <span className="cc-cpd">{c.cpd}</span>
                  </div>
                  <div className="cc-title">{c.title}</div>
                  <div className="cc-note">{c.note}</div>
                  <div className="cc-foot">
                    <span className="cc-kind">{c.kind}</span>
                    <span className="cc-match">{c.match}</span>
                  </div>
                </a>
              ))
            ) : (
              <div className="tl-empty">No courses match that search.</div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
