import gspread
from dotenv import load_dotenv

# === AUTHENTICATION ===
gc = gspread.service_account(filename=os.getenv("API_KEY_PATH"))

# === PROMPTS ===
sheet_url = input("Enter the Google Sheet URL: ").strip()
worksheet_name = input("Enter the worksheet/tab name: ").strip()
col_name = input("Enter the column header name with location data: ").strip()

# === OPEN SHEET ===
sh = gc.open_by_url(sheet_url)
worksheet = sh.worksheet(worksheet_name)

# State mapping
state_map = {
    "Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR",
    "California": "CA", "Colorado": "CO", "Connecticut": "CT", "Delaware": "DE",
    "Florida": "FL", "Georgia": "GA", "Hawaii": "HI", "Idaho": "ID",
    "Illinois": "IL", "Indiana": "IN", "Iowa": "IA", "Kansas": "KS",
    "Kentucky": "KY", "Louisiana": "LA", "Maine": "ME", "Maryland": "MD",
    "Massachusetts": "MA", "Michigan": "MI", "Minnesota": "MN", "Mississippi": "MS",
    "Missouri": "MO", "Montana": "MT", "Nebraska": "NE", "Nevada": "NV",
    "New Hampshire": "NH", "New Jersey": "NJ", "New Mexico": "NM", "New York": "NY",
    "North Carolina": "NC", "North Dakota": "ND", "Ohio": "OH", "Oklahoma": "OK",
    "Oregon": "OR", "Pennsylvania": "PA", "Rhode Island": "RI", "South Carolina": "SC",
    "South Dakota": "SD", "Tennessee": "TN", "Texas": "TX", "Utah": "UT",
    "Vermont": "VT", "Virginia": "VA", "Washington": "WA", "West Virginia": "WV",
    "Wisconsin": "WI", "Wyoming": "WY", "District of Columbia": "DC"
}

# Find the column index
headers = worksheet.row_values(1)
col_index = headers.index(col_name) + 1  # gspread is 1-based

# Loop through rows and compute state abbreviations
abbreviations = []
for row in worksheet.col_values(col_index)[1:]:  # skip header
    if row:
        parts = row.split(",")
        state = parts[1].strip() if len(parts) > 1 else ""
        abbr = state_map.get(state, "")
        abbreviations.append([abbr])
    else:
        abbreviations.append([""])

# Write abbreviations into the next empty column
new_col_index = len(headers) + 1
worksheet.update_cell(1, new_col_index, "state_abbr")
worksheet.update(
    f"{chr(64+new_col_index)}2:{chr(64+new_col_index)}{len(abbreviations)+1}", 
    abbreviations
)

print("✅ Done! Abbreviations added to your Google Sheet.")
