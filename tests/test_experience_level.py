"""Experience-level filter tests (0-2 year level, errs towards including)."""
import pytest
from parsers.experience_level import classify, is_my_experience_level, required_years


def desc(*lines):
    return ''.join(f'<li>{l}</li>' for l in lines)


# --- levels the user asked for must pass -----------------------------------

@pytest.mark.parametrize('line', [
    '1+ years of experience in support',
    '+1 years of experience',
    '1 year of experience',
    '2 years of experience',
    '2+ years hands-on Salesforce delivery',
    '+2 years in Salesforce Ecosystem.',
    '0-2 years of experience',
    '1-3 years of experience',          # range: lower bound counts
    '2 to 4 years of experience',
    '1.5 years of relevant experience',
    'one year of experience',
    'two (2) years of experience',
    '2 yrs experience',
    '18 months of experience',
    'No prior experience required',
    'Fresh graduates welcome',
])
def test_within_level_is_included(line):
    assert is_my_experience_level('Software Engineer', desc(line)), line


def test_no_years_stated_is_included():
    assert classify('Software Engineer', desc('Build things', 'Work with a team')) == (True, 'no years stated')
    assert classify('Software Engineer', '')[0] is True
    assert classify('Software Engineer', None)[0] is True


# --- over the level must be excluded ---------------------------------------

@pytest.mark.parametrize('line', [
    '3+ years of relevant experience',
    '3 years of experience',
    '3-5 years of experience',
    '5-8 years of Salesforce delivery experience',
    '10+ years of enterprise sales',
    'At least 10 years of software sales',
    'Minimum of 5 years of experience working with Salesforce',
    'three years of experience',
    '36 months of experience',
    '9\u201314 years CRM/enterprise software',   # en dash
])
def test_over_level_is_excluded(line):
    assert not is_my_experience_level('Software Engineer', desc(line)), line


def test_html_entity_plus_is_decoded():
    # Salesforce writes "10+" as "10&#43;" - this used to read as "no requirement".
    assert not is_my_experience_level('Account Executive', desc('10&#43; years of experience carrying quota'))


def test_strictest_requirement_is_reported_but_senior_titles_decide_mixed_postings():
    d = desc('2+ years hands-on Salesforce delivery', '7+ years as a Lead Developer overall')
    assert required_years(d) == 7
    assert classify('Developer', d)[0] is True               # mixed, non-senior title: include
    assert classify('Senior Developer', d)[0] is False       # mixed, senior title: exclude


# --- things that must NOT be read as a requirement --------------------------

def test_four_year_degree_is_not_experience():
    assert is_my_experience_level('Software Engineer', desc('A 4-year degree in Computer Science'))


def test_bare_months_timeline_is_not_experience():
    assert is_my_experience_level('Software Engineer', desc('Expected to gain certifications within the first 30 months'))


def test_nice_to_have_years_ignored():
    assert is_my_experience_level('Software Engineer', desc('2 years of experience', '5+ years of Java is a plus'))


def test_preferably_does_not_hide_a_requirement():
    # "preferably" qualifies the domain, not the years.
    assert not is_my_experience_level('Account Executive', desc('10+ years of experience in sales, preferably in SaaS'))


def test_years_in_separate_blocks_do_not_merge():
    assert required_years('<p>2</p><p>years</p>') is None


# --- title rules ------------------------------------------------------------

@pytest.mark.parametrize('title', [
    'Summer 2027 Intern- Technical Support', 'Graduate Engineer', 'Junior Technical Support Engineer',
    'Software Engineer Trainee', 'Fresher - Support', 'Early Career Analyst',
])
def test_entry_level_title_included_even_with_years(title):
    assert classify(title, desc('5 years of experience'))[0] is True


@pytest.mark.parametrize('title', [
    'Director, Technical Consulting', 'Senior Manager, Technical Consulting', 'Principal Engineer',
    'VP, Engineering', 'RVP, Sales', 'Head of Sales', 'Sr. Manager, Support', 'Distinguished Engineer',
])
def test_top_senior_title_without_years_is_excluded(title):
    ok, reason = classify(title, desc('Own the roadmap'))
    assert ok is False and 'senior title' in reason


@pytest.mark.parametrize('title', ['Technical Architect', 'Lead Developer', 'Senior Engineer', 'Staff Accountant', 'Sales Lead Generation Specialist'])
def test_ambiguous_title_without_years_is_included(title):
    # When in doubt include: a missed job costs far more than an extra alert.
    assert classify(title, desc('Own the roadmap'))[0] is True


def test_stated_low_years_beats_senior_title():
    # explicit evidence of a low requirement wins over a title guess
    assert classify('Senior Technical Consultant', desc('2 years of experience'))[0] is True


def test_manager_alone_is_not_treated_as_senior():
    assert classify('Customer Success Manager', desc('Help customers succeed'))[0] is True


def test_reason_strings():
    assert classify('Engineer', desc('2 years of experience'))[1] == 'asks 2 yrs (within 2)'
    assert classify('Engineer', desc('6+ years of experience'))[1] == 'asks 6 yrs (over 2)'


# --- gaps found by auditing the whole feed ----------------------------------

def test_bracketed_plus_is_a_requirement():
    assert not is_my_experience_level('Engineer', desc('[8+] years of experience in enterprise sales'))


def test_plus_word_is_a_requirement():
    assert not is_my_experience_level('Engineer', desc('5 plus years of experience'))


@pytest.mark.parametrize('line', [
    "You've completed a Bachelor's degree within the past three years",
    'Employees within 3 years of joining as new graduates have no prior IT experience',
    'In the first 3 years you will rotate across teams',
    'Graduated 4 years ago',
])
def test_timelines_are_not_requirements(line):
    assert classify('Sales Development Representative', desc(line)) == (True, 'no years stated')


def test_years_under_preferred_heading_are_not_requirements():
    d = '<h3>Required Qualifications</h3>' + desc('1+ years of experience') + \
        '<h3>Preferred Qualifications</h3>' + desc('8+ years of experience in sales')
    assert classify('Account Executive', d) == (True, 'asks 1 yrs (within 2)')


def test_even_better_if_heading_is_preferred():
    d = '<p>Even Better If...</p>' + desc('10+ years of experience')
    assert classify('Account Executive', d) == (True, 'no years stated')


def test_required_heading_after_preferred_resumes_requirements():
    d = ('<p>Preferred Qualifications</p>' + desc('2 years of experience') +
         '<p>Required Qualifications</p>' + desc('6+ years of experience'))
    assert classify('Engineer', d)[0] is False


def test_mixed_levels_in_one_posting_are_included():
    d = desc('2+ years of experience for MTS, 5+ years for SMTS, in Security Engineering')
    ok, reason = classify('Software Security Engineer', d)
    assert ok is True and 'mixed' in reason


def test_mixed_requirements_with_senior_title_are_excluded():
    d = desc('2+ years hands-on Salesforce delivery', '7+ years as a Lead Developer overall')
    assert classify('Senior Technical Consultant', d)[0] is False
    assert classify('Director, Sales', d)[0] is False
    assert classify('Customer Success Manager', d)[0] is False


def test_all_high_requirements_are_excluded_even_with_two_figures():
    assert classify('Account Executive', desc('3-5 years of B2B SaaS sales', '5+ years in enterprise'))[0] is False
