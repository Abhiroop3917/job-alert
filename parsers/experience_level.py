"""Experience-level filter for jobs that have no structured experience field.

Built to avoid MISSING jobs at a 0-2 year level, so every ambiguous case is
resolved by INCLUDING the job (an extra alert is cheap, a missed job is not).

Decision order (first match wins):
  1. Entry-level title (intern, graduate, trainee, junior, fresher, ...) -> include.
  2. No year requirement stated:
       - unambiguously top-level title (director, VP, principal, head of,
         senior manager, ...) -> exclude
       - anything else -> include
  3. Strictest stated requirement <= MAX_YEARS -> include.
  4. Mixed postings (a low AND a high figure, e.g. "2+ years for MTS, 5+ years
     for SMTS"): include unless the title itself is senior.
  5. Every requirement is above MAX_YEARS -> exclude.

What counts as a requirement: "N years" / "N+ years" / "N-M years" (lower bound
counts) / "[8+] years" / words ("two years") / "N months of experience".
What does not: lines that say "a plus"/"nice to have", anything under a
"Preferred" / "Even Better If..." heading, and timelines such as "within the
past three years" or "within 3 years of joining".

Mirrored by extension/experienceLevel.js - keep the two in sync.
"""
import html
import re

MAX_YEARS = 2

_NUM = (r'(\d+(?:\.\d+)?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|'
        r'twelve|thirteen|fourteen|fifteen|twenty)')
_WORDS = {
    'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7,
    'eight': 8, 'nine': 9, 'ten': 10, 'eleven': 11, 'twelve': 12, 'thirteen': 13,
    'fourteen': 14, 'fifteen': 15, 'twenty': 20,
}
# "5 years", "5+ years", "+2 years", "[8+] years", "5 plus years", "3-5 years",
# "9-14 years", "two (2) years", "5 yrs"
_PLUS = r'(?:\+|plus)?\s*[\])]?\s*'
_YEARS_RE = re.compile(
    rf'(?<![\w.]){_NUM}(?:\s*\(\d+\))?\s*{_PLUS}'
    rf'(?:(?:-|\u2013|\u2014|to)\s*{_NUM}\s*{_PLUS})?(?:years?|yrs?)\b',
    re.IGNORECASE,
)
# "24 months of experience" (a bare "3 months" is usually a timeline, so require "experience")
_MONTHS_RE = re.compile(
    r'(?<![\w.])(\d+)\s*\+?\s*months?\s+(?:of\s+)?(?:(?:relevant|prior|work|professional)\s+)*experience',
    re.IGNORECASE,
)
# A year figure in a "nice to have" line is not a requirement.
_OPTIONAL_RE = re.compile(
    r'a plus\b|nice[- ]to[- ]have|\bbonus\b|good to have|would be (?:an? )?(?:advantage|plus)|\bdesirable\b',
    re.IGNORECASE,
)
# Timelines, not requirements: "within the past three years", "within 3 years of joining",
# "in the first 2 years", "3 years ago".
_TIMELINE_BEFORE_RE = re.compile(
    r'\b(?:past|last|previous|next|first|within|following|coming)\b(?:\s+\w+){0,2}\s*$', re.IGNORECASE)
_TIMELINE_AFTER_RE = re.compile(r'^\s*(?:ago\b|of joining|after (?:joining|graduat))', re.IGNORECASE)

# Section headings. Years listed under a "preferred" heading are not requirements.
_PREFERRED_HEAD_RE = re.compile(
    r'^\W*(?:preferred|desired|nice[- ]to[- ]have|bonus|even better|additional (?:qualifications|skills)|'
    r'good to have|extra credit)\b', re.IGNORECASE)
_REQUIRED_HEAD_RE = re.compile(
    r'^\W*(?:required|basic|minimum|requirements?|qualifications?|responsibilit|what you|who you|about|'
    r'benefits|you will|the role|your impact|the team|key|skills|perks|compensation)', re.IGNORECASE)
_HEAD_MAX_LEN = 60

_ENTRY_TITLE_RE = re.compile(
    r'\b(?:interns?|internships?|graduates?|new[- ]grads?|trainees?|apprentices?|apprenticeships?|'
    r'freshers?|entry[- ]level|early[- ]career|junior|jr)\b',
    re.IGNORECASE,
)
# Titles that are senior beyond doubt - used when NO years are stated.
_TOP_SENIOR_TITLE_RE = re.compile(
    r'\b(?:directors?|vice president|[rsea]?vp|head of|principal|distinguished|chief|fellow|'
    r'managing director)\b|\b(?:senior|sr\.?)\s+(?:manager|director)\b',
    re.IGNORECASE,
)
# Broader list (includes everything above) - decides whether a mixed posting is still worth including.
_ANY_SENIOR_TITLE_RE = re.compile(
    r'\b(?:senior|sr|lead|staff|architects?|managers?)\b', re.IGNORECASE)


def _clean(markup):
    """HTML -> plain text, one block element per line, entities decoded (&#43; -> +)."""
    text = re.sub(r'(?i)</(?:p|li|ul|ol|h[1-6]|div|tr|td)>|<br\s*/?>', '\n', markup or '')
    text = re.sub(r'<[^>]+>', ' ', text)
    return html.unescape(text)


def _to_number(token):
    t = token.lower()
    return float(_WORDS[t]) if t in _WORDS else float(t)


def _is_heading(line):
    return len(line) <= _HEAD_MAX_LEN and not _YEARS_RE.search(line)


def year_mentions(description):
    """Every year requirement in the description (lower bound of ranges)."""
    found = []
    in_preferred = False
    for raw in _clean(description).split('\n'):
        line = raw.strip()
        if not line:
            continue
        if _is_heading(line):
            if _PREFERRED_HEAD_RE.match(line):
                in_preferred = True
                continue
            if _REQUIRED_HEAD_RE.match(line):
                in_preferred = False
        if in_preferred or _OPTIONAL_RE.search(line):
            continue
        for m in _YEARS_RE.finditer(line):
            if _TIMELINE_BEFORE_RE.search(line[:m.start()][-40:]) or _TIMELINE_AFTER_RE.match(line[m.end():m.end() + 25]):
                continue
            found.append(_to_number(m.group(1)))
        found += [int(m.group(1)) / 12 for m in _MONTHS_RE.finditer(line)]
    return found


def required_years(description):
    """Strictest year requirement in the description, or None if it states none."""
    found = year_mentions(description)
    return max(found) if found else None


def _shown(n):
    return int(n) if n == int(n) else round(n, 1)


def classify(title, description):
    """Return (include: bool, reason: str)."""
    title = title or ''
    if _ENTRY_TITLE_RE.search(title):
        return True, 'entry-level title'
    found = year_mentions(description)
    if not found:
        if _TOP_SENIOR_TITLE_RE.search(title):
            return False, 'no years stated, senior title'
        return True, 'no years stated'
    lo, hi = min(found), max(found)
    if hi <= MAX_YEARS:
        return True, f'asks {_shown(hi)} yrs (within {MAX_YEARS})'
    if lo <= MAX_YEARS and not (_ANY_SENIOR_TITLE_RE.search(title) or _TOP_SENIOR_TITLE_RE.search(title)):
        return True, f'mixed requirements {_shown(lo)}-{_shown(hi)} yrs (check)'
    return False, f'asks {_shown(hi)} yrs (over {MAX_YEARS})'


def is_my_experience_level(title, description):
    return classify(title, description)[0]
