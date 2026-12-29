import datetime
import re

from parsers.experience_level import is_my_experience_level


def _fnv1a(text):
    """32-bit FNV-1a of the UTF-8 bytes, as 8 hex chars (mirrors extension/salesforceParser.js)."""
    h = 0x811C9DC5
    for b in text.encode('utf-8'):
        h ^= b
        h = (h * 0x01000193) & 0xFFFFFFFF
    return f'{h:08x}'


def _fingerprint(title, locations, description):
    """Short hash of the parts of a posting a human would care about.

    It is baked into the job id, so an edited posting gets a new id and is
    alerted again as if it were a new job.
    """
    desc = re.sub(r'\s+', ' ', description or '').strip()
    return _fnv1a('\x1f'.join([title, ','.join(locations), desc]))


def parse_salesforce_jobs(data, today=None, experience_filter=True):
    """Parse the Salesforce careers feed (a.sfdcstatic.com/.../prod/jobs_2.json).

    Keeps India jobs only. Matches the structured `Countries` field, not the
    location text ("Indiana" contains "India"). The feed has no experience
    field, so jobs are filtered to the 0-2 year level from the title and
    description (see parsers/experience_level.py), erring towards inclusion.
    """
    today = today or datetime.date.today().isoformat()
    entries = (data or {}).get('Report_Entry', [])
    jobs = []
    for e in entries:
        if 'India' not in (e.get('Countries') or []):
            continue
        ref = str(e.get('Job_Requisition_Ref_ID') or '').strip()
        url = e.get('External_Job_Posting_Site') or ''
        if not ref or not url:
            continue
        end = e.get('External_Job_Posting_End_Date') or ''
        if end and end < today:
            continue
        title = (e.get('Job_Posting_Title') or '').strip()
        if experience_filter and not is_my_experience_level(title, e.get('Job_Description')):
            continue
        locations = e.get('Locations') or []
        location = ', '.join(locations) or e.get('Job_Requisition_Primary_Location') or ''
        fp = _fingerprint(title, locations, e.get('Job_Description'))
        jobs.append({
            'id':       f'salesforce-{ref}-{fp}',
            'title':    title,
            'location': location,
            'url':      url,
            'posted':   e.get('External_Job_Posting_Start_Date') or '',
            'source':   'Salesforce',
        })
    return jobs
