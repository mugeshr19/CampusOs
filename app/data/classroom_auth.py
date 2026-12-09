from __future__ import annotations

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

from app.core.config import settings

SCOPES = [
    "https://www.googleapis.com/auth/classroom.courses.readonly",
    "https://www.googleapis.com/auth/classroom.student-submissions.me.readonly",
    "https://www.googleapis.com/auth/classroom.announcements.readonly",
]

def get_credentials() -> Credentials:
    """
    Return valid Google credentials.

    First run: opens a browser for consent and saves token.json.
    Later runs: reuses token.json and refreshes it silently when expired.
    """
    creds: Credentials | None = None

    if settings.google_token_file.exists():
        creds = Credentials.from_authorized_user_file(str(settings.google_token_file), SCOPES)

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    else:
        flow = InstalledAppFlow.from_client_secrets_file(
            str(settings.google_client_secret_file), SCOPES
        )
        creds = flow.run_local_server(port=0)

    settings.google_token_file.write_text(creds.to_json(), encoding="utf-8")
    return creds


if __name__ == "__main__":
    get_credentials()
    print(f"Authorized. Token saved to {settings.google_token_file}")