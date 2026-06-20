import type {
  Session,
  CrmRecord,
  TaskItem,
  VideoItem,
  CourseItem,
  InsightDay,
  Turn,
  CtxTrigger,
  ClientAlias,
} from "./types";

export const ISO_TODAY = "2026-06-20";

export const MONTHS = [
  "Jan", "Feb", "Mar", "Apr", "May", "Jun",
  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
];
export const WEEKDAYS = ["S", "M", "T", "W", "T", "F", "S"];
export const WEEKDAYS_FULL = [
  "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday",
];

// Placeholder document rendered inside artifact frames in the chat thread.
export const ARTIFACT_SRC =
  "<!doctype html><html><head><meta charset='utf-8'><style>html,body{margin:0;height:100%;font-family:ui-sans-serif,system-ui,sans-serif;background:#FFFFFF;color:#9AA0AA}.box{height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;text-align:center}.ic{width:34px;height:34px;color:#D6D7DD}.t{font-size:13.5px;font-weight:500;letter-spacing:-0.01em}.s{font-size:12px;color:#B4B7BE}</style></head><body><div class='box'><svg class='ic' viewBox='0 0 24 24' fill='none'><rect x='3' y='3' width='18' height='18' rx='3' stroke='currentColor' stroke-width='1.5'/><path d='M8 15l3-3 2 2 3-4' stroke='currentColor' stroke-width='1.6' stroke-linecap='round' stroke-linejoin='round'/></svg><div class='t'>Interactive UI renders here</div><div class='s'>Charts, calculators, and canvases stream into this frame</div></div></body></html>";

export const SESSIONS: Session[] = [
  {
    id: "tan",
    title: "Tan Wei Han",
    sub: "Protection review",
    date: "20 JUN",
    dateLong: "20 Jun 2026",
    thread: [
      { role: "bot", html: "<p>Here is what I took from your meeting with <b>Tan Wei Han</b>. I have organised it into the panel on the right: the topics raised, the actions you promised, and who to bring in.</p><p>Edit anything there directly, or ask me about him.</p>" },
      { role: "user", text: "What is his biggest protection gap right now?" },
      { role: "bot", thought: true, html: "<p>His family is the exposed point. He holds only an employer medical card, has a three-month-old daughter, and no dependant cover or education plan. Separately, the business stops if he is out for a few months, an uncovered key-man risk.</p><p>Here is the rough shape of the gap against a basic needs estimate.</p>", artifact: { title: "Protection gap, Tan Wei Han" } },
      { role: "user", text: "Update his record with what we discussed today." },
      { role: "bot", html: "<p>Here is a draft update to Tan Wei Han's record from today's meeting. Edit anything, then apply it.</p>", crm: true },
    ],
    topics: [
      { dot: "green", title: "Family protection after first child", tag: "Your licence", tagc: "", detail: "Daughter born three months ago. Only an employer medical card, nothing for her future. Wants protection and an education path.", items: "Dependant protection · education planning", gate: "Within your <b>life licence</b>. Take it yourself.", gatec: "self" },
      { dot: "amber", title: "Business depends entirely on him", tag: "Your licence", tagc: "", detail: "Sole operator, second F&B outlet opening in Puchong. If he is out for months, the business stops. A clear key-man exposure.", items: "Key-man cover", gate: "Within your <b>life licence</b>. Take it yourself.", gatec: "self" },
      { dot: "blue", title: "Idle savings to put to work", tag: "Needs FIMM", tagc: "warn", detail: "Around RM60,000 sitting in the bank. Wants to invest but has no risk profile yet.", items: "Risk profiling · unit-trust investment", gate: "Needs <b>FIMM</b>, not on your licence. Bring in a colleague.", gatec: "other" },
      { dot: "gray", title: "No will, with a child and a business", tag: "External", tagc: "ext", detail: "No will in place. Wants to avoid disputes and frozen assets. Asked you to help arrange it.", items: "Will drafting · trust structure", gate: "Must be drawn up by an <b>estate firm</b>. You advise, they execute.", gatec: "ext" },
    ],
    todos: [
      { text: "Send the education plan and life cover illustration", due: "In 3 days" },
      { text: "Get business financials, then request the key-man quote", due: "In 5 days" },
      { text: "Send the investment risk-profile questionnaire", due: "Tomorrow" },
      { text: "Arrange the introduction to the estate-planning partner", due: "In 1 week" },
      { text: "Schedule the next meeting with Wei Han", due: "In 2 weeks" },
    ],
    eco: [
      { av: "L", avc: "a1", name: "Lim & Partners", role: "Estate planning · external", rolec: "ext", why: ["Draws up wills and trusts you cannot execute", "Referred 4 times, last in March", "Specialises in business-owner estates"], act: "Request intro" },
      { av: "R", avc: "a2", name: "Rachel Goh", role: "Colleague · FIMM licensed", rolec: "int", why: ["Holds the unit-trust licence you do not", "Co-served two clients with you this year", "Covers mass-affluent clients"], act: "Loop in" },
      { av: "S", avc: "a3", name: "Sia & Co", role: "Accountancy · external", rolec: "ext", why: ["Values the business for the key-man quote", "Audits two F&B groups you introduced", "Based in Kuching, close to Wei Han"], act: "Request intro" },
    ],
  },
  {
    id: "lim",
    title: "Lim Hui Ying",
    sub: "Retirement plan",
    date: "18 JUN",
    dateLong: "18 Jun 2026",
    thread: [
      { role: "bot", html: "<p>Summary from your call with <b>Lim Hui Ying</b>. She is focused on retirement income. The detail is in the panel.</p>" },
      { role: "user", text: "Is she on track to retire at 60?" },
      { role: "bot", html: "<p>Not yet. She is relying almost entirely on EPF, with a projected shortfall against her target monthly income. A PRS top-up and a review of her existing endowment would close most of the gap.</p>" },
      { role: "user", text: "What's on my calendar this week?" },
      { role: "bot", html: "<p>Here is your schedule. The calendar marks days with tasks; tap a day to see what is on.</p>", tasks: true },
    ],
    topics: [
      { dot: "green", title: "Retirement income shortfall", tag: "Your licence", tagc: "", detail: "Targets RM6k a month from age 60 but projects a gap on current savings.", items: "Retirement projection · income planning", gate: "Within your <b>life licence</b>. Take it yourself.", gatec: "self" },
      { dot: "amber", title: "Heavy reliance on EPF alone", tag: "Needs FIMM", tagc: "warn", detail: "Almost all retirement savings sit in EPF, with no private diversification.", items: "PRS top-up · unit-trust review", gate: "Needs <b>FIMM</b>, not on your licence. Bring in a colleague.", gatec: "other" },
      { dot: "gray", title: "Legacy wishes for grandchildren", tag: "External", tagc: "ext", detail: "Wants to set aside something for grandchildren, with no structure yet.", items: "Trust structure · estate planning", gate: "Needs an <b>estate firm</b>. You advise, they execute.", gatec: "ext" },
    ],
    todos: [
      { text: "Prepare a retirement income projection to age 85", due: "In 4 days" },
      { text: "Request her latest EPF statement", due: "Tomorrow" },
      { text: "Review her existing endowment policy", due: "In 1 week" },
    ],
    eco: [
      { av: "R", avc: "a2", name: "Rachel Goh", role: "Colleague · FIMM licensed", rolec: "int", why: ["Holds the PRS and unit-trust licence", "Has co-served clients with you before"], act: "Loop in" },
      { av: "L", avc: "a1", name: "Lim & Partners", role: "Estate planning · external", rolec: "ext", why: ["Sets up trusts for legacy planning", "You have referred to them before"], act: "Request intro" },
    ],
  },
  {
    id: "goh",
    title: "Goh Family",
    sub: "Education savings",
    date: "15 JUN",
    dateLong: "15 Jun 2026",
    thread: [
      { role: "bot", html: "<p>Notes from the <b>Goh family</b> session. Two children, and the education timeline is the priority. See the panel.</p>" },
      { role: "user", text: "How much are they short for the eldest's university?" },
      { role: "bot", html: "<p>The eldest starts in six years. Current savings cover roughly a third of an estimated local-degree cost, less for overseas. A structured education plan plus redirecting some idle savings would close it.</p>" },
    ],
    topics: [
      { dot: "green", title: "Education timeline for two children", tag: "Your licence", tagc: "", detail: "Eldest in 6 years, youngest in 10. Savings cover about a third.", items: "Education planning · savings plan", gate: "Within your <b>life licence</b>. Take it yourself.", gatec: "self" },
      { dot: "amber", title: "Idle savings to redirect", tag: "Needs FIMM", tagc: "warn", detail: "Some cash sitting idle that could be put toward the education goals.", items: "Risk profiling · unit-trust investment", gate: "Needs <b>FIMM</b>, not on your licence. Bring in a colleague.", gatec: "other" },
      { dot: "blue", title: "Breadwinner protection", tag: "Your licence", tagc: "", detail: "Single income household, cover should track the education liability.", items: "Income protection · life cover", gate: "Within your <b>life licence</b>. Take it yourself.", gatec: "self" },
    ],
    todos: [
      { text: "Send an education plan illustration for both children", due: "In 3 days" },
      { text: "Review existing policies for coverage gaps", due: "In 5 days" },
    ],
    eco: [
      { av: "R", avc: "a2", name: "Rachel Goh", role: "Colleague · FIMM licensed", rolec: "int", why: ["Holds the unit-trust licence you do not", "Covers family clients"], act: "Loop in" },
    ],
  },
  {
    id: "syed",
    title: "Syed Razak",
    sub: "Business succession",
    date: "12 JUN",
    dateLong: "12 Jun 2026",
    thread: [
      { role: "bot", html: "<p>Summary from <b>Syed Razak's</b> session. Business succession is the main thread. Detail is in the panel.</p>" },
      { role: "user", text: "What is the first step for his succession plan?" },
      { role: "bot", html: "<p>Start with a business valuation, then a buy-sell agreement funded by insurance. The legal and tax pieces need partners, but the key-man funding is yours to arrange.</p>" },
    ],
    topics: [
      { dot: "amber", title: "Business succession plan", tag: "External", tagc: "ext", detail: "Wants an orderly handover, with no agreement in place yet.", items: "Buy-sell agreement · shareholder structure", gate: "Needs a <b>lawyer and accountant</b>. You fund it.", gatec: "ext" },
      { dot: "green", title: "Key-man funding", tag: "Your licence", tagc: "", detail: "Business depends on him and a co-director, with no cover funding a buyout.", items: "Key-man cover · buy-sell funding", gate: "Within your <b>life licence</b>. Take it yourself.", gatec: "self" },
      { dot: "gray", title: "Shariah estate considerations", tag: "External", tagc: "ext", detail: "Wants the plan to respect faraid for his personal assets.", items: "Shariah estate planning", gate: "Needs a <b>Shariah specialist</b>. You advise, they execute.", gatec: "ext" },
    ],
    todos: [
      { text: "Arrange a business valuation introduction", due: "In 1 week" },
      { text: "Draft the key-man funding proposal", due: "In 5 days" },
    ],
    eco: [
      { av: "S", avc: "a3", name: "Sia & Co", role: "Accountancy · external", rolec: "ext", why: ["Values the business for the buyout", "Audits firms you introduced"], act: "Request intro" },
      { av: "L", avc: "a1", name: "Lim & Partners", role: "Estate planning · external", rolec: "ext", why: ["Drafts the shareholder agreement", "Handles Shariah estate structures"], act: "Request intro" },
    ],
  },
];

export const CRM: Record<string, CrmRecord> = {
  tan: {
    title: "F&B business owner", avColor: "#6366F1",
    labels: ["Active client", "SME owner", "Protection"],
    email: "weihan.tan@example.com", location: "Kuching, Sarawak", company: "Han's Kitchen", last: "Today", lastMeeting: "Jun 20, 2026", nextMeeting: "Jul 4, 2026", aum: "RM 85,000",
    summary: "Tan Wei Han is a young F&B owner who recently became a father. He is under-protected, relying only on an employer medical card, and is opening a second outlet. Priorities are family protection, an education plan, key-man cover, putting idle savings to work, and setting up a will.",
    risk: "Balanced", riskIdx: 1, nextReview: "Follow-up meeting", nextDate: { m: "JUL", d: "04" },
    sources: ["Live meeting", "Fact-find form"], outreach: "Proposal in progress", outreachIdx: 3,
    relationships: "Referred by his accountant at Sia & Co. Introducing his business partner next (pending).",
    activity: [
      { ic: "mic", av: "Y", avc: "you", who: "You", verb: "recorded", obj: "a live session", time: "Today" },
      { ic: "mail", av: "Y", avc: "you", who: "You", verb: "sent", obj: "a follow-up email", time: "2 days ago" },
      { ic: "doc", icc: "green", av: "T", who: "Tan Wei Han", verb: "shared", obj: "a fact-find form", time: "3 days ago" },
    ],
  },
  lim: {
    title: "Senior manager, pre-retiree", avColor: "#0EA5A5",
    labels: ["Active client", "Pre-retiree", "Wealth"],
    email: "huiying.lim@example.com", location: "Petaling Jaya, Selangor", company: "Acme Manufacturing", last: "2 days ago", lastMeeting: "Jun 18, 2026", nextMeeting: "Jun 22, 2026", aum: "RM 680,000",
    summary: "Lim Hui Ying is approaching retirement and focused on income security. She relies almost entirely on EPF, with a projected shortfall against her target income, and wants to set aside a legacy for her grandchildren.",
    risk: "Conservative", riskIdx: 0, nextReview: "Projection review", nextDate: { m: "JUN", d: "22" },
    sources: ["Phone call", "EPF statement"], outreach: "Awaiting documents", outreachIdx: 2,
    relationships: "Her spouse is a prospect, not yet engaged.",
    activity: [
      { ic: "call", av: "Y", avc: "you", who: "You", verb: "made", obj: "an outbound call", time: "2 days ago" },
      { ic: "mail", av: "Y", avc: "you", who: "You", verb: "requested", obj: "her EPF statement", time: "2 days ago" },
    ],
  },
  goh: {
    title: "Family household, two children", avColor: "#C2630E",
    labels: ["Active client", "Family", "Education"],
    email: "goh.family@example.com", location: "Subang Jaya, Selangor", company: "Dual income", last: "5 days ago", lastMeeting: "Jun 15, 2026", nextMeeting: "Jun 25, 2026", aum: "RM 240,000",
    summary: "The Goh family has two young children and treats education funding as the priority. Current savings cover about a third of the eldest's projected university cost, and the single income should be protected against that liability.",
    risk: "Balanced", riskIdx: 1, nextReview: "Education illustration", nextDate: { m: "JUN", d: "18" },
    sources: ["In-person meeting"], outreach: "Illustration to send", outreachIdx: 2,
    relationships: "Referred by Tan Wei Han.",
    activity: [
      { ic: "event", av: "Y", avc: "you", who: "You", verb: "held", obj: "an in-person meeting", time: "5 days ago" },
    ],
  },
  syed: {
    title: "Business owner, succession", avColor: "#7C8CF8",
    labels: ["Active client", "SME owner", "Succession", "HNW"],
    email: "syed.razak@example.com", location: "Shah Alam, Selangor", company: "Razak Holdings", last: "8 days ago", lastMeeting: "Jun 12, 2026", nextMeeting: null, aum: "RM 1,150,000",
    summary: "Syed Razak owns a growing business and wants an orderly succession. The plan needs a valuation, a buy-sell agreement funded by insurance, and a Shariah-aware structure for his personal estate.",
    risk: "Balanced", riskIdx: 1, nextReview: "Valuation introduction", nextDate: { m: "JUN", d: "19" },
    sources: ["Meeting", "Company financials"], outreach: "Partners to engage", outreachIdx: 1,
    relationships: "His co-director is a separate client. Referred to Sia & Co and Lim & Partners.",
    activity: [
      { ic: "doc", icc: "green", av: "S", who: "Syed Razak", verb: "uploaded", obj: "company financials", time: "8 days ago" },
      { ic: "event", av: "Y", avc: "you", who: "You", verb: "held", obj: "a planning meeting", time: "8 days ago" },
    ],
  },
};

export const TASKS: TaskItem[] = [
  { id: "t1", date: "2026-06-18", time: "15:00", title: "Education illustration sent", client: "goh", type: "Document", status: "done" },
  { id: "t2", date: "2026-06-19", time: "10:30", title: "Valuation intro for succession", client: "syed", type: "Intro", status: "done" },
  { id: "t3", date: "2026-06-20", time: "10:00", title: "Live session", client: "tan", type: "Meeting", status: "upcoming" },
  { id: "t4", date: "2026-06-20", time: "14:00", title: "Send fact-find follow-up", client: "tan", type: "Follow-up", status: "upcoming" },
  { id: "t5", date: "2026-06-22", time: "09:00", title: "Request EPF statement", client: "lim", type: "Document", status: "upcoming" },
  { id: "t6", date: "2026-06-22", time: "11:00", title: "Retirement projection review", client: "lim", type: "Review", status: "upcoming" },
  { id: "t7", date: "2026-06-23", time: "09:30", title: "Risk questionnaire to client", client: "tan", type: "Follow-up", status: "upcoming" },
  { id: "t8", date: "2026-06-24", time: "16:00", title: "Call Rachel Goh re: unit-trust licence", client: "", who: "Rachel Goh", type: "Call", status: "upcoming" },
  { id: "t9", date: "2026-06-25", time: "14:00", title: "Education plan illustration", client: "goh", type: "Document", status: "upcoming" },
  { id: "t10", date: "2026-06-26", time: "11:00", title: "Introduce Lim & Partners", client: "tan", type: "Intro", status: "upcoming" },
  { id: "t11", date: "2026-06-27", time: "10:00", title: "Key-man funding proposal", client: "syed", type: "Document", status: "upcoming" },
  { id: "t12", date: "2026-06-30", time: "15:00", title: "Follow-up meeting", client: "tan", type: "Meeting", status: "upcoming" },
  { id: "t13", date: "2026-07-02", time: "11:00", title: "Quarterly book review", client: "", who: "", type: "Review", status: "upcoming" },
];

export const VIDEOS: VideoItem[] = [
  { title: "Estate planning and wills in Malaysia explained", channel: "Harvest Wealth", dur: "14:32", views: "82K", c1: "#6E56F7", c2: "#9F7AEA" },
  { title: "EPF, PRS and retirement income, a planner's guide", channel: "Ringgit Smart", dur: "18:05", views: "120K", c1: "#2D62FE", c2: "#5B8DEF" },
  { title: "Key-man insurance for SME owners", channel: "BizProtect MY", dur: "11:47", views: "45K", c1: "#0E8A96", c2: "#16B5C4" },
  { title: "Takaful vs conventional insurance, what clients ask", channel: "Islamic Finance Hub", dur: "9:21", views: "63K", c1: "#16924f", c2: "#21C16B" },
  { title: "Education planning, funding university in Malaysia", channel: "Family Finance MY", dur: "12:58", views: "38K", c1: "#C2630E", c2: "#F2A93B" },
  { title: "Buy-sell agreements and business succession", channel: "Advisory Edge", dur: "16:10", views: "29K", c1: "#7C3AED", c2: "#8B7CF0" },
];

export const COURSES: CourseItem[] = [
  { title: "Certified Financial Planner (CFP)", provider: "FPAM", provClass: "prov-local", kind: "Certification", note: "Internationally recognised designation across four planning modules.", cpd: "FIMM CPD", match: "Core credential", url: "https://www.fpam.org.my" },
  { title: "Registered Financial Planner (RFP)", provider: "MFPC", provClass: "prov-local", kind: "Certification", note: "Malaysia's locally developed financial planning designation.", cpd: "CPD board", match: "Local standard", url: "https://www.mfpc.org.my" },
  { title: "Shariah RFP", provider: "MFPC", provClass: "prov-local", kind: "Certification", note: "Islamic capital market and Shariah financial planning expertise.", cpd: "CPD eligible", match: "Fits your Shariah estate cases", url: "https://www.mfpc.org.my" },
  { title: "e-RFP Module 1 (online)", provider: "Malaysian Insurance Institute", provClass: "prov-local", kind: "Online course", note: "Self-paced module complementing the RFP programme.", cpd: "15 CPD hours", match: "Quick CPD top-up", url: "https://www.insurance.com.my" },
  { title: "Financial Planning & Wealth Management", provider: "Coursera", provClass: "prov-coursera", kind: "Specialization", note: "Retirement, tax, and estate strategies with case analysis.", cpd: "Certificate", match: "Deepen wealth planning", url: "https://www.coursera.org/specializations/financial-planning-wealth-management" },
  { title: "The Fundamentals of Personal Finance", provider: "Coursera", provClass: "prov-coursera", kind: "Specialization", note: "Insurance and estate planning, including for new parents.", cpd: "Certificate", match: "Matches your young-family clients", url: "https://www.coursera.org/specializations/personal-finance-fundamentals" },
];

export const INS_DATES = ["2026-06-20", "2026-06-19", "2026-06-18"];

export const INSIGHTS_BY_DAY: Record<string, InsightDay> = {
  "2026-06-20": {
    label: "Today, 20 Jun",
    groups: [
      { name: "Market & news", items: ["Bank Negara held the OPR at 3.00% this week. A short note could reassure clients weighing fixed deposits against <b>PRS</b>.", "Bursa's plantation index rose on firmer crude palm oil prices, relevant to two clients with sector exposure.", "<b>EPF</b> confirmed its dividend payout timeline. Expect questions from retiree clients."] },
      { name: "Client opportunities", items: ["<b>Lim Hui Ying</b> is about 16 months from her target retirement date. A projection refresh would be timely.", "<b>Tan Wei Han</b>'s second outlet raises his key-man exposure. Worth revisiting cover.", "Two clients have policy renewals falling due in the next 30 days."] },
      { name: "Watches", items: ["No housing package fits the <b>Goh family</b>'s budget and area yet. I'm scanning new launches daily and will flag a match the moment one appears.", "Monitoring unit-trust options for <b>Lim Hui Ying</b>'s PRS top-up, pending her EPF statement."] },
      { name: "Learning & CPD", items: ["A new FIMM-accredited <b>CPD</b> module on estate planning opens next week, worth 4 hours.", "Coursera's wealth management specialization lines up with your succession cases."] },
    ],
  },
  "2026-06-19": {
    label: "Thu, 19 Jun",
    groups: [
      { name: "Market & news", items: ["US Federal Reserve minutes signalled a hold. The ringgit steadied against the dollar.", "Fresh medical inflation figures were released. Expect repricing questions on health cover."] },
      { name: "Client opportunities", items: ["<b>Syed Razak</b>'s company posted strong results, a good moment to revisit succession funding.", "<b>Goh family</b> received a mid-year bonus, a window to start the education plan."] },
      { name: "Watches", items: ["Still tracking PRS fund options for <b>Lim Hui Ying</b>.", "Watching for a will-writing slot with the estate partner for <b>Tan Wei Han</b>."] },
      { name: "Learning & CPD", items: ["Webinar on takaful nomination rules scheduled for Thursday, worth 1 CPD hour."] },
    ],
  },
  "2026-06-18": {
    label: "Wed, 18 Jun",
    groups: [
      { name: "Market & news", items: ["<b>EPF</b> dividend rate is rumoured higher this year. Retiree clients may ask.", "The Securities Commission released new digital advisory guidelines for consultation."] },
      { name: "Client opportunities", items: ["Two prospects from last week's seminar are worth a follow-up call.", "<b>Tan Wei Han</b>'s medical card has a coverage gap worth flagging."] },
      { name: "Watches", items: ["Began monitoring housing launches for the <b>Goh family</b> around Subang and Shah Alam."] },
      { name: "Learning & CPD", items: ["MFPC's Shariah RFP intake opens this month, relevant to your faith-based cases."] },
    ],
  },
};

export const TURNS: Turn[] = [
  { name: "You", side: "you", av: "Y", at: "00:04", text: "Thanks for making the time, Wei Han. How have things been since we last spoke?" },
  { name: "Tan Wei Han", side: "client", av: "T", at: "00:11", text: "Busy. We just had our first child, a daughter, three months ago. A lot has changed." },
  { name: "You", side: "you", av: "Y", at: "00:21", text: "Congratulations, that is a big one. Has it got you thinking about how she is covered if anything happens to you?" },
  { name: "Tan Wei Han", side: "client", av: "T", at: "00:33", text: "That is actually why I wanted to meet. Right now I only have the basic medical card from work. Nothing for her future." },
  { name: "You", side: "you", av: "Y", at: "00:46", text: "Understood. We should look at your protection and at something for her education. How is the business going?" },
  { name: "Tan Wei Han", side: "client", av: "T", at: "00:58", text: "The outlet is doing okay, second one opening in Puchong next quarter. But it is just me running it. If I am out for a few months, the whole thing stops." },
  { name: "You", side: "you", av: "Y", at: "01:14", text: "So the business depends heavily on you. That is a key-man exposure we should cover, separate from your personal protection." },
  { name: "Tan Wei Han", side: "client", av: "T", at: "01:26", text: "Makes sense. I also have about sixty thousand sitting in the bank doing nothing. I keep meaning to invest but never get around to it." },
  { name: "You", side: "you", av: "Y", at: "01:39", text: "We can put that to work based on your risk appetite. I will send a short questionnaire first so I am not guessing." },
  { name: "Tan Wei Han", side: "client", av: "T", at: "01:51", text: "Good. One more thing. We do not have a will. If something happens, I do not want the family fighting or it getting stuck." },
  { name: "You", side: "you", av: "Y", at: "02:05", text: "Important, especially now with a child and a business. I do not draft wills myself, but I work with an estate-planning firm I trust and can bring them in." },
  { name: "Tan Wei Han", side: "client", av: "T", at: "02:19", text: "That would help. Can we sort the protection and the education plan first, then the will?" },
  { name: "You", side: "you", av: "Y", at: "02:30", text: "Yes. I will prepare the illustrations, follow up on the business figures, and set up the introduction. Let us meet again in two weeks." },
  { name: "Tan Wei Han", side: "client", av: "T", at: "02:43", text: "Sounds good. Thanks, really." },
];

export const CLIENT_ALIASES: ClientAlias[] = [
  { id: "tan", res: [/\btan wei han\b/i, /\bwei han\b/i] },
  { id: "lim", res: [/\blim hui ying\b/i, /\bhui ying\b/i] },
  { id: "goh", res: [/\bgoh\b/i] },
  { id: "syed", res: [/\bsyed\b/i] },
];

export const CTX_TRIGGERS: CtxTrigger[] = [
  { id: "child", re: /child|daughter|baby/i, kind: "record", label: "From your records", title: "New dependent", text: "A newborn daughter reshapes protection and education needs.", act: { t: "profile", label: "Open profile" } },
  { id: "education", re: /education|her future/i, kind: "suggest", label: "Suggested", title: "Education plan", text: "Model savings to university age. A primer sits in Resources.", act: { t: "resource", label: "View resource" } },
  { id: "medical", re: /medical card|covered|protection/i, kind: "gap", label: "Gap detected", title: "Employer cover only", text: "No personal life or critical-illness protection in place yet." },
  { id: "business", re: /business|outlet|puchong|running it/i, kind: "record", label: "Context", title: "Owner-dependent business", text: "Second outlet opening lifts key-man exposure.", act: { t: "profile", label: "Open profile" } },
  { id: "keyman", re: /key-man|key man/i, kind: "partner", label: "Action", title: "Key-man sizing", text: "Quantify cover against business cash flow and debt." },
  { id: "invest", re: /invest|sixty thousand|risk appetite|put that to work/i, kind: "suggest", label: "Suggested", title: "Idle cash to deploy", text: "~RM60k uninvested. Send a risk questionnaire, then route execution to your FIMM colleague.", act: { t: "task", label: "Add task" } },
  { id: "will", re: /\ba will\b|\bwills\b|estate.planning/i, kind: "route", label: "Outside your licence", title: "Estate-planning referral", text: "Wills sit with a lawyer. Bring in your estate partner; logged as external routing.", act: { t: "profile", label: "Open profile" } },
];

export function getSession(id: string): Session {
  return SESSIONS.find((s) => s.id === id) ?? SESSIONS[0];
}

export function getClient(id: string): CrmRecord {
  return CRM[id] ?? CRM[SESSIONS[0].id];
}

export function youtubeSearchUrl(q: string): string {
  return "https://www.youtube.com/results?search_query=" + encodeURIComponent(q);
}

// Calendar / task helpers
export function isoOf(y: number, m: number, d: number): string {
  return y + "-" + ("0" + (m + 1)).slice(-2) + "-" + ("0" + d).slice(-2);
}
export function tasksOn(iso: string): TaskItem[] {
  return TASKS.filter((t) => t.date === iso).sort((a, b) => (a.time < b.time ? -1 : 1));
}
export function fmtSelLabel(iso: string): string {
  const p = iso.split("-");
  const dt = new Date(+p[0], +p[1] - 1, +p[2]);
  return WEEKDAYS_FULL[dt.getDay()] + ", " + +p[2] + " " + MONTHS[+p[1] - 1];
}
export function typeClass(t: string): string {
  const k = t.toLowerCase();
  if (k === "meeting") return "type-meeting";
  if (k === "call") return "type-call";
  if (k === "review") return "type-review";
  if (k === "document") return "type-doc";
  if (k === "intro") return "type-intro";
  return "type-follow";
}
export function clientLabel(t: TaskItem): string {
  if (t.client) {
    return getSession(t.client).title;
  }
  return t.who || "";
}
