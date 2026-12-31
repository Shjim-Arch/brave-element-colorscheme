#!/usr/bin/env python3
"""Lint the shjim-jade Chromium theme without launching a browser.

Checks, in order:

1. the manifest parses as a Manifest V3 theme extension;
2. every colour in it is one of the shjim-jade palette hexes (so a colour
   cannot drift in here without also existing in the other shjim-jade themes);
3. the colour keys the theme uses are keys Chromium actually reads
   (`kOverwritableColorTable` in chrome/browser/themes/browser_theme_pack.cc),
   so a typo cannot silently do nothing;
4. WCAG contrast for every text/background pair the theme paints.

Usage: python3 check.py [path/to/manifest.json]
Default: shjim-jade/manifest.json next to this script.
Exit status is non-zero if anything fails.
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(HERE, "shjim-jade", "manifest.json")

# Same palette as the other shjim-jade themes.
PALETTE = {
    "bg": "#1b1b1b",
    "fg": "#c2c2c2",
    "bg_soft": "#262626",
    "border": "#323232",
    "selection": "#7fd88f",
    "on_bright": "#0b0b0b",
    "dim": "#536e88",
    "accent": "#7fd88f",
    "accent_pale": "#9fcef0",
    "mint": "#b3f4f3",
    "gold": "#dbba55",
    "gold_bright": "#fefdbc",
    "red": "#da4839",
    "red_bright": "#ff7b6a",
    "green": "#7fd88f",
}

# From kOverwritableColorTable in browser_theme_pack.cc. Only these keys are
# read by Chromium; an unimplemented key in the manifest is silently ignored.
KNOWN_KEYS = {
    "background_tab",
    "background_tab_inactive",
    "background_tab_incognito",
    "background_tab_incognito_inactive",
    "bookmark_text",
    "button_background",
    "frame",
    "frame_inactive",
    "frame_incognito",
    "frame_incognito_inactive",
    "ntp_background",
    "ntp_header",
    "ntp_link",
    "ntp_text",
    "omnibox_background",
    "omnibox_text",
    "tab_background_text",
    "tab_background_text_inactive",
    "tab_background_text_incognito",
    "tab_background_text_incognito_inactive",
    "tab_text",
    "toolbar",
    "toolbar_button_icon",
    "toolbar_text",
}

# What the manifest actually paints. With the toolbar colour also acting as
# the active-tab background (the no-image theme), active tab text sits on
# `toolbar`; inactive tabs sit on `background_tab`.
TEXT_PAIRS = [
    ("active tab", "tab_text", "toolbar", 4.5),
    ("inactive tab (decoration)", "tab_background_text", "background_tab", 3.0),
    ("toolbar text", "toolbar_text", "toolbar", 4.5),
    ("toolbar icons", "toolbar_button_icon", "toolbar", 3.0),
    ("omnibox", "omnibox_text", "omnibox_background", 4.5),
    ("bookmark bar", "bookmark_text", "frame", 4.5),
    ("NTP text", "ntp_text", "ntp_background", 4.5),
    ("NTP link", "ntp_link", "ntp_background", 4.5),
]


def hex_of(rgb):
    return "#%02x%02x%02x" % tuple(rgb)


def relative_luminance(hex_color):
    h = hex_color.lstrip("#")
    channels = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]

    def linear(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (linear(c) for c in channels)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = relative_luminance(a), relative_luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else MANIFEST
    failures = 0
    print(f"theme: {path}")

    try:
        with open(path, encoding="utf-8") as f:
            manifest = json.load(f)
    except (OSError, ValueError) as e:
        print(f"  FAIL cannot read manifest: {e}")
        return 1
    theme = manifest.get("theme")
    if not isinstance(theme, dict) or not isinstance(theme.get("colors"), dict):
        print("  FAIL manifest has no theme.colors object")
        return 1
    colors = theme["colors"]

    print("\n-- manifest")
    if manifest.get("manifest_version") != 3:
        failures += 1
        print("  FAIL manifest_version must be 3")
    elif manifest.get("name") != "shjim-jade":
        failures += 1
        print("  FAIL name should be shjim-jade")
    else:
        print("  ok - Manifest V3 theme named shjim-jade")

    print("\n-- keys and palette")
    palette_hexes = set(PALETTE.values())
    for key, value in sorted(colors.items()):
        if key not in KNOWN_KEYS:
            failures += 1
            print(f"  FAIL {key}: not a Chromium theme colour key")
            continue
        if not (isinstance(value, list) and len(value) == 3
                and all(isinstance(c, int) and 0 <= c <= 255 for c in value)):
            failures += 1
            print(f"  FAIL {key}: expected [r, g, b] in 0..255, got {value!r}")
            continue
        hex_color = hex_of(value)
        if hex_color not in palette_hexes:
            failures += 1
            print(f"  FAIL {key}: {hex_color} is not in the shjim-jade palette")
        else:
            print(f"  ok   {key:28s} {hex_color}")

    print("\n-- contrast")
    for name, fg_key, bg_key, floor in TEXT_PAIRS:
        try:
            fg = hex_of(colors[fg_key])
            bg = hex_of(colors[bg_key])
        except (KeyError, TypeError, ValueError) as e:
            failures += 1
            print(f"  FAIL {name:28s} missing pair ({e})")
            continue
        ratio = contrast(fg, bg)
        flag = "ok  " if ratio >= floor else "FAIL"
        if ratio < floor:
            failures += 1
        print(f"  {flag} {name:28s} {ratio:5.2f}:1  (floor {floor})")

    print("\nfailures:", failures)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
