#!/usr/bin/env python3
"""Guards the skill's version and decides whether a commit is a new release.

The version is `metadata.version` in SKILL.md, and its tag is `v<version>`.

- No tag for the version yet: this commit is a release. The version must be
  higher than every version already tagged.
- The tag exists: it must be in this commit's history, and SKILL.md and
  references/ must be unchanged since it. If they changed, the version has to
  be raised.

Usage, from the repository root (needs full git history and tags):

    python3 .github/scripts/release_guard.py            # check; exit 1 on a violation
    python3 .github/scripts/release_guard.py --notes V   # print the changelog entry for V

When $GITHUB_OUTPUT is set, the check writes `release=true|false` and
`version=<version>` to it. Uses only the standard library.
"""
import os
import re
import subprocess
import sys

VERSION_PATTERN = r"(\d{4})\.(\d{2})\.(\d+)"
SKILL_CONTENT = ["SKILL.md", "references"]


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True)


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def skill_version():
    match = re.match(r"---\n(.*?)\n---\n", read("SKILL.md"), re.S)
    frontmatter = match.group(1) + "\n" if match else ""
    found = re.search(r'^metadata:\n(?:[ \t]+.*\n)*?[ \t]+version:\s*"?([^"\n]+)"?', frontmatter, re.M)
    return found.group(1).strip() if found else None


def as_tuple(version):
    match = re.fullmatch(VERSION_PATTERN, version)
    if match is None:
        raise ValueError(f"'{version}' is not in the form YYYY.MM.N")
    return tuple(int(part) for part in match.groups())


def changelog_entry(version):
    text = read("CHANGELOG.md")
    found = re.search(rf"^## {re.escape(version)}\b.*?\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return found.group(1).strip() if found else None


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--notes":
        entry = changelog_entry(sys.argv[2])
        if entry is None:
            sys.exit(f"CHANGELOG.md has no entry for {sys.argv[2]}")
        print(entry)
        return

    version = skill_version()
    if not version or not re.fullmatch(VERSION_PATTERN, version):
        sys.exit(f"SKILL.md: metadata.version '{version}' is missing or not in the form YYYY.MM.N")
    if changelog_entry(version) is None:
        sys.exit(f"CHANGELOG.md has no entry for {version}")

    tag = f"v{version}"
    tagged = [
        name[1:]
        for name in git("tag", "--list", "v*").stdout.split()
        if re.fullmatch("v" + VERSION_PATTERN, name)
    ]

    if version not in tagged:
        newer = [other for other in tagged if as_tuple(other) >= as_tuple(version)]
        if newer:
            highest = max(newer, key=as_tuple)
            sys.exit(f"Version {version} is not higher than the released version {highest}. Raise it.")
        release = True
        print(f"{version} has no tag yet: this commit is a release.")
    else:
        if git("merge-base", "--is-ancestor", tag, "HEAD").returncode != 0:
            sys.exit(
                f"Tag {tag} exists but is not in this commit's history. "
                "History was rewritten after the release: raise the version, or move the tag deliberately."
            )
        if git("diff", "--quiet", tag, "HEAD", "--", *SKILL_CONTENT).returncode != 0:
            changed = git("diff", "--name-only", tag, "HEAD", "--", *SKILL_CONTENT).stdout.split()
            sys.exit(
                f"The skill changed since {tag} ({', '.join(changed)}) but the version is still {version}. "
                "Raise metadata.version in SKILL.md and add a CHANGELOG.md entry."
            )
        release = False
        print(f"{version} is already released and the skill is unchanged since {tag}.")

    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as handle:
            handle.write(f"release={'true' if release else 'false'}\n")
            handle.write(f"version={version}\n")


if __name__ == "__main__":
    main()
