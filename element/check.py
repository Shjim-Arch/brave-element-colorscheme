#!/usr/bin/env python3
"""Lint the Element Web shjim-jade userstyle without launching a browser.

Checks, in order:

1. manifest.json is a content-script-only MV3 extension scoped to
   https://app.element.io/* (no permissions, no host permissions, no JS);
2. shjim-jade.css has balanced braces, early canvas paint, and dark/light
   token blocks with the same set of custom properties;
3. every palette colour is present, and each theme's core Compound/custom
   tokens resolve to the intended palette hexes;
4. WCAG contrast for every text/background pair the stylesheet paints, in
   both dark jade and light jade;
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

# Palette roles per theme. Some roles (selection, red fill, on_bright) are
# shared, while translucent colours use the palette's opposite ink for the
# light surfaces.
PALETTES = {
    "dark": {
        "bg": "#1b1b1b",
        "fg": "#c2c2c2",
        "bg_soft": "#262626",
        "border": "#323232",
        "subtle_primary": "#323232",
        "bubble_hover": "#323232",
        "gray100": "#1b1b1b",
        "gray300": "#262626",
        "gray400": "#323232",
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
        "red_hover": "#e25b4d",
        "red900": "#da4839",
        "critical_subtle": "#3a1d1b",
        "green_subtle": "#1f2d23",
        "info_subtle": "#1f2c38",
        "self_bubble": "#263a2d",
        "badge_accent_fg": "#b3f4f3",
        "badge_accent_bg": "#2d4a35",
        "badge_info_bg": "#2f4d64",
        "lavender": "#cfcfff",
    },
    "light": {
        "bg": "#f2f6f0",
        "fg": "#1b1b1b",
        "bg_soft": "#ffffff",
        "border": "#cfd9cc",
        "subtle_primary": "#d9e4d6",
        "bubble_hover": "#e6ede3",
        "gray100": "#fbfdfa",
        "gray300": "#eef4ec",
        "gray400": "#e0e9dd",
        "selection": "#7fd88f",
        "on_bright": "#0b0b0b",
        "dim": "#6b7a72",
        "accent": "#3d6d48",
        "accent_pale": "#3e6280",
        "mint": "#1f6f6f",
        "gold": "#7a5a25",
        "gold_bright": "#4f3d1c",
        "red": "#da4839",
        "red_bright": "#993f39",
        "red_hover": "#e25b4d",
        "red900": "#993f39",
        "critical_subtle": "#ffe0dc",
        "green_subtle": "#d6f5db",
        "info_subtle": "#d7e9f8",
        "self_bubble": "#d6f5db",
        "badge_accent_fg": "#1f2d23",
        "badge_accent_bg": "#c4f2cc",
        "badge_info_bg": "#d7e9f8",
        "lavender": "#4f4f99",
    },
}

# Token -> palette role it must equal. Tokens actually used to paint the app;
# derived ramp steps are allowed to be mixed tones.
EXPECTED_TOKENS = {
    "--cpd-color-bg-canvas-default": "bg",
    "--cpd-color-gray-100": "gray100",
    "--cpd-color-gray-300": "gray300",
    "--cpd-color-gray-400": "gray400",
    "--cpd-color-gray-1400": "fg",
    "--cpd-color-green-900": "accent",
    "--cpd-color-text-primary": "fg",
    "--cpd-color-text-action-accent": "accent",
    "--cpd-color-text-link-external": "accent_pale",
    "--cpd-color-text-critical-primary": "red_bright",
    "--cpd-color-text-warning-primary": "gold",
    "--cpd-color-text-on-solid-primary": "on_bright",
    "--cpd-color-text-badge-accent": "badge_accent_fg",
    "--cpd-color-text-disabled": "dim",
    "--cpd-color-bg-subtle-primary": "subtle_primary",
    "--cpd-color-bg-subtle-secondary": "bg_soft",
    "--cpd-color-bg-action-primary-rest": "selection",
    "--cpd-color-bg-critical-primary": "red",
    "--cpd-color-bg-critical-hovered": "red_hover",
    "--cpd-color-bg-critical-subtle": "critical_subtle",
    "--cpd-color-bg-success-subtle": "green_subtle",
    "--cpd-color-bg-info-subtle": "info_subtle",
    "--cpd-color-text-decorative-4": "lavender",
    "--cpd-color-bg-accent-subtle": "green_subtle",
    "--cpd-color-bg-badge-accent": "badge_accent_bg",
    "--cpd-color-bg-badge-info": "badge_info_bg",
    "--cpd-color-border-accent-primary": "accent",
    "--cpd-color-border-focused": "accent",
    "--cpd-color-border-critical-primary": "red",
    "--cpd-color-red-900": "red900",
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
    "--eventbubble-self-bg": "self_bubble",
    "--eventbubble-others-bg": "bg_soft",
    "--eventbubble-bg-hover": "bubble_hover",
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

# Light jade hardcoded overrides for dark solid surfaces. The global
# text-on-solid token is dark ink for bright jade controls, so these need
# explicit light-on-dark (or dark-on-jade) rules.
LIGHT_SOLID_RULE_COLORS = [
    ("tooltip", 'body.cpd-theme-light [class*="_tooltip_"]', "#f2f6f0"),
    ("tooltip caption", 'body.cpd-theme-light [class*="_tooltip_"] [class*="_caption_"]', "#d9e4d6"),
    ("on-solid badge", 'body.cpd-theme-light [class*="_badge_"][data-kind="on-solid"]', "#f2f6f0"),
    ("on-solid badge icon", 'body.cpd-theme-light [class*="_badge_"][data-kind="on-solid"] svg', "#f2f6f0"),
    ("unread counter", 'body.cpd-theme-light [class*="_unread-counter_"]', "#f2f6f0"),
    ("dark pill", 'body.cpd-theme-light [class*="_pill_13mxw_"]', "#f2f6f0"),
    ("notification badge", 'body.cpd-theme-light [class*="_notificationBadge_"]', "#f2f6f0"),
    ("notification badge count", 'body.cpd-theme-light [class*="_notificationBadge_"] [class*="_count_"]', "#f2f6f0"),
    ("jump-to-bottom badge", 'body.cpd-theme-light [class*="_jumpToBottomBadge_"]', "#f2f6f0"),
    ("legacy jump-to-bottom badge", "body.cpd-theme-light .mx_JumpToBottomButton_badge", "#f2f6f0"),
    ("tour popover description", 'body.cpd-theme-light [class*="_content_16f2y_"] [class*="_description_16f2y_"]', "#1f2d23"),
    ("tour popover button", 'body.cpd-theme-light [class*="_content_16f2y_"] [class*="_button_16f2y_"]', "#0b0b0b"),
    ("poll checked icon", 'body.cpd-theme-light .mx_PollOption_checked .mx_StyledRadioButton_checked input[type="radio"]:checked + div div svg', "#f2f6f0"),
]

LIGHT_SOLID_CONTRASTS = [
    ("tooltip text on tooltip", "#f2f6f0", "#262626", 4.5),
    ("tooltip caption on tooltip", "#d9e4d6", "#262626", 4.5),
    ("on-solid badge text", "#f2f6f0", "#454f59", 4.5),
    ("unread counter text", "#f2f6f0", "#3d6d48", 4.5),
    ("dark pill text", "#f2f6f0", "#3d6d48", 4.5),
    ("notification badge text", "#f2f6f0", "#454f59", 4.5),
    ("jump-to-bottom text", "#f2f6f0", "#454f59", 4.5),
    ("jump-to-bottom highlight text", "#f2f6f0", "#993f39", 4.5),
    ("tour popover description", "#1f2d23", "#7fd88f", 4.5),
    ("tour popover button", "#0b0b0b", "#7fd88f", 4.5),
    ("poll checked icon", "#f2f6f0", "#1b1b1b", 3.0),
    ("poll ended icon", "#f2f6f0", "#4a8557", 3.0),
]

HEX_RE = re.compile(r"#[0-9a-fA-F]{6}\b")
TOKEN_RE = re.compile(
    r"(--[a-zA-Z0-9-]+)\s*:\s*(#[0-9a-fA-F]{6}|rgba?\([^)]*\))\s*!important\s*;"
)
DARK_BLOCK_RE = re.compile(
    r'body\.cpd-theme-dark,\s*\[class\*="cpd-theme"\]:not\(\.cpd-theme-light\)\s*\{(.*?)\n\}',
    re.S,
)
LIGHT_BLOCK_RE = re.compile(r"(?:^|\n)body\.cpd-theme-light\s*\{(.*?)\n\}", re.S)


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


def has_color_rule(css, selector, color):
    pattern = (
        re.escape(selector)
        + r"[^{}]*\{[^}]*(?<![-a-zA-Z])color:\s*"
        + re.escape(color)
        + r"\s*!important"
    )
    return re.search(pattern, css) is not None


def parse_tokens(block):
    tokens = {}
    conflicts = []
    for name, value in TOKEN_RE.findall(block):
        value = value.lower() if value.startswith("#") else value
        if name in tokens and tokens[name] != value:
            conflicts.append((name, tokens[name], value))
        tokens[name] = value
    return tokens, conflicts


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
        print("  ok - early html/body dark canvas paint")
    if re.search(r"html:has\(body\.cpd-theme-light\)[^{]*\{[^}]*background-color", stripped) is None:
        failures += 1
        print("  FAIL missing light canvas paint")
    else:
        print("  ok - early light canvas paint")
    if re.search(
        r'\.mx_AuthPage_modal:has\(\[class\*="_glass_"\]\)\s*\{[^}]*border-radius:\s*var\(--cpd-space-9x\)\s*!important',
        stripped,
    ) is None:
        failures += 1
        print("  FAIL missing auth modal glass-radius alignment rule")
    else:
        print("  ok - auth modal wrapper follows the glass halo radius")

    theme_matches = {
        "dark": DARK_BLOCK_RE.search(stripped),
        "light": LIGHT_BLOCK_RE.search(stripped),
    }
    theme_tokens = {}
    for theme, match in theme_matches.items():
        if not match:
            failures += 1
            print(f"  FAIL missing {theme} token block")
            continue
        tokens, conflicts = parse_tokens(match.group(1))
        theme_tokens[theme] = tokens
        if conflicts:
            failures += 1
            for name, old, new in conflicts:
                print(f"  FAIL conflicting duplicate {theme} {name}: {old} vs {new}")
        else:
            print(f"  ok - {theme} token block has no conflicting duplicates ({len(tokens)} tokens)")

    if len(theme_tokens) == 2 and set(theme_tokens["dark"]) != set(theme_tokens["light"]):
        failures += 1
        missing_light = sorted(set(theme_tokens["dark"]) - set(theme_tokens["light"]))
        extra_light = sorted(set(theme_tokens["light"]) - set(theme_tokens["dark"]))
        if missing_light:
            print(f"  FAIL light block missing tokens: {', '.join(missing_light)}")
        if extra_light:
            print(f"  FAIL light block has extra tokens: {', '.join(extra_light)}")
    elif len(theme_tokens) == 2:
        print("  ok - dark and light token blocks define the same tokens")

    print("\n-- palette and tokens")
    used = {h.lower() for h in HEX_RE.findall(stripped)}
    for theme, palette in PALETTES.items():
        for role, hex_color in palette.items():
            if hex_color not in used:
                failures += 1
                print(f"  FAIL {theme} palette {role} {hex_color} is not used in any declaration")
        if all(h in used for h in palette.values()):
            print(f"  ok - all {len(palette)} {theme} palette colours appear in the CSS")

    for theme in ("dark", "light"):
        if theme not in theme_tokens:
            continue
        print(f"\n-- {theme} tokens")
        palette = PALETTES[theme]
        tokens = theme_tokens[theme]
        for token, role in sorted(EXPECTED_TOKENS.items()):
            want_hex = palette[role]
            got = tokens.get(token)
            if got != want_hex:
                failures += 1
                print(f"  FAIL {token:42s} got {got!r}, want {want_hex}")
            else:
                print(f"  ok   {token:42s} {got}")

    for theme in ("dark", "light"):
        if theme not in theme_tokens:
            continue
        print(f"\n-- {theme} contrast")
        tokens = theme_tokens[theme]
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

    print("\n-- light solid overrides")
    for name, selector, color in LIGHT_SOLID_RULE_COLORS:
        if has_color_rule(stripped, selector, color):
            print(f"  ok   {name:34s} {color}")
        else:
            failures += 1
            print(f"  FAIL {name:34s} missing rule for {selector} with color {color}")
    for name, fg, bg, floor in LIGHT_SOLID_CONTRASTS:
        ratio = contrast(fg, bg)
        flag = "ok  " if ratio >= floor else "FAIL"
        if ratio < floor:
            failures += 1
        print(f"  {flag} {name:34s} {ratio:5.2f}:1  (floor {floor})")

    print("\n-- dark tooltip caption")
    if has_color_rule(stripped, '[class*="_tooltip_"] [class*="_caption_"]', "#3a424a"):
        print("  ok   caption on light tooltip           #3a424a")
    else:
        failures += 1
        print("  FAIL missing dark tooltip caption override")
    ratio = contrast("#3a424a", "#b9b9b9")  # alpha-gray-1400 .95 over #1b1b1b
    flag = "ok  " if ratio >= 4.5 else "FAIL"
    if ratio < 4.5:
        failures += 1
    print(f"  {flag} caption on light tooltip           {ratio:5.2f}:1  (floor 4.5)")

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
