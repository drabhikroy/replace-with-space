# Security policy

## What Replace with Space can do

Replace with Space is one shell script and one Automator Quick Action. It has
no network code, no updater, no telemetry, no login item, and no background
process. Nothing runs until a person chooses **Replace with Space** in Finder,
and nothing keeps running afterward.

The installer writes only into the current account.

- `~/Library/Services/Replace with Space.workflow`
- `~/Library/Application Support/Replace with Space`

It asks for no administrator password, refuses to install anywhere else, and
pins the Quick Action in place so an upgrade is never redirected to another
copy with the same identifier.

It also changes one setting. Finder lists a Quick Action in its right-click
menu only when macOS has a setting saying so, the same one the checkbox under
Quick Actions, Customize writes. The installer adds that setting for Replace
with Space if it is missing, and leaves it alone if it is already there, so
someone who turned the Quick Action off keeps it off after an upgrade.

## Programs it starts

The Quick Action starts the script with `/usr/bin/env -i`, so it inherits
nothing from the login session apart from the home and temporary folders. The
script sets its own `PATH` and calls every tool by absolute path, among them
`/bin/mv`, `/bin/mkdir`, `/bin/date`, and `/usr/bin/osascript`. No file name
is ever passed through a shell for interpretation. The notification text
reaches AppleScript as an argument, never as part of the script.

## Files it touches

- Renames only the items a person selected, never anything inside a selected
  folder.
- Accepts only absolute paths, which is what Finder passes, so a name can
  never be read as an option.
- Skips hidden items, and any name containing a line break, since such a name
  could split one entry of the log into two.
- Renames with `mv -n`, which refuses to replace an existing item, and then
  checks that the old name is gone and the new one is present. A name held by
  a symbolic link, including one whose target is missing, counts as taken.
- Writes the old and new path of each rename to
  `~/Library/Logs/Replace with Space/renames.log`, which is cut back to its
  most recent half when it passes one megabyte.

The uninstaller removes the two installed paths listed above and nothing
else. The Finder setting stays, and without the Quick Action it has no
effect. It does not search for files to remove. It leaves the log in place
because the log is the only record of the old names.

## Permissions

Replace with Space requests no Full Disk Access, no Accessibility, no
Automation, no camera, no microphone, and no location. macOS may ask once for
permission to change items in a protected folder such as Desktop or
Documents, as it does for other Quick Actions.

## Signing

The installer and uninstaller packages are each signed with a Developer ID
Installer certificate, notarized by Apple, and stapled. Nothing in the payload
is writable by other accounts. Each release publishes a `SHA256SUMS.txt` so a
download can be checked before it is opened.

## Known limits

The script lives in the person's own Library, where any program running as
that person could change it. That is true of every per-user installation and
needs a compromised account to exploit.

## Reporting a vulnerability

Please report a vulnerability privately through a [GitHub security
advisory](https://github.com/drabhikroy/replace-with-space/security/advisories/new)
rather than a public issue. Include the macOS version, the Replace with Space
version, and steps to reproduce, with personal folder paths removed.
