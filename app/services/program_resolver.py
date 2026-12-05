"""Find which degree program (and track) a student's message is about. No AI model, plain word matching.

Rules (decision D-005): a program holds only its newest plan version; regular programs are preferred over
dual-study ones unless the message says "dual".
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.academic import Program
from app.services.academic import list_programs, programs_with_slots

TOKEN_RE = re.compile(r"[a-z0-9]+")
FILLER = {"and", "of", "in", "the", "for", "track", "tracks", "engineering", "science", "sciences", "b", "sc"}
DUAL_WORDS = {"dual", "dual-study", "dualstudy"}


def tokens(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


def _phrase_in(phrase: list[str], words: list[str]) -> bool:
    n = len(phrase)
    return n > 0 and any(words[i:i + n] == phrase for i in range(len(words) - n + 1))


@dataclass
class ProgramChoice:
    program: Program | None
    ask: str | None = None  # a clarification question when no single program could be chosen


def pick_by_message(programs: list[Program], message: str) -> list[Program]:
    """Programs the message names (full name or short code), after applying the regular/dual rule."""
    words = tokens(message)
    wordset = set(words)
    matches: list[tuple[int, Program]] = []
    for p in programs:
        score = 0
        base_code = p.code.removesuffix("-dual")
        if _phrase_in(tokens(p.name), words):
            score = 10 + len(tokens(p.name))
        elif "-" not in base_code and base_code in wordset:
            score = 3  # short code such as "cs" or "ce"
        if score:
            matches.append((score, p))
    if not matches:
        return []
    kind = "dual" if wordset & DUAL_WORDS else "regular"
    chosen = [(s, p) for s, p in matches if p.kind == kind] or matches
    best = max(s for s, _ in chosen)
    return [p for s, p in chosen if s == best]


async def resolve_program(db: AsyncSession, university_id: int, message: str) -> ProgramChoice:
    with_slots = await programs_with_slots(db, university_id)
    programs = [p for p in await list_programs(db, university_id) if p.id in with_slots]
    if not programs:
        return ProgramChoice(None)
    found = pick_by_message(programs, message)
    if len(found) == 1:
        return ProgramChoice(found[0])
    pool = found or [p for p in programs if p.kind == "regular"] or programs
    if not found and len(pool) == 1:
        return ProgramChoice(pool[0])
    names = ", ".join(sorted({p.name for p in pool})[:14])
    return ProgramChoice(None, f"Which program do you mean? I have study plans for: {names}. "
                                "Add \"dual\" if you mean the dual-study version.")


def track_title(track: str) -> str:
    return track.replace("-", " ").title()


def detect_program_track(tracks: list[str], message: str, program_name: str = "") -> list[str]:
    """Tracks of THIS program that the message names. Several results mean the message is ambiguous.

    Words that are part of the program's own name never select a track ("applied" in "Applied Robotics").
    """
    wordset = set(tokens(message)) - set(tokens(program_name))
    scored: list[tuple[float, str]] = []
    for track in tracks:
        if track == "all":
            continue
        distinctive = [w for w in track.split("-") if w and w not in FILLER]
        # a word counts if written fully or as a clear start of it ("cyber" for "cybersecurity")
        hit = [w for w in distinctive if w in wordset or any(len(m) >= 4 and w.startswith(m) for m in wordset)]
        if hit:
            scored.append((len(hit) / max(len(distinctive), 1), track))
    if not scored:
        return []
    best = max(s for s, _ in scored)
    return [t for s, t in scored if s == best]
