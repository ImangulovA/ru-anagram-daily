"""Add `accept` lists to the days: every word that is an exact anagram of the answer C.

The pooled letters of A and B can spell more than one real word (2026-12-15: answer
ВЛАДЕНИЕ, a player typed ДАВЛЕНИЕ and was refused). Any such word counts as a solved
day, as in the English game (`anagram-daily/scripts/gen_puzzles.py: accepted_anagrams`).

Dictionary: `wordfreq` Russian "large" list (pip install wordfreq). Every Cyrillic word
in it with the same letter multiset as C is accepted; Ё stays a separate letter. Rare
junk is accepted too, on purpose: a wrong word accepted costs far less than a right
word refused.

Rewrites `app/src/lib/game/data/days.js` in place; only days whose answer has another
anagram get `accept` (sorted, C included). Idempotent. Run after gen_puzzles.py.

    python scripts/accept_anagrams.py          # write
    python scripts/accept_anagrams.py --check  # report only, exit 1 if out of date
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAYS_JS_PATH = os.path.join(ROOT, "app", "src", "lib", "game", "data", "days.js")
ARRAY_START = "export const DAYS = "
ARRAY_END = "\n];\n"


def signature(word):
    return "".join(sorted(word.upper()))


def build_groups():
    from wordfreq import iter_wordlist

    groups = {}
    for word in iter_wordlist("ru", wordlist="large"):
        if re.fullmatch("[а-яё]+", word):
            groups.setdefault(signature(word), set()).add(word.upper())
    return groups


def accepted(word, groups):
    """All anagrams of `word` in the dictionary, C included, sorted."""
    return sorted(groups.get(signature(word), set()) | {word.upper()})


def main():
    check = "--check" in sys.argv
    with open(DAYS_JS_PATH, encoding="utf-8") as fh:
        text = fh.read()
    start = text.index(ARRAY_START) + len(ARRAY_START)
    end = text.index(ARRAY_END, start) + 2
    days = json.loads(text[start:end])

    groups = build_groups()
    changed = []
    for day in days:
        accept = accepted(day["c"]["word"], groups)
        if len(accept) > 1:
            if day.get("accept") != accept:
                day["accept"] = accept
                changed.append(day)
        elif "accept" in day:
            del day["accept"]
            changed.append(day)

    for day in changed:
        print(f"day {day['day']}: {day['c']['word']} -> {', '.join(day.get('accept', []))}")
    with_accept = sum(1 for day in days if "accept" in day)
    print(f"[accept] {with_accept}/{len(days)} days accept more than one word; {len(changed)} changed")
    if check:
        return 1 if changed else 0
    if changed:
        body = json.dumps(days, ensure_ascii=False, indent=2)
        with open(DAYS_JS_PATH, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text[:start] + body + text[end:])
    return 0


if __name__ == "__main__":
    sys.exit(main())
