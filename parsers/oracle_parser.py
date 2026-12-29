def _location(req):
    """Primary location plus any secondary locations, de-duplicated, in order."""
    names = [req.get('PrimaryLocation') or '']
    names += [s.get('Name') or '' for s in req.get('secondaryLocations') or []]
    seen, out = set(), []
    for n in names:
        n = n.strip()
        if n and n not in seen:
            seen.add(n)
            out.append(n)
    return '; '.join(out)


def _first_item(data):
    items = (data or {}).get('items') or []
    return items[0] if items else {}


def parse_oracle_total(data):
    """TotalJobsCount reported by the Oracle HCM search (for pagination)."""
    return _first_item(data).get('TotalJobsCount') or 0


def parse_oracle_jobs(data):
    """Parse Oracle Careers (Oracle HCM Recruiting Cloud) recruitingCEJobRequisitions JSON.

    The request already carries the India / "0 to 2+ years" / Employee facets
    (see config.ORACLE_URL), so no further filtering is done here.
    """
    reqs = _first_item(data).get('requisitionList') or []
    jobs = []
    for r in reqs:
        rid = str(r.get('Id') or '').strip()
        if not rid:
            continue
        jobs.append({
            'id':       f'oracle-{rid}',
            'title':    (r.get('Title') or '').strip(),
            'location': _location(r),
            'url':      f'https://careers.oracle.com/en/sites/jobsearch/job/{rid}',
            'posted':   r.get('PostedDate') or '',
            'source':   'Oracle',
        })
    return jobs
