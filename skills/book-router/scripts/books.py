#!/usr/bin/env python3
"""Open the programming books: the table of contents, the pages, and an index of their words.

The reader chooses what to read; this script never ranks or guesses.
"""
from __future__ import annotations

import argparse
import json
import re
import shlex
import signal
import textwrap
from bisect import bisect_right
from dataclasses import dataclass, field, replace
from pathlib import Path

REFERENCES = Path(__file__).resolve().parents[1] / "references"
PAGE_CHARS = 22_000  # stays under the output limit of agent shells
WIDTH = 120  # some books keep a whole section on one line
LINKS = ("related_", "likely_", "neighbor_", "starter_", "follow_up_")


@dataclass
class Section:
    id: str
    title: str
    first: int
    last: int
    # Only a section with a card has these three.
    kind: str = ""
    summary: str = ""
    links: dict[str, list[str]] = field(default_factory=dict)

    @property
    def place(self) -> tuple[int, int]:
        return self.first, self.last


class Book:
    def __init__(self, entry: dict):
        self.alias = entry["alias"]
        self.ref = f"book:{entry['alias']} | {entry['title']} | {entry['author']}"
        self.names = {simplify(entry[key]) for key in ("alias", "id", "title")}
        self.description = entry["description"]
        folder = REFERENCES / "books" / entry["id"]
        self.path = folder / "book.md"
        cards = load(folder / "cards.json").get("cards", [])
        index = load(folder / "index.json")
        carded = {card["id"] for card in cards}
        carded |= {card["source_anchor"].get("entry_id") for card in cards}
        self.cards = [card_section(card) for card in cards]
        places = {card.place for card in self.cards}
        others = [index_section(entry) for entry in index.get("entries", [])]
        self.others = [s for s in others if s.id not in carded and s.place not in places]
        self.sections = sorted(self.cards + self.others, key=lambda s: s.place)
        self.chapters = sorted(map(index_section, index.get("chapters", [])), key=lambda c: c.place)
        for chapter, following in zip(self.chapters, self.chapters[1:]):
            chapter.last = following.first - 1  # some indexes end a chapter at its intro
        if self.chapters:
            self.chapters[-1].last = max(s.last for s in self.sections + self.chapters)

    def text(self) -> list[str]:
        return self.path.read_text(encoding="utf-8").split("\n")

    def titled(self, title: str) -> list[Section]:
        """Sections with this title. A card wins over a plain section, and both over a chapter."""
        wanted = simplify(title)
        for group in (self.cards, self.others, self.chapters):
            matches = [section for section in group if simplify(section.title) == wanted]
            if matches:
                return matches
        return []

    def label(self, section: Section) -> str:
        """The title, with the id when the title alone would not open this section."""
        if self.titled(section.title) == [section]:
            return section.title
        return f"{section.title} [id: {section.id}]"

    def chapter_of(self, section: Section) -> Section | None:
        return next((c for c in reversed(self.chapters) if c.first <= section.first), None)

    def section_at(self, line: int) -> Section | None:
        """The shortest section around the line, or else the last one that starts before it."""
        started = [s for s in self.sections if s.first <= line]
        around = [s for s in started if line <= s.last]
        if around:
            return min(around, key=lambda s: s.last - s.first)
        return started[-1] if started else None


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def simplify(title: str) -> str:
    """A title without case, punctuation, or the page number a book prints after it: (106)."""
    return " ".join(re.findall(r"\w+", re.sub(r"['’]|\(\d+\)", "", title.lower())))


def index_section(entry: dict) -> Section:
    return Section(entry["id"], entry["title"], entry["start_line"], entry["end_line"])


def card_section(card: dict) -> Section:
    anchor = card["source_anchor"]
    links = {key.replace("_", " "): ids for key, ids in card.items() if key.startswith(LINKS)}
    return Section(
        card["id"], card["title"], anchor["start_line"], anchor["end_line"],
        card["card_kind"], card["summary"], links,
    )


def load_books() -> list[Book]:
    registry = load(REFERENCES / "library" / "registry.json")
    ready = ("routing-ready", "index-ready")
    books = [Book(entry) for entry in registry["books"] if entry["status"] in ready]
    if not books:
        raise SystemExit("There is no book here yet. To add one: references/book-pack-contract.md")
    return books


def find_book(name: str) -> Book:
    books = load_books()
    wanted = simplify(name.removeprefix("book:").split("|")[0])
    for book in books:
        if wanted in book.names:
            return book
    raise SystemExit(f"No book named '{name}'. Books: {', '.join(b.alias for b in books)}")


def print_library() -> None:
    """Every book: its cards, plus the sections of chapters that have no card."""
    for book in load_books():
        print(f"\n# {book.ref}\n{book.description}")
        covered = {chapter.id for card in book.cards if (chapter := book.chapter_of(card))}
        groups: dict[str, list[str]] = {}
        for card in book.cards:
            groups.setdefault(card.kind, []).append(card.title)
        for section in book.others:
            chapter = book.chapter_of(section)
            if chapter and chapter.id not in covered:
                groups.setdefault(chapter.title, []).append(section.title)
        for name, titles in groups.items():
            print(f"- {name}: {'; '.join(titles)}")


def print_book(book: Book) -> None:
    print(f"# {book.ref}\n{book.description}")
    current = None
    for section in book.sections:
        chapter = book.chapter_of(section)
        if chapter is not current:
            current = chapter
            print(f"\n## {chapter.title if chapter else 'Other'}")
        print(f"- {book.label(section)}{': ' if section.summary else ''}{section.summary}")


def find_section(book: Book, name: str) -> Section:
    """By id, by title, or by line: '763' is the section around it, '763-790' just those lines."""
    if place := re.fullmatch(r"L?(\d+)(?:-L?(\d+))?", name):
        first, last = int(place[1]), int(place[2] or place[1])
        if not 1 <= first <= last <= len(book.text()):
            raise SystemExit(f"{book.alias} has no lines {name}: it ends at {len(book.text())}.")
        around = None if place[2] else book.section_at(first)
        return around or Section("", f"Lines {name}", first, last)
    matches = [s for s in book.sections if s.id == name] or book.titled(name)
    if len(matches) == 1:
        return matches[0]
    if matches:
        options = "\n".join(f"  {m.id}  (lines {m.first}-{m.last})" for m in matches)
        raise SystemExit(f"Several sections are named '{name}'. Use the id:\n{options}")
    wanted = simplify(name)
    near = [s.title for s in book.sections if wanted and wanted in simplify(s.title)]
    hint = f" Close titles: {'; '.join(near)}." if near else ""
    raise SystemExit(
        f"No section named '{name}' in {book.alias}.{hint} "
        f'See: python3 scripts/books.py toc "{book.alias}"'
    )


def with_prose(book: Book, section: Section, text: list[str]) -> Section:
    """The section, or when it is a bare heading, the section up to the text under the next ones."""
    last = section.last
    following = [s for s in book.sections if s.first > last]
    while following and not any(
        line.strip() and not line.startswith("#") for line in text[section.first - 1 : last]
    ):
        last = following.pop(0).last
    return replace(section, last=last)


def heading(book: Book, section: Section) -> str:
    chapter = book.chapter_of(section)
    place = f"lines {section.first}-{section.last}"
    if chapter and chapter.id != section.id:
        place += f', in the chapter "{chapter.title}" (lines {chapter.first}-{chapter.last})'
    parts = [f"\n=== {section.title}", f"id: {section.id}, {place}" if section.id else place]
    titles = {card.id: card.title for card in book.cards}
    shown: set[str] = set()
    for relation, ids in section.links.items():
        names = [titles[i] for i in ids if i in titles and i not in shown]
        shown.update(ids)
        if names:
            parts.append(f"{relation}: {'; '.join(names)}")
    return "\n".join(parts) + "\n"


def print_pages(book: Book, names: list[str]) -> None:
    """The sections one after the other, each paragraph with its line number, up to one page."""
    text = book.text()
    sections = [find_section(book, name) for name in names]
    sections = [with_prose(book, s, text) if s.id else s for s in sections]
    print(book.ref)
    room = PAGE_CHARS
    for position, section in enumerate(sections):
        top = heading(book, section)
        print(top)
        room -= len(top)
        new_paragraph = True
        body = "\n".join(text[section.first - 1 : section.last]).rstrip().split("\n")
        for number, line in enumerate(body, section.first):
            if room < len(line) and room < PAGE_CHARS - len(top):
                rest = [f"{number}-{section.last}", *names[position + 1 :]]
                command = shlex.join(["read", book.alias, *rest])
                print(f"\n[The page is full. The rest: python3 scripts/books.py {command}]")
                return
            between = not line.strip() or line.startswith("#")
            mark = f"L{number}: " if new_paragraph and not between else ""
            print(mark + line if line.startswith(" ") else wrap(mark + line))
            new_paragraph = between
            room -= len(mark + line) + 1
    following = [s.title for s in book.sections if s.first > sections[-1].last]
    if len(sections) == 1 and following:
        print(f"\n[Next in the book: {'; '.join(following[:3])}]")


def wrap(line: str) -> str:
    return textwrap.fill(line, WIDTH, break_long_words=False, break_on_hyphens=False)


def plain(text: str) -> str:
    """Typed characters instead of printed ones, without emphasis marks or page references."""
    for printed, typed in ("’'", "‘'", '“"', '”"'):
        text = text.replace(printed, typed)
    text = re.sub(r"[*`]|\(\d+\)", " ", text.replace("…", "..."))
    return re.sub(r"\s+(?=[.,;:!?)])", "", " ".join(text.split()))


def print_index(books: list[Book], words: str) -> None:
    """Like the index at the back of a book: the sections that hold these exact words."""
    wanted = pattern(words)
    room = PAGE_CHARS
    found = False
    for book in books:
        entries: dict[str, list[str]] = {}
        for number, context in places(book, wanted):
            section = book.section_at(number)
            label = book.label(section) if section else "Before the first section"
            entries.setdefault(label, []).append(f"L{number} …{context}…")
        if not entries:
            continue
        found = True
        print(f"\n# {book.ref}")
        for label, contexts in entries.items():
            line = f"- {label} ({len(contexts)}): {contexts[0]}"
            room -= len(line)
            if room < 0:
                print("\n[The page is full. Name one book, or look for more precise words.]")
                return
            print(line)
    if not found:
        print(
            f"Not in {', '.join(book.alias for book in books)}: {words}\n"
            "A topic: try another word, or the start of one (idempoten). "
            "A quote: it is not word for word."
        )


def pattern(words: str) -> re.Pattern:
    """The words, however they are spaced. '...' stands for skipped text, as in a quote."""
    space = r"[\s\-–—]+"
    parts = []
    for part in plain(words).strip(" .,;:").split("..."):
        pieces = [re.escape(piece) for piece in re.split(space, part) if piece]
        if pieces:
            parts.append(space.join(pieces))
    if not parts:
        raise SystemExit("Give the words to look for.")
    return re.compile(r"(?<!\w)" + ".{0,1500}?".join(parts), re.IGNORECASE)


def places(book: Book, wanted: re.Pattern) -> list[tuple[int, str]]:
    """Where the words are, also across line ends: the line number and the words around them."""
    whole = ""
    starts, numbers = [], []
    for number, line in enumerate(book.text(), 1):
        line = plain(line)
        if line:
            starts.append(len(whole))
            numbers.append(number)
            whole += line[:-1] if re.search(r"[a-z]-$", line) else line + " "
    return [
        (
            numbers[bisect_right(starts, match.start()) - 1],
            whole[max(0, match.start() - 70) : match.end() + 70],
        )
        for match in wanted.finditer(whole)
    ]


def main() -> None:
    if hasattr(signal, "SIGPIPE"):  # not on Windows
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)  # stay quiet when piped into head
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    toc = commands.add_parser("toc", help="table of contents of every book, or of one book")
    toc.add_argument("book", nargs="?")
    read = commands.add_parser("read", help="print sections of a book")
    read.add_argument("book")
    read.add_argument("section", nargs="+", help="a title, an id, a chapter, or lines: 763 or 763-790")
    find = commands.add_parser("find", help="list the sections that hold these exact words")
    find.add_argument("words")
    find.add_argument("book", nargs="?")
    args = parser.parse_args()

    if args.command == "read":
        print_pages(find_book(args.book), args.section)
    elif args.command == "find":
        print_index([find_book(args.book)] if args.book else load_books(), args.words)
    elif args.book:
        print_book(find_book(args.book))
    else:
        print_library()


if __name__ == "__main__":
    main()
