#!/usr/bin/env python3
"""Booky word sourcing: build a canon corpus from a verified fandom wiki and rank
five-letter candidates.

This is the GENERATION half of booky/docs/WORD-SELECTION-PROMPT.md. It proposes; it
never decides. Reader salience (Goodreads saved quotes, Reddit threads) still has to
come from a browser pass, and Olga still approves every word.

Why a wiki and not the book: the novels are in copyright and no full text is legally
reachable. A fandom wiki is the fandom writing down what it considers worth recording,
in prose, which is a decent proxy for "what a reader would recognise" and is the only
large book-specific corpus that a script can fetch unaided.

Usage:
    python3 scripts/word_sources.py --list
    python3 scripts/word_sources.py crescentcity
    python3 scripts/word_sources.py bloodandash --min 6 --top 40
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Wikis VERIFIED by reading their page titles on 2026-12-04. Never add one without
# checking its content: "empyrean" is a reality-TV wiki, "the-empyrean" is a different
# reality-TV wiki, and neither has anything to do with Fourth Wing. A plausible
# subdomain is not a source.
WIKIS = {
    "acourtofthornsandroses": {
        "books": ["A Court of Thorns and Roses", "A Court of Mist and Fury",
                  "A Court of Silver Flames", "A Court of Wings and Ruin"],
        "verify": ["ACOTAR", "A Court of Mist and Fury"],
    },
    "throneofglass": {
        "books": ["Throne of Glass"],
        "verify": ["Aelin Galathynius", "Adarlan"],
    },
    "bloodandash": {
        "books": ["From Blood and Ash"],
        "verify": ["A Kingdom of Flesh and Fire", "Ascended"],
    },
    "crescentcity": {
        "books": ["House of Earth and Blood"],
        "verify": ["Archesian Amulet", "Midgard"],
    },
    "grishaverse": {
        "books": ["Six of Crows"],
        "verify": ["Ketterdam", "Adrik"],
    },
    "the-folk-of-the-air": {
        "books": ["The Cruel Prince"],
        "verify": ["Annet", "Asha"],
    },
    "zodiac-academy": {
        "books": ["Zodiac Academy"],
        "verify": ["Alejandro Polaris", "Alpha Wolf"],
    },
    "alchemised": {
        "books": ["Alchemised"],
        "verify": ["Animancy", "Apollo Holdfast"],
    },
}

# No wiki exists for these, so they stay on the browser route only.
NO_WIKI = ["Fourth Wing", "Iron Flame", "Zodiac Academy", "One Dark Window",
           "The Cruel Prince", "The Bridge Kingdom", "Phantasma", "Quicksilver",
           "Conform", "Gild", "The Serpent and the Wings of Night"]

UA = "booky-word-research/1.0 (personal word game; contact via site)"


def api(subdomain, params):
    params = dict(params)
    params["format"] = "json"
    url = f"https://{subdomain}.fandom.com/api.php?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def verify(subdomain):
    """Refuse to use a wiki whose content does not match what we expect."""
    want = WIKIS[subdomain]["verify"]
    titles = set()
    for letter_batch in (None,):
        d = api(subdomain, {"action": "query", "list": "allpages", "aplimit": 500})
        titles |= {p["title"] for p in d["query"]["allpages"]}
    missing = [w for w in want if w not in titles]
    if missing:
        raise SystemExit(
            f"REFUSING {subdomain}: expected pages not found: {missing}\n"
            "The subdomain resolves but the content is a different fiction. "
            "Verify by hand and update WIKIS."
        )
    return True


def fetch_wikitext(subdomain, page_cap=4000, verbose=True):
    """Pull every page's wikitext, following continuation."""
    out = []
    cont = {}
    fetched = 0
    while True:
        params = {
            "action": "query", "generator": "allpages", "gaplimit": 50,
            "prop": "revisions", "rvprop": "content", "rvslots": "main",
        }
        params.update(cont)
        d = api(subdomain, params)
        pages = d.get("query", {}).get("pages", {})
        for v in pages.values():
            try:
                out.append(v["revisions"][0]["slots"]["main"]["*"])
            except (KeyError, IndexError):
                pass
        fetched += len(pages)
        if verbose:
            print(f"    {fetched} pages, {sum(len(t) for t in out):,} chars",
                  file=sys.stderr)
        if "continue" not in d or fetched >= page_cap:
            break
        cont = d["continue"]
        time.sleep(0.3)
    return out


MARKUP = re.compile(
    r"\{\{[^{}]*\}\}|\[\[[^\]|]*\||\[\[|\]\]|'''|''|<[^>]+>|"
    r"\{\||\|\}|^[|!].*$|\[https?://\S+|https?://\S+",
    re.MULTILINE,
)

# Wiki furniture and editorial vocabulary: present because it is a wiki, not because
# it is in the book. Counting these is how you end up proposing NOVEL and ABOUT.
WIKI_STOP = {
    "image", "title", "align", "class", "style", "width", "color", "right", "float",
    "small", "quote", "notes", "intro", "index", "infob", "citat", "refer", "pages",
    "wikis", "fanon", "canon", "edits", "links", "files", "media", "video", "audio",
    "thumb", "frame", "clear", "table", "cells", "bgcol", "white", "black", "false",
    "stubs", "about", "where", "while", "which", "there", "their", "these", "those",
    "would", "could", "being", "after", "later", "first", "known", "named", "shown",
    "tells", "seems", "later", "using", "takes", "makes", "calls", "finds", "comes",
    "gives", "keeps", "wants", "tries", "turns", "looks", "feels", "knows", "asked",
    "began", "books", "novel", "story", "plots", "chapt", "serie", "sequel",
}


# Words that pass the determiner gate but are not things: adjectives and quantifiers
# that sit happily after "the". Without this list the top of the ranking is OTHER,
# GREAT, FIRST, WHOLE.
NOT_A_THING = {
    "other", "great", "first", "whole", "small", "large", "young", "older", "elder",
    "entire", "exact", "final", "later", "early", "least", "worst", "right", "wrong",
    "close", "heavy", "light", "quick", "sharp", "rough", "clean", "dirty", "quiet",
    "happy", "brave", "cruel", "royal", "noble", "human", "magic", "major", "minor",
    "awful", "awake", "alive", "ready", "false", "usual", "total", "equal", "fifth",
    "sixth", "tenth", "third", "under", "above", "while", "since", "until", "often",
    "along", "among", "about", "after", "every", "their", "there", "these", "those",
    "which", "whose", "means", "point", "place", "forms", "group", "times",
}

DETERMINER = re.compile(
    r"\b(?:the|a|an|his|her|its|their|this|that|one|two|three|some|each|"
    r"every|another|those|these|my|your|our)\s+([a-z]{5})(?![A-Za-z'])"
)


def tokens(texts):
    """Count five-letter lowercase tokens, and separately count how often each one
    follows a determiner.

    The determiner count is the noun test. "the chair" and "her glove" are things;
    UNTIL, SINCE, FOUND and BUILT almost never follow a determiner, so they drop out
    without needing a part-of-speech library. This is the gate that turns a frequency
    list (worthless: it ranks OTHER and FOUND first) into a list of objects.
    """
    counts = {}
    det = {}
    total = 0
    for t in texts:
        t = MARKUP.sub(" ", t)
        # Lowercase-only: a capitalised five-letter token is a proper name, which the
        # penalty model already prices at minus seven points. We want common nouns.
        for m in re.finditer(r"(?<![A-Za-z'])([a-z]{5})(?![A-Za-z'])", t):
            w = m.group(1)
            total += 1
            counts[w] = counts.get(w, 0) + 1
        for m in DETERMINER.finditer(t):
            w = m.group(1)
            det[w] = det.get(w, 0) + 1
    return counts, det, total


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
    return set(wj["queue"]), set(wj["wordBooks"]), dic


def context(texts, word, limit=2):
    """Return real lines carrying the word, so the count is never the only evidence."""
    hits = []
    pat = re.compile(r"[^.\n]*\b" + word + r"\b[^.\n]*", re.IGNORECASE)
    for t in texts:
        clean = MARKUP.sub(" ", t)
        for m in pat.finditer(clean):
            s = " ".join(m.group(0).split())
            if 25 < len(s) < 180:
                hits.append(s)
                if len(hits) >= limit:
                    return hits
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("wiki", nargs="?", help="verified wiki key")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--min", type=int, default=5, help="minimum occurrences")
    ap.add_argument("--top", type=int, default=30)
    ap.add_argument("--pages", type=int, default=4000)
    a = ap.parse_args()

    if a.list or not a.wiki:
        print("Verified wikis (canon corpus available):")
        for k, v in WIKIS.items():
            print(f"  {k:26s} -> {', '.join(v['books'])}")
        print("\nNo wiki, browser route only:")
        for b in NO_WIKI:
            print(f"  {b}")
        return

    if a.wiki not in WIKIS:
        raise SystemExit(f"unknown wiki {a.wiki!r}; run --list")

    print(f"verifying {a.wiki} ...", file=sys.stderr)
    verify(a.wiki)
    print("  identity ok", file=sys.stderr)
    texts = fetch_wikitext(a.wiki, page_cap=a.pages)
    counts, det, total = tokens(texts)
    queued, mapped, dic = booky_state()

    rows = []
    for w, c in counts.items():
        W = w.upper()
        if c < a.min or w in WIKI_STOP or w in NOT_A_THING:
            continue
        if W not in dic or W in queued or W in mapped:
            continue
        # Boilerplate guard from the prompt doc: anything near-ubiquitous is furniture.
        if c > 0.02 * total:
            continue
        d = det.get(w, 0)
        # The noun gate: it has to behave like a thing, not just occur.
        if d < 3 or d < 0.20 * c:
            continue
        rows.append((penalty(W), -d, W, c, d))
    rows.sort()

    print(f"\ncorpus: {len(texts)} pages, {total:,} five-letter lowercase tokens")
    print(f"books:  {', '.join(WIKIS[a.wiki]['books'])}")
    print(f"free candidates (in dictionary, never queued, never mapped), min {a.min}")
    print("ranked by determiner hits (the noun test), not raw frequency:\n")
    for pen, negd, W, c, d in rows[: a.top]:
        lines = context(texts, W.lower(), 1)
        line = lines[0] if lines else "(no line found)"
        print(f"  {W}  p{pen}  {c:3d}x  {d:3d} as noun   {line[:100]}")
    if not rows:
        print("  none")


if __name__ == "__main__":
    main()
