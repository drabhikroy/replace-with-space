Replace with Space gives your file names some room to breathe. Select files or
folders in Finder, right-click, and choose **Replace with Space** under Quick
Actions. Underscores, hyphens, and dots that stand in for spaces become real
spaces, so `my_vacation_photo.jpg` becomes `my vacation photo.jpg`.

## What it does

- **Underscores, plus signs, and `%20`** become spaces.
- **Hyphens, dots, and percent signs between words** become spaces too, so
  `My.Movie.2020.mkv` becomes `My Movie 2020.mkv` and `you%can` becomes
  `you can`.
- **What should stay, stays.** File extensions, dates such as `2026-12-11`,
  version numbers such as `v1.2`, percentages such as `50%`, and separators
  that already have spaces, such as `Artist - Song`, are left as they are.
- **Nothing is ever replaced.** If a new name is taken, a number is added, as
  in `photo 2.jpg`.
- **Every rename is written down,** so you can put an old name back.
- **It all happens on your Mac,** with no account, no server, and no network
  connections.

## Install

Download `Replace-with-Space-1.0.0.pkg` below and open it. It installs into
your own account, asks for no administrator password, and adds Replace with
Space to the Quick Actions menu in Finder.

To remove it, open `Uninstall-Replace-with-Space-1.0.0.pkg`, also below.

## Requirements

macOS 11 or later, Apple silicon or Intel.

## Verify the download

`SHA256SUMS.txt` is published with this release. Put it in the same folder as
the packages and run this command.

```bash
shasum -a 256 -c SHA256SUMS.txt
```

## About Replace with Space

How it works, and how to put a name back, are described in the
[README](https://github.com/drabhikroy/replace-with-space#readme). Every change
is listed in the
[changelog](https://github.com/drabhikroy/replace-with-space/blob/main/CHANGELOG.md).
