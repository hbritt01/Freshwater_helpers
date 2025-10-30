import gspread
from oauth2client.service_account import ServiceAccountCredentials
from gspread.exceptions import WorksheetNotFound
from dotenv import load_dotenv

# ---- CONFIG ----
SHEET_NAME = '2c2i Direct Scouting 2025'  # e.g., "My Outreach Master"
HENRY_SHEET = 'Henry 2'
PAST_SHEET = 'Past Applicants'
MASTER_SHEET = '2024 Master List'
OLD_SHEET = 'Henry'
PROSPECT_SHEET = 'Prospects'

CREDENTIALS_FILE = os.getenv("API_KEY")  # Replace with your service account file

# ---- AUTH ----
scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
creds = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE, scope)
client = gspread.authorize(creds)
sheet = client.open(SHEET_NAME)

def normalize(name):
    return name.strip().lower().replace(' ', '') if name else ''

try:
    henry_ws = sheet.worksheet(HENRY_SHEET)
    past_ws = sheet.worksheet(PAST_SHEET)
    master_ws = sheet.worksheet(MASTER_SHEET)
    old_ws = sheet.worksheet(OLD_SHEET)
    prospect_ws = sheet.worksheet(PROSPECT_SHEET)
except WorksheetNotFound as e:
    print(f"Worksheet not found: {e}")
    exit(1)

# ---- LOAD DATA ----
henry_data = henry_ws.get_all_values()
past_companies = {normalize(row[0]) for row in past_ws.get_all_values() if row}
master_data = master_ws.get_all_values()

master_map = {}
for i, row in enumerate(master_data):
    if len(row) < 3:
        continue
    company = normalize(row[0])
    master_map[company] = {
        'index': i,
        'name': row[1],
        'email': row[2]
    }

# ---- TAKE STATIC COPY OF HENRY COMPANIES ----
henry_companies_orig = [normalize(row[0]) for row in henry_data[1:] if row and row[0]]

# ---- PROCESS ----
header = henry_data[0]
processed_rows = [header]
new_rows = []
rows_to_delete_from_master = []
rows_to_delete_from_henry = []

for i, row in enumerate(henry_data[1:], start=2):  # Start at 2 for 1-based row index
    company = normalize(row[0])
    state = row[1] if len(row) > 1 else ''
    email = row[4] if len(row) > 4 else ''
    flag_past = False

    if not company:
        processed_rows.append(row)
        continue

    if company in past_companies:
        # mark for deletion
        row[5:6] = ['past']
        rows_to_delete_from_henry.append(i)
        continue

    if company in master_map:
        master_entry = master_map[company]
        master_email = master_entry['email']
        master_name = master_entry['name']

        if len(row) < 5:
            row += [''] * (5 - len(row))

        if not email:
            row[4] = master_email
        elif email.lower().strip() != master_email.lower().strip():
            # New row only if this is truly a different email
            new_row = row.copy()
            new_row[4] = master_email
            if len(new_row) < 3:
                new_row += [''] * (3 - len(new_row))
            new_row[2] = master_name
            new_rows.append(new_row)

        if len(row) < 6:
            row += [''] * (6 - len(row))
        row[5] = 'past'

        rows_to_delete_from_master.append(master_entry['index'])

    processed_rows.append(row)

# ---- COMBINE ALL ROWS ----
all_rows = processed_rows + new_rows

# ---- SORT BY COMPANY NAME (column A) ----
header = all_rows[0]
data_to_sort = all_rows[1:]
data_sorted = sorted(data_to_sort, key=lambda row: row[0].strip().lower() if row[0] else '')

# ---- WRITE UPDATED HENRY SHEET ----
henry_ws.clear()
henry_ws.update('A1', [header] + data_sorted)

# ---- DELETE ROWS FROM MASTER (bottom to top) ----
for i in sorted(set(rows_to_delete_from_master), reverse=True):
    master_ws.delete_rows(i + 1)

print("Processing complete and 'Henry' sheet sorted by company name.")
