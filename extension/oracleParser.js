// oracleParser.js — parses the Oracle HCM Recruiting Cloud recruitingCEJobRequisitions JSON
// (careers.oracle.com is a front end for it). The request already carries the
// India / "0 to 2+ years" / Employee facets, so no further filtering happens here.
// Mirrors parsers/oracle_parser.py.

function location(req) {
  const names = [req.PrimaryLocation || ""];
  for (const s of req.secondaryLocations || []) names.push(s.Name || "");
  const out = [];
  for (const n of names.map((x) => x.trim())) {
    if (n && !out.includes(n)) out.push(n);
  }
  return out.join("; ");
}

function firstItem(data) {
  const items = (data && Array.isArray(data.items)) ? data.items : [];
  return items[0] || {};
}

export function parseOracleTotal(data) {
  return firstItem(data).TotalJobsCount || 0;
}

export function parseOracleJobs(data) {
  const reqs = firstItem(data).requisitionList || [];
  const jobs = [];
  for (const r of reqs) {
    const rid = String(r.Id || "").trim();
    if (!rid) continue;
    jobs.push({
      id:       `oracle-${rid}`,
      title:    (r.Title || "").trim(),
      location: location(r),
      url:      `https://careers.oracle.com/en/sites/jobsearch/job/${rid}`,
      posted:   r.PostedDate || "",
      source:   "Oracle",
    });
  }
  return jobs;
}
