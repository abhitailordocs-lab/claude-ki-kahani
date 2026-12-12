"""Run once on your own computer to connect the pipeline to your YouTube channel.

1. In Google Cloud Console: create a project, enable "YouTube Data API v3" and "YouTube Analytics API".
2. OAuth consent screen: External, add yourself as a test user, then click "Publish app"
   (in Testing mode the token stops working after 7 days).
3. Credentials -> Create OAuth client ID -> Desktop app -> download the JSON as client_secret.json here.
4. pip install google-auth-oauthlib && python tools/get_youtube_token.py
5. Sign in with the Google account that owns the channel. Copy the three values it prints into
   GitHub -> Settings -> Secrets and variables -> Actions.
"""
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]

flow = InstalledAppFlow.from_client_secrets_file("client_secret.json", SCOPES)
creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")
print("\nYT_CLIENT_ID     =", creds.client_id)
print("YT_CLIENT_SECRET =", creds.client_secret)
print("YT_REFRESH_TOKEN =", creds.refresh_token)
