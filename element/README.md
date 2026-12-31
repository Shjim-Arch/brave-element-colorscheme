# shjim-jade for Element Web (Matrix)

A dark jade and soft light jade theme for [Element Web](https://app.element.io),
the Matrix chat app, that matches the rest of the shjim-jade desktop. Dark jade
uses a charcoal background with soft grey text and jade highlights; light jade
uses a pale sage background with deep jade text and accents.

It only changes colours on `app.element.io`. Layout and behaviour are untouched,
and images, avatars, room icons and the Element logo keep their original look.
Nothing is sent anywhere and no account details are stored.

## Choose dark or light

The theme follows Element's own theme setting, so there is no extra switch:

- **Element Dark** gives you dark jade.
- **Element Light** gives you soft light jade.
- **Match system** follows your system's light or dark preference.

In Element, open **Settings → Appearance → Theme** and choose **Dark** or
**Light** (or **Match system**). The signed-out welcome page uses Element Light
until you sign in.

### Dark jade

![shjim-jade Element Web dark preview](preview.png)

*Signed-out Element Web welcome page with dark jade applied.*

![shjim-jade Element Web dark chat mockup](chat-mockup.png)

*Illustrative chat-view mockup using the dark jade palette (not a live Element
screenshot).*

### Light jade

![shjim-jade Element Web light preview](preview-light.png)

*Signed-out Element Web welcome page with light jade applied.*

![shjim-jade Element Web light chat mockup](chat-mockup-light.png)

*Illustrative chat-view mockup using the soft light jade palette (not a live
Element screenshot).*

## What you get

| Part | Dark jade | Light jade |
|---|---|---|
| Page and timeline background | `#1b1b1b` | `#f2f6f0` |
| Room list sidebar | `#1b1b1b` | `#e6ede3` |
| Cards, panels, popups | `#262626` | `#ffffff` |
| Borders and hover fills | `#323232` | `#cfd9cc` |
| Main text | `#c2c2c2` | `#1b1b1b` |
| Muted text | `#8e98a4` | `#454f59` |
| Links | `#9fcef0` | `#3e6280` |
| Buttons and highlights | `#7fd88f` with `#0b0b0b` text | `#7fd88f` with `#0b0b0b` text |
| Warnings | `#dbba55` | `#7a5a25` |
| Errors | `#ff7b6a` | `#993f39` |
| Your message bubble | `#263a2d` | `#d6f5db` |
| Other message bubble | `#262626` | `#ffffff` |

## Files

- `shjim-jade.css` — the theme itself; edit this to change colours
- `manifest.json` — lets Brave load the theme as a small local extension
- `shjim-jade.user.js` — the same theme for Tampermonkey (generated)
- `build.py` — rebuilds the Tampermonkey file after editing the CSS
- `check.py` — checks the files for mistakes
- `NOTES.md` — technical details and testing notes

## Before you install

Only install this theme from this repository, and check the files first. The
extension is CSS-only with no scripts or network access, but a modified copy
could hide parts of the Element UI or add remote assets. This theme is provided
as-is, with no warranty — see [LICENSE](../LICENSE). Use it at your own risk.

## Install

Use either option. The extension is the recommended one because it works
without Tampermonkey and applies before the page paints.

### Option 1: local extension in Brave

Brave needs one full restart after this.

1. Open a terminal in this folder (the one containing `README.md`) and copy
   the two extension files into your Brave config:

   ```sh
   install -d ~/.config/brave-origin-nightly/extensions/shjim-jade-element
   install -m644 manifest.json shjim-jade.css \
                  ~/.config/brave-origin-nightly/extensions/shjim-jade-element/
   ```

2. In `~/.config/brave-origin-nightly-flags.conf`, add the extension folder to
   the `--load-extension=` line. Separate multiple folders with a comma, and use
   full paths (Brave does not expand `~`). Replace `YOUR_USER` below with your
   username (run `whoami` if unsure). For example, with the shjim-jade Brave
   theme already loaded:

   ```text
   --load-extension=/home/YOUR_USER/.config/brave-origin-nightly/themes/shjim-jade,/home/YOUR_USER/.config/brave-origin-nightly/extensions/shjim-jade-element
   ```

   If the file is empty or has no line yet, use just the extension path:

   ```text
   --load-extension=/home/YOUR_USER/.config/brave-origin-nightly/extensions/shjim-jade-element
   ```

3. Quit Brave completely and open it again. Visit
   <https://app.element.io> — it should now be jade. Pick Dark or Light in
   Element's **Settings → Appearance → Theme** to switch between dark jade and
   light jade.

### Option 2: Tampermonkey

No Brave restart needed.

1. Open the Tampermonkey dashboard and click **+** to create a new script.
2. Replace everything in the editor with the contents of `shjim-jade.user.js`
   and save.
3. Reload your `app.element.io` tab. Use Element's own Appearance → Theme
   setting to choose dark jade or light jade.

## Changing the colours

Edit `shjim-jade.css`, then open a terminal in this folder and run:

```sh
python3 build.py
python3 check.py
```

`build.py` updates `shjim-jade.user.js`; `check.py` should end with
`failures: 0`.

- If you use the extension: copy `shjim-jade.css` to
  `~/.config/brave-origin-nightly/extensions/shjim-jade-element/` again and
  restart Brave.
- If you use Tampermonkey: paste the regenerated `shjim-jade.user.js` into the
  script editor again.

## Uninstall

- **Extension:** remove the `shjim-jade-element` part from the
  `--load-extension=` line (or remove the whole line), optionally delete
  `~/.config/brave-origin-nightly/extensions/shjim-jade-element/`, then restart
  Brave. Keep the `themes/shjim-jade` path if you still want the matching Brave
  window colours.
- **Tampermonkey:** delete the `shjim-jade for Element` script and reload the
  page.

## Notes

Tested with Brave Origin Nightly 160.1.104.30 on 2026-12-31. See `NOTES.md`
for how it works under the hood, verification details and known limits.

## Licence

AGPL-3.0-only. See [LICENSE](../LICENSE).
