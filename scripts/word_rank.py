#!/usr/bin/env python3
"""Rank Booky candidates by how much a word BELONGS to one book.

This replaces the judgement call that used to sit at the centre of word selection.
"Accurate to the book" and "a word a real reader would pick" were opinions I asserted;
here they are two measurements:

  salience      how much this book's own corpus uses the word, per 10k tokens
  distinctive   how much more this book uses it than the OTHER books do, and than
                ordinary English does

A word can be frequent and worthless (HANDS, CHILD, FRONT appear everywhere, in every
book, and in every business memo). A word can be rare and perfect (MISER appears four
times in Gild and nowhere else, because it is in the book's own rhyme). Only the ratio
separates them, which is why counting alone kept producing filler.

Three signals, all cheap:

1. **The noun gate.** How often the word follows "the", "a", "her", "his". Things pass,
   verbs and adverbs do not. Without this the ranking is OTHER, UNTIL, FOUND, SINCE.
2. **Cross-book inverse frequency.** Appearing in one or two books' corpora is the
   signal; appearing in ten is furniture. This is plain TF-IDF over the corpus set.
3. **General-English commonness**, from booky/research/google-10k-english.txt (the
   google-10000-english list, rank 1 = "the"). A word in the top ~700 of English is
   everyday vocabulary and needs a much stronger book signal to earn a slot.

Usage:
    python3 scripts/word_rank.py                 # every cached corpus
    python3 scripts/word_rank.py gild one-dark-window
    python3 scripts/word_rank.py --top 25 --min 3
"""

import argparse
import collections
import glob
import json
import math
import os
import re

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORPUS = os.path.join(REPO, "booky", "research", "corpus")
COUNTS = os.path.join(REPO, "booky", "research", "counts")
FREQ = os.path.join(REPO, "booky", "research", "google-10k-english.txt")

MARKUP = re.compile(
    r"\{\{[^{}]*\}\}|\[\[[^\]|]*\||\[\[|\]\]|'''|''|<[^>]+>|\{\||\|\}|"
    r"^[|!].*$|\[https?://\S+|https?://\S+",
    re.MULTILINE,
)

DETERMINER = re.compile(
    r"\b(?:[Tt]he|[Aa]n?|[Hh]is|[Hh]er|[Ii]ts|[Tt]heir|[Tt]his|[Tt]hat|[Oo]ne|[Tt]wo|"
    r"[Tt]hree|[Mm]y|[Yy]our|[Oo]ur|[Ss]ome|[Ee]very|[Aa]nother|[Nn]o)\s+([a-z]{5})(?![A-Za-z'])"
)

# Words that pass the noun gate without being things: adjectives, quantifiers and wiki
# furniture. Kept short on purpose; the ratios do most of the work.
NOT_A_THING = set("""
other great first whole small large young older elder entire exact final later early
least worst right wrong close heavy light quick sharp rough clean dirty quiet happy
brave cruel royal noble human magic major minor awful awake alive ready false usual
total equal fifth sixth tenth third while since until often along among about after
every their there these those which whose means going being doesn didnt wasnt hasnt
youre thats gonna whats could would still never where image title align class style
thing world sound voice smile heart truth death power means right first point words
width color float thumb frame clear table cells white black stubs about pages links
files media video audio notes intro index refer quote short
""".split())


def load_freq():
    rank = {}
    if os.path.exists(FREQ):
        for i, line in enumerate(open(FREQ), start=1):
            w = line.strip().lower()
            if len(w) == 5:
                rank.setdefault(w, i)
    return rank


def tokenize(text):
    """Count lowercase occurrences and capitalised ones SEPARATELY.

    Case is the only cheap signal that separates a character from a thing, and a
    distinctiveness score rewards names above everything else: TARYN, MADOC, LOCKE and
    RYDER are each perfectly specific to one book. Lowercasing the text before counting
    threw that signal away and put four names at the top of the first ranking I ran.

    So: count /[a-z]{5}/ against the ORIGINAL text, count /[A-Z][a-z]{4}/ alongside it,
    and let the caller drop any word that is mostly capitalised. "the Roach" is a person;
    "the acorn" is a thing.
    """
    text = MARKUP.sub(" ", text)
    counts = collections.Counter(
        m.group(1) for m in re.finditer(r"(?<![A-Za-z'])([a-z]{5})(?![A-Za-z'])", text)
    )
    caps = collections.Counter(
        m.group(1).lower()
        for m in re.finditer(r"(?<![A-Za-z'])([A-Z][a-z]{4})(?![A-Za-z'])", text)
    )
    det = collections.Counter(m.group(1) for m in DETERMINER.finditer(text))
    return counts, caps, det, sum(counts.values()), text


def evidence(text, word):
    pat = re.compile(r"[^.!?\n]{0,60}\b" + word + r"\b[^.!?\n]{0,60}", re.IGNORECASE)
    best = ""
    for m in pat.finditer(text):
        s = " ".join(m.group(0).split())
        if 30 < len(s) < 170:
            return s
        if len(s) > len(best):
            best = s
    return best[:170]


def penalty(w):
    p = 0
    if len(set(w)) < len(w):
        p += 1
    if any(c in "JQXZVKWY" for c in w.upper()):
        p += 1
    return p


def booky_state():
    wj = json.load(open(os.path.join(REPO, "booky", "words.json")))
    dic = set(json.load(open(os.path.join(REPO, "booky", "dictionary.json"))))
    return set(wj["queue"]) | set(wj["wordBooks"]), dic


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("books", nargs="*", help="corpus slugs; default all")
    ap.add_argument("--top", type=int, default=18)
    ap.add_argument("--min", type=int, default=3, help="minimum occurrences")
    ap.add_argument("--mindet", type=int, default=2, help="minimum noun hits")
    ap.add_argument("--all", action="store_true", help="include words already used")
    a = ap.parse_args()

    files = sorted(glob.glob(os.path.join(CORPUS, "*.txt")))

    data = {}
    for f in files:
        slug = os.path.basename(f)[:-4]
        counts, caps, det, total, text = tokenize(open(f, encoding="utf-8", errors="replace").read())
        data[slug] = dict(counts=counts, caps=caps, det=det, total=total, text=text)

    # Reader corpora arrive as compact "WORD:count:nounhits" lines instead of raw text,
    # because the quotes live behind a signed-in browser and shipping 140KB of prose
    # back through a tool result costs more than it is worth. Same scoring, no text, so
    # evidence lines for these have to be pulled on demand.
    for f in sorted(glob.glob(os.path.join(COUNTS, "*.txt"))):
        slug = os.path.basename(f)[:-4]
        counts, det = collections.Counter(), collections.Counter()
        header = ""
        for line in open(f, encoding="utf-8"):
            if line.startswith("#"):
                header = line.lstrip("# ").strip()
                continue
            for tok in line.split():
                parts = tok.split(":")
                if len(parts) != 3:
                    continue
                w, c, dn = parts[0].lower(), int(parts[1]), int(parts[2])
                counts[w] += c
                det[w] += dn
        if counts:
            data[slug] = dict(counts=counts, caps=collections.Counter(), det=det,
                              total=sum(counts.values()), text="", header=header)

    nbooks = len(data)
    # Doc-frequency counts a book only where the word is actually SALIENT there, not
    # merely present once. Presence is worthless across corpora of wildly different
    # size: a 2MB wiki contains almost every common word, so a presence count put
    # THING and MOUTH at "8/9 books" alongside a 900-token quote corpus and the
    # inverse-frequency term stopped discriminating entirely.
    SALIENT = 1.0  # occurrences per 10k tokens
    docfreq = collections.Counter()
    for d in data.values():
        tot = max(d["total"], 1)
        for w, c in d["counts"].items():
            if c / tot * 10000 >= SALIENT:
                docfreq[w] += 1

    rank = load_freq()
    taken, dic = booky_state()
    want = a.books or sorted(data)

    print(f"corpora: {nbooks} books, english baseline: {len(rank):,} five-letter words\n")

    for slug in want:
        if slug not in data:
            print(f"-- {slug}: no corpus")
            continue
        d = data[slug]
        rows = []
        for w, c in d["counts"].items():
            W = w.upper()
            if c < a.min or w in NOT_A_THING:
                continue
            if W not in dic:
                continue
            if not a.all and W in taken:
                continue
            dn = d["det"].get(w, 0)
            # The gate scales: a word used 160 times that follows "the" four times is a
            # verb (TAKES, MAKES, GIVES all slipped through a flat floor of 2).
            if dn < a.mindet or dn < 0.25 * c:
                continue
            # Name test: a word written with a capital more often than not is a
            # character or a place, however distinctive it looks.
            cap = d["caps"].get(w, 0)
            if cap > c:
                continue
            # salience: uses per 10k tokens of this book's corpus
            sal = c / max(d["total"], 1) * 10000
            # cross-book: 1 book = strong, all books = furniture
            # In every corpus means furniture, and idf of 0 then zeroes the score
            # outright. A flat "0.4 + idf" let HANDS and TAKES win on volume alone.
            idf = math.log(nbooks / max(docfreq[w], 1))
            # english commonness: top of the list needs a much stronger book signal
            r = rank.get(w)
            # 700 was far too generous: THING sits at english rank #823 and escaped
            # the discount entirely, then won on raw volume. Everyday vocabulary has
            # to be pushed down hard, because a common word can never feel like it
            # belongs to one book.
            common = 1.0 if r is None else min(1.0, (r / 3000.0) ** 0.5)
            score = sal * idf * common
            rows.append((score, W, c, dn, docfreq[w], r))
        rows.sort(reverse=True)

        src = "reader quotes" if not d["text"] else "canon wiki"
        print(f"== {slug}  ({d['total']:,} tokens, {src})")
        if not rows:
            print("   nothing clears the gates\n")
            continue
        for score, W, c, dn, df, r in rows[: a.top]:
            books = f"{df}/{nbooks} books"
            eng = "not in top 10k" if r is None else f"eng #{r}"
            print(f"   {W}  p{penalty(W)}  score {score:6.1f}  {c:3d}x  {dn} noun  {books:12s} {eng}")
            ev = evidence(d["text"], W.lower())[:120] if d["text"] else "(line on demand)"
            print(f"        {ev}")
        print()


if __name__ == "__main__":
    main()
