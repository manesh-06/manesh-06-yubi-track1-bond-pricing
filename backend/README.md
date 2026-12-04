# Backend

The FastAPI application is in `backend/app`. Backend tests are kept in the repository-root `tests/` folder to match the assignment's required layout. From the project root, run `python -m unittest discover -s tests -v`; start the API alone with `python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000`.
