"""The app's "what's new" (frontend/app/news.json), made from the top section of the CHANGELOG.

Run after writing the section of a new version:  python tools/gen_news.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).parents[1]
OUT = ROOT / "custom_components" / "car_costs" / "frontend" / "app" / "news.json"
LANGUAGES = {"English": "en", "Italiano": "it", "Deutsch": "de", "Čeština": "cs"}


def _plain(text: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = text.replace("**", "").replace("`", "")
    text = re.sub(r"(?<![\w*])\*([^*]+)\*(?![\w*])", r"\1", text)  # *italics*: plain text
    return re.sub(r"\s+", " ", text).strip()


def news(changelog: str) -> dict[str, object]:
    section = re.search(r"^## (\S+)[^\n]*\n(.*?)(?=^## |\Z)", changelog, re.M | re.S)
    if section is None:
        raise ValueError("no version in the CHANGELOG")
    result: dict[str, object] = {"version": section[1]}
    for title, body in re.findall(r"^### (\S+)\n(.*?)(?=^### |\Z)", section[2], re.M | re.S):
        if code := LANGUAGES.get(title):
            bullets = re.findall(r"^- (.*?)(?=^- |^\s*$|\Z)", body, re.M | re.S)
            result[code] = [_plain(b) for b in bullets]
    return result


def render() -> str:
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    return json.dumps(news(changelog), ensure_ascii=False, indent=1) + "\n"


if __name__ == "__main__":
    OUT.write_text(render(), encoding="utf-8", newline="\n")
    print(f"wrote {OUT.name}")
