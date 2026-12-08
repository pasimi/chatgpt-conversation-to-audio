"""Turn pasted Markdown into text that Piper can read aloud."""

import re

import emoji
from markdown_it import MarkdownIt


MARKDOWN = MarkdownIt("commonmark", {"html": False}).enable(["table", "strikethrough"])
URL = re.compile(r"""\b(?:https?://|www\.)[^\s<>"']*[^\s<>"'.,!?;:)\]}]""", re.IGNORECASE)


def prepare_speech(text: str) -> list[tuple[bool, str]]:
    sections = []
    parts = []
    starts_with_heading = False
    for token in MARKDOWN.parse(text.lstrip("\ufeff")):
        if token.type == "heading_open":
            sections.append((starts_with_heading, _clean_speech("".join(parts))))
            parts.clear()
            starts_with_heading = True
        elif token.type == "inline":
            for child in token.children or ():
                if child.type in {"text", "code_inline", "image"}:
                    parts.append(child.content)
                elif child.type in {"softbreak", "hardbreak"}:
                    parts.append("\n")
        elif token.type in {"fence", "code_block"}:
            parts.extend((token.content, "\n\n"))
        elif token.type in {"paragraph_close", "heading_close", "tr_close"}:
            parts.append("\n\n")
        elif token.type in {"th_close", "td_close"}:
            parts.append(". ")

    sections.append((starts_with_heading, _clean_speech("".join(parts))))
    return [(heading, spoken) for heading, spoken in sections if spoken]


def _clean_speech(text: str) -> str:
    spoken = URL.sub("", text)
    spoken = emoji.replace_emoji(spoken, replace=" ")
    spoken = re.sub(r"[^\S\n]+", " ", spoken)
    spoken = re.sub(r" *\n *", "\n", spoken)
    return re.sub(r"\n{3,}", "\n\n", spoken).strip()
