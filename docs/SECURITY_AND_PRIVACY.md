# Security and Privacy (baseline)

## Findings so far
- Secrets committed to a public repo (WJ-001). Rotate JWT secret and DB password; purging history needs owner authorization and a force-push or repo recreation.
- Open tenant registration (WJ-005); no tenant filter in retrieval (WJ-008).
- Admin token carries `university_id`, which is the right mechanism, but nothing enforces it on data access yet.
- Passwords: bcrypt via passlib (works with `bcrypt==4.0.1`). No login rate limiting. Passwords over 72 bytes are not handled.

## Privacy rules
- Student data stays local. Free-tier Gemini may use submitted content to improve Google products, so only public/approved institutional text may be sent to it.
- Logs must not contain secrets or student records.
- Data inspection/deletion and retention rules: not designed yet.

## Not yet assessed
Prompt-injection tests, upload validation (no upload exists), dependency vulnerability scan.

## Staff directory data
Instructor names, emails, phones and offices come from the university and are personal data. Real files live in the git-ignored `data/` folder, never in the public repo; tests use a synthetic fixture. The importer prints counts only. Before exposing contact details in chat answers, confirm the university publishes them and show only what is needed.

## Creating universities (WJ-005, 2026-12-05)
- `POST /api/auth/register-tenant` is closed unless `TENANT_REGISTRATION_TOKEN` is set in `.env` and the caller sends the same value in the `X-Registration-Token` header. Empty setting = closed. The answer is the same 403 for "closed" and "wrong token".
- Preferred way: `python -m scripts.create_tenant` on your own machine; the password is typed at a hidden prompt (12+ characters) and never appears in shell history.
- Domains are stored in lower case, so case cannot be used to take another university's domain.
- Still not done: login rate limiting; password rules in the API; email/domain ownership checks (needed before any self-service sign-up).
