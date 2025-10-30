import gspread
from oauth2client.service_account import ServiceAccountCredentials
from gspread.exceptions import WorksheetNotFound
from dotenv import load_dotenv

# Google Sheets auth setup
scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
creds = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE = os.getenv("API_KEY"), scope)
client = gspread.authorize(creds)

# Open the Google Sheet
spreadsheet = client.open("2c2i_invites_cleaned (current final)")
inputsheet = spreadsheet.worksheet("MASTER_SHEET (deduped)")

rows = inputsheet.get_all_values()

seen_names = set()
highlight_rows = []

for idx, row in enumerate(rows):
    if len(row) >= 3:
        first = row[2].strip().lower()
        last = row[3].strip().lower()
        name_key = (first, last)

        if name_key in seen_names:
            highlight_rows.append(idx + 1)  # 1-based row index for Google Sheets
        else:
            seen_names.add(name_key)

# Apply yellow background to duplicate rows
yellow_rgb = {
    "red": 1.0,
    "green": 1.0,
    "blue": 0.6
}

# Prepare batch update request
requests = []
for row_num in highlight_rows:
    requests.append({
        "repeatCell": {
            "range": {
                "sheetId": inputsheet._properties['sheetId'],
                "startRowIndex": row_num - 1,
                "endRowIndex": row_num,
            },
            "cell": {
                "userEnteredFormat": {
                    "backgroundColor": yellow_rgb
                }
            },
            "fields": "userEnteredFormat.backgroundColor"
        }
    })

# Send formatting requests via Sheets API
if requests:
    spreadsheet.batch_update({"requests": requests})
    print(f"Highlighted {len(highlight_rows)} duplicate row(s) in yellow.")
else:
    print("No duplicate names found.")

print("Done!")
