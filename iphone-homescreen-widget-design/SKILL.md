---
name: iphone-homescreen-widget-design
description: Visual playbook for Claude Home Screen widgets on iPhone and iPad - draw any Google Font as outlines, fine film grain, fluid mesh gradients, liquid chrome, holographic foil, retro photo posters, tap paging and the 400k budget. Use together with iphone-widget-builder when a widget needs a particular look, a reference matched, a font the system lacks, or an art piece.
---

# iPhone Home Screen widget design

A companion to Anthropic's built-in **iphone-widget-builder** skill. That skill owns the steps, the checker, the review
and publishing: load it first and follow it exactly. This one is about making the picture good. It covers what the
widget runtime can do beyond flat cards, and how to do it within its limits.

It comes from about 15 widgets built and checked on an iPhone in December 2026: a flip card with a mesh-gradient
sunset, an angel-number aura poster, holographic pool caustics, a playing card with handwritten text, a Y2K desktop, an
embroidery hoop that stitches through the day, liquid chrome art, a holographic ribbon, retro city postcards, and a 1:1
copy of a Scriptable widget. The runtime limits below are as observed then: if the checker says otherwise, the checker
wins.

Code for each effect is in `references/recipes.md`. Scripts: `scripts/font_to_paths.py` and `scripts/measure_chars.mjs`.

## Taste defaults that tested well (the person's own words always win)

- **Grain should be fine film grain**: an even haze of 0.4 pt dots. Visible dots read as specks, not grain.
- **Gradients should flow.** Avoid patches and blobs with hard edges. Start from a native mesh, then add many
  faint layers.
- **Decorate by drawing**: sparkles, stitches, barcodes, crosshairs, dashed grids, waves, all as Paths. Avoid emoji as
  decoration, clip art, and on-the-nose props for a culture or place.
- **Wow comes from craft and depth**: real light (rims, glints, a dark horizon band in chrome), many layers, texture. A
  flat fill with a nice font is not enough.
- **Materials must be believable.** Holo is rainbow bands slanting across metal that goes dark and bright; a
  rainbow strip is just a gradient. A ribbon must read as one surface, not as separate lines. Chrome spheres are
  gradient balls; concentric rings look like eyeballs.
- **A reference means exactly that.** When asked for a 1:1 copy, match colors, fonts, layout and text, and add nothing
  that isn't in the reference. Change only what the person names. For a screenshot of their own widget, measure it
  (PIL) and copy positions and colors.
- **Let the hero size lead.** For posters and art, the size the person names gets the full design; the other sizes
  get a smaller cut of it. Tiny text is fine there if the person says so.
- **Expect a second pass.** People judge widgets on the phone, so plan one more round after their screenshots.

## When the asked-for look and the checker disagree

- Put the person's words on the look into `look.json` → `asked`, and pick recipes from this skill, not the checker's
  default flat style.
- Fix every `broken(` and `cut(` line, always.
- A `design(` line that only argues with the asked-for look can stay: texture, glow, grain, small type on a poster, a
  dark or bright ground, tap halves that cover the small size. These lines don't stop publishing. Fix the `design(`
  lines that point at real problems: overlaps, parts off the edge, text in the lowest 16 pt at the right.
- Sample text must never be cut with "…". Shorten it.

## Any font: draw the letters as outlines

Widgets have 4 type designs: standard (also condensed or expanded), rounded, serif and monospaced. For anything else
(handwriting, a Didone display serif, a Y2K face), draw the letters as filled Paths from the font's own outlines.

1. **Get the font file through npm.** The workspace can reach npm, though usually not fonts.google.com. In a
   scratch folder run `npm install @fontsource/<id>`, where `<id>` is the Google Fonts name in lowercase with dashes
   (`homemade-apple`, `playfair-display`, `sacramento`).
   - The file is `node_modules/@fontsource/<id>/files/<id>-latin-400-normal.woff`. Other weights replace `400`, and
     `latin-ext` has letters like ā or ł.
   - Use the `.woff`: fontTools reads it, while `.woff2` needs brotli.
   - Read `node_modules/@fontsource/<id>/LICENSE`: OFL or Apache allows this. Never trace a brand's font or one the
     person has no license for.
2. **Convert:**
   `python3 <this skill>/scripts/font_to_paths.py FONT.woff --lines "today is your" "lucky day" --out glyphs.js --png preview.png`
   - It takes each letter's outline and straightens curves to steps of 0.003 em. `--simplify 0` keeps the curves,
     which suits a serif at display size.
   - It codes each number in 2 characters, and finds the line spacing at which no descender touches the next line
     (`--gap`, default 0.06 em).
   - It writes one JS block, `const SCRIPT = (() => {...})()`, and prints the steps per letter and the cost per picture.
   - Options: `--chars` adds letters for text that changes; `--align center|leading|trailing`, `--lead` and `--name`.
3. **Look at `preview.png`** before building. It draws exactly what the widget will draw.
4. **Paste the block** above `widget = ...`.
   - `SCRIPT.draw(lines, em, fill, label)` returns a ZStack of filled Paths, sized by `SCRIPT.size(lines, em)` →
     `[w, h]`. Place it like any node.
   - Give `label` the whole text, which is what VoiceOver reads.
   - For a second font, make a second block with another `--name`.
   - Text that changes (a daily phrase) needs every letter of every phrase in the table, so pass them with `--chars`.
     Letters missing from the table draw as a space.
5. **Limits**:
   - There is no kerning, ligatures or contextual alternates. Script joins of Homemade Apple still looked right.
   - Counters (o, a, e) stay open, because Paths fill nonzero.
   - Each Path holds at most 190 steps; the helper packs them for you.
   - Cost: a handwriting letter takes 60–160 steps, so "today is your lucky day" is about 2,000 steps, or 40k
     characters per picture. A serif word with its curves kept ("Aurora") is about 230 steps, or 7k.

## Runtime facts that cost rounds

- **Path**: x and y run 0..1 in the Path's own frame. To draw in widget points, give every Path the whole widget as
  its frame and divide by w and h. A Path takes at most 200 steps, so split long lines into runs.
- **Gradients**:
  - Ends take only named points: `top, bottom, leading, trailing, topLeading, topTrailing, bottomLeading,
    bottomTrailing`.
  - Custom `{x, y}` points are ignored, so for any other direction use the nearest of these 8.
  - A native mesh exists: `{mesh: [4, 6 or 9 colors]}`.
- **`border` on a shape** draws square corners. For a rounded outline, lay a stroked
  `RoundedRectangle(radius r − 0.5, width w − 1, height h − 1)` over the fill.
- **Rotated Text** keeps its upright layout box and pushes its neighbors. Stack the letters in a VStack, or draw the
  text as outlines.
- **Absolute layout**:
  - Use `at(x, y, node)`, a topLeading ZStack with leading and top padding.
  - `offset` on a ZStack that has its own frame can land in the wrong place.
  - Give the root ZStack `align: "topLeading"`, or a narrow column gets centered.
- **Limits**:
  - At most 400 nodes per picture: prefer a few heavy Paths over many small nodes, and trace shapes into polylines.
  - At most 8 Images, and every image host goes in `hosts`.
  - Many stroked Circles get flagged; draw rims as Paths.
- **Controls**:
  - Keep them 8 pt inside the edges, never overlapping, and at least 32 pt.
  - An invisible tap area is a `Rectangle` filled white at 0.001 opacity inside a Button.
  - A page indicator is a label, never a second set of buttons over the tap areas.
  - Keep text and controls out of the lowest 16 pt at the right, where the app may show a photo site's credit.
- **Motion**: only on a tap (spring or bouncy, 2 s at most, via `animation: {curve, duration, value}` and
  `transition`) or by timeline entries. There is no continuous animation. A live countdown is
  `Text({date, style: "timer"})`.

## Budget: 400,000 characters per family

- Every timeline entry is a whole picture, and the entries add up.
  - Art that never changes gets 1 entry and can spend nearly all of it: a full-bleed chrome piece came to ~385k.
  - Art that changes through the day splits the budget across its entries: 8 embroidery pictures came to ~330k.
- Before the checker, run `node <this skill>/scripts/measure_chars.mjs widget.js [hour] [dayOffset]`. It prints the
  characters, the most nodes and the longest Path per family. Keep 5–10% of room: its count is close to the
  checker's, not equal.
- Round every number you emit (4 decimals for coordinates, 2 for widths and offsets).
- Drive the density from 1 constant per family (points per letter, slices, copies) and tune that.

## Photos from the web

- Wikimedia Commons thumbnails:
  - URL: `https://upload.wikimedia.org/wikipedia/commons/thumb/{h[0]}/{h[0:2]}/{File}/{W}px-{File}`.
  - `File` is the file name with spaces as `_`, URL-encoded (`,` → `%2C`), and `h` is the md5 of that name before
    encoding.
  - `W` must be 120, 250, 330, 500, 960 or 1280; other widths answer 400.
  - The API and the thumbnails rate-limit (429), so fetch one or two at a time and wait.
- Put the credit and the license on the widget. CC BY-SA requires it, and CC0 or public-domain photos still deserve a
  short credit.
- The checker draws web photos as grey boxes. Mock the grade on the real photo with PIL before judging colors.
- Use `media: true` on an Image that is the content, and `mode: "fill"` with an exact box.

## How a session goes

1. Load iphone-widget-builder and do its step 1. Read the taste defaults above against the request.
2. Collect the material: measure any reference images, run `font_to_paths.py` for fonts, and for photos get the
   thumbnail URLs, the licenses and a PIL mock.
3. Pick a recipe per layer from `references/recipes.md`. Build the hero size first, then cut it down for the others.
4. Measure the budget, run the checker, and view every sheet. Treat its lines as described above.
5. In the reply, say what to look at on the phone (grain, how the photos read, tap paging) and anything that was
   declined. Add the builder's step-7 list.

## What not to make

Don't make a 1:1 copy of someone else's artwork, cover, logo or branded image, even for a demo that links to it. Offer
an original design in the same spirit, with the link. The person's own widgets and screenshots are fine to copy.
