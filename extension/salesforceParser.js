// salesforceParser.js — parses the Salesforce careers feed (a.sfdcstatic.com/.../prod/jobs_2.json).
// Keeps India jobs only (structured `Countries` field; "Indiana" must not match).
// The feed has no experience field, so jobs are filtered to the 0-2 year level from the
// title and description (see experienceLevel.js), erring towards inclusion.

import { isMyExperienceLevel } from "./experienceLevel.js";

// 32-bit FNV-1a of the UTF-8 bytes, as 8 hex chars (mirrors parsers/salesforce_parser.py).
function fnv1a(text) {
  let h = 0x811c9dc5;
  for (const b of new TextEncoder().encode(text)) {
    h ^= b;
    h = Math.imul(h, 0x01000193) >>> 0;
  }
  return h.toString(16).padStart(8, "0");
}

// Baked into the job id, so an edited posting gets a new id and alerts again.
function fingerprint(title, locations, description) {
  const desc = (description || "").replace(/\s+/g, " ").trim();
  return fnv1a([title, locations.join(","), desc].join("\x1f"));
}

export function parseSalesforceJobs(data, today = new Date().toISOString().slice(0, 10)) {
  const entries = (data && Array.isArray(data.Report_Entry)) ? data.Report_Entry : [];
  const jobs = [];
  for (const e of entries) {
    if (!(e.Countries || []).includes("India")) continue;
    const ref = String(e.Job_Requisition_Ref_ID || "").trim();
    const url = e.External_Job_Posting_Site || "";
    if (!ref || !url) continue;
    const end = e.External_Job_Posting_End_Date || "";
    if (end && end < today) continue;
    const title = (e.Job_Posting_Title || "").trim();
    if (!isMyExperienceLevel(title, e.Job_Description)) continue;
    const locations = e.Locations || [];
    jobs.push({
      id:       `salesforce-${ref}-${fingerprint(title, locations, e.Job_Description)}`,
      title,
      location: locations.join(", ") || e.Job_Requisition_Primary_Location || "",
      url,
      posted:   e.External_Job_Posting_Start_Date || "",
      source:   "Salesforce",
    });
  }
  return jobs;
}
