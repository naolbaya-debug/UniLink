# UniLink client

React and Vite frontend for the UniLink Telegram Mini App. The Flask API lives
in `../server`.

## Local development

1. From this directory, install dependencies with `npm install`.
2. Copy `.env.example` to `.env.local`. Keep `VITE_API_URL=http://localhost:5000`
   for the local Flask API, or set it to the deployed API origin.
3. Configure the backend using `../server/.env.example` as a template, create
   the PostgreSQL database, and apply migrations from `../server` with
   `./scripts/migrate.sh up`. Keep `DEV_AUTH_ENABLED=true` for local development.
4. Start Flask from `../server` with
   `flask --app wsgi run --debug --host 0.0.0.0`.
5. Start Vite from this directory with `npm run dev`. In a regular browser,
   choose a development test account on the sign-in screen. In Telegram, the
   app continues to sign in with verified Telegram `initData`.

The test accounts are persisted in the local database and use the same API
routes as regular accounts. The first development sign-in seeds ten complete
profiles (five male, five female); `New student` exercises onboarding. Sign
into two accounts in separate browser sessions to test reciprocal likes,
matches, contact sharing, and safety flows.

The backend must allow the Vite origin through `CORS_ORIGINS`. The default
backend configuration allows `localhost` ports 3000, 3001, and 5173, plus the
deployed UniLink Mini App origin. For deployment, set the Vercel build variable
`VITE_API_URL` to the API origin and set the Render backend's `CORS_ORIGINS` to
include the exact frontend origin (scheme and hostname, without a trailing
slash). The checked deployment needs:

```text
VITE_API_URL=https://unilink-l4bw.onrender.com
CORS_ORIGINS=...,https://uni-link-hkmqm3v1i-sudonerd.vercel.app
```

If `CORS_ORIGINS` is explicitly set in Render, the code default does not
override it; add the Vercel origin to that Render setting and redeploy the API.
The Telegram Mini App URL must also be publicly accessible. Vercel deployment
protection redirects unauthenticated users to SSO, which Telegram cannot use;
disable protection for the Mini App deployment or configure a public
production domain.
When opening the Mini App from another device, point `VITE_API_URL` at the
development machine's LAN address and include the frontend's LAN origin in
`CORS_ORIGINS`.

The Telegram login token is held in memory. Reloading the page clears it and
requires signing in again.

## First-time setup

From the backend directory, apply the migrations and seed the fixed interest
keywords and relationship types:

```bash
cd ../server
./scripts/migrate.sh up
python scripts/seed_keywords.py
```

The seed script includes both the 80 interest keywords and the 7 relationship
types. It is safe to run more than once.

## Profile and match photo upload contract

Request `POST /photo/upload-signature` with `{"purpose":"profile"}` for the
camera-captured profile picture or `{"purpose":"account"}` for the separately
selected photo shown to matches. Submit the returned values to Cloudinary as a
multipart form with these fields:

- `file`: the selected image file.
- `api_key`: the returned Cloudinary API key.
- `timestamp`, `signature`, `folder`, `type`, and `allowed_formats`: the
  corresponding values returned by the API.

The server signs the timestamp, folder, type, and allowed formats. Keep those
values exactly as returned; changing them makes the signature invalid. The
folder is scoped to the authenticated user and photo purpose. The API secret is
never sent to the client. The server cannot verify live-camera capture or
enforce a maximum file size in this flow.
