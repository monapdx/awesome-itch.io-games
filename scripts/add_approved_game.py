"""Add an owner-approved itch.io submission to the README."""

import json
import os
import re
from pathlib import Path

from update_rss import entries

GAME_URL = re.compile(
    r"https?://([a-z0-9][a-z0-9-]*\.itch\.io)/([a-z0-9][a-z0-9_-]*)/?",
    re.I,
)
CATEGORY = re.compile(r"[A-Za-z0-9][A-Za-z0-9 &/-]{0,59}")
SECTION = re.compile(r"^##[ \t]+(.+)$", re.M)


def game_url(value):
    match = GAME_URL.fullmatch(value)
    if not match:
        return None
    host, slug = match.groups()
    return f"https://{host.lower()}/{slug.lower()}"


def plain_markdown(value):
    return re.sub(r'[&<>\[\]\\*_\x60~!]', lambda m: f"&#{ord(m[0])};", value)


def submission(body):
    parts = re.split(r"^###[ \t]+([^\n]+)\n", body.replace("\r\n", "\n"), flags=re.M)
    fields = {name.strip().casefold(): value.strip()
              for name, value in zip(parts[1::2], parts[2::2])}
    title = " ".join(fields.get("game title", "").split())
    category = fields.get("genre", "")
    link, _, notes = fields.get("game link", "").partition("\n")
    url = game_url(link.strip())
    if not title or len(title) > 160 or not CATEGORY.fullmatch(category) or not url:
        raise SystemExit("Expected a game title, a plain-text genre, and an itch.io game URL.")
    description = " ".join((fields.get("description") or notes).split())
    if description == "_No response_":
        description = ""
    return title, category, url, description


def add_game(readme, title, category, url, description):
    if any(game_url(link) == url for _, link, _, _ in entries(readme)):
        return readme
    row = f"- **[{plain_markdown(title)}]({url})**"
    if description:
        row += f" — {plain_markdown(description)}"
    sections = list(SECTION.finditer(readme))
    aliases = {"cards": "card"}
    key = aliases.get(category.casefold(), category.casefold())
    for index, section in enumerate(sections):
        name = re.sub(r"<img\b[^>]*>", "", section[1], flags=re.I).strip()
        if name.casefold() == key:
            end = sections[index + 1].start() if index + 1 < len(sections) else len(readme)
            prefix = readme[:end]
            return prefix.rstrip() + "\n" + row + prefix[len(prefix.rstrip()):] + readme[end:]
    return readme.rstrip() + f"\n\n## {category}\n\n{row}\n"


def main():
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    readme = Path("README.md")
    original = readme.read_text(encoding="utf-8")
    updated = add_game(original, *submission(event["issue"].get("body") or ""))
    if updated != original:
        readme.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    main()
