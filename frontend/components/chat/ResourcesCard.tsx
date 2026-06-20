"use client";

import { VIDEOS, COURSES, youtubeSearchUrl } from "@/lib/data";

const PLAY = (
  <svg viewBox="0 0 24 24" fill="currentColor">
    <path d="M7 5l12 7-12 7V5z" />
  </svg>
);

export default function ResourcesCard() {
  const vids = VIDEOS.slice(0, 2);
  const crs = COURSES.slice(0, 2);
  return (
    <div className="res-card">
      <div className="res-card-head">
        <svg viewBox="0 0 24 24" fill="none">
          <path d="M3 9l9-4 9 4-9 4-9-4z" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
          <path d="M7 11v4c0 1.1 2.2 2 5 2s5-.9 5-2v-4" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
        </svg>
        Resources for you
      </div>
      <div className="rc-group">
        <div className="rc-glabel">Videos</div>
        {vids.map((v) => (
          <a className="rc-vid" href={youtubeSearchUrl(v.title)} target="_blank" rel="noopener" key={v.title}>
            <span className="rc-vthumb" style={{ background: `linear-gradient(135deg,${v.c1},${v.c2})` }}>
              {PLAY}
            </span>
            <span className="rc-vmeta">
              <span className="rc-vtitle">{v.title}</span>
              <span className="rc-vchan">{v.channel}</span>
            </span>
          </a>
        ))}
      </div>
      <div className="rc-group">
        <div className="rc-glabel">Courses &amp; CPD</div>
        {crs.map((c) => (
          <a className="rc-course" href={c.url} target="_blank" rel="noopener" key={c.title}>
            <span className="rc-cmeta">
              <span className="rc-ctitle">{c.title}</span>
              <span className="rc-cprov">{c.provider}</span>
            </span>
            <span className="rc-ccpd">{c.cpd}</span>
          </a>
        ))}
      </div>
    </div>
  );
}
