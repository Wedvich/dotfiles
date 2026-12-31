#!/usr/bin/env python3
"""Print what happened in a Claude Code session since the user's last message."""

import argparse
import json
import os
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

SKILL = "catch-up"


def find_transcript(session):
    session = session or os.environ.get("CLAUDE_CODE_SESSION_ID")
    if not session:
        sys.exit("No session id in CLAUDE_CODE_SESSION_ID. Pass --session or --transcript.")
    # Exclaves keep transcripts in ~/.claude-<name>, and CLAUDE_CONFIG_DIR doesn't reach the shell.
    found = list(Path.home().glob(f".claude*/projects/*/{session}.jsonl"))
    if not found:
        sys.exit(f"No transcript for session {session} in ~/.claude*/projects.")
    return max(found, key=lambda path: path.stat().st_mtime)


def entries(path):
    with path.open(encoding="utf-8") as lines:
        for line in lines:
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue  # last line may be half written
            if isinstance(entry, dict) and not entry.get("isSidechain"):
                yield entry


def text_of(content):
    if isinstance(content, str):
        return content.strip()
    parts = [
        part.get("text", "")
        for part in content or []
        if isinstance(part, dict) and part.get("type") == "text"
    ]
    return "\n".join(parts).strip()


def is_human(origin):
    return isinstance(origin, dict) and origin.get("kind") == "human"


def human_text(entry):
    """What the user wrote, whether it opened a turn or arrived in the middle of one."""
    if entry.get("type") == "user" and is_human(entry.get("origin")):
        text = text_of(entry["message"].get("content"))
    else:
        attachment = entry.get("attachment") or {}
        if attachment.get("type") != "queued_command" or not is_human(attachment.get("origin")):
            return ""
        text = text_of(attachment.get("prompt"))
    return re.sub(r"<system-reminder>.*?</system-reminder>", "", text, flags=re.S).strip()


def dialog_answers(entry):
    result = entry.get("toolUseResult")
    answers = result.get("answers") if isinstance(result, dict) else None
    if not isinstance(answers, dict):
        return ""
    return "\n".join(f"[dialog] {question} -> {answer}" for question, answer in answers.items())


def calls_skill(text):
    return text.startswith(f"/{SKILL}") or f"<command-name>/{SKILL}" in text


def read(path):
    said, told, files = [], [], []
    for entry in entries(path):
        if not entry.get("timestamp"):
            continue
        at = datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00")).astimezone()
        if text := human_text(entry) or dialog_answers(entry):
            said.append((at, text))
        if entry.get("type") != "assistant":
            continue
        message = entry["message"]
        if text := text_of(message.get("content")):
            told.append((at, text))
        for part in message.get("content") or []:
            if isinstance(part, dict) and part.get("name") == "SendUserFile":
                sent = part.get("input") or {}
                files.append((at, sent.get("files") or [], sent.get("caption", "")))
    return said, told, files


def parse_since(value):
    now = datetime.now().astimezone()
    if span := re.fullmatch(r"(\d+)([mhd])", value):
        unit = {"m": "minutes", "h": "hours", "d": "days"}[span[2]]
        return now - timedelta(**{unit: int(span[1])})
    if clock := re.fullmatch(r"(\d{1,2}):(\d{2})", value):
        at = now.replace(hour=int(clock[1]), minute=int(clock[2]), second=0, microsecond=0)
        return at if at <= now else at - timedelta(days=1)
    return datetime.fromisoformat(value).astimezone()


def last_message(said):
    earlier = [at for at, text in said if not calls_skill(text)]
    return earlier[-1] if earlier else None


def shorten(text, limit):
    return text if len(text) <= limit else f"{text[:limit]} [+{len(text) - limit} characters]"


def describe(name):
    return f"    {name}{'' if Path(name).exists() else '  GONE'}"


def show(title, items):
    print(f"\n## {title}")
    for item in items or ["(none)"]:
        print(item)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--since", help="14:30, 45m, 2h, 1d or an ISO date")
    parser.add_argument("--session", help="session id, default is this one")
    parser.add_argument("--transcript", type=Path)
    parser.add_argument("--messages", type=int, default=15, help="how many of the user's to show")
    parser.add_argument("--limit", type=int, default=1500, help="characters for each message")
    options = parser.parse_args()

    said, told, files = read(options.transcript or find_transcript(options.session))
    try:
        since = parse_since(options.since) if options.since else last_message(said)
    except ValueError:
        parser.error(f"cannot read --since {options.since}")

    stamp = "%d %b %H:%M"
    print(f"Now {datetime.now():{stamp}}. Since {since:{stamp}}." if since else "No earlier message.")
    show(
        "What the user wrote, latest last",
        [f"[{at:{stamp}}] {shorten(text, options.limit)}" for at, text in said[-options.messages :]],
    )
    show(
        "What you told them since",
        [
            f"[{at:{stamp}}] {shorten(text, options.limit)}\n"
            for at, text in told
            if not since or at > since
        ],
    )
    show(
        "Files sent in this session, latest last",
        [
            "\n".join([f"[{at:{stamp}}] {caption}", *(describe(name) for name in names)])
            for at, names, caption in files
        ],
    )


if __name__ == "__main__":
    main()
