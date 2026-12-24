"""Small keyword search (BM25) over documents. No index, no server, no extra dependency."""
import math
import re
from collections import Counter

from .text import chunks, norm

STOP = set("a an the of to in on for and or is are be do does did can could will would i you we they it my your our this that with at by from as if how what when where who which not have has had there "
           "o os as um uma de do da dos das em no na nos nas para por e ou que se com como quando onde qual quais nao não eu voces é sao são tem posso "
           "de het een van en in op te dat die is zijn ik je jij wij met voor hoe wat wanneer waar kan "
           "el la los las un una y con por para como cuando donde der die das und ist ein eine le les des et est".split())


def terms(s: str) -> list[str]:
    out = []
    for w in re.findall(r"\w+", norm(s)):
        if w in STOP or len(w) < 2:
            continue
        for suf in ("ing", "ies", "es", "s"):  # light stemming is enough for matching
            if w.endswith(suf) and len(w) - len(suf) >= 4:
                w = w[: -len(suf)]
                break
        out.append(w)
    return out


def best_passages(question: str, docs: list[tuple[str, int, str]], k: int = 6, size: int = 900) -> list[dict]:
    """docs is a list of (document name, page, text). Return the k best passages with a score above zero."""
    items = [{"doc": d, "page": p, "text": c} for d, p, t in docs for c in chunks(t, size)]
    q = set(terms(question))
    bags = [Counter(terms(i["text"])) for i in items]
    n = len(items)
    if not n or not q:
        return []
    avg = sum(sum(b.values()) for b in bags) / n or 1
    df = {t: sum(t in b for b in bags) for t in q}
    for i, b in zip(items, bags):
        ln = sum(b.values())
        i["score"] = sum(math.log(1 + (n - df[t] + .5) / (df[t] + .5)) * b[t] * 2.2 / (b[t] + 1.2 * (.25 + .75 * ln / avg)) for t in q if b[t])
    return sorted((i for i in items if i["score"] > 0), key=lambda i: -i["score"])[:k]
