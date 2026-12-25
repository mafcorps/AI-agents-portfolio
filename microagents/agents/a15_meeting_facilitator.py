import calendar
import re
from datetime import date, timedelta

from pydantic import BaseModel, Field, model_validator

from ..core.contract import Agent, AgentInput, FileInput, Prepared
from ..core.errors import AgentError
from ..core.text import bullets, norm, quote_in, spoken_in, table, words

DAYS = {d: i for i, names in enumerate([("monday", "segunda", "segunda feira", "maandag"), ("tuesday", "terça", "terça feira", "dinsdag"), ("wednesday", "quarta", "quarta feira", "woensdag"), ("thursday", "quinta", "quinta feira", "donderdag"),
                                      ("friday", "sexta", "sexta feira", "vrijdag"), ("saturday", "sábado", "zaterdag"), ("sunday", "domingo", "zondag")]) for d in names}
MONTHS = {m.lower(): i for i, m in enumerate(calendar.month_name) if m} | {"janeiro": 1, "fevereiro": 2, "março": 3, "abril": 4, "maio": 5, "junho": 6, "julho": 7, "agosto": 8, "setembro": 9, "outubro": 10, "novembro": 11, "dezembro": 12}
TBC = "To be confirmed"


def resolve_deadline(phrase: str, meeting: date) -> date | None:
    """Turn the spoken words into a date only when they have one meaning."""
    p = norm(phrase)
    m = re.search(r"\b(\d{4}) (\d{2}) (\d{2})\b", p)
    try:
        if m:
            return date(*map(int, m.groups()))
        m = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?(?: of| de)? ([a-zç]+)(?:(?: de)? (\d{4}))?\b", p) or None
        if m and m[2] in MONTHS:
            d, mo, y = int(m[1]), MONTHS[m[2]], m[3]
        else:
            m = re.search(r"\b([a-zç]+) (\d{1,2})(?:st|nd|rd|th)?(?:,? (\d{4}))?\b", p)
            if m and m[1] in MONTHS:
                d, mo, y = int(m[2]), MONTHS[m[1]], m[3]
            else:
                m = None
        if m:
            got = date(int(y) if y else meeting.year, mo, d)
            return got if y or got >= meeting else date(meeting.year + 1, mo, d)
    except ValueError:
        return None
    m = re.search(r"\b(?:dia|the|op de|de) (\d{1,2})(?:st|nd|rd|th|e)?\b(?! (?:dias|days|dagen|horas|euros?))", p)
    if m:
        try:
            got = meeting.replace(day=int(m[1]))
            if got < meeting:
                got = got.replace(year=got.year + got.month // 12, month=got.month % 12 + 1)
            return got
        except ValueError:
            return None
    if re.search(r"\b(day after tomorrow|depois de amanhã|overmorgen)\b", p):
        return meeting + timedelta(2)
    if re.search(r"\b(tomorrow|amanhã|morgen)\b", p):
        return meeting + timedelta(1)
    if re.search(r"\b(today|hoje|vandaag)\b", p):
        return meeting
    m = re.search(r"\b(?:in|within|daqui a|em|over) (\d{1,3}) (day|week|dia|semana|dag|week)", p)
    if m:
        return meeting + timedelta(int(m[1]) * (7 if m[2] in ("week", "semana") else 1))
    if re.search(r"\b(next|próxim[ao]|volgende|week|semana)\b", p):
        return None  # "next Friday" can mean two dates
    hits = {DAYS[d] for d in DAYS if re.search(rf"\b{d}\b", p)}
    if len(hits) == 1:
        return meeting + timedelta((hits.pop() - meeting.weekday() - 1) % 7 + 1)
    return None


class Input(AgentInput):
    title: str = Field(min_length=2, max_length=300)
    meeting_date: date
    participants: list[str] = Field(min_length=1, max_length=100)
    transcript: str = Field("", max_length=200_000)
    transcript_file: FileInput | None = None
    audio_file: FileInput | None = None

    @model_validator(mode="after")
    def _one(self):
        if sum(map(bool, (self.transcript, self.transcript_file, self.audio_file))) != 1:
            raise ValueError("send exactly one of transcript, transcript_file or audio_file")
        return self


class Decision(BaseModel):
    decision: str
    quote: str = Field(description="Words that show the group agreed")


class Task(BaseModel):
    task: str
    owner: str = Field(description="Name of a participant, or empty")
    deadline_words: str = Field(description="The deadline exactly as it was said, or empty")
    quote: str = Field(description="Words that show the task was accepted or given")


class Output(BaseModel):
    summary: str
    decisions: list[Decision]
    tasks: list[Task]
    proposals_not_decided: list[str]
    open_questions: list[str]
    next_meeting_words: str


class MeetingFacilitator(Agent):
    id, name, tagline = "15", "Meeting Facilitator", "Writes the minutes and the task list, with proof for every decision"
    needs = ("ai", "transcription (only for audio)", "Trello or Notion (optional)")
    Input, Output = Input, Output
    instructions = """
You write minutes that people who missed the meeting can trust.
- A decision needs clear agreement, with a quote. Copy one continuous piece of the transcript, best the sentence where the decision is said. A suggestion that nobody confirmed goes under proposals_not_decided.
- A task needs a quote. The owner is a participant who accepted it or was clearly given it. Otherwise leave the owner empty.
- Copy the deadline exactly as it was said. Do not calculate dates.
- Leave out private remarks that have nothing to do with the work."""

    def prepare(self, inp, ctx):
        if inp.audio_file:
            if ctx.llm is None:
                raise AgentError("MISSING_CREDENTIAL", "OPENAI_API_KEY is not configured.")
            text = ctx.llm.transcribe(inp.audio_file.filename, inp.audio_file.data)
            ctx.warn("The transcript does not show who speaks, so check the owners. The cost of the transcription is not in the estimate.")
        else:
            text = "\n".join(inp.transcript_file.pages()) if inp.transcript_file else inp.transcript
        if words(text) < 20 and ctx.settings.mode != "mock":
            raise AgentError("INVALID_INPUT", "The transcript is too short to write minutes.")
        info = self.lines(meeting=inp.title, date=inp.meeting_date, participants=", ".join(inp.participants))
        return Prepared({}, f"{info}\n\nTRANSCRIPT\n{text}")

    def check(self, inp, prep, out, ctx):
        src = prep.content
        good = [d for d in out.decisions if spoken_in(d.quote, src)]
        moved = [d.decision for d in out.decisions if d not in good]
        if moved:
            ctx.warn(f"{len(moved)} decision(s) without proof were moved to the proposals: {'; '.join(moved)}.")
            ctx.need_review("A possible decision has no proof")
        out.decisions, out.proposals_not_decided = good, out.proposals_not_decided + moved
        rows, names = [], {}
        for p in inp.participants:
            names[norm(p)] = p
        firsts = [norm(p).split()[0] for p in inp.participants if norm(p)]
        for p in inp.participants:
            f = norm(p).split()[0] if norm(p) else ""
            if f and firsts.count(f) == 1:
                names.setdefault(f, p)
        kept = []
        for t in out.tasks:
            if not spoken_in(t.quote, src):
                ctx.warn(f"A task without proof was removed: {t.task}.")
                continue
            t.owner = names.get(norm(t.owner), "")
            if t.deadline_words and not quote_in(t.deadline_words, src, 3):
                t.deadline_words = ""
            due = resolve_deadline(t.deadline_words, inp.meeting_date) if t.deadline_words else None
            rows.append({"task": t.task, "owner": t.owner or TBC, "deadline": due.isoformat() if due else TBC, "deadline_words": t.deadline_words, "status": "To do", "quote": t.quote})
            kept.append(t)
            ctx.cite(t.quote, "Transcript")
        for d in good:
            ctx.cite(d.quote, "Transcript")
        if any(TBC in (r["owner"], r["deadline"]) for r in rows):
            ctx.need_review("Some tasks have no clear owner or deadline")
        out.tasks, prep.facts["action_items"] = kept, rows
        return out

    def report(self, inp, prep, out):
        rows = prep.facts["action_items"]
        return "\n\n".join([f"# Minutes: {inp.title}", f"{inp.meeting_date}. Present: {', '.join(inp.participants)}.", out.summary, "## Decisions\n\n" + bullets(f"{d.decision} (\"{d.quote}\")" for d in out.decisions) if out.decisions else "## Decisions\n\nNo confirmed decision.",
                            "## Tasks\n\n" + table(["Task", "Owner", "Deadline", "As said"], [[r["task"], r["owner"], r["deadline"], r["deadline_words"]] for r in rows]), "## Suggested, not decided\n\n" + bullets(out.proposals_not_decided),
                            "## Open questions\n\n" + bullets(out.open_questions), f"## Next meeting\n\n{out.next_meeting_words or 'Not mentioned'}"])

    @classmethod
    def example(cls):
        return dict(title="Weekly", meeting_date="2026-12-23", participants=["Ana Silva", "Rui Costa"], transcript="Ana: Shall we open on Sundays? Rui: Let's think about it. Ana: We agreed to raise the lunch price to 12 euros. Rui: Yes, agreed. Rui: I will print the new menu by Friday. Ana: Someone should call the supplier.")

    @classmethod
    def sample_output(cls, system, user, schema):
        return dict(summary="Prices and menu.", decisions=[dict(decision="Lunch costs 12 euros", quote="We agreed to raise the lunch price to 12 euros"), dict(decision="Open on Sundays", quote="We will open every Sunday")],
                    tasks=[dict(task="Print the menu", owner="Rui", deadline_words="by Friday", quote="I will print the new menu by Friday"), dict(task="Call the supplier", owner="Somebody", deadline_words="", quote="Someone should call the supplier")], proposals_not_decided=[], open_questions=["Sundays?"], next_meeting_words="")
