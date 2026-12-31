import re
import tomllib
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from silencescope import __version__

ROOT = Path(__file__).resolve().parents[1]


class ReleaseTest(unittest.TestCase):
    def test_version(self):
        project = tomllib.loads((ROOT/"pyproject.toml").read_text("utf-8"))["project"]
        self.assertEqual(project["version"], __version__)
        self.assertEqual((ROOT/"RELEASE_NOTES.md").read_text("utf-8").splitlines()[0],
                         "# SilenceScope v" + __version__)

    def test_diagram(self):
        svg = ET.parse(ROOT/"docs/images/timeline.svg")
        self.assertIn("15 min  /  below minimum", list(svg.getroot().itertext()))
        for name in ("README.md", "README.en.md"):
            text = (ROOT/name).read_text("utf-8")
            self.assertIn("docs/images/timeline.svg", text)
            self.assertIn("```mermaid", text)

    def test_links(self):
        for path in [*ROOT.glob("*.md"), *(ROOT/"docs").glob("*.md")]:
            for link in re.findall(r"\]\(([^)]+)\)", path.read_text("utf-8")):
                if not link.startswith(("https://", "#")):
                    if link.startswith(".github/") and not (ROOT/".git").exists():
                        continue  # Workflows are not part of the Python sdist.
                    self.assertTrue((path.parent/link).exists(), (path, link))
