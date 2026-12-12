# Contributing

Thank you for helping improve Replace with Space.

## Before opening a pull request

1. Run the tests and the writing gate. Both must pass.

   ```bash
   python3 -m unittest discover -s tests
   python3 Scripts/standards_gate.py
   ```

2. Keep the engine compatible with Bash 3.2, the version macOS ships as
   `/bin/bash`. That rules out associative arrays, `mapfile`, `${var,,}`, and
   `${var^^}`.
3. Call system tools by absolute path, as the engine already does. The Quick
   Action runs with an empty environment, and a bare name could pick up a
   different program.
4. Never replace a file. Every rename goes through `mv -n` and is checked
   afterward, and a name that is already taken gets a number instead.
5. Add an engine test for any change in behavior. Each test makes real files
   in a private temporary folder and runs the real script on them.
6. Update the README and the installer pages whenever something a person sees
   or does changes.

## Changes to the renaming rules

The rules live in `clean` in `src/replace_with_space.sh`. Each rule needs a
test showing a name it changes and a name it leaves alone, since the hard part
of this tool is knowing when not to act. Dates, version numbers, and
separators that already have spaces around them are kept on purpose.

## Changes to the icon

The icon is generated. Edit `Scripts/make_icons.py` rather than the SVG files,
then run it and commit the SVG and PNG output together. See
[Assets/README.md](Assets/README.md) for how the artwork is put together.

## House writing rules

These apply to code comments, documentation, installer pages, and messages,
and `Scripts/standards_gate.py` checks them.

- No em or en dashes. Use a comma, a period, or a rewrite.
- No contractions. Write the words out.
- None of the blocked words in `house-standards/lexicon.json`. That folder is
  the shared copy every app carries, so change the rules in the
  house-standards repository rather than here.
- American spelling.
- Comments explain why the code is the way it is, not what each line does.

## Reporting problems

Bug reports are most useful with the macOS version, the Replace with Space
version, the name that was renamed wrongly, and what you expected instead.
Please remove personal folder paths first.

By contributing, you agree that your contribution is licensed under the
repository's PolyForm Noncommercial License 1.0.0.
