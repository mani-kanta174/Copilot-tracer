# Copilot Usage Dashboard (per-user)

A single-screen dashboard for a **custom chat app built on the GitHub Models API**.
Each person signs in and sees **only their own** stats: credits used / remaining,
total tokens, sessions, models used, a usage trend, a per-model breakdown, a
sessions table, and a live activity feed.

```
React (Vite)            FastAPI                         GitHub Models API
 ── login ──▶  /api/auth/login ─▶ issues a signed JWT
 ── stats ──▶  Authorization: Bearer <jwt>
                 │  every query filters WHERE user_id = <you>
                 └─ /api/chat ─▶ calls GitHub Models, logs the call under your user_id → SQLite
```

## How per-user isolation works

- Login returns a **signed JWT** carrying your `user_id`.
- Every API call sends `Authorization: Bearer <jwt>`; the backend verifies it and
  resolves the `user_id`.
- **Every** database read filters `WHERE user_id = <you>` (see `db.py`), and every
  logged call is written with your `user_id`. One person can never read another's rows.

> **Identity is a stub in this starter.** `auth.login()` trusts the username with
> no password so the project runs end to end. The *data isolation* is real; the
> *identity verification* is not. Before production, replace `login()` with real
> auth — see **Swapping in GitHub OAuth** below. Nothing else changes: set
> `user_id` to the verified GitHub login and all the scoping keeps working.

## Backend (Python / FastAPI)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # then edit .env
uvicorn main:app --reload --port 8000
```

Required in `.env`:
- `JWT_SECRET` — signs login tokens. Generate: `python -c "import secrets; print(secrets.token_urlsafe(48))"`
- `GITHUB_TOKEN` — GitHub token with the **models** permission (stays server-side).
- `BUDGET_CREDITS` — per-user credit allowance, so "credits remaining" shows per person.

### Endpoints
| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| POST | `/api/auth/login` | – | Returns a JWT for a username |
| GET | `/api/auth/me` | ✓ | Current signed-in user |
| POST | `/api/chat` | ✓ | Proxy to GitHub Models, log usage under the user |
| GET | `/api/metrics/summary` | ✓ | Totals for the user |
| GET | `/api/metrics/by-model` | ✓ | Per-model breakdown for the user |
| GET | `/api/metrics/daily` | ✓ | Daily trend for the user |
| GET | `/api/sessions` | ✓ | The user's sessions |
| GET | `/api/activity` | ✓ | The user's recent calls |
| GET | `/api/credits` | ✓ | The user's credits used vs budget |

## Frontend (React / Vite)

```bash
cd frontend
npm install
npm run dev          # http://localhost:5173
```

Sign in with any username to see that user's dashboard. The token is stored in
`localStorage`; "sign out" clears it.

## Wiring your chat app

Route model calls through `POST /api/chat` (with the signed-in user's bearer
token) so usage is logged under the right person. Send a stable `session_id`
per conversation:

```js
await fetch('/api/chat', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
  body: JSON.stringify({
    session_id: 'conv_8a1f',
    model: 'openai/gpt-4o-mini',
    messages: [{ role: 'user', content: 'Hello' }],
  }),
})
```

## Why credits are per-user from the log (not the billing API)

GitHub's billing/usage APIs report at the **account / org** level, not per
app-user. So true per-user attribution comes from your own request log — which
is exactly why every call is logged with tokens + `user_id`. Tune the per-model
multipliers in `pricing.py` from GitHub's "Costs and multipliers" doc. If you
also want the org-wide spend figure, call the Usage summary API separately for
an admin view.

## Swapping in GitHub OAuth

1. Register an OAuth app (GitHub → Settings → Developer settings).
2. Add a `/api/auth/github/callback` route that exchanges the OAuth `code` for a
   GitHub access token, fetches the user (`GET https://api.github.com/user`), and
   then calls `auth.issue_token(github_login)`.
3. Point the frontend "Continue" button at the GitHub authorize URL instead of
   the username form. Everything downstream is unchanged.

## Docs
- GitHub Models: https://docs.github.com/github-models/prototyping-with-ai-models
- Models billing: https://docs.github.com/billing/managing-billing-for-your-products/about-billing-for-github-models
- Usage summary API: https://gh.io/usage-summary-api
- Budgets API: https://gh.io/budget-api-docs
