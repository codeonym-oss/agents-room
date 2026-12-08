"""Repo consistency: the manifests, the skill and the version agree."""
import json
import os
import unittest
from pathlib import Path

REPO = Path(__file__).parent.parent


class RepoTest(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads((REPO / ".claude-plugin/plugin.json").read_text())
        self.portable = json.loads((REPO / "plugin.json").read_text())

    def test_the_skill_and_its_script_are_there(self):
        self.assertEqual(self.manifest["skills"], ["./skills/agents-room"])
        self.assertIn("\nname: agents-room\n", (REPO / "skills/agents-room/SKILL.md").read_text(encoding="utf-8"))
        self.assertTrue(os.access(REPO / "skills/agents-room/scripts/agents-room", os.X_OK))
        self.assertTrue((REPO / self.portable["extensions"]["com.openai"]["onboardingSkill"]).is_file())

    def test_versions_agree(self):
        version = (REPO / "VERSION").read_text().strip()
        released = json.loads((REPO / ".release-please-manifest.json").read_text())
        self.assertEqual({self.manifest["version"], self.portable["version"], released["."]}, {version})

    def test_portable_manifest_matches_the_claude_one(self):
        for field in set(self.manifest) - {"skills"}:
            self.assertEqual(self.portable[field], self.manifest[field], field)


if __name__ == "__main__":
    unittest.main()
