import re

def find_terms(text):
    # Includes uppercase terms (OROP) and mixed-case forms (GeM, MoD).
    words = re.findall(r"\b[A-Za-z][A-Za-z0-9]{1,14}\b", text)
    return list(dict.fromkeys(w for w in words if sum(c.isupper() for c in w) >= 2 or re.fullmatch(r"[A-Z]+[0-9]+", w)))


def explicit_expansion(text, term):
    # Look immediately before "(TERM)" for a phrase with matching initials.
    for match in re.finditer(r"\(\s*" + re.escape(term) + r"\s*\)", text):
        words = re.findall(r"[A-Za-z]+", text[:match.start()])[-15:]
        for start in range(len(words) - 1, -1, -1):
            phrase = words[start:]
            initials = "".join(w[0] for w in phrase)
            if initials.casefold() == term.casefold():
                return " ".join(phrase)
    # Some PDFs use TERM (Full Name), or give the full title separately.
    def initials(phrase):
        return "".join(word[0] for word in re.findall(r"[A-Za-z]+", phrase)).lower()

    for match in re.finditer(r"\b" + re.escape(term) + r"\s*\(([^()]{3,100})\)", text):
        if initials(match[1]) == term.lower():
            return match[1].strip()

    definition = re.search(r"what is\s+" + re.escape(term) +
                           r"\s*\?\s*([A-Za-z ,\-]{3,80}?)\s+means\b", text, re.I)
    if definition and initials(definition[1]) == term.lower():
        return definition[1].strip()

    # Accept a separate title only when the same letters imply one unique phrase.
    words = list(re.finditer(r"\b[A-Za-z]+\b", text))
    candidates = {}
    for start in range(len(words) - len(term) + 1):
        group = words[start:start + len(term)]
        phrase = text[group[0].start():group[-1].end()]
        if (all(w[0][0].isupper() for w in group)
                and re.fullmatch(r"[A-Za-z ,\-]+", phrase)
                and initials(phrase) == term.lower()):
            key = " ".join(w[0].lower() for w in group)
            candidates[key] = phrase
    if len(candidates) == 1:
        return next(iter(candidates.values()))
    return None


def source_summary(text):
    sentences = re.split(r"(?<=[.!?])\s+", text)
    cues = ("is aimed at", "means ", "this implies", "objective", "approved", "launched")
    candidates = [s for s in sentences if 8 <= len(s.split()) <= 65 and s.endswith((".", "!", "?"))]
    ranked = sorted(candidates, key=lambda s: next(
        (i for i, cue in enumerate(cues) if cue in s.lower()), len(cues)))
    selected = []
    for sentence in ranked:
        if sum(len(s.split()) for s in selected) + len(sentence.split()) <= 120:
            selected.append(sentence)
        if len(selected) == 3:
            break
    return " ".join(sorted(selected, key=text.index))


