# Brightpoint brand assets

Candidate brand for the project (domain brightpointmed.com). **Not yet the public name**: the repository, README and the Vernier assets one level up are unchanged until the rename is decided. A trademark search is pending: a BRIGHTPOINT mark exists in Class 10 for a needle guidance device.

The mark is a **bp** monogram: the tail of the b crosses into the p, and the amber dot is the bright point itself. Letters are Inter SemiBold (SIL OFL 1.1) converted to outlines, so the SVG files need no installed font.

| Token | Value | Use |
|---|---|---|
| Ink | `#0E1116` | Background, and letters on light |
| White | `#FFFFFF` | Letters on dark |
| Amber | `#FFB000` | The dot, and the full stop after the name |
| Red | `#E5484D` | Reserved for a stop or a fault. Never in the logo |

| Folder | Contents |
|---|---|
| `svg/` | `logo-*` horizontal, `logo-vertical-*`, `mark-*`; variants `on-dark`, `on-light`, `black`, `white` (transparent background; `black` and `white` are one colour) |
| `png/` | The same, transparent PNG (logo 2400 px wide, vertical 1600, mark 1024) |
| `icons/` | `favicon.svg/.ico/-16/-32/-48/-64`, `icon` and `apple-touch-icon` (180), `icon-192`, `icon-512`, `icon-maskable-512`, `avatar-512/1024` |
| `social/` | `social-preview` (1280x640, GitHub), `og-image` (1200x630), `x-header` (1500x500), each also `-es` with the Spanish tagline |

Rebuild everything with `python brand_brightpoint.py OUT_DIR` (needs fontTools, Pillow and Chrome; edit `FONT_DIR` and `CHROME` at the top).
Use the one-colour variants for engraving, laser marking and stamps. Keep clear space equal to the height of the dot around the logo; below 24 px use the favicon, not the wordmark.
