# Recipes

Code that rendered on an iPhone (Dec 2026). Copy, then tune. All of it draws with plain widget nodes; nothing
here needs a host or a fetch.

## Shared helpers

```js
const FULL = { maxWidth: "infinity", maxHeight: "infinity" };
const r2 = v => Math.round(v * 100) / 100, r4 = v => Math.round(v * 10000) / 10000;   // round every number you emit: budget
const A = (hex, a) => ({ color: hex, opacity: a });
const dice = seed => () => (seed = (seed * 16807) % 2147483647) / 2147483647;          // the same "random" every render
const hex = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16));
const toHex = c => "#" + c.map(v => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, "0")).join("").toUpperCase();
const mix = (a, b, f) => a.map((v, i) => v + (b[i] - v) * f);
// a color ramp: ramp([[0, "#..."], [0.5, "#..."], [1, "#..."]])(t) -> hex
const ramp = stops => { const R = stops.map(([t, c]) => [t, hex(c)]);
  return t => { let i = 1; while (i < R.length - 1 && R[i][0] < t) i++;
    const [t0, a] = R[i - 1], [t1, b] = R[i], f = Math.min(1, Math.max(0, (t - t0) / (t1 - t0)));
    return toHex(mix(a, b, f)); }; };
// place a node at x, y points from the top left (absolute layout; offsets on framed stacks misplaced things)
const at = (x, y, node) => ZStack({ align: "topLeading", frameAlign: "topLeading", ...FULL, padding: { leading: r2(x), top: r2(y) } }, node);
// a line in widget points: give the Path the whole widget as its frame, divide by w and h
const line = (w, h, x0, y0, x1, y1, stroke, o = {}) => Path({ d: [["M", r4(x0 / w), r4(y0 / h)], ["L", r4(x1 / w), r4(y1 / h)]], stroke, lineWidth: 0.8, width: w, height: h, ...o });
```

The root: `ZStack({ align: "topLeading", fullBleed: true, padding: 0, containerBackground: ..., ...FULL }, layers...)`.
Art layers go first, text and controls last.

## Fine film grain

12 long zigzag lines between random edge points, each dashed into 0.4 pt dots far apart, half white and half black at
11%. No line shows; together they read as fine, even film grain. `per` is the density (dots per square point).

```js
const FILM = (() => { const r = dice(20261217), edge = () => { const t = r() * 4, k = Math.round((t % 1) * 1000) / 1000;
    return t < 1 ? [k, -0.01] : t < 2 ? [1.01, k] : t < 3 ? [k, 1.01] : [-0.01, k]; };
  return Array.from({ length: 12 }, () => { const d = [["M", ...edge()]]; for (let k = 0; k < 199; k++) d.push(["L", ...edge()]); return d; }); })();
const grain = (w, h, light = 0.11, dark = 0.11, per = 0.6) => { let L = 0;
  for (const d of FILM) for (let i = 1; i < d.length; i++) L += Math.hypot((d[i][1] - d[i - 1][1]) * w, (d[i][2] - d[i - 1][2]) * h);
  const G = Math.max(1.5, L / 2 / (per * w * h) - 0.4), dash = [0.4, r2(0.7 * G), 0.4, r2(1.3 * G), 0.4, r2(0.9 * G), 0.4, r2(1.1 * G)];
  return ZStack({ width: w, height: h }, FILM.map((d, i) => Path({ d, stroke: i % 2 ? A("#000000", dark) : A("#FFFFFF", light),
    lineWidth: 0.4, lineCap: "butt", dash, width: w, height: h }))); };
```
Cost: 12 nodes, ~44k characters per picture (13 nodes with its ZStack). On a light ground lower `light`; on a dark one lower `dark`.
What fails: round dots of 1.4 pt drawn one by one read as specks, not grain.

## Fluid color: native mesh, then soft bands

Start from a native mesh (`{mesh: [9 colors]}`, 3x3 row by row from the top left; 4 = 2x2, 6 = 2 wide x 3 tall). Pick
a different 9 for each family's shape so the light falls where the words are not.

For flowing bands with no rim (separate blobs look patchy), stroke one curve 26 times at 6% opacity, from wide to narrow.
The widths follow a smooth curve, so the color thickens toward the middle and fades at the edge.

```js
const SOFT = 26;
// d: a Path in 0..1, core/spread: widths in hundredths of the widget's mean side
const swirl = (w, h, d, color, core, spread) => { const s = Math.sqrt(w * h) / 100, r0 = core * s / 2, R = spread * s / 2;
  return Array.from({ length: SOFT }, (_, i) => { const u = 0.5 - Math.sin(Math.asin(1 - 2 * (1 - (i + 0.5) / SOFT)) / 3);
    return Path({ d, stroke: A(color, 0.06), lineWidth: Math.max(0.5, r2(2 * (r0 + (R - r0) * u))), lineCap: "round", width: w, height: h }); }); };
```
A soft spot: `Circle({ fill: { radial: [A(c, 0.5), A(c, 0)], radius: L / 2 }, width: L, height: L })`. Keep L no larger than the
widget's shorter side, or the checker flags it.

## Liquid chrome: tube shading

A tube is its center line stroked many times. Copy k covers the band from t to 0.97 of the tube's width (narrower and
lower each time) in the color that the studio reflection has at t. Add copies until no band is wider than ~1.5 pt.

```js
// what a tube reflects from its top (0) to its bottom (1): rim, sky, glint, dark horizon, ground, kick light, rim
const COOL = ramp([[0, "#1E2230"], [0.05, "#59647E"], [0.12, "#A9BEDB"], [0.2, "#DDF0FF"], [0.27, "#FFFFFF"], [0.33, "#E8E2FF"], [0.4, "#9CA3C2"], [0.46, "#3A3F55"],
  [0.5, "#1C1F2B"], [0.55, "#3D3550"], [0.63, "#8E77A8"], [0.72, "#D6B5DD"], [0.8, "#F4E4F7"], [0.87, "#FFFFFF"], [0.93, "#C9D2E6"], [0.97, "#4A5268"], [1, "#1E2230"]]);
const tube = (d, w, h, W, n, tint) => {
  const p = (color, lw, dy) => Path({ d, stroke: { color }, lineWidth: r2(lw), lineCap: "round", width: w, height: h, offset: { x: 0, y: r2(dy) } });
  const out = [p(tint(0), W, 0)];
  for (let k = 0; k < n; k++) { const t = 0.02 + 0.9 * k / n; out.push(p(tint(t), (0.97 - t) * W, ((t + 0.97) / 2 - 0.5) * W)); }
  return out; };
```
Two more tints on the same stops:
```js
const ROSE = ramp([[0, "#22202E"], [0.05, "#6E5C7E"], [0.12, "#C9B3DE"], [0.2, "#F3E6FF"], [0.27, "#FFFFFF"], [0.33, "#FFE3F2"], [0.4, "#B59ABD"], [0.46, "#4A3A55"],
  [0.5, "#241B2E"], [0.55, "#4A3550"], [0.63, "#B07CA8"], [0.72, "#F0B8D8"], [0.8, "#FFE6F2"], [0.87, "#FFFFFF"], [0.93, "#DCC8E6"], [0.97, "#5A4868"], [1, "#22202E"]]);
const AQUA = ramp([[0, "#1B2430"], [0.05, "#4F6B80"], [0.12, "#9FD6EA"], [0.2, "#D8FAFF"], [0.27, "#FFFFFF"], [0.33, "#DDF2FF"], [0.4, "#8FA9C4"], [0.46, "#33415A"],
  [0.5, "#18202E"], [0.55, "#2E3D55"], [0.63, "#7C8FC0"], [0.72, "#C7C2EE"], [0.8, "#ECE6FF"], [0.87, "#FFFFFF"], [0.93, "#C6DCEA"], [0.97, "#465A6E"], [1, "#1B2430"]]);
```
A thin film of color: 2 extra strokes of cyan and pink
at 30–40% just above and below the middle. Shadow where a ribbon lies over another: the same line, dark, 5% opacity,
3 widths, offset down. Spheres: a Circle filled with the tint's whole ramp top to bottom + a darker radial edge + a small
white highlight; concentric rings looked like eyeballs. Each tube line must stay under 200 steps; long lines are split
into runs and only the parts that show are kept.

## Holographic foil: slices

"A gradient ribbon" is not holo. Holo is a mirror with a diffraction grating: dark metal where the foil turns away,
bright where it faces the light, with rainbow bands whose phase depends on the viewing angle, so they slant across the
ribbon and race along it where it twists.

- The ribbon's center line in points, resampled to ~330 points at equal length.
- Each slice is 1 filled 4-point Path (its own bbox frame) as wide as the ribbon looks at that twist (cos of the twist:
  it pinches where it turns edge-on; edges swap sides when it turns over).
- Its fill: a 7-stop linear gradient across the width. Gradients take only named ends, so pick the nearest of 8:
  `DIRS = [["leading","trailing"],["topLeading","bottomTrailing"],["top","bottom"],["topTrailing","bottomLeading"],["trailing","leading"],["bottomTrailing","topLeading"],["bottom","top"],["bottomLeading","topTrailing"]]`.
- Per slice: surface normal `m = (T.y·sinφ, −T.x·sinφ, cosφ)` (T the tangent, φ the twist), `diffuse = max(0, m·L)`,
  `spec = max(0, m·H)^36`, `view = acos(|m.z|)/(π/2)`, `lit = clamp(0.24 + 0.55·diffuse + 0.25·max(0, −m.y) − (back ? 0.16 : 0))`.
- Stop u (0..1): `mix(DARK, spectrum(1.6u + 5s + 2.2·view + 0.3·diffuse + hue), min(1, 0.3 + 0.9·lit))`, then toward white by
  `0.4·lit³ + 0.7·streak + 0.35·spec`, with a white streak at `0.5 + 0.42·sin(1.3φ + turn)` across the slice.
  Spectrum: pink #FF4FA3, orange #FF8A3D, yellow #FFE14D, green #5BF29A, cyan #3DD9FF, blue #5B7BFF, violet #B45BFF, back to pink.
- Prismatic glitter: tiny 4-point sparkles in spectrum colors on the lit slices; a soft shadow under the whole ribbon
  (the center line, every 2nd point, 3 dark strokes at 5%).
- Later slices draw over earlier ones, so the loop crosses itself. ~364 nodes, ~125k characters.

## Retro photo poster

A blurred, graded copy of the photo edge to edge, sharp windows of it on top, then one ink color for all type and marks.

```js
const ground = (c, w, h) => [
  Image(c.url, { mode: "fill", width: w, height: h, blur: 8, scale: 1.12, label: c.name + " photo" }),   // blur, a little larger: no soft edge
  Rectangle({ fill: { linear: [c.top, c.bottom], from: "top", to: "bottom" }, width: w, height: h }),   // the grade, e.g. A("#FF9A3D",.22) -> A("#7A2A6E",.36)
  Rectangle({ fill: A("#F3E6D8", 0.08), width: w, height: h }),                                          // faded blacks
  ...(L => [Circle({ fill: { radial: [A(c.leak, 0.5), A(c.leak, 0)], radius: r2(L / 2) }, width: L, height: L,
      offset: { x: r2(w - L * 0.54), y: r2(-L * 0.54) } })])(Math.min(280, w, h)),                       // a light leak in a corner
  Rectangle({ fill: { radial: [A("#000000", 0), A("#000000", 0.42)], radius: r2(Math.max(w, h) * 0.78) }, width: w, height: h })];   // vignette
// a sharp window: the photo, the same grade at 85%, a cream haze, a 1 pt ink outline
const windowAt = (c, x, y, ww, wh, radius) => at(x, y, ZStack({ width: ww, height: wh },
  Image(c.url, { mode: "fill", media: true, width: ww, height: wh, cornerRadius: radius, label: c.kicker }),
  RoundedRectangle({ radius, fill: { linear: [{ ...c.top, opacity: r2(c.top.opacity * 0.85) }, { ...c.bottom, opacity: r2(c.bottom.opacity * 0.85) }], from: "top", to: "bottom" }, width: ww, height: wh }),
  RoundedRectangle({ radius, fill: A("#F3E6D8", 0.1), width: ww, height: wh }),
  RoundedRectangle({ radius, stroke: c.ink, lineWidth: 1, width: ww, height: wh })));
```
Then: the name in a big serif (`nameSize = min(cap, room / (letters × 0.82))`, minScale 0.5), a barcode Path drawn
from the coordinates, mono captions at 8 pt, a year stacked letter over letter, dashed grid lines (`dash: [3,3]`, ink at
60%), plus marks, a crosshair, a 4-point sparkle, the credit in mono 6 pt, then grain. Ink colors that held on the
photos: butter #FFE45E, pink #FFB3DA, lilac #F2C4FF.

## Tap to page ("swipe")

Widgets can't swipe. Two invisible buttons, the left and right halves, 8 pt inside the edges, over everything; the card
carries an id per index, so the change animates as a push from the side it came from.

```js
const zones = () => HStack({ padding: 8, spacing: 0, ...FULL },
  Button({ action: "prev", style: "plain", label: "Previous card", ...FULL }, Rectangle({ fill: A("#FFFFFF", 0.001), ...FULL })),
  Button({ action: "next", style: "plain", label: "Next card", ...FULL }, Rectangle({ fill: A("#FFFFFF", 0.001), ...FULL })));
// actions: next(ctx) { ctx.state.i = (i + 1) % n; ctx.state.dir = 1 }   prev: (i - 1 + n) % n, dir = -1
const card = ZStack({ id: "card-" + i, transition: dir > 0 ? "push:trailing" : "push:leading",
  animation: { curve: "smooth", duration: 0.55, value: i }, ...FULL }, parts);
// root: ZStack(card, pageIndicator, zones())   the indicator is a label only, never a second set of buttons
```
A spring on tap: `animation: { curve: "bouncy", duration: 0.9, value: pose }` on the moving layer, with
rotation, scale and offset changing per pose. Keep it under 2 s.

## Art that changes through the day

A timeline entry per step of the day (`timeline: [{ at, state }]`, ≤ 8 a day was enough) and the picture computed from
the hour. Every entry is a full picture in the 400k budget, so the heaviest art gets 1 entry; day-driven art splits the
budget across its entries. A live countdown with no reload: `Text({ date: target, style: "timer" })`.

## Pool light caustics

Jittered points (rows pressed together toward the top, as the water goes back), joined to neighbours by curved lines;
each line drawn as a tapered sliver (out along one side, back along the other, half width t at the middle), with a soft
white bloom, yellow and cyan fringes offset ±0.6 pt, a white core and bright knots where lines meet, over a pastel
lilac/pink/periwinkle mesh.
