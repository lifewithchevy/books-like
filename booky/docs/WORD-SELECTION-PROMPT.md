# Booky word selection: the prompt I run on myself

Paste this whole file as the instruction for any word-research run, scheduled or manual.
It replaces every earlier method.

The change from the old version: I used to start from statistics and then ask whether a
reader would like the result. That ordering produced character names and filler verbs,
because the maths ranks those first. This version starts where a reader starts, and uses
the statistics only to kill bad candidates, never to generate them.

---

## The bar

A word a romantasy reader would be happy to see, that happens to be anchored to a book.
Not "the word most statistically specific to this book."

The best days the game has ever had were CHAIR (Iron Flame), BAGEL (Fourth Wing) and
PHONE (Crescent City). None of them would ever come out of a frequency ranking. They came
out of knowing what readers joke about. That is the target.

---

## Step 1 — Read like a reader, before touching any data

For the book in hand, answer these four questions in writing, from reader material, not
from the plot summary:

1. **What scene does every reader bring up?** The one that gets screenshotted, quoted and
   argued about. Not the climax, the moment.
2. **What object or image is attached to that scene?** A chair. A phone. A signet. A venom.
   Readers remember objects, not themes.
3. **What word would make a reader say "oh, THAT book" before they even see the title?**
4. **What is the in-joke?** Every fandom has one. If I cannot name it, I have not read
   enough reader material yet and I go back to step 1.

Where to find reader material, in this order:

- **Reddit, in Olga's own browser, signed in as her.** Authorised by her on 4 Dec 2026:
  "use my browser, log in on Reddit and Goodreads, whatever you need to check the reviews of
  real readers." This is now the FIRST stop, not a last resort, because it is the only place
  the in-joke lives. Open the book's subreddit, sort Top / This year, and read the titles
  before any post bodies: titles are where the fandom's own shorthand surfaces. `curl` to
  reddit.com returns 403 and that block is to be respected, not worked around; the browser
  is the sanctioned route because it is her real signed-in session.
- **Goodreads most-saved quotes, in her browser.** `https://www.goodreads.com/work/quotes/<legacyId>`
  is sorted by how many readers saved each line. Page 1 is the fandom's collective memory.
  Later pages are just text. Read page 1 as a human before counting anything. `curl` to
  Goodreads returns an 8KB block page where every count is 0, which reads exactly like a real
  absence. Never measure Goodreads from the shell.
- **The book's Goodreads reviews** (capped at 30, but those 30 are the top-voted ones, which
  is exactly the signal I want).
- **Shelf and tag names** readers invented for the book.

## Step 1b — The canon corpus, automated

`python3 scripts/word_sources.py <wiki>` builds a book-specific corpus from a fandom wiki
and ranks five-letter candidates. Run it to GENERATE, never to decide. It already applies
every mechanical gate: in `dictionary.json`, never queued, never mapped, penalty counted,
boilerplate dropped.

What it is and why it exists: the novels are in copyright, so there is no legal full text
anywhere. I checked on 4 Dec 2026 and the alternatives are dead ends. archive.org has no copy
of any of these books (`advancedsearch` returns Wattpad archives and NASA reports). The
Google Books API rate-limits to 429 and only ever returns blurbs. A fandom wiki is the
fandom writing down what it thinks is worth recording, in prose, and `action=query&
prop=revisions&rvslots=main` returns the whole wiki's wikitext in 50-page pages.

**Two hard lessons already built into the script:**

1. **Verify a wiki by its content, never by its name.** `empyrean.fandom.com` and
   `the-empyrean.fandom.com` both resolve, and both are reality-TV wikis with nothing to do
   with Fourth Wing. The script refuses to run on a wiki whose expected pages are missing.
2. **Frequency generates garbage.** Raw counts rank OTHER, UNTIL, FOUND, SINCE and ALONG
   first, which is precisely the failure this whole document was written to stop. The script
   gates on a determiner test instead: how often the word follows "the", "a", "her", "his".
   Things pass that test and verbs and adverbs do not, so the ranking becomes objects without
   needing a part-of-speech library. Ranked output is by noun hits, not occurrences.

Verified wikis, with the books they cover:

| Wiki | Books |
|---|---|
| `acourtofthornsandroses` | ACOTAR, ACOMAF, ACOSF, ACOWAR |
| `throneofglass` | Throne of Glass |
| `bloodandash` | From Blood and Ash |
| `crescentcity` | House of Earth and Blood |
| `grishaverse` | Six of Crows |

**No wiki exists** for Fourth Wing, Iron Flame, Zodiac Academy, One Dark Window, The Cruel
Prince, The Bridge Kingdom, Phantasma, Quicksilver, Conform, Gild or The Serpent and the
Wings of Night. Those books are browser-only, and Fourth Wing being on that list matters
because it carries more days than anything else.

Only after those four answers exist do I generate candidates. Candidates come from the
answers. The corpus confirms them; it does not propose them.

## Step 2 — The reader test

Each candidate faces three questions. A no on any one kills it.

- **Would a reader screenshot this day?** The word plus the book together have to land.
  VEILS plus A Court of Mist and Fury lands. ANGER plus A Court of Silver Flames does not.
- **Is it equally at home in a business memo?** Then it is out. BEATS, STEAL, BEGUN, CHOSE,
  SHAME, LEANS, THINK, WOULD, THERE, ABOUT all pass the data gates easily and are worthless.
- **Is it a concrete thing from the genre's own world, or a mundane object the book made
  strange?** Those are the two shapes that work. Proven: THORN, GHOST, SIREN, REALM, CROWN,
  VENOM, WINGS, FANGS, HARPY, NYMPH, RELIC, RITES, OMENS, WRATH, GUILE, CODEX, SPICE, KNAVE.

## Step 2b — Difficulty is NOT the priority. Accuracy to the book is.

Olga, 4 Dec 2026: "The difficulty is not like a priority. Once in a while we can have
difficult words to guess, but they have to be accurate to the book. They have to be really
like a real reader pick up the word."

This demotes step 3 from a gate to a label. The ranking order is now:

1. Is it genuinely in this book, with a line to prove it?
2. Would a reader recognise it as that book's word?
3. Only then, what does it cost to play?

A hard word that is unmistakably the book's own beats an easy word that could belong to any
of them. BRUGH, MISER and CROOK are the shape to aim for: a reader of that book says "oh,
that book" instantly, and a non-reader has to work. Never drop a candidate for being hard,
and never pad a batch with easy generic nouns to keep the average win rate up. Report the
penalty count on every row so she can see the cost, then let her choose.

## Step 3 — Playability (MEASURED, a label now, not a gate)

From 143 played days in PostHog project 443166, `booky_game_complete`. Baseline 89.3% win,
4.12 guesses. Three properties each cost 5-7 points of win rate and they STACK:

| penalties | win rate |
|---|---|
| 0 | 93.3% |
| 1 | 89.1% |
| 2 | 84.6% |
| 3 | 72.1% |

One penalty for each of: it is a proper name; it repeats a letter; it contains any of
J Q X Z V K W Y.

**Target zero. One is affordable when the word is worth it. Two is a bad day. Three is RAKER (44.6%).**

Names are the trap. A name can be the perfect reader word and still be the wrong answer,
because it costs 7 points. When a name is genuinely the best idea, say so out loud and let
Olga decide rather than quietly shipping it or quietly dropping it.

## Step 4 — Evidence

The word must have a count and a line. No count, no word. "It feels like this book" is not
evidence, including when step 1 produced it.

Source: Goodreads reader-saved quotes, `https://www.goodreads.com/work/quotes/<legacyId>?page=N`,
up to 20 pages at ~30 per page. `legacyId` comes from the book page HTML via
`/"legacyId":(\d+),"bestBook"/`. Never guess a legacyId; a guess returns zero quotes and
reads as an absence.

**Resolve the book through `/book/auto_complete?format=json&q=<title>`, not the search page.**
Found 4 Dec 2026 after the old route failed completely. Goodreads search is now a Next.js app:
it server-renders no `tr[itemtype]` rows at all, so every selector in the old method matched
nothing, and the first six results for "From Blood and Ash" were a study guide, a novel unit,
two Rebind special editions and a "3D PRINTED PAGES" listing. The real book was not among
them. The autocomplete endpoint returns clean canonical editions with the author attached and
puts the right book first. From there, fetch `/book/show/<bookId>` and take the
`work/quotes/(\d+)` link out of its HTML; that is the only work id that reliably has quotes.
Reject any title matching study guide, novel unit, boxed/collection set, dramatized,
companion, rebind, special edition or printed pages, and confirm the quotes page returns a
non-zero `.quoteText` count before trusting an id.

Two older traps, both of which have burned me:

1. **Goodreads search returns study guides and summaries first.** Filter `tr[itemtype]` rows with
   `/study guide|summary|workbook|analysis|boxed|box set|trivia|conversation starters|unofficial|collection/i`
   and require `a.authorName` to match the real author.
2. **Page boilerplate.** The author name and title appear once per quote, so any token with
   `count >= 0.4 * quotes` is boilerplate, not vocabulary. Drops SARAH, LEIGH, HOLLY, CROWS,
   FLAME, QUEEN.

**Absence is only evidence when the corpus is big enough.** JEWEL at 0 in Gild is real: 8,224
five-letter tokens across 234 quotes. COAST at 0 in The Bridge Kingdom is NOT real: that corpus
is 196 tokens. State the corpus size with every zero, or the zero is a lie.

Minimum: **5 occurrences** in a corpus of 5,000+ tokens, or 4 if the line carrying it is one
of the book's most-saved quotes.

A fandom word (CHAIR, BAGEL) will fail this gate by design, because it is not in the prose.
That is allowed, but only on pasted reader material as the source, and it ships labelled as
a fandom word, never dressed up as canon.

## Step 5 — Does the week work?

A word is never judged alone. Check the finished week, not the slot.

- **Slot reality.** Index is `(date - epoch).days` against `booky/words.json`. The word must
  not appear earlier in `queue` (already played) or anywhere else in the future queue. Day
  >= today+1 only, never today or the past. It must be in `booky/dictionary.json` or added
  in the same change (adds are always allowed, never reject a real word for being missing).
- **Resolve the book through `wordBooksFrom`, not `wordBooks`.** Take every entry whose `from`
  is <= the target date and use the latest one. Reading `wordBooks` alone gives the wrong book.
  This has produced a wrong answer twice and Olga caught it both times.
- **No five-day book-spacing rule. Dropped for good, Olga's call 24 Nov 2026.** The same
  book may appear twice in a week, on back-to-back days, or three times in six days. Never
  block, delay or reshape a word because of book adjacency, and never ask about it. Mention
  a cluster once, in passing, only if she would want to know; her answer is already yes.
- **Spread across the quarter.** No book gets more than about 8 of any 100 future days. From
  Blood and Ash sat at 24 of 178, which is why 13 of 21 broken slots were FBAA. Count before
  proposing, not after.
- **Protect the series cadences.** Zodiac Academy runs every Thursday and must never have a
  gap. Any change that touches a Thursday is checked against that chain first.

---

## Her job is one word: yes or no

Olga's instruction, 4 Dec 2026: "I cannot do this manually... I need you to provide good
words as close as possible as a real reader, like me picking words from real books, opening
books, and because I cannot do it... So I just have to approve or not."

So the run is mine end to end. I do the sourcing, the browser passes, the measurement, the
slot arithmetic and the week check, and I bring back a batch that is ready to ship. I never
hand her a research task, a list to filter, a question I could have answered by opening a
page, or a command to paste. If a candidate needs a count I do not have, I go and get it
before showing her the row, or I leave the row out.

What she sees is a batch of finished rows and nothing else. Each row is a day she can wave
through. If I am unsure about one, it still gets a row, with the doubt named in its own
column, because a labelled doubt she can overrule in a second beats a word I quietly dropped.

**Default batch size: a fortnight.** Enough that she is not approving every other day,
small enough that a bad call costs little.

## Output format, every time

One row per word: date, word, book, occurrence count, corpus size, the confirming line,
penalty count, canon or fandom. Then the finished week as a table, and the per-book day
spread after the change.

Nothing is written to `booky/words.json` without Olga saying yes. `booky/daily-words.json`
must stay a byte-identical copy, and both validators
(`scripts/validate_daily_words_sync.py`, `scripts/validate_queue_lock.py`) must pass before
anything is committed.
