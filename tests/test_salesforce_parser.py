"""Salesforce parser tests.
Covers: India-only filtering (structured Countries, not text), field mapping,
no experience filtering, expired postings, and change detection via the id.
"""
from parsers.salesforce_parser import parse_salesforce_jobs

TODAY = '2026-12-29'


def _entry(**over):
    e = {
        'Job_Requisition_Ref_ID': 'JR100',
        'Job_Posting_Title': 'Software Engineer',
        'Job_Requisition_Primary_Location': 'India - Hyderabad',
        'Locations': ['Hyderabad'],
        'Countries': ['India'],
        'External_Job_Posting_Site': 'https://salesforce.wd12.myworkdayjobs.com/External_Career_Site/job/India---Hyderabad/Software-Engineer_JR100',
        'External_Job_Posting_Start_Date': '2026-12-28',
        'Job_Description': '<p>Do things.</p>',
    }
    e.update(over)
    return e


def _parse(*entries):
    return parse_salesforce_jobs({'Report_Entry': list(entries)}, today=TODAY)


def test_maps_fields():
    (job,) = _parse(_entry())
    assert job['id'].startswith('salesforce-JR100-')
    assert job['title'] == 'Software Engineer'
    assert job['location'] == 'Hyderabad'
    assert job['url'].endswith('Software-Engineer_JR100')
    assert job['posted'] == '2026-12-28'
    assert job['source'] == 'Salesforce'


def test_india_only_uses_countries_not_location_text():
    us = _entry(Job_Requisition_Ref_ID='JR1', Countries=['United States'],
                Locations=['Indianapolis'], Job_Requisition_Primary_Location='Indiana - Indianapolis')
    jp = _entry(Job_Requisition_Ref_ID='JR2', Countries=['Japan'], Locations=['Remote - Japan'])
    assert _parse(us, jp, _entry()) != []
    assert [j['id'].split('-')[1] for j in _parse(us, jp, _entry())] == ['JR100']


def test_no_experience_filter_senior_and_year_requirements_kept():
    senior = _entry(Job_Requisition_Ref_ID='JR7', Job_Posting_Title='Director, Technical Consulting',
                    Job_Description='<p>10&#43; years of experience</p>')
    assert len(_parse(senior)) == 1


def test_expired_posting_skipped_but_future_end_date_kept():
    expired = _entry(Job_Requisition_Ref_ID='JR8', External_Job_Posting_End_Date='2026-12-01')
    open_ = _entry(Job_Requisition_Ref_ID='JR9', External_Job_Posting_End_Date='2027-01-15')
    assert [j['id'].split('-')[1] for j in _parse(expired, open_)] == ['JR9']


def test_skips_entries_without_id_or_url():
    assert _parse(_entry(Job_Requisition_Ref_ID=''), _entry(External_Job_Posting_Site='')) == []


def test_id_is_stable_when_nothing_changes():
    assert _parse(_entry())[0]['id'] == _parse(_entry())[0]['id']


def test_id_changes_when_description_title_or_location_changes():
    base = _parse(_entry())[0]['id']
    assert _parse(_entry(Job_Description='<p>Do other things.</p>'))[0]['id'] != base
    assert _parse(_entry(Job_Posting_Title='Senior Software Engineer'))[0]['id'] != base
    assert _parse(_entry(Locations=['Bangalore']))[0]['id'] != base


def test_whitespace_only_description_change_does_not_alert():
    a = _parse(_entry(Job_Description='<p>Do   things.</p>\n'))[0]['id']
    b = _parse(_entry(Job_Description='<p>Do things.</p>'))[0]['id']
    assert a == b


def test_empty_and_malformed_input():
    assert parse_salesforce_jobs(None) == []
    assert parse_salesforce_jobs({}) == []
    assert parse_salesforce_jobs({'Report_Entry': []}) == []
