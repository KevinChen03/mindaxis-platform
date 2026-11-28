# Deployment

Build the React application before starting FastAPI so it can mount the generated assets. Run each command from the indicated directory. Use Python 3.12 and a dedicated environment.

```bash
python -m pip install -r requirements-lock.txt
cd frontend
npm ci
npm run build
cd ..
python -m uvicorn src.main:app --host 127.0.0.1 --port 8000
```

Configure these variables in the service environment or a private `src/.env` before starting the service.

| Variable | Purpose |
| --- | --- |
| `APP_ENV=production` | Enforces explicit signing and administrator bootstrap secrets. |
| `SESSION_SECRET_KEY` | Generate a separate random value using a secrets manager and share it across workers. Changing it invalidates existing sessions and launch tokens. |
| `SESSION_COOKIE_SECURE=true` | Send the session cookie over HTTPS. Put a TLS reverse proxy in front of the service. |
| `ADMIN_ACCOUNT_EMAIL`, `ADMIN_INITIAL_PASSWORD` | Dedicated administrator login and strong initial password. Bootstrap creates the account on first use. Existing password hashes are preserved. |
| `DATABASE_URL` | Defaults to a local SQLite database. For PostgreSQL install `psycopg[binary]` and supply a `postgresql+psycopg` URL. Existing PostgreSQL schema changes require separate migrations. |
| `MAIN_APP_URL` | Base URL for links back to the application. |
| `DASHSCOPE_API_KEY` | Optional model access. Providing a key enables external processing of selected context. |

For an existing installation that ever used demo administrator credentials, rotate the existing database account's password through an authorized maintenance session, and rotate the session signing key before exposing the service. Changing the bootstrap password alone leaves the existing hash in place.

Keep databases, backups, signing keys, model credentials, access logs and exports in private storage. Use synthetic data when evaluating model and search integrations.
