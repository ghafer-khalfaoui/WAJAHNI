# Decisions

- D-001 (2026-10-20): Keep the existing FastAPI/PostgreSQL/pgvector stack; no rewrite. Reason: it matches the owner's plan and nothing in the audit shows the stack itself is wrong.
- D-002: Pin `bcrypt==4.0.1` with `passlib==1.7.4` because bcrypt 5 breaks passlib hashing (reproduced). Revisit by replacing passlib with direct `bcrypt`.
- D-003: JWT secret, algorithm and expiry come only from validated settings; no literal fallback.
- D-004: No Gemini calls until exact model + free quota are confirmed in AI Studio (see COST_POLICY).
- D-005 (2026-10-25): The chatbot serves all students, so no per-student admission-year question. While only one plan version can be stored, always load the NEWEST official study plan of a program (CS: 2023/2024) and ignore versions older than two years. Owner decision. Revisit when `plan_version` support is added (WJ-024).
- D-006 (2026-10-25): Priority order set by the owner: all GJU study plans first, German universities later (API or own data layer, see ROADMAP). GJU plans: undergraduate regular plans first, dual-study variants second; graduate programs later; newest version per program (D-005).
- D-007 (2026-12-05): `BSC001` is a stage requirement (first part of the bachelor at GJU, needed before the exchange semester in Germany), not a course. It stays a plain-text condition in `prerequisite_note`, never a prerequisite row, and never counts as a conflict with a real prerequisite listed in another table.
- D-008 (2026-12-05): Creating a university is closed by default (owner chose the local command over a public endpoint). The only ways: `python -m scripts.create_tenant` on the owner's machine, or the API with `TENANT_REGISTRATION_TOKEN` set and sent in `X-Registration-Token`. No self-service registration until universities can be verified.
