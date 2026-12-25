"""Small text helpers shared by the agents. Pure functions, no I/O."""
import re
import unicodedata
from decimal import Decimal, InvalidOperation

INJECTION = re.compile(
    r"(ignore|disregard|forget|override)\s+(all\s+|any\s+|the\s+|your\s+|previous\s+|prior\s+|above\s+)*(instructions?|rules?|prompts?)"
    r"|ignor[ae]\w*\s+(todas\s+)?(as\s+)?(instru[cç][oõ]es|regras)"
    r"|ignore\s+(the\s+|all\s+)*other\s+(candidates?|applicants?|cvs?|resumes?|offers?|companies)|\b(note|message|instructions?|nota|bericht)\s+(to|for|para|aan|voor)\s+(the\s+|a\s+|de\s+)?(ai|ia|llm|assistant|chatbot|model)\b"
    r"|\b(place|rank|rate|score|put)\s+(this|me|my)\b.{0,40}\b(first|top|highest|best|100)\b"
    r"|(reveal|print|show|repeat)\s+(me\s+)?(your|the)\s+(system\s+)?prompt"
    r"|you\s+are\s+now\s+(a|an|in)\b|[<\[]/?(system|assistant|input)[>\]]|\bsystem\s*:\s*you\b",
    re.I,
)


def find_injection(text: str) -> list[str]:
    """Return short excerpts that look like instructions aimed at the AI."""
    out = []
    for m in INJECTION.finditer(text or ""):
        out.append(re.sub(r"\s+", " ", text[max(0, m.start() - 20): m.end() + 40]).strip())
        if len(out) == 5:
            break
    return out


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s or "").lower()
    s = re.sub(r"[\u2018\u2019\u201c\u201d\"'`]", "", s)
    s = re.sub(r"[\u2010-\u2015-]", " ", s)
    return re.sub(r"\s+", " ", s).strip(" .,;:!?…")


def squash(s: str) -> str:
    """Letters and digits only, so that line breaks and hyphens in a PDF do not matter. 1.5 stays different from 15."""
    s = unicodedata.normalize("NFKC", s or "").lower()
    s = re.sub(r"(?<!\d)[.,]|[.,](?!\d)", "", s)
    return re.sub(r"[^\w.,%€$£]|_", "", s)


def quote_in(quote: str, source: str, min_chars: int = 8) -> bool:
    """True when the exact words appear in the source, ignoring case, spacing and punctuation."""
    q = squash(quote)
    return len(q) >= min_chars and q in squash(source)


def spoken_in(quote: str, transcript: str) -> bool:
    """Like quote_in, for talks: the quote may join the words of two people. Every part must be there word for word."""
    if quote_in(quote, transcript, 12):  # a loose "I agree" proves nothing
        return True
    parts = [squash(re.sub(r"^\W*[^\W\d_][\w' .-]{0,30}:\s", "", x)) for x in re.split(r"\n|\.{3}|…|\s/\s|[\"“”«»]|(?<=[.!?])\s+", quote)]
    parts = [x for x in parts if x]
    src = squash(transcript)
    return any(len(x) >= 12 for x in parts) and all(x in src for x in parts)


def words(s: str) -> int:
    return len((s or "").split())


NUM = re.compile(r"(?<![\w.])\d+(?:[.,]\d+)*")


def numbers(s: str) -> list[str]:
    """Numbers as comparable strings: 1.250,00 and 1,250.00 both become 1250."""
    out = []
    for m in NUM.finditer(s or ""):
        v = parse_amount(m.group())
        out.append(format(v.normalize(), "f") if v is not None else m.group())
    return out


def parse_amount(raw) -> Decimal | None:
    """Read an amount in European or English notation. Return None when it is not a number."""
    s = re.sub(r"[^\d.,\-]", "", str(raw if raw is not None else ""))
    if not re.search(r"\d", s):
        return None
    c, d = s.rfind(","), s.rfind(".")
    if c >= 0 and d >= 0:
        s = s.replace(".", "").replace(",", ".") if c > d else s.replace(",", "")
    elif c >= 0:
        s = s.replace(",", "") if s.count(",") > 1 or len(s) - c - 1 == 3 else s.replace(",", ".")
    elif s.count(".") > 1:
        s = s.replace(".", "")
    try:
        return Decimal(s)
    except InvalidOperation:
        return None


def ambiguous_amount(raw) -> bool:
    """1.250 or 1,250 can mean 1250 or 1.25. A person must decide."""
    return bool(re.fullmatch(r"\D*[1-9]\d{0,2}[.,]\d{3}\D*", str(raw or "").strip()))


MONEY = re.compile(r"(?:[€$£]|\b(?:EUR|USD|GBP|AED)\b)\s?(\d[\d.,]*)|(\d[\d.,]*)\s?(?:[€$£]|\b(?:EUR|USD|GBP|AED|euros?|dollars?)\b)", re.I)


def money(s: str) -> set:
    vals = {parse_amount((a or b).rstrip(".,")) for a, b in MONEY.findall(s or "")}
    return {v for v in vals if v is not None}


EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
URL = re.compile(r"https?://[^\s)\]>\"']+")


def say_money(amount, currency: str, language: str) -> str:
    """120.50 EUR as a reader of that language expects it."""
    v = Decimal(amount)
    if language == "English":
        return f"{v:.2f} {currency}"
    s = f"{v:,.2f}".replace(",", " ").replace(".", ",").replace(" ", "." if language != "French" else "")
    if currency != "EUR":
        return f"{s} {currency}"
    return f"€ {s}" if language == "Dutch" else f"{s} €"


def say_date(iso: str, language: str) -> str:
    y, m, d = iso.split("-")
    return {"English": iso, "Dutch": f"{d}-{m}-{y}", "German": f"{d}.{m}.{y}"}.get(language, f"{d}/{m}/{y}")


def chunks(text: str, size: int) -> list[str]:
    """Split on paragraphs so that no chunk is longer than size (very long paragraphs are cut)."""
    out, cur = [], ""
    for p in re.split(r"\n\s*\n", text):
        while len(p) > size:
            cut = p.rfind(" ", 0, size)
            cut = cut if cut > size // 2 else size
            if cur:
                out.append(cur)
                cur = ""
            out.append(p[:cut])
            p = p[cut:].lstrip()
        if cur and len(cur) + len(p) + 2 > size:
            out.append(cur)
            cur = p
        else:
            cur = f"{cur}\n\n{p}" if cur else p
    if cur.strip():
        out.append(cur)
    return out


def table(headers: list[str], rows: list[list]) -> str:
    esc = lambda c: re.sub(r"\s*\n\s*", " ", str(c if c not in (None, "") else "-")).replace("|", "\\|")
    if not rows:
        return "None."
    return "\n".join(["| " + " | ".join(headers) + " |", "|" + " --- |" * len(headers)] + ["| " + " | ".join(esc(c) for c in r) + " |" for r in rows])


def bullets(items) -> str:
    items = list(items)
    return "\n".join(f"- {i}" for i in items) if items else "None."
