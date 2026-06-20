import { getSession } from "./data";

interface DocDef {
  file: string;
  title: string;
  meta: string;
  body: (name: string) => string; // HTML
}

export const DOCS: Record<string, DocDef> = {
  proposal: {
    file: "Advisory Proposal.docx",
    title: "Advisory Proposal",
    meta: "Prepared by your advisory practice",
    body: (n) =>
      "<h2>Client</h2><p>" +
      n +
      "</p><h2>Overview</h2><p>Following our recent meeting, this proposal sets out a protection and planning approach tailored to " +
      n +
      "&#39;s circumstances and goals.</p><h2>Recommendations</h2><ul><li>Family protection and an education plan for the new dependant.</li><li>Key-man cover to protect the business.</li><li>A risk-profiled investment of idle savings.</li><li>An estate plan arranged with a partner firm.</li></ul><h2>Next steps</h2><p>On acceptance we will prepare illustrations, gather the required documents, and schedule a follow-up to finalise the plan.</p>",
  },
  factfind: {
    file: "Fact-find form.docx",
    title: "Client Fact-Find",
    meta: "Confidential",
    body: (n) =>
      "<h2>Personal details</h2><p>Name: " +
      n +
      "</p><p>Dependants, income, and existing cover were captured during the meeting.</p><h2>Goals</h2><ul><li>Protect the family and fund education.</li><li>Secure the business against key-person risk.</li><li>Grow idle savings appropriately.</li></ul><h2>Attitude to risk</h2><p>Balanced. Comfortable with measured exposure for long-term growth.</p>",
  },
  gap: {
    file: "Protection Gap Analysis.docx",
    title: "Protection Gap Analysis",
    meta: "Analysis summary",
    body: (n) =>
      "<h2>Summary</h2><p>" +
      n +
      " currently holds only an employer medical card, leaving both the family and the business exposed.</p><h2>Identified gaps</h2><ul><li>No dependant or life cover.</li><li>No key-man protection for the business.</li><li>No education funding in place.</li></ul><h2>Estimated need</h2><p>Cover should track income, liabilities, and the education timeline, and be reviewed annually.</p>",
  },
  education: {
    file: "Education Plan Illustration.docx",
    title: "Education Plan Illustration",
    meta: "Illustration",
    body: (n) =>
      "<h2>Objective</h2><p>Fund tertiary education for " +
      n +
      "&#39;s children within the expected timeline.</p><h2>Approach</h2><p>A structured savings plan supplemented by a portion of redirected idle savings, reviewed as each goal approaches.</p><h2>Projection</h2><p>Current savings cover roughly a third of the estimated cost; the plan closes the remainder over the funding horizon.</p>",
  },
};

export function docPageHTML(key: string, clientId: string): string {
  const doc = DOCS[key] || DOCS.proposal;
  const n = getSession(clientId).title;
  return (
    '<div class="doc-page"><h1>' +
    doc.title +
    '</h1><div class="doc-meta">' +
    doc.meta +
    " &middot; " +
    n +
    "</div>" +
    doc.body(n) +
    "</div>"
  );
}

export function uploadedPageHTML(filename: string): string {
  return (
    '<div class="doc-page"><h1>' +
    filename.replace(/\.docx$/i, "") +
    '</h1><div class="doc-meta">Loaded into canvas</div><p>This document is now attached to the client and loaded into the canvas. Full content rendering and two-way sync arrive with the Google Drive integration.</p><p>For now the canvas confirms the file is attached and ready to work with.</p></div>'
  );
}
