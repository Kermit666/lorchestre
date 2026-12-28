# Book Pack Contract

Use this contract when adding a new book to the local routing system.

## Registry

Each book must have one entry in [library/registry.json](library/registry.json).

Required fields:

- `id`
- `alias`
- `title`
- `author`
- `status`
- `description`
- `domains`
- `strengths`
- `pick_when`
- `avoid_when`
- `manifest_path`

Status values:

- `planned`: the book is known but no usable source is ready
- `raw-source-present`: the source file exists, but no routing artifacts are ready
- `index-ready`: cleaned markdown and a structural index exist, but semantic cards do not
- `routing-ready`: cards and index artifacts exist

## Book Manifest

Each book lives at `books/<book-id>/book.json`.

Required fields:

- `schema_version`
- `id`
- `title`
- `author`
- `status`
- `description`
- `strengths`
- `pick_when`
- `avoid_when`
- `artifacts`
- `routing_notes`

Required `artifacts` fields for an `index-ready` book:

- `cleaned_markdown`
- `index`

Required `artifacts` fields for a `routing-ready` book:

- `cleaned_markdown`
- `index`
- `cards`

Recommended `artifacts` field when local tooling exists:

- `validator`

Optional `artifacts` fields:

- `raw_markdown`

Useful `routing_notes` fields:

- `primary_entrypoints`
- `query_examples`
- `preferred_lookup_order`
- `limitations`

## What `books.py` Reads

`book.md` is the cleaned text of the book. Lines are counted from 1, and must
not move afterwards: reports cite them.

`index.json` says where each chapter and each section is:

```json
{
  "chapters": [
    {"id": "chapter/naming", "title": "Naming", "start_line": 10, "end_line": 90}
  ],
  "entries": [
    {"id": "smell/vague-name", "title": "Vague Name", "start_line": 12, "end_line": 30}
  ]
}
```

`cards.json` adds a summary and links to the sections worth choosing between:

```json
{
  "cards": [
    {
      "id": "smell/vague-name",
      "title": "Vague Name",
      "card_kind": "smell",
      "summary": "One sentence, in your own words: when this section helps.",
      "source_anchor": {"start_line": 12, "end_line": 30},
      "related_refactorings": ["refactoring/rename"]
    }
  ]
}
```

`read` shows as links the lists of card ids under keys that start with
`related_`, `likely_`, `neighbor_`, `starter_`, or `follow_up_`. Other fields are
ignored.

## Writing Rules

- Use lowercase hyphenated ids such as `fowler-refactoring`.
- Use one canonical prompt-facing alias per book, such as `Fowler Refactoring`
  or `DDIA`.
- Display books as `book:<alias> | <Full Title> | <Author>` when citing them
  in prompts, evidence records, or routing output.
- Keep descriptions decision-oriented, not marketing-oriented.
- `toc` shows only the registry `description`, titles, and card summaries: make
  them enough to choose from.
- Write `pick_when` as concrete cues.
- Write `avoid_when` so the model knows when another book should win.
- Keep file paths repo-relative.
- Check every line range: `python3 scripts/books.py read "<alias>" "<title>"`
  must open on that title.

## Minimal Manifest Skeleton

```json
{
  "schema_version": 1,
  "id": "book-id",
  "title": "Book Title",
  "author": "Author Name",
  "status": "raw-source-present",
  "description": "What the book is best used for.",
  "strengths": [],
  "pick_when": [],
  "avoid_when": [],
  "artifacts": {},
  "routing_notes": {
    "primary_entrypoints": [],
    "query_examples": [],
    "preferred_lookup_order": ["cards", "index", "cleaned_markdown"],
    "limitations": []
  }
}
```
