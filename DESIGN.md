# Cert Study Trackers: design system

**Feel:** friendly and motivating, with Notion's calm, document-like pages and Linear's crisp precision.
**Job:** help a busy professional see where they stand in seconds, tick the next item, and feel progress.
**Basis:** the owner's references (Notion, Linear), the VectorLab UI/UX rules, and a light layer of Apple-style glass on floating chrome. Tokens live in `template/tracker.css`.

## Color
Neutrals do the structure, one blue does actions, green means progress, and amber is kept for milestones.

| Token | Light | Dark | Role |
|---|---|---|---|
| `--bg` | #FFFFFF | #111214 | Page background (L0) |
| `--surface` | #F7F7F8 | #18191C | Lists, panels, inputs (L1) |
| `--raised` | #FFFFFF | #1F2024 | Menus, the dialog (L2); 1px border first, then a soft shadow |
| `--border` | #E5E6EA | #2A2C31 | Hairlines and frames |
| `--text` | #1A1B1F | #ECEDEF | Body and headings |
| `--muted` | #5F636D | #A0A3AC | Secondary text, 4.5:1 or better on `--bg` and `--surface` |
| `--primary` | #3654D6 | #8EA2FF | Buttons, links, focus ring, checked boxes |
| `--progress` | #177A51 | #4CC38A | Progress rings and bars, completed sections |
| `--milestone` | #B7790B | #F2BE4B | Streaks and "section complete" moments only |
| `--danger` | #C8372D | #FF7A6E | Reset confirmation |

Category marks are small 8px dots next to the category name, never fills:
project management #C46F1C, AI #7C55C9, cyber #2378AD.

**Issuer themes (home cards and the strip above each tracker title).** Each certifying body gets a cover colour, an accent line and an emblem whose shape echoes its badges, all redrawn as original artwork. No logos or badge images. Defined in `ISSUERS` in `scripts/build.py`. Google Cloud stays neutral grey because Google asks others not to use its brand colours.

Distribution is about 60% neutral background, 30% surfaces and text, and under 10% color.

## Typography
**Figtree**, one family: rounded, friendly geometry that stays crisp at small sizes. Weights 400, 500 and 600 only. Numbers use tabular figures; no monospace anywhere.

| Step | Size / line height | Use |
|---|---|---|
| Display | 36 / 1.15, 600 | Page title |
| H1 | 28 / 1.2, 600 | Tracker title |
| H2 | 20 / 1.25, 600 | Section titles |
| H3 | 16 / 1.3, 600 | Group titles |
| Body | 16 / 1.55, 400 | Checklist text, prose |
| Secondary | 14 / 1.5, 400–500 | Meta, row subtitles |
| Meta | 12 / 1.4, 500 | Timestamps and legal only |

Prose is capped at 68ch.

## Spacing and shape
- **Spacing:** 4px base, using 4, 8, 12, 16, 24, 32, 48 and 64. Sections are 48px apart; rows have 12px vertical padding.
- **Content width:** 1080px for the home page, 760px for the tracker document column.
- **Radius:** 999px (pill) for buttons, segmented controls and tabs; 6px for inputs, checkboxes and small chips; 10px for panels; 12px for cards; 22px for the top bar; 30px for the dock.
- **Shadow:** one, `0 4px 16px rgba(17,18,20,.06)`, on L2 surfaces only. In dark mode, use a 1px inset top highlight instead.

## Glass
Glass goes only on chrome that floats above content: the top bar, the dock and the To do/Done control. Cards, panels, checklist rows and anything that scrolls with the page stay solid.

| Token | Light | Dark | Role |
|---|---|---|---|
| `--g-fill` | white at 80% | #1E2025 at 84% | Glass tint |
| `--g-rim` | ink at 10% | black at 40% | 1px outer edge |
| `--g-edge` | white at 75% | white at 14% | Inner top highlight |
| `--g-sheen` | white gradient, 55% to 0 | white gradient, 10% to 0 | Light falling on the top half |
| `--pill-on` | #FFFFFF | #2E3036 | Selected option in a pill control |

The material (`.gl`) is the tint plus a 30px blur at 180% saturation, the rim, the highlight and a soft shadow. With `prefers-reduced-transparency`, it turns solid `--bg`. Keep the tint opaque enough that text scrolling underneath never competes with the bar's own labels.

## Components
- **Top bar:** a glass capsule inset 10px from the edges (8px on phones), 56px tall, sticky. On desktop it shows "n of m" once you scroll; on phones the dock shows progress instead.
- **Up next dock (tracker pages, phones only):** a glass capsule pinned to the bottom with the progress ring, the next item on one line and a Go button. It slides up once the progress panel leaves the screen and is hidden when everything is done. Screen readers skip it while the panel is visible.
- **Pill controls:** the To do/Done filter is a glass pill; the home field tabs are a solid `--surface` pill because they don't float. The selected option is a solid `--pill-on` pill with a small shadow.
- **Buttons:**
  - Primary: solid blue, white text.
  - Secondary: a border on `--bg`.
  - Quiet: text only.
  - All are 44px tall pills, with a visible 2px `--primary` focus ring at a 2px offset.
  - Labels start with a verb.
- **Progress ring:** a 40px circle (64px in a tracker header) with a 4px stroke in `--progress` over `--border`. Its center shows a percentage or a check.
- **Checklist row:**
  - The whole row is a 44px+ tap target, with a 20px checkbox.
  - Checked: the box fills `--primary` with a white tick, and the text turns `--muted`.
  - Objective IDs are plain secondary text, with no badge.
- **Section:** a Notion-style toggle. The header shows the title, an "n of m" count and a slim bar. Finished sections collapse by default and show a green check.
- **Tags:** plain text in `--muted`. "Optional" is written as a word, not a pill. The tier is an icon plus text.
- **Card (home):** a cover strip in the issuer colour with an emblem over its edge, then issuer, name, level, trust tier, item count and your progress. On phones it becomes a compact row with a coloured left edge.
- **Search:** a visible input labeled "Search trackers", with a magnifier icon. Press `/` to focus it.
- **Dialog:** a 1px border, the single shadow, a focus trap, Escape to close, and focus returned to the button that opened it.

## Motion
- **Durations:** 150ms or 200ms, ease-out on enter and ease-in on exit. The dock's entrance is the one exception: 320ms with a slight overshoot, like an iOS sheet.
- **What animates:** only transform and opacity. Progress bars use `scaleX`.
- **The one celebratory moment:** when a section reaches 100%, its check scales in and the line "Section complete" fades in.
- **Reduced motion:** with `prefers-reduced-motion`, everything is instant.

## Icons
Lucide-style 1.5px line icons, inline SVG: search, check, chevron, flame (streak), sun/moon, share, archive. No emoji.
