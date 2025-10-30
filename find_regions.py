import re
from ddgs import DDGS
import gspread
from oauth2client.service_account import ServiceAccountCredentials

# US states abbreviations and full names for matching
states = {
    'AL':'Alabama', 'AK':'Alaska', 'AZ':'Arizona', 'AR':'Arkansas', 'CA':'California',
    'CO':'Colorado', 'CT':'Connecticut', 'DE':'Delaware', 'FL':'Florida', 'GA':'Georgia',
    'HI':'Hawaii', 'ID':'Idaho', 'IL':'Illinois', 'IN':'Indiana', 'IA':'Iowa',
    'KS':'Kansas', 'KY':'Kentucky', 'LA':'Louisiana', 'ME':'Maine', 'MD':'Maryland',
    'MA':'Massachusetts', 'MI':'Michigan', 'MN':'Minnesota', 'MS':'Mississippi', 'MO':'Missouri',
    'MT':'Montana', 'NE':'Nebraska', 'NV':'Nevada', 'NH':'New Hampshire', 'NJ':'New Jersey',
    'NM':'New Mexico', 'NY':'New York', 'NC':'North Carolina', 'ND':'North Dakota', 'OH':'Ohio',
    'OK':'Oklahoma', 'OR':'Oregon', 'PA':'Pennsylvania', 'RI':'Rhode Island', 'SC':'South Carolina',
    'SD':'South Dakota', 'TN':'Tennessee', 'TX':'Texas', 'UT':'Utah', 'VT':'Vermont',
    'VA':'Virginia', 'WA':'Washington', 'WV':'West Virginia', 'WI':'Wisconsin', 'WY':'Wyoming', 
    'DC' : 'Washington DC', 'D.C.': 'Washington D.C.', 'CA' : 'San Francisco', 'IL' : 'Chicago', 'PA' : 'Philidelphia',
    'NC' : 'Wilmington', 'MD' : 'Baltimore'
}

# Regex to match city,state pattern and state abbreviation
city_state_pattern = re.compile(r'\b([A-Za-z\s]+),\s*(' + '|'.join(states.keys()) + r')\b', re.IGNORECASE)

def find_state_precise(text):
# Normalize text to ignore lowercase 'in', 'or' etc.
    text = re.sub(r'[^\w\s,]', '', text)  # Remove punctuation for clean matching
    words = set(text.split())

    # Check for full state names (most reliable)
    for full_name in states.values():
        if full_name in text:
            return [abbr for abbr, name in states.items() if name == full_name][0]

    # Check for exact match of 2-letter state abbreviation (case-sensitive)
    for abbr in states.keys():
        # Exclude ambiguous matches like 'IN' and 'OR' unless clearly uppercase
        if abbr in ['IN', 'OR']:
            if abbr in words and abbr.isupper():
                return abbr
        else:
            if abbr in words:
                return abbr

    return "Unknown"

def find_state_in_company_name(company_name):
    """First check if company name itself contains a state abbreviation or full state name."""
    # Check for state abbreviation as whole word
    for abbr, full_name in states.items():
        # Look for ' , ST' or ' ST ' or ' ST' at end (to avoid partial words)
        pattern_abbr = re.compile(r'\b' + abbr + r'\b', re.IGNORECASE)
        if pattern_abbr.search(company_name):
            return abbr
        # Also check full state name
        pattern_full = re.compile(r'\b' + re.escape(full_name) + r'\b', re.IGNORECASE)
        if pattern_full.search(company_name):
            return abbr
    return None

# === Google Sheets auth and setup ===

scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
creds = ServiceAccountCredentials.from_json_keyfile_name("awesome-pivot-466021-p7-0c16680e392c.json", scope)
client = gspread.authorize(creds)

sheet = client.open("2c2i_invites_cleaned (current final)").worksheet("CleanedCompanies")
companies_raw = sheet.col_values(1)

ddgs = DDGS()
results = []

for company in companies_raw:
    company = company.strip()
    if not company:
        continue

    # 1) Check company name first
    state_found = find_state_in_company_name(company)
    if state_found:
        print(f"{company} -> {state_found} (from company name)")
    else:
        # 2) Otherwise do search
        print(f"Searching for: {company}")
        try:
            search_results = ddgs.text(company, max_results=3)
            state_found = "Unknown"
            if search_results:
                for result in search_results:
                    combined_text = (result.get('title','') + " " + result.get('body','')).strip()
                    candidate_state = find_state_precise(combined_text)
                    if candidate_state != "Unknown":
                        state_found = candidate_state
                        break
            else:
                print(f"No search results found for {company}")
            print(f"{company} -> {state_found} (from search)")
        except Exception as e:
            print(f"Error searching {company}: {e}")
            state_found = "Error"
    
    results.append((company, state_found))

# Write results back to a worksheet
try:
    try:
        output_sheet = client.open("2c2i_invites_cleaned (current final)").worksheet("Company_States")
    except gspread.WorksheetNotFound:
        output_sheet = client.open("2c2i_invites_cleaned (current final)").add_worksheet(title="Company_States", rows="1000", cols="2")
    
    output_sheet.update('A1', [['Company', 'State']])
    output_sheet.update(f'A2:B{len(results)+1}', results)
    print("Written results back to 'Company_States' worksheet.")
except Exception as e:
    print(f"Error writing results to sheet: {e}")
