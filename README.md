# Gmail API Demo

A simple Flask web application that demonstrates the Google OAuth 2.0 flow and Gmail API integration. This project allows users to authenticate with their Google account and view their most recent Gmail messages.

## Features

- Google OAuth 2.0 authentication flow
- Gmail API integration for read-only access
- Display of the 10 most recent email messages
- Session management with credential persistence
- Responsive web interface
- Automatic token refresh handling

## Prerequisites

- Python 3.7 or higher
- Google Cloud Project with Gmail API enabled
- OAuth 2.0 Client ID credentials from Google Cloud Console

## Installation

1. **Clone the repository:**

   ```bash
   git clone <repository-url>
   cd gmail-demo
   ```

2. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

3. **Set up Google Cloud credentials:**
   - Go to the [Google Cloud Console](https://console.cloud.google.com/)
   - Create a new project or select an existing one
   - Enable the Gmail API
   - Create OAuth 2.0 Client ID credentials
   - Download the credentials JSON file and save it as `credentials.json` in the project root

## Configuration

### Google Cloud Setup

1. **Enable Gmail API:**

   - In Google Cloud Console, go to "APIs & Services" > "Library"
   - Search for "Gmail API" and enable it

2. **Create OAuth 2.0 Credentials:**

   - Go to "APIs & Services" > "Credentials"
   - Click "Create Credentials" > "OAuth 2.0 Client IDs"
   - Choose "Web application"
   - Add authorized redirect URI: `http://localhost:5000/oauth2callback`
   - Download the JSON file and rename it to `credentials.json`

3. **Update Flask Secret Key:**
   - In `app.py`, replace `YOUR_FLASK_SECRET_KEY` with a strong, random secret key

### Using ngrok for HTTPS Access

For production-like testing or when you need a publicly accessible HTTPS URL (required by some OAuth flows), you can use ngrok:

1. **Install ngrok:**

   ```bash
   # macOS (using Homebrew)
   brew install ngrok

   # Or download from https://ngrok.com/download
   ```

2. **Start your Flask application:**

   ```bash
   python app.py
   ```

3. **In a new terminal, start ngrok:**

   ```bash
   ngrok http 5000
   ```

4. **Update OAuth credentials:**

   - Copy the HTTPS URL provided by ngrok (e.g., `https://abc123.ngrok.io`)
   - In Google Cloud Console, add the ngrok URL to authorized redirect URIs:
     - `https://abc123.ngrok.io/oauth2callback`
   - Update the `REDIRECT_URI` in `app.py` to use the ngrok URL

5. **Access your application:**
   - Use the HTTPS ngrok URL to access your application
   - This allows testing with a publicly accessible HTTPS endpoint

### Why HTTPS is Important

Google's OAuth 2.0 implementation requires HTTPS for redirect URIs in production. While `http://localhost` is allowed for local development, using ngrok provides:

- A real HTTPS endpoint for testing
- Public accessibility for sharing demos
- Production-like environment testing
- Compatibility with stricter OAuth policies

## Running the Application

1. **Start the Flask server:**

   ```bash
   python app.py
   ```

2. **Open your browser and navigate to:**

   ```
   http://localhost:5000
   ```

3. **Follow the OAuth flow:**
   - Click "Login with Google"
   - Authorize the application in your browser
   - View your recent Gmail messages

## Project Structure

```
gmail-demo/
├── app.py                    # Main Flask application
├── credentials.json          # Google OAuth credentials (not in repo)
├── requirements.txt          # Python dependencies
├── templates/
│   ├── index.html           # Landing page
│   └── emails.html          # Email display page
├── token.pickle             # Stored credentials (created at runtime)
├── credentials_debug.json   # Debug credentials (created at runtime)
├── labels.json              # Gmail labels (created at runtime)
└── messages.json            # Email messages (created at runtime)
```

## API Endpoints

- `/` - Landing page with login button
- `/authorize` - Initiates OAuth flow
- `/oauth2callback` - Handles OAuth callback
- `/emails` - Displays recent emails (requires authentication)
- `/logout` - Clears session and logs out user

## Security Considerations

- **Never commit `credentials.json`** to version control
- Use environment variables for sensitive configuration in production
- The Flask secret key should be a strong, random value
- Consider implementing CSRF protection for production use
- Token files are stored locally for development convenience only

## Development Notes

- The application uses Flask's development server (not suitable for production)
- Credentials are stored in session and optionally persisted to `token.pickle`
- Debug files (`credentials_debug.json`, `labels.json`, `messages.json`) are created for development purposes
- The app automatically handles token refresh when credentials expire
