"""Oracle parser tests: field mapping, location merge, pagination total, malformed input."""
from parsers.oracle_parser import parse_oracle_jobs, parse_oracle_total


def _req(**over):
    r = {
        'Id': '352830',
        'Title': ' Billing Analyst- Netsuite ',
        'PostedDate': '2026-12-29',
        'PrimaryLocation': 'BENGALURU, KARNATAKA, India',
        'secondaryLocations': [],
    }
    r.update(over)
    return r


def _page(*reqs, total=None):
    return {'items': [{'TotalJobsCount': len(reqs) if total is None else total,
                       'requisitionList': list(reqs)}]}


def test_maps_fields():
    (job,) = parse_oracle_jobs(_page(_req()))
    assert job == {
        'id': 'oracle-352830',
        'title': 'Billing Analyst- Netsuite',
        'location': 'BENGALURU, KARNATAKA, India',
        'url': 'https://careers.oracle.com/en/sites/jobsearch/job/352830',
        'posted': '2026-12-29',
        'source': 'Oracle',
    }


def test_secondary_locations_merged_and_deduplicated():
    r = _req(PrimaryLocation='India',
             secondaryLocations=[{'Name': 'BENGALURU, KARNATAKA, India'},
                                 {'Name': 'India'}, {'Name': ''}])
    assert parse_oracle_jobs(_page(r))[0]['location'] == 'India; BENGALURU, KARNATAKA, India'


def test_skips_entries_without_id():
    assert parse_oracle_jobs(_page(_req(Id=''), _req(Id=None))) == []


def test_total_for_pagination():
    assert parse_oracle_total(_page(_req(), total=57)) == 57
    assert parse_oracle_total({}) == 0


def test_empty_and_malformed_input():
    assert parse_oracle_jobs(None) == []
    assert parse_oracle_jobs({}) == []
    assert parse_oracle_jobs({'items': []}) == []
    assert parse_oracle_jobs({'items': [{'TotalJobsCount': 0}]}) == []
