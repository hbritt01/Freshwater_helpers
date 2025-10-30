#key: 514309133172-q2v6pn2ikgd7en3oulnuvjq3epgmhvt6.apps.googleusercontent.com

import gspread
from oauth2client.service_account import ServiceAccountCredentials
from gspread.exceptions import WorksheetNotFound
from dotenv import load_dotenv

# Google Sheets auth setup
scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
creds = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE = os.getenv("API_KEY"), scope)
client = gspread.authorize(creds)

# Open the Google Sheet
spreadsheet = client.open("2c2i_invites_cleaned (current final)")  # Change to your actual sheet name
inputsheet = spreadsheet.worksheet("MASTER_SHEET (deduped)")
# Read values from column A
rows = inputsheet.get_all_values()  # Change column index if your data is elsewhere

# Deduplicate while preserving order
seen = set()
unique_rows = []

for row in rows:
    if (len(row)) >= 4: # check to see if col 4 exists.
        email = row[3].strip() # col 4 = index 3
    if email and email not in seen:
        seen.add(email)
        unique_rows.append(row)

# Sort alphabetically
# unique_companies_sorted = sorted(unique_companies)

# (Optional) Write back to a new sheet
output_title = "MASTER_SHEET (deduped)"
try:
    output_sheet = spreadsheet.worksheet(output_title)
    output_sheet.clear()
    print(f"Sheet '{output_title}' already exists. It will be cleared and updated.")
except WorksheetNotFound:
    output_sheet = spreadsheet.add_worksheet(title=output_title, rows="1000", cols="2")
    print(f"Sheet '{output_title}' created.")
output_sheet.update( 
    f"A1", unique_rows)


print("Done! Cleaned and sorted list written to 'MASTER_SHEET (deduped)' tab.")


