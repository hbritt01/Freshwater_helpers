import re
from ddgs import DDGS
import gspread
from oauth2client.service_account import ServiceAccountCredentials

# === State Definitions ===
states = {
    'AL': 'Alabama', 'AK': 'Alaska', 'AZ': 'Arizona', 'AR': 'Arkansas', 'CA': 'California',
    'CO': 'Colorado', 'CT': 'Connecticut', 'DE': 'Delaware', 'FL': 'Florida', 'GA': 'Georgia',
    'HI': 'Hawaii', 'ID': 'Idaho', 'IL': 'Illinois', 'IN': 'Indiana', 'IA': 'Iowa',
    'KS': 'Kansas', 'KY': 'Kentucky', 'LA': 'Louisiana', 'ME': 'Maine', 'MD': 'Maryland',
    'MA': 'Massachusetts', 'MI': 'Michigan', 'MN': 'Minnesota', 'MS': 'Mississippi', 'MO': 'Missouri',
    'MT': 'Montana', 'NE': 'Nebraska', 'NV': 'Nevada', 'NH': 'New Hampshire', 'NJ': 'New Jersey',
    'NM': 'New Mexico', 'NY': 'New York', 'NC': 'North Carolina', 'ND': 'North Dakota', 'OH': 'Ohio',
    'OK': 'Oklahoma', 'OR': 'Oregon', 'PA': 'Pennsylvania', 'RI': 'Rhode Island', 'SC': 'South Carolina',
    'SD': 'South Dakota', 'TN': 'Tennessee', 'TX': 'Texas', 'UT': 'Utah', 'VT': 'Vermont',
    'VA': 'Virginia', 'WA': 'Washington', 'WV': 'West Virginia', 'WI': 'Wisconsin', 'WY': 'Wyoming',
    'DC': 'Washington DC', 'D.C.': 'Washington D.C.', 'CA': 'San Francisco', 'IL': 'Chicago', 'PA': 'Philadelphia',
    'NC': 'Wilmington', 'MD': 'Baltimore'
}

city_state_pattern = re.compile(r'\b([A-Za-z\s]+),\s*(' + '|'.join(states.keys()) + r')\b', re.IGNORECASE)

# === Functions ===

def extract_company_location(company_name, snippet_text):
    text = snippet_text.replace('\n', ' ').strip()
    
    # Pattern: company name followed by optional comma, then city, then state abbreviation
    pattern = re.compile(
        re.escape(company_name) + r'\s*,?\s*([A-Za-z\s]+),?\s*(' + '|'.join(states.keys()) + r')\b',
        re.IGNORECASE
    )
    
    match = pattern.search(text)
    if match:
        city = match.group(1).strip()
        state_abbr = match.group(2).upper()
        return city, state_abbr
    
    # Fallback: search for any city,state pattern anywhere in text
    city_state_match = city_state_pattern.search(text)
    if city_state_match:
        city = city_state_match.group(1).strip()
        state_abbr = city_state_match.group(2).upper()
        return city, state_abbr
    
    return None, "Unknown"

def find_state_precise(text):
    text = re.sub(r'[^\w\s,]', '', text)  # Remove punctuation
    words = set(text.split())

    # Match full state name
    for full_name in states.values():
        if full_name in text:
            return [abbr for abbr, name in states.items() if name == full_name][0]

    # Match abbreviation
    for abbr in states.keys():
        if abbr in ['IN', 'OR']:
            if abbr in words and abbr.isupper():
                return abbr
        else:
            if abbr in words:
                return abbr

    return "Unknown"

def find_state_in_company_name(company_name):
    for abbr, full_name in states.items():
        pattern_abbr = re.compile(r'\b' + abbr + r'\b', re.IGNORECASE)
        pattern_full = re.compile(r'\b' + re.escape(full_name) + r'\b', re.IGNORECASE)
        if pattern_abbr.search(company_name) or pattern_full.search(company_name):
            return abbr
    return None

# === Google Sheets Setup ===

scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
creds = ServiceAccountCredentials.from_json_keyfile_name("awesome-pivot-466021-p7-0c16680e392c.json", scope)
client = gspread.authorize(creds)

sheet = client.open("2c2i_invites_cleaned (current final)").worksheet("Company_States (unknown)")
companies_data = sheet.get_all_values()[1:]  # Skip header

ddgs = DDGS()
manual_lookups = []

# We'll keep track of states to write back to column D (index 3)
states_to_write = []

for idx, row in enumerate(companies_data, start=2):  # start=2 because row 1 is header
    if len(row) < 3:
        states_to_write.append(["Unknown"])  # If incomplete, mark unknown
        continue
    company = row[0].strip()
    first_name = row[1].strip()
    last_name = row[2].strip()
    person = first_name + ' ' + last_name
    if not company or not first_name or not last_name:
        states_to_write.append(["Unknown"])
        continue

    state_found = find_state_in_company_name(company)
    if not state_found:
        search_query = f'"{person}" "{company}" site:linkedin.com/in'
        try:
            search_results = ddgs.text(search_query, max_results=5)
            state_found = "Unknown"
            if search_results:
                for result in search_results:
                    combined_text = (result.get('title', '') + " " + result.get('body', '')).strip()
                    city, candidate_state = extract_company_location(company, combined_text)
                    if candidate_state != "Unknown":
                        state_found = candidate_state
                        break

        except Exception as e:
            print(f"Error searching for {company} ({person}): {e}")
            state_found = "Error"

    print(f"{company} ({person}) -> {state_found}")
    states_to_write.append([state_found])

    if state_found == "Unknown":
        manual_lookups.append((company, person))

# Now update column D (state) starting from row 2
try:
    sheet.update(range_name=f'D2:D{len(states_to_write)+1}', values=states_to_write)
    print("✅ States written to column D.")
except Exception as e:
    print(f"❌ Error writing states to sheet: {e}")

# Optional: Write manual lookups somewhere if you want (same as before)
