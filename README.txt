CARENEST - LOCAL DEVELOPMENT STARTER

REQUIREMENTS
- Python 3.10 or newer
- MySQL Server
- MySQL Workbench (recommended for running schema.sql)
- VS Code
- Internet connection for Gemini API and map tiles

1. EXTRACT THIS ZIP
Extract the folder. Open the carenest_project folder in VS Code.

2. CREATE A VIRTUAL ENVIRONMENT (PowerShell terminal)
    py -m venv .venv
    .\.venv\Scripts\Activate.ps1
If PowerShell blocks activation, run:
    Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
Then activate again.

3. INSTALL PACKAGES
    python -m pip install --upgrade pip
    pip install -r requirements.txt

4. SET UP MYSQL
- Start MySQL Server.
- Open MySQL Workbench and connect to your local server.
- Open schema.sql in Workbench.
- Click the lightning bolt (Execute).
- This creates the carenest database and required tables.

5. CONFIGURE .env
- Open .env in VS Code.
- Set DB_USER and DB_PASSWORD to your own MySQL login.
- Replace FLASK_SECRET_KEY with a long random private value.
- Add your Gemini API key to GEMINI_API_KEY.
- Do not share this file or upload it to GitHub.

Get a Gemini API key at https://aistudio.google.com/app/apikey
Gemini API documentation: https://ai.google.dev/gemini-api/docs

6. START CARENEST
    python app.py
Open this address in your browser:
    http://127.0.0.1:5000

7. FIRST TEST
- Register an account with your name, email and password.
- Leave Family code blank to create a new family.
- Your family code appears on the dashboard.
- Register another account in a private/incognito browser window using that family code to join the same family.
- Add a medicine schedule and a family reminder.
- Open Location and choose Start sharing. Allow browser location permission.
- Open AI Assistant and try a question.

LOCATION NOTES
- Browser geolocation generally requires localhost or HTTPS.
- The member must explicitly grant browser location permission.
- A member can stop sharing at any time.
- This starter app displays locations only to authenticated users in the same family group.
- This is a development prototype, not a production-grade safety tracking service.
- Location refresh currently happens when the page is loaded/refreshed; continuous background tracking is not implemented.

IMPORTANT LIMITATIONS / NEXT DEVELOPMENT WORK
- Reminder records are stored, but automatic timed notifications are not implemented yet.
- Email OTP verification is not implemented.
- The AI agent is intentionally limited and does not autonomously change medicine records.
- Add production security protections (CSRF protection, rate limiting, HTTPS, secure cookie settings,
  audit logs, stronger family invitation controls, backups and privacy review) before public deployment.
- Do not use this prototype as an emergency response or medical decision system.
