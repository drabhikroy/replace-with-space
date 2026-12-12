# Replace with Space

[![License](https://img.shields.io/badge/license-PolyForm%20Noncommercial%201.0.0-blue)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-macOS%2011%2B-lightgrey)](#requirements)
![Architecture](https://img.shields.io/badge/architecture-Apple%20silicon%20%7C%20Intel-black?logo=apple&logoColor=white)
[![Release](https://img.shields.io/github/v/release/drabhikroy/replace-with-space)](https://github.com/drabhikroy/replace-with-space/releases/latest)

Replace with Space turns the underscores, hyphens, and dots in file names back
into real spaces, right from Finder.

Everything is done on your Mac. Nothing is sent over the internet.

Everything is done on your Mac. Nothing is sent over the internet.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/removal_steps_dark.png">
  <img src="Assets/png/removal_steps_light.png" width="160" alt="Steps to replace select special characters into spaces.">
</picture>

## What it does

Select files or folders in Finder, right-click, and choose **Replace with
Space** from the Quick Actions menu. The names are tidied in place and a
notification tells you how many changed.

| Before | After |
| --- | --- |
| `my_vacation_photo.JPG` | `my vacation photo.JPG` |
| `My.Movie.2020.mkv` | `My Movie 2020.mkv` |
| `data%20export+final.csv` | `data export final.csv` |
| `new_achievement-you%can+read.txt` | `new achievement you can read.txt` |
| `Report-Final-2026-12-11.docx` | `Report Final 2026-12-11.docx` |
| `Artist - Song_Title.mp3` | `Artist - Song Title.mp3` |

- **Underscores, plus signs, and `%20`** always become spaces.
- **Hyphens and dots** become spaces when they join two words. A run of them,
  such as `--`, counts as one.
- **Percent signs** become spaces when they join two words, as in `you%can`.
  After a number a percent sign means percent, so `50% off` keeps it.
- **Extra spaces** are trimmed, so `a___b` becomes `a b` rather than `a   b`.
- **A clean way out.** An uninstaller removes everything the installer added.

## What it does not do

It never replaces a file. When a new name is already taken, the item gets
` 2`, ` 3`, and so on, as in `photo 2.jpg`.

It leaves these alone:

- File extensions, including two-part ones such as `.tar.gz`
- Dates and version numbers, such as `2026-12-11` and `v1.2`
- Percentages, such as `50%`
- Separators that already have spaces around them, such as `Artist - Song`
- Hidden files, whose names start with a dot
- Anything inside a folder you select. Only the folder itself is renamed.

It does not change letter case, remove other characters, or touch what is
inside a file.

## Requirements

- macOS 11 or later
- An Apple silicon or Intel Mac

Nothing else is needed. The installer does not ask for an administrator
password.

## Install

1. Download `Replace-with-Space-1.0.0.pkg` from the
   [latest release](https://github.com/drabhikroy/replace-with-space/releases/latest).
2. Open it and follow the steps. Everything installs into your own account.

### Checking the download

`SHA256SUMS.txt` is published with each release. Put it in the same folder as
the package and run this command.

```bash
shasum -a 256 -c SHA256SUMS.txt
```

### Removing Replace with Space

Open `Uninstall-Replace-with-Space-1.0.0.pkg` from the same release. Your
files keep the names they have now, and the list of past renames stays in
case you need an old name back.

## Using Replace with Space

1. In Finder, select one or more files or folders.
2. Right-click the selection and choose **Quick Actions**, then **Replace
   with Space**.

A notification says how many items were renamed, how many were left alone,
and how many could not be renamed.

If the action is missing from the Quick Actions menu, choose **Customize** at
the bottom of that menu and turn on **Replace with Space**. The same switch is
in System Settings.

- macOS 15 and later. **General**, then **Login Items & Extensions**, then
  **Finder**.
- macOS 13 and 14. **Privacy & Security**, then **Extensions**, then
  **Finder**.
- macOS 11 and 12. **Extensions** in System Preferences, then **Finder**.

### Putting a name back

Finder cannot undo a rename made by a Quick Action, so every rename is written
down. Open `~/Library/Logs/Replace with Space/renames.log` in TextEdit or
Console. Each line holds the date and time, the old path, and the new path,
separated by tabs.

## Your data

Every rename happens on your Mac. Replace with Space makes no network
connections.

| What Replace with Space writes | Where | How long it stays |
| --- | --- | --- |
| New names for the items you select | In place | Until you rename them again |
| A list of past renames | `~/Library/Logs/Replace with Space/renames.log` | Trimmed past one megabyte, kept after uninstalling |
| The setting that shows it in Finder's Quick Actions menu | macOS Services settings | Until you turn it off under Quick Actions, Customize |

The list holds the full paths of renamed items. Delete it whenever you like.

## Accessibility

- **Standard menus.** The action is an ordinary entry in Finder's Quick
  Actions menu, so VoiceOver, Full Keyboard Access, and Voice Control reach it
  as they reach any other menu item.
- **Spoken results.** The result arrives as a standard notification, which
  VoiceOver reads aloud.
- **Light and dark.** The installer pages follow your appearance and meet WCAG
  2.2 AA contrast.

## How it works

The Quick Action is an Automator workflow. It passes the Finder selection to
a shell script, `replace_with_space.sh`.

1. The script splits each name into its stem and its extension.
2. It changes underscores, plus signs, and `%20` in the stem to spaces.
3. It looks at each run of hyphens and dots, and turns it into a space when
   it sits between two words and is not part of a date or a version number.
   A percent sign between two words becomes a space too, unless a number
   comes right before it.
4. It trims doubled spaces and spaces at either end.
5. It renames the item with `mv -n`, which refuses to replace anything, and
   writes the old and new path to the log.

The script runs with an empty environment and calls every tool by its full
path, so nothing else in your login session can change what it does.

## For developers

### Project layout

| Path | Holds |
| --- | --- |
| `src/replace_with_space.sh` | The renaming engine the Quick Action runs |
| `workflow/` | The Quick Action itself |
| `package/` | The installer layout, pages, backgrounds, and postinstall script |
| `package/uninstall/` | The uninstaller pages and the script that removes the Quick Action |
| `Assets/` | Icon sources and rendered PNGs. See [Assets/README.md](Assets/README.md) |
| `Scripts/` | Generators for the icon and the license pane, plus the writing gate |
| `tests/` | Engine tests that run the real script against real files |
| `house-standards/` | The shared house writing rules every app carries |

### Dependencies

| Task | Needs |
| --- | --- |
| Building | Xcode or the Command Line Tools |
| Tests | Python 3 and Bash |
| Rebuilding the icons | The `cairosvg` and `Pillow` Python packages |

### Running from source

```bash
git clone https://github.com/drabhikroy/replace-with-space.git
cd replace-with-space
bash src/replace_with_space.sh "$PWD/some_file_name.txt"
```

The script expects full paths, as Finder passes them.

### Tests and standards gates

```bash
python3 -m unittest discover -s tests
python3 Scripts/standards_gate.py
```

The engine tests run the real script with an empty environment, as the Quick
Action does, against files in a private temporary folder. They switch off the
notification with `REPLACE_WITH_SPACE_QUIET=1`, and each run has a 20 second
limit, so a script that stalls fails the test instead of hanging the build. They pass on Linux
as well as macOS. They cover the renaming rules, names that are already
taken, links that point nowhere, names that look like options, names with
line breaks, and trimming of the log.

The gate checks the house writing rules described in
[CONTRIBUTING.md](CONTRIBUTING.md).

### Building distributable packages

Double-click **Make Installer.command**. It runs the tests and the writing
gate, then builds, signs, notarizes, and staples two packages and checks them
with Gatekeeper.

| Package | What it does |
| --- | --- |
| `Replace-with-Space-VERSION.pkg` | Installs the Quick Action and its script |
| `Uninstall-Replace-with-Space-VERSION.pkg` | Carries no files. Its one script removes what the installer placed |

Both land in `Release/` with `SHA256SUMS.txt`. The version comes from the
`VERSION` file alone.

To check the installer pages without signing or notarizing, run the command
from Terminal with `--preview`. Unsigned copies of both packages go to
`dist/` and the installer opens.

### Code signing and verification

The build uses the first Developer ID Installer certificate in your keychain.
It notarizes with the keychain profile named **ReplaceWithSpace**, which holds
an App Store Connect API key. Create that profile once.

```bash
xcrun notarytool store-credentials ReplaceWithSpace --key /path/to/AuthKey_KEYID.p8 --key-id KEYID --issuer ISSUER_ID
```

To check a finished package, run these commands.

```bash
pkgutil --check-signature Release/Replace-with-Space-1.0.0.pkg
spctl --assess --type install --verbose=2 Release/Replace-with-Space-1.0.0.pkg
spctl --assess --type install --verbose=2 Release/Uninstall-Replace-with-Space-1.0.0.pkg
```

## Contributing

Conventions, tests, and house writing rules are in
[CONTRIBUTING.md](CONTRIBUTING.md). To report a security problem, see
[SECURITY.md](SECURITY.md).

## Releases

Each release lists its changes in [CHANGELOG.md](CHANGELOG.md). The installer,
the uninstaller, and `SHA256SUMS.txt` are on the
[Releases](https://github.com/drabhikroy/replace-with-space/releases) page.

## License

[PolyForm Noncommercial License 1.0.0](LICENSE). The full text is also at
<https://polyformproject.org/licenses/noncommercial/1.0.0>.

Personal use, personal study, hobby projects, teaching, academic research, and
use by charitable, educational, nonprofit, public research, public health, and
government organizations are permitted. Commercial use is not permitted without
a separate license.

Required notice: Copyright 2026 Abhik Roy.
