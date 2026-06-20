// Shared domain types for the advisory platform.
// Fields documented as "HTML" hold trusted markup strings and are rendered
// with dangerouslySetInnerHTML; all other strings are plain text.

export type ScreenName =
  | "dashboard"
  | "clients"
  | "client"
  | "tasks"
  | "resources"
  | "assistant"
  | "session";

export interface Artifact {
  title: string;
}

export interface ThreadItem {
  role: "bot" | "user";
  text?: string;
  html?: string; // HTML
  thought?: boolean;
  artifact?: Artifact;
  crm?: boolean;
  tasks?: boolean;
}

export interface Topic {
  dot: "green" | "amber" | "blue" | "gray";
  title: string;
  tag: string;
  tagc: "" | "warn" | "ext";
  detail: string;
  items: string;
  gate: string; // HTML
  gatec: "self" | "other" | "ext";
}

export interface Todo {
  text: string;
  due: string;
}

export interface EcoPartner {
  av: string;
  avc: string;
  name: string;
  role: string;
  rolec: "int" | "ext";
  why: string[];
  act: string;
}

export interface Session {
  id: string;
  title: string;
  sub: string;
  date: string;
  dateLong: string;
  thread: ThreadItem[];
  topics: Topic[];
  todos: Todo[];
  eco: EcoPartner[];
}

export interface ActivityItem {
  ic: string;
  icc?: string;
  av: string;
  avc?: string;
  who: string;
  verb: string;
  obj: string;
  time: string;
}

export interface CrmRecord {
  title: string;
  avColor: string;
  labels: string[];
  email: string;
  location: string;
  company: string;
  last: string;
  lastMeeting: string;
  nextMeeting: string | null;
  aum: string;
  summary: string;
  risk: string;
  riskIdx: number;
  nextReview: string;
  nextDate: { m: string; d: string };
  sources: string[];
  outreach: string;
  outreachIdx: number;
  relationships: string;
  activity: ActivityItem[];
}

export interface TaskItem {
  id: string;
  date: string;
  time: string;
  title: string;
  client: string;
  who?: string;
  type: string;
  status: "done" | "upcoming";
}

export interface VideoItem {
  title: string;
  channel: string;
  dur: string;
  views: string;
  c1: string;
  c2: string;
}

export interface CourseItem {
  title: string;
  provider: string;
  provClass: string;
  kind: string;
  note: string;
  cpd: string;
  match: string;
  url: string;
}

export interface InsightGroup {
  name: string;
  items: string[]; // HTML
}

export interface InsightDay {
  label: string;
  groups: InsightGroup[];
}

export interface Turn {
  name: string;
  side: "you" | "client";
  av: string;
  at: string;
  text: string;
}

export interface CtxTrigger {
  id: string;
  re: RegExp;
  kind: "record" | "gap" | "suggest" | "partner" | "route";
  label: string;
  title: string;
  text: string;
  act?: { t: "profile" | "resource" | "task"; label: string };
}

export interface ClientAlias {
  id: string;
  res: RegExp[];
}
