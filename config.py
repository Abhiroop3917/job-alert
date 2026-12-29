import os

# ntfy.sh topic — set this as a GitHub Secret named NTFY_TOPIC
# Never hardcode it here if the repo is public
NTFY_TOPIC         = os.environ.get("NTFY_TOPIC", "")
GMAIL_ADDRESS      = os.environ.get("GMAIL_ADDRESS", "")
GMAIL_APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD", "")

# Keywords to match (case-insensitive substring match on job title)
# Empty list = match all jobs
KEYWORDS  = []  # URLs already handle filtering
LOCATIONS = []  # URLs already handle filtering

# Job source URLs
GOOGLE_URL    = "https://www.google.com/about/careers/applications/jobs/results?target_level=EARLY&employment_type=FULL_TIME&sort_by=date&location=India"
SERVICENOW_URL = "https://careers.servicenow.com/jobs/xml/?rss=true"
APPLE_URL     = "https://jobs.apple.com/en-in/search?sort=newest&location=india-INDC&key=Ai&lang=english-us-en_US"
DELOITTE_URL  = "https://southasiacareers.deloitte.com/search/?q=&title=Developer&sortColumn=referencedate&sortDirection=desc&searchby=location"
IBM_ENABLED   = True
MICROSOFT_URL = (
    "https://apply.careers.microsoft.com/careers"
    "?start=0&location=India&sort_by=recent"
    "&filter_include_remote=1&filter_seniority=Entry"
)
AMAZON_URL    = (
    "https://amazon.jobs/en/search.json?result_limit=100&sort=recent"
    "&category[]=software-development&category[]=data-science"
    "&category[]=fulfillment-warehouse-associate"
    "&category[]=machine-learning-science&category[]=systems-quality-security-engineering"
    "&category[]=operations-it-support-engineering&category[]=business-merchant-development"
    "&category[]=project-program-product-management-technical&category[]=business-intelligence"
    "&industry_experience=less_than_1_year&country=IND"
)
META_PAGE_URL = (
    "https://www.metacareers.com/jobsearch/?sort_by_new=true"
    "&offices[0]=Mumbai%2C%20India&offices[1]=Gurgaon%2C%20India"
    "&offices[2]=Bangalore%2C%20India&offices[3]=Hyderabad%2C%20India"
    "&offices[4]=New%20Delhi%2C%20India&roles[0]=Full%20time%20employment"
)
# Salesforce publishes all jobs as one static JSON feed; the careers page filters it
# client-side (?country=India). The parser keeps India jobs and applies no experience filter.
SALESFORCE_URL = "https://a.sfdcstatic.com/digital/xsf/careers/prod/jobs_2.json"
# Oracle Careers is a front end for Oracle HCM Recruiting Cloud. This is the REST call the
# page makes (careers.oracle.com itself does not proxy /hcmRestApi, so use the pod host).
# Facets mirror the careers link: location India (300000000106947), Years = "0 to 2+ years",
# Job Type = Employee. {offset} is filled in per page.
ORACLE_URL = (
    "https://eeho.fa.us2.oraclecloud.com/hcmRestApi/resources/latest/recruitingCEJobRequisitions"
    "?onlyData=true&expand=requisitionList.secondaryLocations"
    "&finder=findReqs;siteNumber=CX_45001,limit=25,offset={offset},"
    "locationId=300000000106947,selectedLocationsFacet=300000000106947,"
    "selectedFlexFieldsFacets=%22AttributeChar6%7C0+to+2%2B+years%7C%7CAttributeChar4%7CEmployee%22"
)
NVIDIA_URL = (
    "https://jobs.nvidia.com/api/pcsx/search"
    "?domain=nvidia.com&query=&location=India&start=0&num_rec=100"
    "&sort_by=timestamp&filter_include_remote=1"
    "&filter_job_category=engineering&filter_job_type=regular+employee"
    "&filter_time_type=full+time"
)
