# Abhinaya Darpanam - Backend

Flask backend for the Abhinaya Darpanam Bharatanatyam mudra recognition and practice system.

The backend uses Supabase PostgreSQL and pgvector. Recognition is landmark similarity matching, not a trained CNN or deep-learning classifier.

## Setup

Python 3.11 is recommended.

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Configure placeholder values in `.env`:

- `DATABASE_URL`
- `SUPABASE_URL`
- `SUPABASE_ANON_KEY`
- `ALLOWED_ORIGINS`
- `SECRET_KEY`

Never commit `.env` or real credentials.

## Run

```powershell
python run.py
```

The default server is `http://127.0.0.1:5000`.

## Test

Run tests only from the backend directory:

```powershell
$env:PYTHONPATH = (Get-Location).Path
.\venv\Scripts\python.exe -m pytest -v tests\
```

## API overview

- `GET /api/health`
- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/mudras`
- `GET /api/mudras/<mudra_id>`
- `POST /api/recognize`
- `POST /api/hand-landmarks`
- `POST /api/feedback`
- `GET /api/progress` - protected
- `POST /api/practice/sessions` - protected
- `GET /api/practice/sessions` - protected
- `PATCH /api/practice/sessions/<session_id>/complete` - protected
- `PATCH /api/practice/sessions/<session_id>/cancel` - protected
- `POST /api/practice/sessions/<session_id>/recognitions` - protected
- `GET /api/practice/sessions/<session_id>/recognitions` - protected

Protected routes require `Authorization: Bearer <Supabase access token>`.

## Recognition and feedback

- Accepts exactly 21 MediaPipe landmarks with numeric `x`, `y`, and `z` values.
- Normalizes by wrist centering and scale normalization.
- Searches training embeddings only.
- Uses cosine similarity and the existing `CONFIDENCE_THRESHOLD = 0.99`.
- Learning mode feedback uses the selected target mudra.
- Free-practice feedback uses the predicted mudra.

Similarity is not a calibrated probability.

## Database

The existing Supabase database is the source of truth. `app/database/schema.sql` is only a placeholder and must not be used to recreate or migrate the database.
