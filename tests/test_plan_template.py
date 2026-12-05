"""plan_template.parse_items on a small synthetic plan (no PDF, no network, no database).

The synthetic plan has one course (NEE101) whose credit cell cannot be read, like NEE101 in several
real GJU PDFs. See docs/ISSUES.md WJ-029.
"""
from app.services.plan_template import parse_items

ITEMS = [
    ("text", "Framework for B.Sc. Degree in Testing"),
    ("text", "1. University Requirements (6 credit hours)"),
    ("table", [
        ["TS101", "Intro", "3", "3", "3", "0", "F2F", "-"],
        ["NEE101", "National Education in English", None, None, None, None, None, None],
        ["Total", "6"],
    ]),
    ("text", "Study Plan Guide for a B.Sc. Degree in Testing"),
    ("text", "First Year"),
    ("text", "First Semester"),
    ("table", [
        ["TS101", "Intro", "3", "3", "3", "0", "F2F", "-"],
        ["NEE101", "National Education in English", None, None, None, None, None, None],
        ["Total", "6"],
    ]),
]


def _codes(result):
    return {c["code"] for c in result["courses"]}


def test_unreadable_credit_without_a_fallback_leaves_the_course_out_and_says_so():
    result = parse_items(ITEMS)
    assert "NEE101" not in _codes(result)
    assert any("NEE101" in w and "credit hours" in w for w in result["warnings"])


def test_unreadable_credit_is_filled_from_the_fallback_and_reported():
    result = parse_items(ITEMS, fallback_credits={"NEE101": 3})
    course = next(c for c in result["courses"] if c["code"] == "NEE101")
    assert course["credit_hours"] == 3
    # the guide slot exists too, so the semester can show the course
    assert [(e["code"], e["credit_hours"]) for e in result["plan_entries"]] == [("TS101", 3), ("NEE101", 3)]
    # never silent: one warning says where the number came from
    assert sum("NEE101" in w and "taken from" in w for w in result["warnings"]) == 1
    # with the credit known, the PDF's own totals now agree (3 + 3 = 6) and no sum warning is left
    assert not [w for w in result["warnings"] if "add up" in w]


def test_the_fallback_never_overrides_a_credit_the_pdf_does_state():
    result = parse_items(ITEMS, fallback_credits={"TS101": 9, "NEE101": 3})
    assert next(c for c in result["courses"] if c["code"] == "TS101")["credit_hours"] == 3
    assert not any("TS101" in w and "taken from" in w for w in result["warnings"])


# ---- BSC001: the stage "first part of the bachelor at GJU", required for the exchange semester in
# Germany. It is a plain-text condition, not a course (WJ-033, explained by the owner 2026-12-05).

def _two_tables(prereq_in_school_table: str, prereq_in_program_table: str) -> list[tuple]:
    def row(code, prereq):
        return [code, "Name " + code, "3", "3", "3", "0", "F2F", prereq]
    return [
        ("text", "Framework for B.Sc. Degree in Testing"),
        ("text", "1. University Requirements (3 credit hours)"),
        ("table", [row("TS101", "-"), ["Total", "3"]]),
        ("text", "2. School Requirements (6 credit hours)"),
        ("table", [row("TS201", "TS101"), row("TS301", prereq_in_school_table), ["Total", "6"]]),
        ("text", "3. Program Requirements (3 credit hours)"),
        ("table", [row("TS301", prereq_in_program_table), ["Total", "3"]]),
    ]


def test_a_stage_requirement_next_to_a_real_prerequisite_is_not_a_conflict():
    result = parse_items(_two_tables("TS201", "BSC001"))
    assert not [w for w in result["warnings"] if "prerequisites differ" in w]
    course = next(c for c in result["courses"] if c["code"] == "TS301")
    assert course["prerequisite_note"] == "BSC001"  # kept as a condition, not lost
    assert {(p["course"], p["prereq"]) for p in result["prerequisites"]} == {("TS201", "TS101"), ("TS301", "TS201")}


def test_two_different_real_prerequisites_still_warn():
    result = parse_items(_two_tables("TS201", "TS101"))
    assert any("TS301: prerequisites differ" in w for w in result["warnings"])


def test_no_prerequisite_in_one_table_and_a_course_in_another_still_warns():
    result = parse_items(_two_tables("-", "TS201"))
    assert any("TS301: prerequisites differ" in w for w in result["warnings"])


# ---- chat wording of the BSC001 stage (D-007)

def test_chat_explains_bsc001_in_words_and_leaves_other_notes_alone():
    from types import SimpleNamespace

    from app.services.chat_router import format_prerequisites

    def course(note):
        return SimpleNamespace(code="CE461", name="Robotics", prerequisite_note=note)

    text = format_prerequisites(course("BSC001"), [])
    assert "BSC001" in text
    assert "first part of the bachelor" in text and "Germany" in text  # the owner's explanation, in words
    mixed = format_prerequisites(course("Placement test; BSC001"), [])
    assert "Placement test" in mixed and "first part of the bachelor" in mixed
    plain = format_prerequisites(course("Placement test"), [])
    assert "Other conditions listed: Placement test." in plain and "Germany" not in plain
