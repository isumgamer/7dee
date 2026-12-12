"""Rhyme by SOUND (not spelling), with Dreyy's own pronunciations on top.
Ideas borrowed (methods only, no lyric data): CMU Pronouncing Dictionary for sounds,
DopeLearning's "rhyme density", Hirjee-style multisyllable / internal rhyme checks."""
import re

try:
    import pronouncing
except ImportError:  # still works, just rougher
    pronouncing = None

# How Dreyy SAYS it. Add more as he corrects us. Values are ARPAbet phones.
DRE_SAYS = {
    "sight": "S EY1",          # "say-ee": rhymes with say/way for Dre
    "een": "IY1 N",           # "even"
    "even": "IY1 N",
    "ima": "AY1 M AH0",
    "jus": "JH AH1 S",
    "za": "Z AA1",
    "opps": "AA1 P S",
    "lil": "L IH1 L",
}

VOWELS = "AA AE AH AO AW AY EH ER EY IH IY OW OY UH UW".split()
_SPELL_VOWELS = re.compile(r"[aeiouy]+")


def words(line):
    return re.findall(r"[a-z']+", line.lower().replace("'", ""))


def phones(word):
    w = word.lower().strip("'")
    if w in DRE_SAYS:
        return DRE_SAYS[w]
    if w.endswith("in") and not w.endswith("ain") and pronouncing:  # walkin -> walking
        p = pronouncing.phones_for_word(w + "g")
        if p:
            return p[0].replace(" NG", " N")
    if pronouncing:
        p = pronouncing.phones_for_word(w)
        if p:
            return p[0]
    return None


def syllables(word):
    p = phones(word)
    if p:
        return sum(1 for ph in p.split() if ph[-1].isdigit())
    return max(1, len(_SPELL_VOWELS.findall(word.lower())))


def rhyme_tail(word, n_vowels=1):
    """Sound from the n-th last vowel to the end, stress marks dropped. None if unknown."""
    p = phones(word)
    if not p:
        return None
    ph = [re.sub(r"\d", "", x) for x in p.split()]
    idx = [i for i, x in enumerate(ph) if x in VOWELS]
    if not idx:
        return None
    start = idx[-min(n_vowels, len(idx))]
    return " ".join(ph[start:])


def vowel_seq(line):
    seq = []
    for w in words(line):
        p = phones(w)
        if p:
            seq += [re.sub(r"\d", "", x) for x in p.split() if x[-1].isdigit()]
    return seq


def end_match(a, b):
    """How many vowel sounds the two line endings share, counted from the end (multisyllable rhyme)."""
    va, vb = vowel_seq(a), vowel_seq(b)
    n = 0
    while n < min(len(va), len(vb)) and va[-1 - n] == vb[-1 - n]:
        n += 1
    return n


def rhyme_density(line):
    """Share of stressed vowel sounds that repeat inside the line (internal rhyme)."""
    v = vowel_seq(line)
    if len(v) < 2:
        return 0.0
    repeats = sum(1 for i, x in enumerate(v) if x in v[:i] + v[i + 1:])
    return round(repeats / len(v), 2)


def report(text):
    """Plain numbers the grader reads before scoring."""
    lines = [l.strip() for l in re.split(r"[\n/|]+", text) if l.strip()]
    out = []
    for l in lines:
        ws = words(l)
        syl = sum(syllables(w) for w in ws)
        last = ws[-1] if ws else ""
        out.append(f"- \"{l}\": {syl} syllables, ends on {last} [{rhyme_tail(last) or '?'}], internal rhyme {rhyme_density(l)}")
    for i in range(len(lines) - 1):
        m = end_match(lines[i], lines[i + 1])
        out.append(f"- lines {i + 1} and {i + 2} share the last {m} vowel sound(s)")
    halves = [h for h in re.split(r",", lines[0]) if h.strip()] if len(lines) == 1 else []
    if len(halves) == 2:
        out.append(f"- the two halves share the last {end_match(*halves)} vowel sound(s)")
    return "\n".join(out)


if __name__ == "__main__":
    import sys
    print(report(" / ".join(sys.argv[1:]) or "run to the car and i'm out of their sight / hop in the whip, i don't care what they say"))
