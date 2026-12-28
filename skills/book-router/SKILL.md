---
name: book-router
description: Find the exact section of a programming book that answers an engineering question, then apply the selected source's engineering philosophy and reasoning to concrete project decisions while preserving canonical IDs and prose anchors for later work. Use when you need to diagnose or name code smells, plan or review refactoring, evaluate architecture, dependencies, testing strategy, data or state flow, reliability, or engineering tradeoffs, choose or query an indexed book, or maintain the local book registry and manifests.
---

# Book Router

Book Router opens the right pages of a programming book for a design question,
so you can apply the author's reasoning to the project. You choose the section
from the table of contents; the script only shows it and prints the text.

Treat the book as an engineering lens, not as authority: current code,
evidence, constraints, and user intent determine whether and how its
philosophy applies.

## Find and read

Run from this skill's root:

```bash
python3 scripts/books.py toc                           # every book, by title
python3 scripts/books.py toc "Fowler Refactoring"      # one book, with summaries
python3 scripts/books.py read "Fowler Refactoring" "Feature Envy" "Move Function"
python3 scripts/books.py find idempoten                # where a word is, in all the books
```

1. Read `toc`. Say in your own words what the problem is, then pick the
   sections that speak to it, whatever language or wording the question used.
2. If no title fits, the topic may sit inside a section. `find` works like the
   index at the back of a book: it lists the sections that hold a word, or the
   start of one. It knows only those exact words, so try the author's other
   words before you decide that a book says nothing. The `toc` of one book
   lists all its sections, chapter by chapter.
3. `read` what you picked: one or several sections, by title or id; a chapter,
   by title; or the lines an earlier report cites (`763`, `763-790`). It prints
   the canonical id, the line numbers, and the related sections, which are often
   the next thing to read (a smell names its likely refactorings). A long text
   comes in pages; each ends with the command for the rest.

Use `read` rather than cutting lines out of `book.md`: in some books a whole
section is a single line, and a cut silently loses most of it.

Nothing here is ranked. A title that sounds right can still be wrong for the
case: the pages decide. If nothing fits, say the books have no useful guidance
here rather than forcing a match.

## Choose the book

- For code structure, smells, and refactoring, start with Fowler Refactoring.
  Its "Principles in Refactoring" chapter covers when to refactor and when not
  to; read it before recommending a large cleanup.
- Take the book that answers the question most directly. Add a second one only
  when it brings a different view that could change the decision.

## Use what you read

- Before an architecture, refactoring, testing, domain, data, resilience, or
  dependency decision, read
  [references/reading-depth.md](references/reading-depth.md). Important claims
  need the pages, not only a title or summary; if you read no pages, say
  "card-level guidance only".
- Apply the reasoning to this code instead of copying the prescription. Say how
  it changes the decision and what it does not prove.
- When a finding has an honest match, keep its id, lines, related refactorings,
  and safety conditions, so later work can reopen it. Do not force a book label
  onto an ordinary defect.
- For a decision worth revisiting, use
  [references/book-evidence-record.md](references/book-evidence-record.md).
- Put quotation marks only around words copied from the page. Check them with
  `find "<the words>"`, with `...` for skipped text: it gives their line, or says
  they are not in the book. Otherwise use your own words, without the marks.
- Cite a book as `book:<alias> | <Full Title> | <Author>`.

## Add a book

Follow [references/book-pack-contract.md](references/book-pack-contract.md).
`toc` shows a book once its registry status is `index-ready` or
`routing-ready`.
