# Log in to Google Calendar.
#
# The first time, a browser window opens and you allow access.
# After that, the login is saved in token.json and reused.
# credentials.json and token.json are secret: they are in .gitignore,
# never commit them.

from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

PROJECT_ROOT = Path(__file__).resolve().parents[3]
CREDENTIALS_PATH = PROJECT_ROOT / "credentials.json"
TOKEN_PATH = PROJECT_ROOT / "token.json"

# Only access to events: read exams and create study sessions.
# No access to calendar settings or sharing.
SCOPES = ["https://www.googleapis.com/auth/calendar.events"]


class CalendarSetupError(Exception):
    # Something is wrong with the login (missing file, access denied, ...).
    pass


def get_credentials(credentials_path=CREDENTIALS_PATH, token_path=TOKEN_PATH):
    credentials_path = Path(credentials_path)
    token_path = Path(token_path)

    # 1. Reuse the saved login if there is one.
    creds = None
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    if creds is not None and creds.valid:
        return creds

    # 2. The saved login has expired: try to refresh it.
    if creds is not None and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            save_token(creds, token_path)
            return creds
        except Exception:
            creds = None  # refresh failed, log in again below

    # 3. Log in with the browser.
    if not credentials_path.exists():
        raise CalendarSetupError(
            "credentials.json not found at " + str(credentials_path) + ". "
            "Download the OAuth client file (Desktop app) from Google Cloud Console "
            "and save it there."
        )
    try:
        flow = InstalledAppFlow.from_client_secrets_file(str(credentials_path), SCOPES)
        creds = flow.run_local_server(port=0)
    except Exception as error:
        raise CalendarSetupError("Google login failed or access was denied: " + str(error))

    save_token(creds, token_path)
    return creds


def save_token(creds, token_path):
    with open(token_path, "w", encoding="utf-8") as file:
        file.write(creds.to_json())


def get_calendar_service(credentials_path=CREDENTIALS_PATH, token_path=TOKEN_PATH):
    # The object we use to talk to Google Calendar.
    creds = get_credentials(credentials_path, token_path)
    return build("calendar", "v3", credentials=creds)
