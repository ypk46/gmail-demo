import json
import os
import pickle

from flask import Flask, redirect, render_template, request, session, url_for
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from werkzeug.middleware.proxy_fix import ProxyFix


app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
app.secret_key = (
    "YOUR_FLASK_SECRET_KEY"  # **IMPORTANT: Replace with a strong, random secret key**
)

# # --- GCP CREDENTIALS PLACEHOLDERS ---
# # The redirect URI must exactly match one of the "Authorized redirect URIs"
# # configured in your Google Cloud Project's OAuth 2.0 Client ID credentials.
# # For local development, this is often 'http://localhost:5000/oauth2callback'
REDIRECT_URI = "http://localhost:5000/oauth2callback"

# # Scopes define what access your application is requesting.
# # 'https://www.googleapis.com/auth/gmail.readonly' allows read-only access to Gmail.
SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

# # Define the path to store credentials locally during development (optional, for persistent testing)
# # For production, credentials should be managed securely, typically in a database.
TOKEN_FILE = "token.pickle"


# --- OAuth 2.0 Flow Setup ---
def get_google_flow():
    """
    Configures and returns the Google OAuth 2.0 Flow object.
    """
    flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
    flow.redirect_uri = REDIRECT_URI
    return flow


@app.route("/")
def index():
    """
    Renders the homepage with a login button or a link to emails if authenticated.
    """
    if "credentials" in session:
        return redirect(url_for("emails"))
    return render_template("index.html")


@app.route("/authorize")
def authorize():
    """
    Initiates the Google OAuth 2.0 authorization flow.
    """
    flow = get_google_flow()
    authorization_url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )
    session["oauth_state"] = state
    return redirect(authorization_url)


@app.route("/oauth2callback")
def oauth2callback():
    """
    Handles the redirect from Google's authorization server.
    """
    flow = get_google_flow()

    try:
        flow.fetch_token(authorization_response=request.url)
    except Exception as e:
        app.logger.error(f"Error fetching token: {e}")
        return "Failed to fetch token. Please try again or check logs.", 500

    credentials = flow.credentials
    session["credentials"] = {
        "token": credentials.token,
        "refresh_token": credentials.refresh_token,
        "token_uri": credentials.token_uri,
        "client_id": credentials.client_id,
        "client_secret": credentials.client_secret,
        "scopes": credentials.scopes,
    }

    # Optionally save the credentials to a file for persistent testing (not for production)
    with open(TOKEN_FILE, "wb") as token:
        pickle.dump(credentials, token)
        with open("credentials_debug.json", "w") as f:
            json.dump(session["credentials"], f, indent=2)

    return redirect(url_for("emails"))


@app.route("/emails")
def emails():
    """Fetches and displays the 10 most recent email headers."""
    if "credentials" not in session:
        return redirect(url_for("authorize"))

    creds = session["credentials"]
    credentials = None
    try:
        # Reconstruct credentials object from session data
        from google.oauth2.credentials import Credentials

        credentials = Credentials(
            token=creds["token"],
            refresh_token=creds.get("refresh_token"),
            token_uri=creds["token_uri"],
            client_id=creds["client_id"],
            client_secret=creds["client_secret"],
            scopes=creds["scopes"],
        )

        # Refresh token if expired
        if not credentials.valid and credentials.refresh_token:
            credentials.refresh(Request())
            session["credentials"] = {  # Update session with refreshed token
                "token": credentials.token,
                "refresh_token": credentials.refresh_token,
                "token_uri": credentials.token_uri,
                "client_id": credentials.client_id,
                "client_secret": credentials.client_secret,
                "scopes": credentials.scopes,
            }
            with open(
                TOKEN_FILE, "wb"
            ) as token:  # Update persistent token file (optional)
                pickle.dump(credentials, token)
        elif not credentials.valid and not credentials.refresh_token:
            # No valid token and no refresh token, force re-authorization
            return redirect(url_for("authorize"))

    except Exception as e:
        app.logger.error(f"Error refreshing credentials: {e}")
        session.pop("credentials", None)  # Clear invalid credentials
        return redirect(url_for("authorize"))  # Force re-authorization

    try:
        service = build("gmail", "v1", credentials=credentials)

        # Call the Gmail API to fetch messages
        results = service.users().messages().list(userId="me", maxResults=10).execute()
        messages = results.get("messages", [])

        # Get labels
        results = service.users().labels().list(userId="me").execute()
        labels = results.get("labels", [])
        messages_dump = []

        with open("labels.json", "w") as f:
            json.dump(labels, f, indent=2)

        email_headers = []
        if not messages:
            app.logger.info("No messages found.")
        else:
            for message in messages:
                msg = (
                    service.users()
                    .messages()
                    .get(userId="me", id=message["id"], format="full")
                    .execute()
                )
                headers = msg["payload"]["headers"]
                subject = next(
                    (
                        header["value"]
                        for header in headers
                        if header["name"] == "Subject"
                    ),
                    "No Subject",
                )
                sender = next(
                    (header["value"] for header in headers if header["name"] == "From"),
                    "Unknown Sender",
                )
                date = next(
                    (header["value"] for header in headers if header["name"] == "Date"),
                    "Unknown Date",
                )
                messages_dump.append(msg)

                email_headers.append(
                    {
                        "id": message["id"],
                        "subject": subject,
                        "sender": sender,
                        "date": date,
                    }
                )

            with open("messages.json", "w") as f:
                json.dump(messages_dump, f, indent=2)

        return render_template("emails.html", email_headers=email_headers)

    except Exception as e:
        app.logger.error(f"Error fetching emails from Gmail API: {e}")
        return f"Error fetching emails: {e}", 500


@app.route("/logout")
def logout():
    """Logs out the user by clearing the session."""
    session.pop("credentials", None)
    # Optionally remove the local token file
    if os.path.exists(TOKEN_FILE):
        os.remove(TOKEN_FILE)
    return redirect(url_for("index"))


if __name__ == "__main__":
    # For local development, optionally load credentials from token.pickle if it exists
    if os.path.exists(TOKEN_FILE):
        try:
            with open(TOKEN_FILE, "rb") as token:
                creds = pickle.load(token)
                # Store enough info in session to rebuild Credentials object
                app.logger.info("Loaded credentials from token.pickle")
                session["credentials"] = {
                    "token": creds.token,
                    "refresh_token": creds.refresh_token,
                    "token_uri": creds.token_uri,
                    "client_id": creds.client_id,
                    "client_secret": creds.client_secret,
                    "scopes": creds.scopes,
                }
        except Exception as e:
            app.logger.warning(f"Could not load token.pickle: {e}")

    app.run(debug=True, port=5000)
