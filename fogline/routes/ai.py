"""Conversations and voice. The independent spending ledger records paid calls."""
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from .. import characters, debrief, mentor, speech, store
from ..scenario import GREETINGS, MENTOR_VOICE_ID
from ..views import student_view
from .common import get_student_run

router = APIRouter()

INTERVIEW_PHASES = ("investigate", "quarter")
AUDIO_HEADERS = {"Cache-Control": "private, max-age=3600"}


class ChatIn(BaseModel):
    message: str = Field(..., min_length=1, max_length=600)


@router.post("/api/runs/{run_id}/chat/{cid}")
def chat(cid: str, body: ChatIn, run: dict = Depends(get_student_run)):
    """One message to a character; returns their reply, any fact it revealed, and the updated view."""
    if cid not in characters.BY_ID:
        raise HTTPException(404, "Unknown character")
    if run["phase"] not in INTERVIEW_PHASES:
        raise HTTPException(400, "Interviews are open during the investigation and the quarters")
    out = characters.chat(run, cid, body.message.strip())
    store.save(run)
    return {**out, "index": len(run["chats"][cid]) - 1, "view": student_view(run)}


@router.post("/api/runs/{run_id}/greet/{cid}")
def greet(cid: str, run: dict = Depends(get_student_run)):
    """First time a student opens an interview, the character (or Sam) speaks first with a
    recorded greeting. Stored as the first turn; no AI call. Later opens do nothing."""
    if cid not in GREETINGS:
        raise HTTPException(404, "Unknown character")
    is_mentor = cid == "mentor"
    if not is_mentor and run["phase"] not in INTERVIEW_PHASES:
        raise HTTPException(400, "Interviews are not open yet.")
    history = run.setdefault("mentor", []) if is_mentor else run.setdefault("chats", {}).setdefault(cid, [])
    if history:
        return {"greeted": False, "view": student_view(run)}
    n = int(uuid.uuid4().int % len(GREETINGS[cid]))
    history.append({"role": "mentor" if is_mentor else "character", "text": GREETINGS[cid][n], "revealed": [], "greeting": n})
    store.save(run)
    return {"greeted": True, "audio": f"/audio/greet-{cid}-{n}.mp3", "view": student_view(run)}


def _speak(run: dict, voice_id: str, text: str, purpose: str) -> Response:
    """Text-to-speech for one reply; 503 when voice isn't available. Saves the cost log either way."""
    try:
        audio = speech.tts(voice_id, text, run, purpose)
    except speech.SpeechError as e:
        raise HTTPException(503, str(e))
    return Response(audio, media_type="audio/mpeg", headers=AUDIO_HEADERS)


@router.get("/api/runs/{run_id}/chat/{cid}/audio")
def chat_audio(cid: str, i: int, run: dict = Depends(get_student_run)):
    """Character reply number `i`, spoken in their voice."""
    turns = run.get("chats", {}).get(cid, [])
    if cid not in characters.BY_ID or not (0 <= i < len(turns)) or turns[i]["role"] != "character":
        raise HTTPException(404, "No such reply")
    return _speak(run, characters.BY_ID[cid]["voice_id"], turns[i]["text"], f"tts:{cid}")


@router.get("/api/runs/{run_id}/mentor/audio")
def mentor_audio(i: int, run: dict = Depends(get_student_run)):
    """Sam's reply number `i`, spoken."""
    turns = run.get("mentor", [])
    if not (0 <= i < len(turns)) or turns[i]["role"] != "mentor":
        raise HTTPException(404, "No such reply")
    return _speak(run, MENTOR_VOICE_ID, turns[i]["text"], "tts:mentor")


@router.post("/api/runs/{run_id}/stt")
async def transcribe(request: Request, run: dict = Depends(get_student_run)):
    """The student's recorded question (raw audio body) as text."""
    audio = bytearray()
    async for chunk in request.stream():
        if len(audio) + len(chunk) > speech.MAX_AUDIO_BYTES:
            raise HTTPException(413, "Recording too long.")
        audio.extend(chunk)
    if not audio:
        raise HTTPException(400, "No audio")
    try:
        text = await run_in_threadpool(speech.stt, bytes(audio), request.headers.get("content-type", ""), run)
    except speech.SpeechError as e:
        raise HTTPException(503, str(e))
    return {"text": text}


class MentorIn(BaseModel):
    message: str = Field(..., min_length=1, max_length=600)
    screen: str = Field("", max_length=400)


@router.post("/api/runs/{run_id}/mentor")
def ask_mentor(body: MentorIn, run: dict = Depends(get_student_run)):
    """A question for Sam; `screen` says where the student is so Sam can point to the next step."""
    reply = mentor.ask(run, body.message.strip(), body.screen)
    store.save(run)
    return {"reply": reply}


class Answer(BaseModel):
    answer: str = Field("", max_length=2000)


@router.post("/api/runs/{run_id}/debrief")
def debrief_step(body: Answer, run: dict = Depends(get_student_run)):
    """Record the student's answer (if any) and get the board's next turn. The verdict opens the post-check."""
    if run["phase"] != "debrief":
        raise HTTPException(400, "Not in debrief")
    deb = debrief.debrief_record(run)
    if bool(deb["turns"]) != bool(body.answer.strip()):
        raise HTTPException(400, "Answer the board's current question before continuing.")
    if body.answer.strip():
        deb["turns"].append({"role": "student", "text": body.answer.strip()})
    turn = debrief.next_step(run)
    if turn["stage"] == "verdict":
        run["phase"] = "post"
    store.save(run)
    return {"turn": turn, "phase": run["phase"], "view": student_view(run)}
