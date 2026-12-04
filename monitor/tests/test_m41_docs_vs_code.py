# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The guides written by hand against the code: every option of a command line is in its guide (and in the seven translations of it), a guide has no line with a broken pair of backticks, no
paragraph written twice and the same addresses of tabs in every language. The help of the page and the generated guides have their own tests (help_sync); these are the ones that nothing
generates."""
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402

DOCS = HERE / "docs"
SUFFIXES = ("", "_spa", "_deu", "_fra", "_ita", "_jpn", "_por", "_zho")
SOURCE = HERE / "src" / "github_actions_monitor" / "cli"

# the files that read a command line: every option of each has to be written in the guides of every language (the guides of the tools, which are read together)
OPTIONS = (
    HERE / "tools" / "monitor_updater.py",
    SOURCE / "lint_workflows.py",
    SOURCE / "gha_dispatch_all.py",
    SOURCE / "release_candidates.py",
    SOURCE / "monitor_cli.py",
    SOURCE / "doctor.py",
)


def guides():
    """The names of the guides in English (a file `NAME.md` with its seven translations `NAME_xxx.md`), without the changelog."""
    return sorted(p.stem for p in DOCS.glob("*.md") if not re.search(r"_(spa|deu|fra|ita|jpn|por|zho)\.md$", p.name) and not p.name.startswith("CHANGELOG"))


def read(name, suffix):
    return (DOCS / f"{name}{suffix}.md").read_text(encoding="utf-8")


def long_options(path):
    text = path.read_text(encoding="utf-8")
    found = set(re.findall(r"add_argument\(\s*(?:\"-[a-z]\",\s*)?\"(--[a-z][a-z0-9-]+)\"", text))
    return found - {"--help", "--version"}


class OptionsInTheGuides(unittest.TestCase):
    def test_every_option_of_a_command_is_in_the_guides_of_the_eight_languages(self):
        lacking = []
        for suffix in SUFFIXES:
            everything = " ".join(read(name, suffix) for name in guides())
            for path in OPTIONS:
                options = long_options(path)
                lacking += [f"{path.name}: {option} is in no guide{suffix}" for option in sorted(options) if option not in everything]
        self.assertEqual(lacking, [])


class TheGuidesAreWellFormed(unittest.TestCase):
    def test_no_line_has_a_broken_pair_of_backticks(self):
        broken = []
        for name in guides():
            for suffix in SUFFIXES:
                fenced = False
                for number, line in enumerate(read(name, suffix).splitlines(), 1):
                    if line.lstrip().startswith("```"):
                        fenced = not fenced
                    elif not fenced and len(re.findall(r"(?<!`)`(?!`)", line)) % 2:
                        broken.append(f"{name}{suffix}.md:{number}")
        self.assertEqual(broken, [])

    def test_no_paragraph_is_written_twice_in_a_guide(self):
        twice = []
        for name in guides():
            for suffix in SUFFIXES:
                seen = {}
                for number, line in enumerate(read(name, suffix).splitlines(), 1):
                    if len(line) > 120:
                        if line in seen:
                            twice.append(f"{name}{suffix}.md:{seen[line]} and {number}")
                        seen[line] = number
        self.assertEqual(twice, [])

    def test_the_addresses_of_the_tabs_are_the_same_in_every_language(self):
        lacking = []
        for name in guides():
            wanted = set(re.findall(r"`(#[a-z][a-z0-9-]+)`", read(name, "")))
            for suffix in SUFFIXES[1:]:
                lacking += [f"{name}{suffix}.md: {anchor}" for anchor in sorted(wanted - set(re.findall(r"`(#[a-z][a-z0-9-]+)`", read(name, suffix))))]
        self.assertEqual(lacking, [])

    def test_german_addresses_the_person_with_sie_never_du(self):
        import json
        pronoun = re.compile(r"(?<![-_/\w„“\"«»])(?:[Dd]u|[Dd]ein|[Dd]eine[nmrs]?|[Dd]ich|[Dd]ir)(?![-_/\w“”\"«»])")
        texts = [("de.json:" + key, value) for key, value in json.loads((HERE / "assets" / "locales" / "de.json").read_text(encoding="utf-8")).items() if isinstance(value, str)]
        paths = [p for p in DOCS.glob("*_deu.md") if not p.name.startswith(("AI_SETUP_PROMPT", "SETTINGS"))] + list(HERE.parent.glob("*_deu.md")) + list(DOCS.glob("*_de.txt"))
        for path in paths:
            fenced = False
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if line.lstrip().startswith("```"):
                    fenced = not fenced
                elif not fenced:
                    texts.append((f"{path.name}:{number}", line))
        found = []
        for where, text in texts:
            plain = re.sub(r"`[^`\n]*`|\{[^}\n]*\}", " ", text)
            found += [f"{where}: {plain[max(0, m.start() - 20):m.end() + 20]}" for m in pronoun.finditer(plain)]
        self.assertEqual(found, [])

    @unittest.skipUnless((HERE.parent / ".github" / "workflows").is_dir(), "the README of the repository does not travel in the zip of a release")
    def test_the_list_of_guides_of_the_readme_is_the_same_in_every_language(self):
        def linked(path):
            text = path.read_text(encoding="utf-8")
            names = re.findall(r"\]\(monitor/docs/([A-Za-z0-9_]+\.(?:md|txt))\)", text)
            return sorted(re.sub(r"_(spa|deu|fra|ita|jpn|por|zho|es|en|de|fr|it|ja|pt|zh)(?=\.)", "", name) for name in names)
        english = linked(HERE.parent / "README.md")
        self.assertTrue(english)
        for suffix in SUFFIXES[1:]:
            self.assertEqual(linked(HERE.parent / f"README{suffix}.md"), english, suffix)

    def test_a_translation_has_as_many_paragraphs_as_the_english_guide(self):
        # the guides are written line by line (a paragraph, a bullet, a row): a translation that merges or drops one has drifted from the guide
        different = []
        for name in guides():
            count = len([line for line in read(name, "").splitlines() if line.strip()])
            for suffix in SUFFIXES[1:]:
                other = len([line for line in read(name, suffix).splitlines() if line.strip()])
                if other != count and name not in KNOWN_MERGES.get(suffix, ()):
                    different.append(f"{name}{suffix}.md: {other} lines, the English one has {count}")
        self.assertEqual(different, [])


# guides of the Japanese and the Chinese translation that join two lines of the English one (the content is all there); a new case is a drift to fix, not to add here
KNOWN_MERGES = {"_jpn": ("CI_RED_SCHEMA", "OUTPUTS", "SETTINGS"), "_zho": ("CI_RED_SCHEMA", "OUTPUTS", "SETTINGS")}


if __name__ == "__main__":
    unittest.main()
