# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The fixed form of the explanation of a failed run: cause, where, what to do, how sure the model is and one line of the log that shows it. The quoted line is looked for in the text that was really
sent: when it is not there letter for letter, the answer is marked as having no proof and its confidence is not believed."""
import re

FIELDS = ("cause", "where", "do", "confidence", "quote")
LABELS = {"cause": "CAUSE", "where": "WHERE", "do": "DO", "confidence": "CONFIDENCE", "quote": "QUOTE"}
CONFIDENCE = ("high", "medium", "unknown")
MIN_QUOTE = 6
_LINE = re.compile(r"(?im)^[ \t>*#-]*\**(CAUSE|WHERE|DO|CONFIDENCE|QUOTE)\**[ \t]*:\**[ \t]*(.*)$")


def task(language):
    """What the model is asked to do with the data of a failed run."""
    return ("Explain why this CI run failed. Answer with exactly these five lines, the labels in English as written here and one line each:\n"
            f"CAUSE: the most probable cause, in {language}\n"
            f"WHERE: the file, step or test involved\n"
            f"DO: what to look at or change first, in {language}\n"
            "CONFIDENCE: high, medium or unknown\n"
            "QUOTE: one line of the data, copied character for character, that shows the cause\n"
            f"Use only what the data says: do not invent a file, a reason or an error that is not written there. Read the lines that say what went wrong before the end of the log. When the data does not show the cause, "
            f"write CAUSE: unknown (in {language}), CONFIDENCE: unknown and QUOTE: the line that comes closest.")


def _flat(text):
    return re.sub(r"\s+", " ", str(text or "").replace("\u2026", "...")).strip()      # a model writes three dots where the log has one ellipsis


def parse(text, sent, cleaner=None):
    """{"cause", "where", "do", "confidence", "quote", "proof"} from the answer, or None when it does not have the form. `sent` is the data that went to the model and `cleaner` the same cleaning the
    answer went through (so that a line with an address in it can still be found)."""
    found = {}
    for label, value in _LINE.findall(str(text or "")):
        found.setdefault(label.lower(), _flat(value))
    if not found.get("cause"):
        return None
    out = {key: found.get(key, "")[:400] for key in FIELDS}
    quote = out["quote"].strip()
    for mark in ("`", '"', "'"):
        if len(quote) > 1 and quote.startswith(mark) and quote.endswith(mark):
            quote = quote[1:-1].strip()
    quote = re.sub(r"\s*\(x\d+\)$", "", quote)
    haystack = [_flat(cleaner(line) if cleaner else line) for line in str(sent or "").splitlines()]
    out["quote"] = quote
    out["proof"] = len(quote) >= MIN_QUOTE and any(_flat(quote) in line for line in haystack)
    sure = out["confidence"].strip().lower().split(" ")[0].strip(".,;")
    out["confidence"] = sure if sure in CONFIDENCE and out["proof"] else "unknown"
    return out
