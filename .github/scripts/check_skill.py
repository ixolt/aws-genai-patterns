#!/usr/bin/env python3
"""Checks that the skill is well formed. Uses only the standard library.

Run from the repository root:  python3 .github/scripts/check_skill.py
"""
import glob
import json
import os
import re
import sys

errors = []


def fail(message):
    errors.append(message)


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


# --- SKILL.md frontmatter -------------------------------------------------
skill = read("SKILL.md")
match = re.match(r"---\n(.*?)\n---\n", skill, re.S)
if not match:
    fail("SKILL.md: no YAML frontmatter block at the top of the file")
    frontmatter = ""
else:
    frontmatter = match.group(1)


def field(name):
    found = re.search(rf"^{name}:\s*(.+)$", frontmatter, re.M)
    return found.group(1).strip() if found else None


name = field("name")
description = field("description")
version_match = re.search(r'^metadata:\n(?:[ \t]+.*\n)*?[ \t]+version:\s*"?([^"\n]+)"?', frontmatter + "\n", re.M)
version = version_match.group(1).strip() if version_match else None

if not name:
    fail("SKILL.md: frontmatter has no 'name'")
elif not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
    fail(f"SKILL.md: name '{name}' must be lowercase letters, digits and hyphens, at most 64 characters")

if not description:
    fail("SKILL.md: frontmatter has no 'description'")
else:
    if len(description) > 1024:
        fail(f"SKILL.md: description is {len(description)} characters; the limit is 1024")
    if not description.startswith("Use when"):
        fail("SKILL.md: description should start with 'Use when' and say when to use the skill")

if len(frontmatter) > 1024:
    fail(f"SKILL.md: frontmatter is {len(frontmatter)} characters; keep it at or under 1024")

# The folder that holds SKILL.md must carry the skill's name. In CI that is the repository name.
repository = os.environ.get("GITHUB_REPOSITORY", "")
if name and repository and repository.split("/")[-1] != name:
    fail(f"SKILL.md: name '{name}' does not match the repository name '{repository.split('/')[-1]}'")

readme = read("README.md")
heading = re.search(r"^# (.+)$", readme, re.M)
if name and heading and heading.group(1).strip() != name:
    fail(f"README.md: the title '{heading.group(1).strip()}' does not match the skill name '{name}'")

# --- version --------------------------------------------------------------
if not version:
    fail("SKILL.md: frontmatter has no metadata.version")
elif not re.fullmatch(r"\d{4}\.\d{2}\.\d+", version):
    fail(f"SKILL.md: version '{version}' is not in the form YYYY.MM.N")

changelog = read("CHANGELOG.md")
latest = re.search(r"^## (\S+)", changelog, re.M)
if not latest:
    fail("CHANGELOG.md: no version heading found")
elif version and latest.group(1) != version:
    fail(f"CHANGELOG.md: latest entry is {latest.group(1)} but SKILL.md says {version}")

# --- Markdown files -------------------------------------------------------
markdown_files = sorted(
    path
    for path in glob.glob("**/*.md", recursive=True)
    if not path.startswith("node_modules")
)

for path in markdown_files:
    text = read(path)
    folder = os.path.dirname(path)

    # Relative links must point at files that exist.
    for target in re.findall(r"\]\(([^)\s]+)\)", text):
        if re.match(r"[a-z][a-z0-9+.-]*:", target) or target.startswith(("#", "<")):
            continue
        target_path = os.path.normpath(os.path.join(folder, target.split("#")[0]))
        if not os.path.exists(target_path):
            fail(f"{path}: link to '{target}' does not resolve")

    # Every row of a table must have as many columns as its header.
    lines = text.split("\n")
    index = 0
    while index < len(lines) - 1:
        if lines[index].startswith("|") and re.fullmatch(r"\|(\s*:?-+:?\s*\|)+", lines[index + 1]):
            columns = lines[index].count("|")
            row = index + 2
            while row < len(lines) and lines[row].startswith("|"):
                if lines[row].count("|") != columns:
                    fail(f"{path}:{row + 1}: table row has a different number of columns from its header")
                row += 1
            index = row
        else:
            index += 1

    # JSON examples must parse.
    for block in re.findall(r"```json\n(.*?)```", text, re.S):
        try:
            json.loads(block)
        except ValueError as error:
            fail(f"{path}: a json code block does not parse ({error})")

    # Placeholders that should have been filled in.
    if not path.startswith("evals" + os.sep):
        for placeholder in ("<repository-url>", "<COPYRIGHT HOLDER>", "TODO", "FIXME"):
            if placeholder in text:
                fail(f"{path}: contains the placeholder '{placeholder}'")

# Every reference file must be reachable from SKILL.md.
for path in sorted(glob.glob("references/*.md")):
    if path.replace(os.sep, "/") not in skill:
        fail(f"SKILL.md: does not link to {path}")

# --- result ---------------------------------------------------------------
if errors:
    print(f"{len(errors)} problem(s) found:")
    for message in errors:
        print(f"  - {message}")
    sys.exit(1)

print(f"OK: {name} {version}, {len(markdown_files)} Markdown files checked")
