#!/usr/bin/env python3
"""Lint the Element Web shjim-jade userstyle without launching a browser.

Checks, in order:

1. manifest.json is a content-script-only MV3 extension scoped to
   https://app.element.io/* (no permissions, no host permissions, no JS);
2. shjim-jade.css has balanced braces and every palette colour is present;
3. the core Compound/custom-theme tokens resolve to the intended palette hexes
   (a typo or missing override fails here);
4. WCAG contrast for every text/background pair the stylesheet paints;
5. shjim-jade.user.js embeds the current CSS verbatim (re-run build.py after
   editing the CSS).

Usage: python3 check.py
Exit status is non-zero if anything fails.
"""

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CSS = os.path.join(HERE, "shjim-jade.css")
MANIFEST = os.path.join(HERE, "manifest.json")
USERJS = os.path.join(HERE, "shjim-jade.user.js")

MATCH = "https://app.element.io/*"

# Same palette as the other shjim-jade themes. #727399 is only a palette
# colour carried in the header for completeness; Element has no muted-violet
# slot.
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
    "lavender": "#cfcfff",
}

# Token -> palette role it must equal. These are the tokens actually used to
# paint the app; derived ramp steps are allowed to be mixed tones.
EXPECTED_TOKENS = {
    "--cpd-color-bg-canvas-default": "bg",
    "--cpd-color-gray-100": "bg",
    "--cpd-color-gray-300": "bg_soft",
    "--cpd-color-gray-400": "border",
    "--cpd-color-gray-1400": "fg",
    "--cpd-color-green-900": "accent",
    "--cpd-color-text-primary": "fg",
    "--cpd-color-text-action-accent": "accent",
    "--cpd-color-text-link-external": "accent_pale",
    "--cpd-color-text-critical-primary": "red_bright",
    "--cpd-color-text-warning-primary": "gold",
    "--cpd-color-text-on-solid-primary": "on_bright",
    "--cpd-color-text-badge-accent": "mint",
    "--cpd-color-text-disabled": "dim",
    "--cpd-color-bg-subtle-primary": "border",
    "--cpd-color-bg-subtle-secondary": "bg_soft",
    "--cpd-color-bg-action-primary-rest": "selection",
    "--cpd-color-bg-critical-primary": "red",
    "--cpd-color-bg-critical-hovered": "#e25b4d",
    "--cpd-color-bg-critical-subtle": "#3a1d1b",
    "--cpd-color-bg-success-subtle": "#1f2d23",
    "--cpd-color-bg-info-subtle": "#1f2c38",
    "--cpd-color-text-decorative-4": "lavender",
    "--cpd-color-bg-accent-subtle": "#1f2d23",
    "--cpd-color-border-accent-primary": "accent",
    "--cpd-color-border-focused": "accent",
    "--cpd-color-border-critical-primary": "red",
    "--cpd-color-red-900": "red",
    "--cpd-color-red-1100": "red_bright",
    "--cpd-color-orange-900": "gold",
    "--cpd-color-yellow-900": "gold",
    "--cpd-color-blue-900": "accent_pale",
    "--cpd-color-blue-1100": "accent_pale",
    "--timeline-background-color": "bg",
    "--timeline-text-color": "fg",
    "--roomlist-highlights-color": "bg_soft",
    "--roomlist-separator-color": "border",
    "--accent-color": "accent",
    "--secondary-content": "fg",
    "--eventbubble-self-bg": "#263a2d",
    "--eventbubble-others-bg": "bg_soft",
    "--eventbubble-bg-hover": "border",
}

# Text pairs the stylesheet paints. Values come from the CSS declarations;
# floors are WCAG AA (4.5 normal, 3.0 disabled/large) or AAA (7.0 primary).
TEXT_PAIRS = [
    ("primary text on canvas", "--cpd-color-text-primary", "--cpd-color-bg-canvas-default", 7.0),
    ("secondary text on panel", "--cpd-color-text-secondary", "--cpd-color-bg-subtle-secondary", 4.5),
    ("secondary text on canvas", "--cpd-color-text-secondary", "--cpd-color-bg-canvas-default", 4.5),
    ("accent text on canvas", "--cpd-color-text-action-accent", "--cpd-color-bg-canvas-default", 4.5),
    ("link on canvas", "--cpd-color-text-link-external", "--cpd-color-bg-canvas-default", 4.5),
    ("critical text on canvas", "--cpd-color-text-critical-primary", "--cpd-color-bg-canvas-default", 4.5),
    ("warning text on canvas", "--cpd-color-text-warning-primary", "--cpd-color-bg-canvas-default", 4.5),
    ("disabled text on canvas", "--cpd-color-text-disabled", "--cpd-color-bg-canvas-default", 3.0),
    ("ink on primary button", "--cpd-color-text-on-solid-primary", "--cpd-color-bg-action-primary-rest", 4.5),
    ("ink on critical fill", "--cpd-color-text-on-solid-primary", "--cpd-color-bg-critical-primary", 4.5),
    ("badge accent on accent badge", "--cpd-color-text-badge-accent", "--cpd-color-bg-badge-accent", 4.5),
    ("badge info on info badge", "--cpd-color-text-badge-info", "--cpd-color-bg-badge-info", 4.5),
    ("critical text on critical subtle", "--cpd-color-text-critical-primary", "--cpd-color-bg-critical-subtle", 4.5),
    ("success text on success subtle", "--cpd-color-text-success-primary", "--cpd-color-bg-success-subtle", 4.5),
    ("info text on info subtle", "--cpd-color-text-info-primary", "--cpd-color-bg-info-subtle", 4.5),
    ("warning text on warning subtle", "--cpd-color-text-warning-primary", "--cpd-color-bg-decorative-5", 4.5),
]

HEX_RE = re.compile(r"#[0-9a-fA-F]{6}\b")
TOKEN_RE = re.compile(
    r"(--[a-zA-Z0-9-]+)\s*:\s*(#[0-9a-fA-F]{6}|rgba?\([^)]*\))\s*!important\s*;"
)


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
    failures = 0

    print(f"manifest: {MANIFEST}")
    try:
        with open(MANIFEST, encoding="utf-8") as f:
            manifest = json.load(f)
    except (OSError, ValueError) as e:
        print(f"  FAIL cannot read manifest: {e}")
        return 1

    print("\n-- manifest")
    if manifest.get("manifest_version") != 3:
        failures += 1
        print("  FAIL manifest_version must be 3")
    if manifest.get("permissions") or manifest.get("host_permissions"):
        failures += 1
        print("  FAIL manifest must not request permissions (pure content CSS)")
    if manifest.get("background") or manifest.get("action") or manifest.get("content_scripts", [{}])[0].get("js"):
        failures += 1
        print("  FAIL manifest must be CSS-only (no JS/background/action)")
    scripts = manifest.get("content_scripts", [])
    if len(scripts) != 1:
        failures += 1
        print(f"  FAIL expected one content_scripts entry, got {len(scripts)}")
    else:
        cs = scripts[0]
        if cs.get("matches") != [MATCH]:
            failures += 1
            print(f"  FAIL content_scripts.matches must be exactly [{MATCH!r}]")
        if cs.get("css") != ["shjim-jade.css"]:
            failures += 1
            print("  FAIL content_scripts.css must be ['shjim-jade.css']")
        if cs.get("run_at") != "document_start":
            failures += 1
            print("  FAIL content_scripts.run_at must be document_start")
    if failures == 0:
        print("  ok - MV3 content-script extension scoped to app.element.io, CSS only")

    with open(CSS, encoding="utf-8") as f:
        css = f.read()
    # Strip /* ... */ comments before checking colours/braces.
    stripped = re.sub(r"/\*.*?\*/", "", css, flags=re.S)

    print("\n-- stylesheet")
    if stripped.count("{") != stripped.count("}"):
        failures += 1
        print(f"  FAIL unbalanced braces: {stripped.count('{')} open, {stripped.count('}')} close")
    else:
        print(f"  ok - balanced braces ({stripped.count('{')} rule blocks)")
    if re.search(r"(^|[\s,}])html\s*,\s*body\s*\{[^}]*background-color", stripped) is None:
        failures += 1
        print("  FAIL missing early html/body background paint")
    else:
        print("  ok - early html/body #1b1b1b canvas paint")

    tokens = {}
    duplicate_conflicts = []
    for name, value in TOKEN_RE.findall(stripped):
        value = value.lower() if value.startswith("#") else value
        if name in tokens and tokens[name] != value:
            duplicate_conflicts.append((name, tokens[name], value))
        tokens[name] = value
    if duplicate_conflicts:
        failures += 1
        for name, old, new in duplicate_conflicts:
            print(f"  FAIL conflicting duplicate {name}: {old} vs {new}")
    else:
        print("  ok - no conflicting token declarations")

    print("\n-- palette and tokens")
    used = {h.lower() for h in HEX_RE.findall(stripped)}
    for role, hex_color in PALETTE.items():
        if hex_color not in used:
            failures += 1
            print(f"  FAIL palette {role} {hex_color} is not used in any declaration")
    if all(h in used for h in PALETTE.values()):
        print(f"  ok - all {len(PALETTE)} palette colours appear in the CSS")

    for token, want in sorted(EXPECTED_TOKENS.items()):
        want_hex = PALETTE.get(want, want)
        got = tokens.get(token)
        if got != want_hex:
            failures += 1
            print(f"  FAIL {token:42s} got {got!r}, want {want_hex}")
        else:
            print(f"  ok   {token:42s} {got}")

    print("\n-- contrast")
    for name, fg_token, bg_token, floor in TEXT_PAIRS:
        fg = tokens.get(fg_token)
        bg = tokens.get(bg_token)
        if not (fg and bg and fg.startswith("#") and bg.startswith("#")):
            failures += 1
            print(f"  FAIL {name:34s} missing hex token pair ({fg_token}={fg!r}, {bg_token}={bg!r})")
            continue
        ratio = contrast(fg, bg)
        flag = "ok  " if ratio >= floor else "FAIL"
        if ratio < floor:
            failures += 1
        print(f"  {flag} {name:34s} {ratio:5.2f}:1  (floor {floor})")

    print("\n-- userscript")
    if not os.path.exists(USERJS):
        failures += 1
        print("  FAIL shjim-jade.user.js missing: run python3 build.py")
    else:
        with open(USERJS, encoding="utf-8") as f:
            userjs = f.read()
        if json.dumps(css) not in userjs:
            failures += 1
            print("  FAIL shjim-jade.user.js is stale: run python3 build.py")
        elif f"// @match        {MATCH}" not in userjs or "// @run-at       document-start" not in userjs:
            failures += 1
            print("  FAIL userscript header must match app.element.io at document-start")
        else:
            print("  ok - userscript embeds current CSS and targets app.element.io")

    print("\nfailures:", failures)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
