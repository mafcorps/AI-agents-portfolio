import re
from typing import Annotated, Literal

from pydantic import BaseModel, Field, model_validator

from ..core.contract import Agent, AgentInput, FileInput, Prepared
from ..core.errors import AgentError
from ..core.text import norm, quote_in, table, words

STAMP = re.compile(r"(?<!\d)(?:(\d{1,2}):)?([0-5]?\d):([0-5]\d)(?:[.,]\d{1,3})?(?!\d)")


def secs(m) -> int:
    return int(m[1] or 0) * 3600 + int(m[2]) * 60 + int(m[3])


def clock(s: int) -> str:
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def segments(text: str) -> list[dict]:
    """Read lines that start with a time, and SRT or VTT files."""
    out: list[dict] = []
    for line in text.splitlines():
        line = line.strip()
        ms = list(STAMP.finditer(line))
        if ms and (ms[0].start() <= 2):
            rest = line[ms[1].end():] if "-->" in line and len(ms) > 1 else line[ms[0].end():]
            out.append({"start": secs(ms[0]), "end": secs(ms[1]) if "-->" in line and len(ms) > 1 else None, "text": rest.strip(" ]):-")})
        elif out and line and not line.isdigit():
            out[-1]["text"] = (out[-1]["text"] + " " + line).strip()
    for a, b in zip(out, out[1:]):
        a["end"] = a["end"] or b["start"]
    if out and not out[-1]["end"]:
        out[-1]["end"] = out[-1]["start"] + max(3, round(words(out[-1]["text"]) / 2.5))
    return out


class Input(AgentInput):
    video_title: str = Field(min_length=2, max_length=300)
    brand: str = Field("", max_length=200)
    target_audience: str = Field(min_length=3, max_length=1000)
    transcript: str = Field("", max_length=200_000, description="Plain text, or lines with times, SRT or VTT")
    transcript_file: FileInput | None = None
    audio_file: FileInput | None = Field(None, description="Transcribed first. The transcript has no times")
    clips: Literal[3, 5, 8] = 5
    platforms: list[Literal["YouTube Shorts", "TikTok", "Instagram Reels"]] = ["YouTube Shorts"]
    min_seconds: int = Field(15, ge=5, le=60)
    max_seconds: int = Field(60, ge=15, le=180)

    @model_validator(mode="after")
    def _one(self):
        if sum(map(bool, (self.transcript, self.transcript_file, self.audio_file))) != 1:
            raise ValueError("send exactly one of transcript, transcript_file or audio_file")
        if self.min_seconds >= self.max_seconds:
            raise ValueError("min_seconds must be lower than max_seconds")
        return self


class Clip(BaseModel):
    first_segment: int = Field(description="Number of the first segment")
    last_segment: int
    opening_line: str = Field(description="First words of the clip, copied word for word")
    hook_text: str = Field(description="At most 8 words, and true to the clip")
    topic: str
    why: str
    clarity: Annotated[int, Field(ge=1, le=5)] = Field(description="1 to 5: understandable without the rest of the video")
    interest: Annotated[int, Field(ge=1, le=5)] = Field(description="1 to 5: how strong the opening is")
    ending: Annotated[int, Field(ge=1, le=5)] = Field(description="1 to 5: how complete the ending is")
    description: str
    hashtags: Annotated[list[str], Field(max_length=6)]
    edit_note: str
    claims_to_check: list[str]


class Output(BaseModel):
    clips: list[Clip]


class ClipFinder(Agent):
    id, name, tagline = "11", "Clip Finder", "Finds the best Shorts inside a long video, with exact times"
    needs = ("ai", "transcription (only for audio)")
    Input, Output = Input, Output
    instructions = """
You are an editor of short vertical videos.
- The transcript is divided into numbered segments. Choose clips by the numbers of the first and last segment.
- A good clip makes sense alone, opens strongly, holds one idea and ends properly. Fewer good clips are better than weak ones.
- Clips must not overlap.
- The opening line is copied from the first segment.
- Score honestly from 1 to 5. Never predict views and never call a clip viral.
- Do not choose a passage that changes what the speaker meant."""

    def prepare(self, inp, ctx):
        if inp.audio_file:
            if ctx.llm is None:
                raise AgentError("MISSING_CREDENTIAL", "OPENAI_API_KEY is not configured.")
            text = ctx.llm.transcribe(inp.audio_file.filename, inp.audio_file.data)
            ctx.warn("The audio was transcribed without times, so the clips show sentences instead. The cost of the transcription is not in the estimate.")
        else:
            text = "\n".join(inp.transcript_file.pages()) if inp.transcript_file else inp.transcript
        segs = segments(text)
        timed = len(segs) >= 3
        if timed and any(b["start"] < a["start"] for a, b in zip(segs, segs[1:])):
            timed = False
            ctx.warn("The times in the transcript go backwards, so they were not used.")
        if not timed:
            segs = [{"start": None, "end": None, "text": s.strip()} for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()]
        if sum(words(s["text"]) for s in segs) < 80 and ctx.settings.mode != "mock":
            raise AgentError("INVALID_INPUT", "The transcript is too short. Send at least 80 words.")
        body = "\n".join(f"[{n}]{' ' + clock(s['start']) if timed else ''} {s['text']}" for n, s in enumerate(segs, 1))
        info = self.lines(video=inp.video_title, brand=inp.brand, audience=inp.target_audience, number_of_clips=inp.clips, length=f"{inp.min_seconds} to {inp.max_seconds} seconds", platforms=", ".join(inp.platforms))
        return Prepared({"has_times": timed, "segments": len(segs), "_segs": segs}, f"{info}\n\nTRANSCRIPT\n{body}")

    def check(self, inp, prep, out, ctx):
        segs, timed = prep.facts.pop("_segs"), prep.facts["has_times"]
        rows, kept, used, dropped = [], [], set(), 0
        for c in sorted(out.clips, key=lambda c: -(c.clarity + c.interest + c.ending)):
            a, b = c.first_segment, c.last_segment
            if not (1 <= a <= b <= len(segs)) or used & set(range(a, b + 1)):
                dropped += 1
                continue
            text = " ".join(s["text"] for s in segs[a - 1:b])
            length = segs[b - 1]["end"] - segs[a - 1]["start"] if timed else round(words(text) / 2.5)
            if not inp.min_seconds <= length <= inp.max_seconds + 5:
                dropped += 1
                continue
            if not quote_in(c.opening_line, text, 3) or not norm(text).startswith(norm(c.opening_line)[:25]):
                c.opening_line = " ".join(segs[a - 1]["text"].split()[:15])
            used |= set(range(a, b + 1))
            kept.append(c)
            rows.append({"start": clock(segs[a - 1]["start"]) if timed else None, "end": clock(segs[b - 1]["end"]) if timed else None, "seconds": length, "seconds_are_estimated": not timed,
                         "score": round((c.clarity + c.interest + c.ending) / 15 * 100), "last_sentence": " ".join(segs[b - 1]["text"].split()[-15:])})
            if len(kept) == inp.clips:
                break
        if dropped:
            ctx.warn(f"{dropped} clip(s) were removed because they overlapped, did not exist or had the wrong length.")
        if len(kept) < inp.clips:
            ctx.warn(f"Only {len(kept)} good clip(s) were found.")
        out.clips, prep.facts["timing"] = kept, rows
        return out

    def report(self, inp, prep, out):
        t = prep.facts["timing"]
        when = lambda r: f"{r['start']} to {r['end']}" if r["start"] else "No times in the transcript"
        if not out.clips:
            return f"# Clips from {inp.video_title}\n\n**No good clip was found.** No part of this transcript was strong and complete enough on its own, or the parts had the wrong length."
        o = [f"# Clips from {inp.video_title}", table(["#", "Time", "Seconds", "Score", "Topic"], [[n, when(r), r["seconds"], r["score"], c.topic] for n, (c, r) in enumerate(zip(out.clips, t), 1)])]
        for n, (c, r) in enumerate(zip(out.clips, t), 1):
            o.append(f"## {n}. {c.hook_text}\n\n- Time: {when(r)}\n- Starts with: \"{c.opening_line}\"\n- Ends with: \"{r['last_sentence']}\"\n- Why: {c.why}\n- Description: {c.description} {' '.join(c.hashtags)}\n- Editing: {c.edit_note}\n- Check: {'; '.join(c.claims_to_check) or 'nothing'}")
        return "\n\n".join(o)

    TALK = (
        "We opened our cafe three years ago, and in the first year we threw away a lot of food every single day.",
        "I thought that was normal. Every cafe has some waste, right? Then I started to write it down in a notebook.",
        "After one week I saw the problem. Almost everything we threw away was soup and cake.",
        "So we changed one thing. We stopped making soup in the morning and started making it at eleven, in two small pots.",
        "That was it. The second pot only goes on if the first one is half empty before twelve.",
        "If you own a cafe, do this for one week. Write down everything you throw away, and only then change your menu.",
        "Now, people often ask me about prices, because that is the scary part.",
        "For two years I did not raise my coffee price, because I was afraid that my regular customers would leave.",
        "Then the price of milk went up again, and I had to do it. I put a small sign on the counter and explained why.",
        "Do you know how many people complained? Two. And both of them were back the next morning.",
        "I learned that customers do not hate a higher price. They hate a surprise.",
        "So tell them before it happens, tell them why, and look them in the eye when you say it.",
        "What else can I tell you? We also painted the wall, which took much longer than we planned.",
        "My brother chose the colour and we are still talking about it.",
        "The last thing is about quiet days. Tuesday was always empty, and I wanted to close.",
        "Instead I asked the knitting group next door if they needed a table. Now they come every Tuesday with twelve people.",
        "I did not need an advert. I needed to ask one question to the people next door.",
        "So before you spend money on marketing, talk to the ten people closest to your shop.",
        "Thank you for listening, and see you in the next video.",
    )

    @classmethod
    def example(cls):
        t = "\n".join(f"00:{i * 8 // 60:02d}:{i * 8 % 60:02d} {x}" for i, x in enumerate(cls.TALK))
        return dict(video_title="How we run a cafe", target_audience="Cafe owners", transcript=t, clips=3)

    @classmethod
    def sample_output(cls, system, user, schema):
        c = lambda a, b, s: dict(first_segment=a, last_segment=b, opening_line=" ".join(cls.TALK[a - 1].split()[:7]), hook_text="One small thing", topic="Savings", why="Clear", clarity=s, interest=s, ending=s, description="A tip.", hashtags=["#cafe"], edit_note="Cut pauses", claims_to_check=[])
        return dict(clips=[c(1, 3, 5), c(3, 5, 4), c(8, 11, 4), c(19, 99, 3)])
