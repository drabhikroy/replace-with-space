#!/bin/bash
#
# Builds the signed, notarized installer and uninstaller that go on the
# Releases page. Double-click it in Finder on a Mac that holds the Developer
# ID Installer certificate. The finished packages land in Release/ beside
# SHA256SUMS.txt.
#
# Run it from Terminal with --preview to check the installer pages instead.
# That build needs no certificates and skips notarization. It leaves unsigned
# packages in dist/, opens the installer, and leaves Release/ alone.
#
# Notarization uses a notarytool keychain profile that holds the App Store
# Connect API key (.p8). Create it once with:
#   xcrun notarytool store-credentials ReplaceWithSpace \
#     --key /path/to/AuthKey_XXXXXXXXXX.p8 --key-id XXXXXXXXXX --issuer <issuer UUID>

set -euo pipefail

PREVIEW=false
if [[ "${1:-}" == "--preview" ]]; then
    PREVIEW=true
fi

NAME="Replace with Space"
ROOT="$(cd "$(dirname "$0")" && pwd)"
VERSION="$(/usr/bin/tr -d '[:space:]' < "$ROOT/VERSION")"
# Packages are assembled in a private temporary folder. Inside Documents or
# Desktop, iCloud and Finder can attach Finder information between clearing
# it and packaging.
BUILD="$(/usr/bin/mktemp -d "${TMPDIR:-/tmp}/replacewithspace-build.XXXXXX")"
trap '/bin/rm -rf "$BUILD"' EXIT
DIST="$ROOT/dist"
RELEASE="$ROOT/Release"
PAYLOAD="$BUILD/payload"
APP_SUPPORT="$PAYLOAD/Library/Application Support/$NAME"
SERVICES="$PAYLOAD/Library/Services"
WORKFLOW="$SERVICES/$NAME.workflow"
SCRIPTS="$BUILD/scripts"
RESOURCES="$BUILD/resources"
COMPONENTS="$BUILD/components"
DISTRIBUTION="$BUILD/Distribution.xml"
UNINSTALL_COMPONENTS="$BUILD/uninstall-components"
UNINSTALL_RESOURCES="$BUILD/uninstall-resources"
UNINSTALL_SCRIPTS="$BUILD/uninstall-scripts"
UNINSTALL_DISTRIBUTION="$BUILD/UninstallDistribution.xml"
PROFILE="${REPLACEWITHSPACE_NOTARY_PROFILE:-ReplaceWithSpace}"
FILE_BASE="Replace-with-Space"
if [[ "$PREVIEW" == true ]]; then
    PACKAGE_NAME="$FILE_BASE-$VERSION-preview.pkg"
    UNINSTALL_NAME="Uninstall-$FILE_BASE-$VERSION-preview.pkg"
else
    PACKAGE_NAME="$FILE_BASE-$VERSION.pkg"
    UNINSTALL_NAME="Uninstall-$FILE_BASE-$VERSION.pkg"
fi

fail() {
    /usr/bin/printf '\nInstaller build stopped.\n%s\n' "$1" >&2
    exit 1
}

if [[ "$(/usr/bin/uname -s)" != "Darwin" ]]; then
    fail 'This command must be run on a Mac.'
fi

if [[ ! "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    fail "VERSION must hold a version such as 1.0.0, not '$VERSION'."
fi

for tool in /usr/bin/pkgbuild /usr/bin/productbuild /usr/bin/xcrun /usr/bin/security /usr/sbin/pkgutil /usr/sbin/spctl /usr/bin/plutil /usr/bin/xattr; do
    [[ -x "$tool" ]] || fail "Required macOS tool is missing: $tool"
done

if [[ "$PREVIEW" == false ]]; then
    INSTALLER_IDENTITY="$(/usr/bin/security find-identity -v 2>/dev/null | /usr/bin/sed -n 's/.*"\(Developer ID Installer:.*\)"/\1/p' | /usr/bin/head -n 1)"
    [[ -n "$INSTALLER_IDENTITY" ]] || fail 'A Developer ID Installer certificate was not found in Keychain.'
fi

# The engine is checked with the same bash Finder will use, then the tests and
# the house writing gate run, so a mistake stops the build rather than
# reaching people.
/bin/bash -n "$ROOT/src/replace_with_space.sh" || fail 'src/replace_with_space.sh has a syntax error.'
(cd "$ROOT" && /usr/bin/xcrun python3 -m unittest discover -s tests) || fail 'The engine tests failed.'
/usr/bin/xcrun python3 "$ROOT/Scripts/standards_gate.py" || fail 'The house writing gate failed.'

/bin/rm -rf "$DIST"
if [[ "$PREVIEW" == false ]]; then
    /bin/rm -rf "$RELEASE"
    /bin/mkdir -p "$RELEASE"
fi
/bin/mkdir -p "$APP_SUPPORT/bin" "$SERVICES" "$SCRIPTS" "$RESOURCES" "$COMPONENTS" \
    "$UNINSTALL_COMPONENTS" "$UNINSTALL_RESOURCES" "$UNINSTALL_SCRIPTS" "$DIST"

/bin/cp "$ROOT/src/replace_with_space.sh" "$APP_SUPPORT/bin/"
/bin/cp -R "$ROOT/workflow/$NAME.workflow" "$SERVICES/"

# VERSION is the only place the number is typed. Every file that shows it
# receives it here, so a release can never ship two different numbers.
/usr/bin/sed "s/__VERSION__/$VERSION/g" "$ROOT/package/Distribution.xml" > "$DISTRIBUTION"
/usr/bin/sed "s/__VERSION__/$VERSION/g" "$ROOT/package/uninstall/UninstallDistribution.xml" > "$UNINSTALL_DISTRIBUTION"
/usr/bin/plutil -replace CFBundleShortVersionString -string "$VERSION" "$WORKFLOW/Contents/Info.plist"
/usr/bin/plutil -replace CFBundleVersion -string "$VERSION" "$WORKFLOW/Contents/Info.plist"

# Installer pages. The uninstaller shares the installer's backgrounds so the
# two look like a pair. The license is set as formatted text from LICENSE.
/bin/cp "$ROOT"/package/resources/*.html "$ROOT"/package/resources/background*.png "$RESOURCES/"
/bin/cp "$ROOT"/package/uninstall/resources/*.html "$ROOT"/package/resources/background*.png "$UNINSTALL_RESOURCES/"
/usr/bin/xcrun python3 "$ROOT/Scripts/make_license.py" "$ROOT/LICENSE" "$RESOURCES/License.rtf"
/bin/cp "$ROOT/package/scripts/postinstall" "$SCRIPTS/"
/bin/cp "$ROOT/package/uninstall/scripts/postinstall" "$UNINSTALL_SCRIPTS/"

# Finder and iCloud attach extended attributes and .DS_Store files on their
# own. Nobody wants either installed. Files unpacked from an archive can
# arrive locked, which pkgbuild reports. Nothing installed is left writable by
# other accounts on the Mac.
/usr/bin/find "$PAYLOAD" -name .DS_Store -delete
/usr/bin/xattr -cr "$PAYLOAD"
/usr/bin/chflags -R nouchg "$PAYLOAD"
/bin/chmod -R u+w,go-w "$PAYLOAD"
/bin/chmod 755 "$APP_SUPPORT/bin/replace_with_space.sh" "$SCRIPTS/postinstall" "$UNINSTALL_SCRIPTS/postinstall"

# Installer can move an upgrade to wherever it finds a bundle with the same
# identifier. The Quick Action only works from ~/Library/Services, so every
# bundle in the payload is pinned in place.
PLIST="$BUILD/component.plist"
/usr/bin/pkgbuild --analyze --root "$PAYLOAD" "$PLIST"
index=0
while /usr/bin/plutil -extract "$index" xml1 -o /dev/null "$PLIST" 2>/dev/null; do
    /usr/bin/plutil -replace "$index.BundleIsRelocatable" -bool NO "$PLIST"
    index=$((index + 1))
done
/usr/bin/pkgbuild \
    --root "$PAYLOAD" \
    --component-plist "$PLIST" \
    --identifier com.drabhikroy.replacewithspace.pkg \
    --version "$VERSION" \
    --install-location / \
    --scripts "$SCRIPTS" \
    "$COMPONENTS/ReplaceWithSpace.pkg"

# The uninstaller is a package with no files, only a script that removes
# what the installer placed.
/usr/bin/pkgbuild \
    --nopayload \
    --scripts "$UNINSTALL_SCRIPTS" \
    --identifier com.drabhikroy.replacewithspace.uninstall \
    --version "$VERSION" \
    "$UNINSTALL_COMPONENTS/Uninstall.pkg"

# Builds one product. A preview is left unsigned. A release is signed,
# notarized, stapled, and checked by Gatekeeper before it is copied to
# Release.
product() {
    local distribution="$1" resources="$2" components="$3" name="$4"
    local output="$DIST/$name"
    if [[ "$PREVIEW" == true ]]; then
        /usr/bin/productbuild --distribution "$distribution" --resources "$resources" \
            --package-path "$components" "$output"
        return
    fi
    /usr/bin/productbuild --distribution "$distribution" --resources "$resources" \
        --package-path "$components" --sign "$INSTALLER_IDENTITY" "$output"
    /usr/sbin/pkgutil --check-signature "$output"

    local result="$BUILD/$name-notarization.json" log="$DIST/$name-notarization-log.json"
    if ! /usr/bin/xcrun notarytool submit "$output" --keychain-profile "$PROFILE" --wait --output-format json > "$result"; then
        fail "Apple notarization could not be submitted. If this is the first release build, create the '$PROFILE' profile with your .p8 key (see the top of this file)."
    fi
    local status submission
    status="$(/usr/bin/plutil -extract status raw -o - "$result")"
    submission="$(/usr/bin/plutil -extract id raw -o - "$result")"
    # The log is fetched even on success. It lists any warnings Apple raised.
    if [[ -n "$submission" ]]; then
        /usr/bin/xcrun notarytool log "$submission" --keychain-profile "$PROFILE" "$log" || true
    fi
    [[ "$status" == "Accepted" ]] || fail "Apple notarization of $name returned: $status. See $log"

    /usr/bin/xcrun stapler staple "$output"
    /usr/bin/xcrun stapler validate "$output"
    /usr/sbin/spctl --assess --type install --verbose=2 "$output"
    /bin/cp "$output" "$RELEASE/$name"
}

product "$DISTRIBUTION" "$RESOURCES" "$COMPONENTS" "$PACKAGE_NAME"
product "$UNINSTALL_DISTRIBUTION" "$UNINSTALL_RESOURCES" "$UNINSTALL_COMPONENTS" "$UNINSTALL_NAME"

if [[ "$PREVIEW" == true ]]; then
    /usr/bin/printf '\nPreview packages are ready. They are unsigned and only for checking:\n%s\n%s\n\n' \
        "$DIST/$PACKAGE_NAME" "$DIST/$UNINSTALL_NAME"
    /usr/bin/open "$DIST/$PACKAGE_NAME"
    exit 0
fi

# Written from inside Release so the file lists bare names, which is what
# `shasum -c` expects when a person checks the downloads beside it.
(cd "$RELEASE" && /usr/bin/shasum -a 256 "$PACKAGE_NAME" "$UNINSTALL_NAME" > SHA256SUMS.txt)

/usr/bin/printf '\nRelease packages are ready in %s:\n%s\n%s\n\n' "$RELEASE" "$PACKAGE_NAME" "$UNINSTALL_NAME"
/usr/bin/printf 'Upload both packages and SHA256SUMS.txt to the GitHub release.\n'
/usr/bin/open "$RELEASE"
