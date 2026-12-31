# shjim-jade for Brave Origin Nightly

A local Chromium theme extension that carries the shjim-jade palette into
Brave's own chrome (tabs, toolbar, omnibox, bookmarks bar, new-tab page text).
It uses only colours that already exist in the other shjim-jade themes:
kitty, rofi, tmux, qutebrowser, ranger, cmus, superfile and jellyfin-tui.

```
shjim-jade/manifest.json   Manifest V3 theme extension (colours only)
check.py                   lint: manifest schema, Chromium theme keys,
                           palette membership, WCAG contrast
```

## What it covers (and what it cannot)

Verified 2026-12-25 against **Brave Origin Nightly 160.1.104.14** (Chromium 160)
under Xvfb, using a throwaway profile and `--load-extension`.

Covered:

- **Frame / toolbar** `#1b1b1b` (flat, same as rofi window and tmux bar).
- **Tabs**: active tab text jade `#7fd88f` on flat `#1b1b1b`; inactive tab
  text slate `#536e88` on `#1b1b1b` (3.24:1, matching kitty's inactive tab and
  tmux's inactive window number). Tabs share the toolbar colour, so the active
  tab is marked by text colour only.
- **Toolbar text and icons** `#c2c2c2`; **omnibox** `#262626` with `#c2c2c2`
  text (same surface as rofi's inputbar).
- **Bookmarks bar** `#c2c2c2` text on `#1b1b1b`.
- **New-tab-page text** `#c2c2c2`, header `#262626`, links `#7fd88f` — wherever
  Brave's NTP respects theme colours.

Limits of Chromium/Brave theming (not fixable from a colour manifest):

- **New-tab wallpaper** is Brave's own rotating bridge/wave image;
  `ntp_background` / `theme_ntp_background` are ignored by Brave's NTP.
- **Omnibox focus ring** stays Chromium blue (`#5b67e8`); `toolbar` /
  `button_background` do not recolour the focus outline.
- **Hamburger menu and popups** use Chromium's derived dark surface, with a
  blue-ish selection highlight. They do not read these theme keys.
- **Web content** is never recoloured by a browser theme. Use a userscript /
  userstyle (or qutebrowser-style per-site CSS) if pages should match.
- **Incognito** windows keep Chromium's own incognito frame unless
  `frame_incognito*` colours are added later; the manifest leaves them untouched.

A toolbar/tab image was tried and abandoned: a `theme_toolbar` image can paint
the active tab green, but it also taints the 4px window border with repeating
stripes. A colours-only theme avoids that and is what is staged here.

## Palette mapping

| Chromium key | Hex | Palette role / source |
|---|---|---|
| `frame`, `frame_inactive` | `#1b1b1b` | bg — rofi background, tmux bar, kitty background |
| `toolbar` | `#1b1b1b` | bg — also the flat active-tab background |
| `background_tab`, `background_tab_inactive` | `#1b1b1b` | bg — flat tabs |
| `tab_text` | `#7fd88f` | accent — rofi selected / tmux active pill / kitty active tab |
| `tab_background_text`, `tab_background_text_inactive` | `#536e88` | dim — kitty inactive_tab_foreground, tmux inactive window |
| `toolbar_text`, `toolbar_button_icon` | `#c2c2c2` | fg — rofi foreground, tmux text, kitty foreground |
| `bookmark_text` | `#c2c2c2` | fg |
| `button_background`, `omnibox_background`, `ntp_header` | `#262626` | bg_soft — rofi inputbar |
| `omnibox_text`, `ntp_text` | `#c2c2c2` | fg |
| `ntp_background` | `#1b1b1b` | bg (ignored by Brave's NTP wallpaper) |
| `ntp_link` | `#7fd88f` | accent |

Everything the manifest paints passes WCAG contrast (`check.py`):

```
python3 check.py
```

## Before you install

Only install this theme from this repository, and check the files first. The
manifest and stylesheets here are colours and CSS with no scripts or network
access, but a modified copy could change what you see on a page or add remote
assets. This project is provided as-is, with no warranty — see
[LICENSE](LICENSE). Use it at your own risk.

## Install

The theme lives in this folder. Install it into the live profile at
`~/.config/brave-origin-nightly/themes/shjim-jade`. From the
`brave-colorscheme` folder, run:

```sh
mkdir -p ~/.config/brave-origin-nightly/themes
cp -r shjim-jade ~/.config/brave-origin-nightly/themes/
echo "--load-extension=$HOME/.config/brave-origin-nightly/themes/shjim-jade" \
      >> ~/.config/brave-origin-nightly-flags.conf
```

`/usr/bin/brave-origin-nightly` reads extra flags from
`~/.config/brave-origin-nightly-flags.conf`.

Use an absolute path in the flag: Chromium does not expand `~`. Stop Brave
completely and start it again through the wrapper; `--load-extension` is what
registers/reloads the theme. After the first load Brave writes
`Cached Theme.pak` inside the theme directory — a read-only directory or a
manifest edit without `--load-extension` on the next launch will serve stale
colours.

Local unpacked themes are not offered by `brave://settings/appearance`, so
the flags file is the working install path that was tested here.

## Uninstall

1. Remove the `--load-extension=...shjim-jade` line from
   `~/.config/brave-origin-nightly-flags.conf` (and the directory from
   `~/.config/brave-origin-nightly/themes/` if desired).
2. Restart Brave. The profile falls back to its previous theme
   (`browser.theme` / `extensions.theme` are left untouched).

## Testing notes

- Tested with `/usr/bin/brave-origin-nightly --user-data-dir=<throwaway> \
  --enable-features=BraveOrigin --load-extension=<theme dir> --new-window
  about:blank` on Xvfb; active tab text, inactive tab text, toolbar, omnibox
  and bookmarks were read from screenshots and matched the hex table above.
- The live profile was not modified during testing.

## Element Web (app.element.io)

The browser theme cannot recolour web pages, so `element/` brings the same
shjim-jade colours to Element Web, the Matrix chat app. It works as a small
local Brave extension or as a Tampermonkey userscript, and follows Element's
own Light/Dark setting: Element Dark gets dark jade, Element Light gets soft
light jade. See [`element/README.md`](element/README.md) for install and
uninstall steps, and the Element previews
([dark](element/preview.png), [light](element/preview-light.png)) and
chat mockups ([dark](element/chat-mockup.png),
[light](element/chat-mockup-light.png)) for a look at the colours.

## Licence

AGPL-3.0-only. See [LICENSE](LICENSE).
