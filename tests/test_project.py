"""Checks the parts of the project that only a Mac can run.

Packaging, signing, notarization, and the Finder workflow cannot run in
continuous integration on Linux, so these tests confirm the files that drive
them are well formed and agree with each other.

    python3 -m unittest discover -s tests
"""

import plistlib
import re
import subprocess
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "Replace with Space"
WORKFLOW = ROOT / "workflow" / f"{NAME}.workflow" / "Contents"
BUILD = ROOT / "Make Installer.command"
POSTINSTALL = ROOT / "package" / "scripts" / "postinstall"
UNINSTALL = ROOT / "package" / "uninstall" / "scripts" / "postinstall"
VERSION = (ROOT / "VERSION").read_text().strip()


def read(path):
    return Path(path).read_text(encoding="utf-8")


class ProjectTest(unittest.TestCase):
    def setUp(self):
        self.info = plistlib.loads((WORKFLOW / "Info.plist").read_bytes())
        self.document = plistlib.loads((WORKFLOW / "document.wflow").read_bytes())
        self.service = self.info["NSServices"][0]

    def test_version_is_semantic(self):
        self.assertRegex(VERSION, r"^\d+\.\d+\.\d+$")

    def test_changelog_has_a_dated_entry_for_this_version(self):
        self.assertRegex(read(ROOT / "CHANGELOG.md"), rf"## \[{re.escape(VERSION)}\] - \d{{4}}-\d\d-\d\d")

    def test_release_notes_exist_for_this_version(self):
        notes = read(ROOT / f"release-notes-v{VERSION}.md")
        self.assertIn(f"Replace-with-Space-{VERSION}.pkg", notes)
        self.assertIn(f"Uninstall-Replace-with-Space-{VERSION}.pkg", notes)

    def test_quick_action_shows_in_finder_for_any_file_or_folder(self):
        self.assertEqual(self.service["NSMenuItem"]["default"], NAME)
        self.assertEqual(self.service["NSRequiredContext"]["NSApplicationIdentifier"], "com.apple.finder")
        self.assertEqual(self.service["NSSendFileTypes"], ["public.item"])
        self.assertEqual(self.document["workflowMetaData"]["serviceInputTypeIdentifier"],
                         "com.apple.Automator.fileSystemObject")

    def test_postinstall_turns_on_this_exact_quick_action(self):
        # Finder only lists the Quick Action when this setting names its
        # bundle identifier and menu title exactly, so any rename has to
        # change both files together.
        entry = f'{self.info["CFBundleIdentifier"]} - {NAME} - {self.service["NSMessage"]}'
        self.assertIn(f'ENTRY="{entry}"', read(POSTINSTALL))
        self.assertIn("<key>ContextMenu</key><true/>", read(POSTINSTALL))

    def test_postinstall_keeps_a_choice_already_made(self):
        self.assertIn("grep -qF", read(POSTINSTALL))

    def test_workflow_runs_the_engine_with_a_cleared_environment(self):
        command = self.document["actions"][0]["action"]["ActionParameters"]["COMMAND_STRING"]
        self.assertTrue(command.startswith("/usr/bin/env -i "))
        self.assertIn(f"$HOME/Library/Application Support/{NAME}/bin/replace_with_space.sh", command)

    def test_installer_stays_in_the_user_home(self):
        for path in (ROOT / "package" / "Distribution.xml", ROOT / "package" / "uninstall" / "UninstallDistribution.xml"):
            domains = ET.parse(path).getroot().find("domains").attrib
            self.assertEqual(domains, {"enable_localSystem": "false", "enable_currentUserHome": "true", "enable_anywhere": "false"})

    def test_installer_has_its_panes_and_backgrounds(self):
        root = ET.parse(ROOT / "package" / "Distribution.xml").getroot()
        for tag in ("welcome", "license", "conclusion", "background", "background-darkAqua"):
            self.assertIsNotNone(root.find(tag), tag)
        for name in ("welcome.html", "conclusion.html", "background.png", "background-dark.png"):
            self.assertTrue((ROOT / "package" / "resources" / name).is_file(), name)

    def test_uninstaller_removes_exactly_what_the_installer_places(self):
        build, uninstall = read(BUILD), read(UNINSTALL)
        self.assertIn('APP_SUPPORT="$PAYLOAD/Library/Application Support/$NAME"', build)
        self.assertIn('WORKFLOW="$SERVICES/$NAME.workflow"', build)
        self.assertIn(f'"Library/Services/{NAME}.workflow"', uninstall)
        self.assertIn(f'"Library/Application Support/{NAME}"', uninstall)

    def test_identifiers_agree_across_the_build(self):
        build = read(BUILD)
        for identifier in ("com.drabhikroy.replacewithspace.pkg", "com.drabhikroy.replacewithspace.uninstall"):
            self.assertIn(identifier, build)
        self.assertIn("com.drabhikroy.replacewithspace.pkg", read(ROOT / "package" / "Distribution.xml"))
        self.assertIn("com.drabhikroy.replacewithspace.pkg", read(UNINSTALL))

    def test_release_build_signs_notarizes_and_staples(self):
        build = read(BUILD)
        for step in ("--sign", "notarytool submit", "stapler staple", "spctl --assess", "SHA256SUMS.txt"):
            self.assertIn(step, build)

    def test_preview_build_leaves_the_release_alone(self):
        build = read(BUILD)
        self.assertIn('if [[ "$PREVIEW" == false ]]; then\n    /bin/rm -rf "$RELEASE"', build)

    def test_files_the_build_copies_exist(self):
        for path in ("src/replace_with_space.sh", "LICENSE", "Scripts/make_license.py", "Scripts/standards_gate.py",
                     "package/scripts/postinstall", "package/uninstall/scripts/postinstall"):
            self.assertTrue((ROOT / path).is_file(), path)

    def test_shell_scripts_parse(self):
        for path in (BUILD, POSTINSTALL, UNINSTALL, ROOT / "src" / "replace_with_space.sh"):
            subprocess.run(["bash", "-n", str(path)], check=True)

    def test_readme_images_exist(self):
        for source in re.findall(r'src(?:set)?="([^"]+)"', read(ROOT / "README.md")):
            self.assertTrue((ROOT / source).is_file(), source)


if __name__ == "__main__":
    unittest.main()
