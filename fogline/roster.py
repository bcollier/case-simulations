"""Random, individually revocable invitations for one class offering."""
import re
import secrets
import uuid

from . import access, store

MAX_CLASS_SIZE = 300
COURSE_CHARS = 8
CODE_PATTERN = re.compile(r"[A-F0-9]{24}")
COURSE_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ._/-]{0,19}")
NAME_PATTERN = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ .'\-]{0,39}")


def course_slug(course: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "", course).upper()[:COURSE_CHARS]


def valid_course(course: str) -> bool:
    return bool(COURSE_PATTERN.fullmatch(course.strip()))


def valid_name(name: str) -> bool:
    return bool(NAME_PATTERN.fullmatch(name.strip()))


def _code_document(course: str, offering: str, seat: int, run_id: str | None = None) -> tuple[str, dict]:
    raw = secrets.token_hex(12).upper()
    code = "-".join(raw[i:i + 6] for i in range(0, len(raw), 6))
    return code, {"id": f"code-{access.digest(raw)}", "kind": "class_code", "course": course,
                  "offering": offering, "seat": seat, "run_id": run_id or uuid.uuid4().hex}


def issue_codes(course: str, count: int) -> list[tuple[str, dict]]:
    """Issue fresh, independent credentials each time the instructor makes a batch."""
    course = course.strip()
    if not valid_course(course):
        raise ValueError("Enter a course starting with a letter or number, e.g. 45-884.")
    if not 1 <= count <= MAX_CLASS_SIZE:
        raise ValueError(f"Choose between 1 and {MAX_CLASS_SIZE} students")
    offering = uuid.uuid4().hex
    pairs = [_code_document(course, offering, seat) for seat in range(1, count + 1)]
    store.insert_many([doc for _, doc in pairs])
    return pairs


def class_codes(course: str, count: int) -> list[str]:
    return [code for code, _ in issue_codes(course, count)]


def participant_label(code: dict) -> str:
    """A non-credential reference in the instructor list and the certificate."""
    return f"Seat {code['seat']} · {code['run_id'][:8].upper()}"


def replacement_code(course: str, run_id: str, seat: int = 1) -> tuple[str, dict]:
    """Prepare a credential that can be attached to an existing run."""
    return _code_document(course, uuid.uuid4().hex, seat, run_id)


def find_code(text: str) -> dict | None:
    raw = text.strip().upper().replace("-", "")
    if not CODE_PATTERN.fullmatch(raw):
        return None
    return store.load(f"code-{access.digest(raw)}")
