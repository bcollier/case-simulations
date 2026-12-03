"""Class codes: anonymous, unique logins an instructor hands out instead of names.

An instructor enters a course and a class size; each student gets a code like
``45884-07-K3PX`` and an invite link that fills it in. The code carries the
course and a seat number, signed with FOG_CODE_SECRET, so codes can't be
guessed and nothing needs to be stored ahead of time. The app never learns who
holds which code; the instructor keeps that list.
"""
import base64
import hashlib
import hmac
import re

from . import config

MAX_CLASS_SIZE = 300
COURSE_CHARS = 8                      # the course part of a code: up to 8 letters and digits
SIGNATURE_CHARS = 4
# course slug (1-COURSE_CHARS) - seat (2-3 digits) - base-32 signature (SIGNATURE_CHARS of A-Z, 2-7)
CODE_PATTERN = re.compile(r"^([A-Z0-9]{1,8})-(\d{2,3})-([A-Z2-7]{4})$")
NAME_PATTERN = re.compile(r"^[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ .'\-]{0,39}$")


def course_slug(course: str) -> str:
    """'45-884' → '45884'; 'AI Biz' → 'AIBIZ'. Letters and digits only, upper case, at most 8 characters."""
    return re.sub(r"[^A-Za-z0-9]", "", course).upper()[:COURSE_CHARS]


def _signature(slug: str, seat: int) -> str:
    """Four base-32 characters of an HMAC over the course and seat (no 0/1/8/9, so it reads cleanly)."""
    digest = hmac.new(config.CODE_SECRET.encode(), f"class:{slug}:{seat}".encode(), hashlib.sha256).digest()
    return base64.b32encode(digest).decode()[:SIGNATURE_CHARS]


def make_code(course: str, seat: int) -> str:
    """The code for one seat in a class, e.g. make_code('45-884', 7) → '45884-07-K3PX'."""
    slug = course_slug(course)
    if not slug:
        raise ValueError("Enter a course, e.g. 45-884")
    return f"{slug}-{seat:02d}-{_signature(slug, seat)}"


def class_codes(course: str, count: int) -> list:
    """Codes for seats 1..count."""
    if not 1 <= count <= MAX_CLASS_SIZE:
        raise ValueError(f"Choose between 1 and {MAX_CLASS_SIZE} students")
    return [make_code(course, seat) for seat in range(1, count + 1)]


def parse_code(text: str):
    """(course slug, seat) for a valid code, else None. Ignores case and surrounding spaces."""
    match = CODE_PATTERN.match((text or "").strip().upper())
    if not match:
        return None
    slug, seat, signature = match.group(1), int(match.group(2)), match.group(3)
    if not hmac.compare_digest(signature, _signature(slug, seat)):
        return None
    return slug, seat


def valid_name(name: str) -> bool:
    """Letters (including accented), spaces, hyphens, apostrophes and periods; 1 to 40 characters."""
    return bool(NAME_PATTERN.match((name or "").strip()))
