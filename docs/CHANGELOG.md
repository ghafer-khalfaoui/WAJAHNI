# Changelog

## 2026-10-29
- Added: multi-program model (`programs`, `program_courses`, `plan_entries.program_id`, migration c5f1a7d3e826). A course is stored once per university; which requirement table it sits in is stored per program.
- Changed: importer replaces requirement rows and year/semester slots per program (only for tracks the file lists), keeps shared-course data from another file when it disagrees and reports it (`DIFFERENCES`), `--overwrite` replaces. Verified data still beats unverified.
- Added: `app/services/plan_template.py` (table-based PDF parser), `scripts/build_gju_program.py`, 30 generated datasets in `datasets/gju/programs/`, CS dataset converted to the program format, `tests/test_programs.py`.
- Added (2026-12-05): program-aware chat answers (`program_resolver.py`), tests in `tests/test_programs.py`.

## 2026-10-22
- Added: rule-based chat endpoint `POST /api/v1/chat/{domain}` (no AI model, $0). Answers course info, direct/full-chain prerequisites and staff office/phone/email from the structured tables, scoped to one university taken from the URL. Replaces the earlier mock stub (response schema changed: `answer`, `status`, `sources`, `data_verified`).
- Behaviour: returns only the contact detail asked for; says when data is unverified; asks which person when a name is ambiguous; year-like text ("deadlines in 2026") is not treated as a course code.
- Added: `tests/test_chat.py`, `tests/db_helpers.py` (temporary-schema helpers). Sandbox: 28 pass; the drift test fails only on an unmigrated sandbox DB.

## 2026-10-21 (b)
- Added: tenant-scoped `courses`, `course_prerequisites`, `instructors` (migration `c7d2f4a8b516`), each row with `source` and `verified`.
- Added: `app/services/academic.py` (validated, repeatable importer; exact lookups for courses, prerequisites incl. transitive, staff search) and `scripts/import_academic_data.py` (prints counts only).
- Added: `data/` is git-ignored for real university data; synthetic fixture in `tests/fixtures`.
- Fixed (WJ-022): all models imported in `app/models/__init__.py`.

## 2026-10-21
- Fixed (WJ-007): models rebuilt to match migrations; new migration `a3c5e7f91b24` (admin_users, chunk university_id NOT NULL + FK, data backfilled).
- Added (WJ-008): tenant-restricted `VectorStoreService.search`; ingest now writes chunk `university_id`.
- Added: `tests/test_models.py`, opt-in `tests/test_schema_drift.py` (set `WAJAHNI_TEST_DB_URL`).
- Changed: `docker-compose.yml` reads password from `.env`, port bound to 127.0.0.1.

## 2026-10-20
- Fixed: requirements encoding and missing packages; bcrypt/passlib incompatibility (WJ-003).
- Fixed: removed hard-coded JWT fallback secret; algorithm/expiry from settings (WJ-004).
- Added: `.gitignore`, `.env.example`, `tests/`, audit and policy docs.
- Changed (index only): stopped tracking `.env`, `venv/`, `__pycache__`.

## 2026-10-22 (later)
- Added: `app/services/gju_parser.py`, `scripts/parse_gju.py` (saved GJU directory pages -> `data/gju_official.json`), `--verified` flag on the importer, fixtures and `tests/test_gju_parser.py`. Checked on real pages: 10/10 faculty rows and 15/15 staff rows parsed.

## 2026-10-23
- Changed: importer now also updates a row when only its source or verified flag changes (so importing unverified first and re-running with `--verified` works), and an unverified import never overwrites verified rows (`skipped_already_verified` count). Test added.
- Real parse result on owner's 30 saved pages: faculty 150 rows / 144 with email / 141 unique; staff 225 / 218 / 207; 333 unique people. 13 listing rows have no email and are not importable.

## 2026-10-23 (calendar)
- Added: `academic_events` table + migration `d9e1b3c5a728` (verified equal to the model in a scratch DB), `AcademicEvent` model, `events` support in the importer, `app/services/calendar_answers.py` (word-matching answers, no AI), chat now answers calendar questions ("When are the midterm exams?").
- Added: `datasets/gju/calendar_2026_2027.json` (84 entries read from the official PDF; every weekday in the PDF matches its date), `tests/test_calendar.py`, API tests.
- Changed: the "not verified" note no longer claims the data came from a student (it was wrong for official data).
- Not independently verified: the wording of the entries was read from page images by hand (OCR could not read the scan). Rows stay `verified=false` until the owner compares them with the PDF.

## 2026-10-24
- Added: study-plan parser (`app/services/plan_parser.py`, `scripts/build_gju_plan.py`) and dataset `datasets/gju/cs_study_plan_2023_2024.json` (103 courses, 106 prerequisite rows; newest CS plan only). Cross-checked: table vs course-block agreement 90/96, credit totals match the PDF.
- Added: corequisites, "A or B" alternatives, plan groups and non-course conditions (migration `f3a9c1d7e054`); `replace_prerequisites` flag; chat answers for track questions and the new prerequisite wording.
- Added: importer prints courses in the DB that are not in the plan (never deletes). Sandbox run of import, repeat (no changes) and `--verified` promotion was correct. Tests: 80 pass.

## 2026-10-25
- Added: study-plan guide placement. New table `plan_entries` (migration `b4e8d2a6c913`), `parse_guide` in `plan_parser.py`, 162 slots (3 tracks x 8 semesters) in the CS dataset, importer support (idempotent; a file listing a track replaces that track's slots; unverified imports never touch verified rows).
- Added: chat answers for "what do I take in <year> <semester> [track]" (`app/services/plan_answers.py`). Asks for the track only when the tracks differ; German B1/B2 pair shown as one slot; says the guide excludes remedial courses.
- Checked: every semester's credit sum equals the PDF's own Total line. Tests: 100 pass (with a scratch Postgres); migration verified against the model and reversible.

## 2026-10-25 (later)
- Added: `datasets/gju/study_plan_sources.json` (33 plan files across 8 schools: regular and dual-study, newest per program, known gaps listed) and `scripts/fetch_gju_plans.py` (polite 10 s delay, checks the file really is a PDF/Word file, `--zip` for attaching). Offline tests in `tests/test_fetch_plans.py` (81 non-DB tests pass). The site cannot be reached from the sandbox, so the downloader has NOT been run against the real site yet.
- Changed: `scripts/fetch_gju.py` no longer downloads the old 2022/23 CS plan.

## 2026-12-05
- Fixed: courses with an unreadable credit cell were silently dropped by the program parser (WJ-032). `parse_items`/`parse_plan_pdf` take `fallback_credits`; `scripts/build_gju_program.py` passes the CS catalog and its two unreachable fallback branches are gone. Each fallback use is a review warning.
- Added: `tests/test_plan_template.py` (first tests of `plan_template.py`). Suite here: 84 pass, 27 skipped (DB tests need `WAJAHNI_TEST_DB_URL`).
- Fixed (WJ-033): a prerequisite cell that holds only plain-text conditions (BSC001) no longer triggers "prerequisites differ between tables" and is kept in `prerequisite_note`. Real disagreements (two different courses, or "-" versus a course) still warn. 3 new tests; suite: 87 pass, 27 skipped.
- Added: chat explains the BSC001 condition in words (`CONDITION_MEANINGS`); other notes unchanged. Suite: 88 pass, 27 skipped.
- Security (WJ-005): creating a university is closed by default. New setting `TENANT_REGISTRATION_TOKEN` (empty = closed), header `X-Registration-Token`, shared service `app/services/tenants.py`, command `python -m scripts.create_tenant`. Also fixed: duplicate name/email now 400 (was a database error), domains stored in lower case. 17 new tests. Suite: 131 pass with a real Postgres (drift test excluded, needs a migrated DB), 99 pass + 33 skipped offline.
