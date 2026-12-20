"""Run locally once with a Google OAuth Desktop client JSON file.
Never commit the JSON file or share the printed refresh token.
"""
from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
CLIENT_FILE = Path("client_secret.json")

if not CLIENT_FILE.exists():
    raise SystemExit(
        "Coloca el JSON OAuth de tipo Aplicación de escritorio en esta carpeta "
        "con el nombre client_secret.json y vuelve a ejecutar este archivo."
    )

flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_FILE), SCOPES)
credentials = flow.run_local_server(host="localhost", port=0, access_type="offline", prompt="consent")

print("\nCopia estos valores directamente a GitHub → Settings → Secrets and variables → Actions.")
print("No los publiques ni los pegues en chats.\n")
print("YOUTUBE_CLIENT_ID=" + (credentials.client_id or ""))
print("YOUTUBE_CLIENT_SECRET=" + (credentials.client_secret or ""))
print("YOUTUBE_REFRESH_TOKEN=" + (credentials.refresh_token or ""))
if not credentials.refresh_token:
    print("\nNo se recibió refresh token. Revoca el acceso de la app en tu cuenta Google y vuelve a autorizar con prompt=consent.")
