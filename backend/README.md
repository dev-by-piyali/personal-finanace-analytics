# Backend (FastAPI)

## Basic Requirements

- Python 3.10+
- pip

## Run the Backend

1. Create and activate a virtual environment.

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
python -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

The requirements file is intentionally limited to the backend's direct runtime dependencies. Pip will resolve transitive packages automatically.

3. Create a `.env` file in this folder with required values:

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_CHAT_MODEL=gemini-2.5-flash
CORS_ORIGINS=*
```

4. Start the API server:

```bash
python server.py
```

5. API base URL:

```text
http://localhost:8000
```

## Notes

- SQLite database file (`finance.db`) is auto-created on first run.
- Demo data is auto-seeded when the database is empty.
