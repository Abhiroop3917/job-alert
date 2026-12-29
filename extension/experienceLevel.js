// experienceLevel.js — experience-level filter for jobs with no structured experience field.
// Mirror of parsers/experience_level.py — keep the two in sync (see its docstring for the full rules).
//
// Built to avoid MISSING jobs at a 0-2 year level, so every ambiguous case is resolved by
// INCLUDING the job (an extra alert is cheap, a missed job is not).
//
// Decision order (first match wins):
//   1. Entry-level title (intern, graduate, trainee, junior, fresher, ...)      -> include
//   2. No year requirement stated: top-level title (director, VP, ...) -> exclude, else include
//   3. Strictest stated requirement <= MAX_YEARS                                -> include
//   4. Mixed posting (a low AND a high figure) and the title is not senior      -> include
//   5. Every requirement above MAX_YEARS                                        -> exclude

export const MAX_YEARS = 2;

const NUM = "(\\d+(?:\\.\\d+)?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|twenty)";
const WORDS = {
  one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10,
  eleven: 11, twelve: 12, thirteen: 13, fourteen: 14, fifteen: 15, twenty: 20,
};
// "5 years", "5+ years", "+2 years", "[8+] years", "5 plus years", "3-5 years",
// "9-14 years", "two (2) years", "5 yrs"
const PLUS = "(?:\\+|plus)?\\s*[\\])]?\\s*";
const YEARS_SRC =
  `(?<![\\w.])${NUM}(?:\\s*\\(\\d+\\))?\\s*${PLUS}` +
  `(?:(?:-|\\u2013|\\u2014|to)\\s*${NUM}\\s*${PLUS})?(?:years?|yrs?)\\b`;
// "24 months of experience" (a bare "3 months" is usually a timeline, so require "experience")
const MONTHS_RE = /(?<![\w.])(\d+)\s*\+?\s*months?\s+(?:of\s+)?(?:(?:relevant|prior|work|professional)\s+)*experience/gi;
// A year figure in a "nice to have" line is not a requirement.
const OPTIONAL_RE = /a plus\b|nice[- ]to[- ]have|\bbonus\b|good to have|would be (?:an? )?(?:advantage|plus)|\bdesirable\b/i;
// Timelines, not requirements: "within the past three years", "within 3 years of joining", "3 years ago".
const TIMELINE_BEFORE_RE = /\b(?:past|last|previous|next|first|within|following|coming)\b(?:\s+\w+){0,2}\s*$/i;
const TIMELINE_AFTER_RE = /^\s*(?:ago\b|of joining|after (?:joining|graduat))/i;
// Section headings. Years listed under a "preferred" heading are not requirements.
const PREFERRED_HEAD_RE = /^\W*(?:preferred|desired|nice[- ]to[- ]have|bonus|even better|additional (?:qualifications|skills)|good to have|extra credit)\b/i;
const REQUIRED_HEAD_RE = /^\W*(?:required|basic|minimum|requirements?|qualifications?|responsibilit|what you|who you|about|benefits|you will|the role|your impact|the team|key|skills|perks|compensation)/i;
const HEAD_MAX_LEN = 60;

const ENTRY_TITLE_RE = /\b(?:interns?|internships?|graduates?|new[- ]grads?|trainees?|apprentices?|apprenticeships?|freshers?|entry[- ]level|early[- ]career|junior|jr)\b/i;
// Titles that are senior beyond doubt - used when NO years are stated.
const TOP_SENIOR_TITLE_RE = /\b(?:directors?|vice president|[rsea]?vp|head of|principal|distinguished|chief|fellow|managing director)\b|\b(?:senior|sr\.?)\s+(?:manager|director)\b/i;
// Broader list - decides whether a mixed posting is still worth including.
const ANY_SENIOR_TITLE_RE = /\b(?:senior|sr|lead|staff|architects?|managers?)\b/i;

const NAMED_ENTITIES = {
  amp: "&", lt: "<", gt: ">", quot: '"', apos: "'", nbsp: "\u00a0", plus: "+",
  ndash: "\u2013", mdash: "\u2014", rsquo: "\u2019", lsquo: "\u2018", ldquo: "\u201c",
  rdquo: "\u201d", hellip: "\u2026", bull: "\u2022", middot: "\u00b7",
};

// Service workers have no DOM, so decode entities by hand (&#43; -> +).
function decodeEntities(s) {
  return s.replace(/&(?:#(\d+)|#x([0-9a-f]+)|([a-z]+));/gi, (m, dec, hex, name) => {
    if (dec) return String.fromCodePoint(parseInt(dec, 10));
    if (hex) return String.fromCodePoint(parseInt(hex, 16));
    return Object.prototype.hasOwnProperty.call(NAMED_ENTITIES, name.toLowerCase())
      ? NAMED_ENTITIES[name.toLowerCase()] : m;
  });
}

// HTML -> plain text, one block element per line.
function clean(markup) {
  let t = (markup || "").replace(/<\/(?:p|li|ul|ol|h[1-6]|div|tr|td)>|<br\s*\/?>/gi, "\n");
  t = t.replace(/<[^>]+>/g, " ");
  return decodeEntities(t);
}

const toNumber = (token) => {
  const t = token.toLowerCase();
  return Object.prototype.hasOwnProperty.call(WORDS, t) ? WORDS[t] : parseFloat(t);
};

// Fresh regex per use: a shared /g regex keeps lastIndex state between calls.
const yearsRe = () => new RegExp(YEARS_SRC, "gi");
const isHeading = (line) => line.length <= HEAD_MAX_LEN && !new RegExp(YEARS_SRC, "i").test(line);

// Every year requirement in the description (lower bound of ranges).
export function yearMentions(description) {
  const found = [];
  let inPreferred = false;
  for (const raw of clean(description).split("\n")) {
    const line = raw.trim();
    if (!line) continue;
    if (isHeading(line)) {
      if (PREFERRED_HEAD_RE.test(line)) { inPreferred = true; continue; }
      if (REQUIRED_HEAD_RE.test(line)) inPreferred = false;
    }
    if (inPreferred || OPTIONAL_RE.test(line)) continue;
    for (const m of line.matchAll(yearsRe())) {
      const before = line.slice(0, m.index).slice(-40);
      const after = line.slice(m.index + m[0].length, m.index + m[0].length + 25);
      if (TIMELINE_BEFORE_RE.test(before) || TIMELINE_AFTER_RE.test(after)) continue;
      found.push(toNumber(m[1]));
    }
    for (const m of line.matchAll(MONTHS_RE)) found.push(parseInt(m[1], 10) / 12);
  }
  return found;
}

// Strictest year requirement in the description, or null if it states none.
export function requiredYears(description) {
  const found = yearMentions(description);
  return found.length ? Math.max(...found) : null;
}

const shown = (n) => (Number.isInteger(n) ? n : Math.round(n * 10) / 10);

// Returns { include: boolean, reason: string }.
export function classify(title, description) {
  title = title || "";
  if (ENTRY_TITLE_RE.test(title)) return { include: true, reason: "entry-level title" };
  const found = yearMentions(description);
  if (found.length === 0) {
    return TOP_SENIOR_TITLE_RE.test(title)
      ? { include: false, reason: "no years stated, senior title" }
      : { include: true, reason: "no years stated" };
  }
  const lo = Math.min(...found), hi = Math.max(...found);
  if (hi <= MAX_YEARS) return { include: true, reason: `asks ${shown(hi)} yrs (within ${MAX_YEARS})` };
  if (lo <= MAX_YEARS && !(ANY_SENIOR_TITLE_RE.test(title) || TOP_SENIOR_TITLE_RE.test(title))) {
    return { include: true, reason: `mixed requirements ${shown(lo)}-${shown(hi)} yrs (check)` };
  }
  return { include: false, reason: `asks ${shown(hi)} yrs (over ${MAX_YEARS})` };
}

export function isMyExperienceLevel(title, description) {
  return classify(title, description).include;
}
