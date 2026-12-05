#!/usr/bin/env python3
"""
check_locales.py — compare every language file against en.json.

The app's texts live in app/static/locales/:
    index.json   manifest: the languages offered in the language selector
    en.json      reference language (key -> text); also the fallback for missing keys
    <code>.json  one file per language, same keys as en.json

For each language this lists:
    - missing keys   (in en.json, not in the language: the app shows the English text)
    - extra keys     (in the language, not in en.json: never used, usually a typo)
    - placeholders   ({name} in the English text that the translation lost or changed)
and checks that the manifest and the files agree.

Usage (from the repository root):
    python scripts/check_locales.py            # all languages
    python scripts/check_locales.py fr pt      # only these
    python scripts/check_locales.py --dir path/to/locales

Exit code: 0 when everything matches, 1 when something needs fixing.
Only the Python standard library is needed.
"""
import argparse
import json
import os
import re
import sys

DEFAULT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app", "static", "locales")
REFERENCE = "en"
PLACEHOLDER = re.compile(r"\{(\w+)\}")


def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def check(locales_dir, only=None):
    """Return (report_lines, problem_count)."""
    lines, problems = [], 0
    locales_dir = os.path.normpath(locales_dir)

    try:
        manifest = _load(os.path.join(locales_dir, "index.json"))
        manifest_codes = [l["code"] for l in manifest.get("languages", [])]
    except (OSError, ValueError, KeyError, TypeError) as e:
        return [f"ERROR index.json: {e}"], 1

    try:
        ref = _load(os.path.join(locales_dir, f"{REFERENCE}.json"))
    except (OSError, ValueError) as e:
        return [f"ERROR {REFERENCE}.json: {e}"], 1

    files = sorted(f[:-5] for f in os.listdir(locales_dir)
                   if f.endswith(".json") and f != "index.json")

    # Manifest <-> files
    for code in manifest_codes:
        if code not in files:
            lines.append(f"MANIFEST  '{code}' is in index.json but {code}.json does not exist")
            problems += 1
    for code in files:
        if code not in manifest_codes:
            lines.append(f"MANIFEST  {code}.json exists but is not listed in index.json "
                         f"(it will not appear in the language selector)")
            problems += 1

    lines.append(f"{REFERENCE}.json: {len(ref)} keys (reference)")
    for code in files:
        if code == REFERENCE or (only and code not in only):
            continue
        try:
            data = _load(os.path.join(locales_dir, f"{code}.json"))
        except ValueError as e:
            lines.append(f"{code}.json: INVALID JSON — {e}")
            problems += 1
            continue
        if not isinstance(data, dict):
            lines.append(f"{code}.json: must be an object of \"key\": \"text\"")
            problems += 1
            continue

        missing = [k for k in ref if k not in data]
        extra = [k for k in data if k not in ref]
        placeholders = []
        for k, text in data.items():
            if k in ref and isinstance(text, str) and isinstance(ref[k], str):
                if set(PLACEHOLDER.findall(text)) != set(PLACEHOLDER.findall(ref[k])):
                    placeholders.append(k)

        status = "OK" if not (missing or extra or placeholders) else "NEEDS WORK"
        lines.append(f"{code}.json: {len(data)} keys | missing: {len(missing)} | extra: {len(extra)} "
                     f"| placeholder mismatches: {len(placeholders)} — {status}")
        for k in missing:
            lines.append(f"  missing      {k}")
        for k in extra:
            lines.append(f"  extra        {k}")
        for k in placeholders:
            lines.append(f"  placeholder  {k}: English has {sorted(set(PLACEHOLDER.findall(ref[k])))}, "
                         f"{code} has {sorted(set(PLACEHOLDER.findall(data[k])))}")
        problems += len(missing) + len(extra) + len(placeholders)

    if only:
        for code in only:
            if code not in files:
                lines.append(f"{code}.json: not found")
                problems += 1
    return lines, problems


def main(argv=None):
    parser = argparse.ArgumentParser(description="Compare every language file against en.json.")
    parser.add_argument("languages", nargs="*", help="language codes to check (default: all)")
    parser.add_argument("--dir", default=DEFAULT_DIR, help="locales folder (default: app/static/locales)")
    args = parser.parse_args(argv)

    lines, problems = check(args.dir, set(args.languages) or None)
    print("\n".join(lines))
    print("All good." if not problems else f"{problems} thing(s) to fix.")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
