#!/usr/bin/env python3
"""Turn a font's letters into outline data for a Claude widget, so any font can be drawn with Path nodes.

Widgets only have 4 type designs (standard, rounded, serif, monospaced). This reads a font file, takes the
outline of each letter it needs, simplifies it to straight steps, codes each number in 2 characters, and
writes 1 JavaScript block to paste into widget.js:

    const SCRIPT = (() => { ...glyph table and helpers... })();
    SCRIPT.draw(["today is your", "lucky day"], 34, "#E58AB4", "today is your lucky day")  // a ZStack of Paths
    SCRIPT.size(["today is your", "lucky day"], 34)                                         // [width, height] in points

It also finds the line spacing at which the lines keep a gap (a descender of one line never touches the next
line), and can render a preview PNG of the lines as the widget will draw them.

Usage:
  python3 font_to_paths.py FONT.woff --lines "today is your" "lucky day" --out glyphs.js --png preview.png
Options:
  --chars "abc..."   more characters to include (for text that changes); the lines' own characters are always in
  --simplify 0.003   tolerance in em for straightening curves (0 keeps the font's curves: more exact, more steps)
  --gap 0.06         the least gap in em between 2 lines when the spacing is found
  --lead 1.3         a fixed line spacing in em instead of finding one
  --align center     center, leading or trailing
  --name SCRIPT      the name of the JavaScript object
Needs fontTools (pip install fonttools --break-system-packages); the spacing and the preview need cairocffi and numpy.
"""
import argparse, json, math, sys
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen

B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"


class Recorder(BasePen):
    def __init__(self, glyph_set):
        super().__init__(glyph_set)
        self.out = []
    def _moveTo(self, p): self.out.append(["M", *p])
    def _lineTo(self, p): self.out.append(["L", *p])
    def _qCurveToOne(self, c, p): self.out.append(["Q", *c, *p])
    def _curveToOne(self, c1, c2, p): self.out.append(["C", *c1, *c2, *p])
    def _closePath(self): self.out.append(["Z"])
    def _endPath(self): self.out.append(["Z"])


def read_glyphs(path, chars):
    font = TTFont(path)
    gs, cmap, upm = font.getGlyphSet(), font.getBestCmap(), font["head"].unitsPerEm
    out, missing = {}, []
    for ch in chars:
        name = cmap.get(ord(ch))
        if name is None:
            missing.append(ch); continue
        pen = Recorder(gs); gs[name].draw(pen)
        out[ch] = (font["hmtx"][name][0] / upm, [[c[0]] + [v / upm for v in c[1:]] for c in pen.out])
    meta = {"ascent": font["hhea"].ascent / upm, "descent": font["hhea"].descent / upm}
    try:
        meta["family"] = font["name"].getDebugName(1)
    except Exception:
        meta["family"] = None
    return out, missing, meta


def flatten(cmds, n=10):
    contours, cur, p = [], None, (0, 0)
    for c in cmds:
        k, v = c[0], c[1:]
        if k == "M":
            cur = [(v[0], v[1])]; contours.append(cur); p = (v[0], v[1])
        elif k == "L":
            cur.append((v[0], v[1])); p = (v[0], v[1])
        elif k == "Q":
            for i in range(1, n + 1):
                t = i / n
                cur.append(((1 - t) ** 2 * p[0] + 2 * (1 - t) * t * v[0] + t * t * v[2],
                            (1 - t) ** 2 * p[1] + 2 * (1 - t) * t * v[1] + t * t * v[3]))
            p = (v[2], v[3])
        elif k == "C":
            for i in range(1, n + 1):
                t = i / n; a, b, cc, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3
                cur.append((a * p[0] + b * v[0] + cc * v[2] + d * v[4], a * p[1] + b * v[1] + cc * v[3] + d * v[5]))
            p = (v[4], v[5])
    return [c for c in contours if len(c) > 2]


def rdp(pts, eps):
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    dmax, idx = 0, 0
    for i in range(1, len(pts) - 1):
        d = abs(dy * pts[i][0] - dx * pts[i][1] + b[0] * a[1] - b[1] * a[0]) / L if L > 1e-9 else math.hypot(pts[i][0] - a[0], pts[i][1] - a[1])
        if d > dmax:
            dmax, idx = d, i
    if dmax > eps:
        return rdp(pts[:idx + 1], eps)[:-1] + rdp(pts[idx:], eps)
    return [a, b]


def simplify(cmds, eps):
    """Curves to straight steps within eps (em). A closed contour is split in 2 halves so its ends stay."""
    if eps <= 0:
        return cmds
    out = []
    for c in flatten(cmds):
        h = len(c) // 2
        s = rdp(c[:h + 1], eps)[:-1] + rdp(c[h:] + [c[0]], eps)[:-1]
        if len(s) < 3:
            continue
        out.append(["M", *s[0]]); out += [["L", *q] for q in s[1:]]; out.append(["Z"])
    return out


def code(cmds):
    s = ""
    for c in cmds:
        s += c[0]
        for v in c[1:]:
            n = round(v * 1000) + 1500
            if not 0 <= n < 4096:
                sys.exit(f"a point lies at {v:.3f} em, outside -1.5 to 2.595 em: this font cannot be coded so")
            s += B64[n // 64] + B64[n % 64]
    return s


def polylines(cmds):
    """Contours as point lists (for spacing and preview), curves flattened."""
    return flatten(cmds, 8)


def line_width(text, G, space):
    return sum(G[ch][0] if ch in G else space for ch in text)


def render_masks(lines, G, space, em, lead, top, bot, align, pad):
    import cairocffi as cairo
    widths = [line_width(l, G, space) for l in lines]
    W = int(math.ceil(max(widths) * em + pad * em)); H = int(math.ceil((top + bot + lead * (len(lines) - 1)) * em))
    masks = []
    for li, line in enumerate(lines):
        surf = cairo.ImageSurface(cairo.FORMAT_A8, W, H); ctx = cairo.Context(surf)
        x = (W - widths[li] * em) / 2 if align == "center" else (pad / 2 * em if align == "leading" else W - pad / 2 * em - widths[li] * em)
        base = (top + lead * li) * em
        for ch in line:
            if ch in G:
                for poly in polylines(G[ch][1]):
                    ctx.move_to(x + poly[0][0] * em, base - poly[0][1] * em)
                    for q in poly[1:]:
                        ctx.line_to(x + q[0] * em, base - q[1] * em)
                    ctx.close_path()
            x += (G[ch][0] if ch in G else space) * em
        ctx.set_fill_rule(cairo.FILL_RULE_WINDING); ctx.fill()
        surf.flush(); masks.append((surf, W, H))
    return masks, W, H


def find_lead(lines, G, space, top, bot, align, pad, gap):
    """The smallest spacing (em) at which no 2 neighbouring lines come closer than gap."""
    import numpy as np
    em = 60
    dil = max(1, int(round(gap * em)))
    for lead100 in range(90, 260, 2):
        lead = lead100 / 100
        masks, W, H = render_masks(lines, G, space, em, lead, top, bot, align, pad)
        arrs = []
        for surf, w, h in masks:
            a = np.frombuffer(surf.get_data(), dtype=np.uint8).reshape(h, surf.get_stride())[:, :w] > 40
            arrs.append(a)
        ok = True
        for a, b in zip(arrs, arrs[1:]):
            grown = a.copy()   # grow line a by the gap, then look for any touch with line b
            for dy in range(-dil, dil + 1):
                for dx in range(-dil, dil + 1):
                    if dx * dx + dy * dy <= dil * dil:
                        grown |= np.roll(np.roll(a, dy, 0), dx, 1)
            if (grown & b).any():
                ok = False; break
        if ok:
            return lead
    return 2.6


def preview(path, lines, G, space, top, bot, lead, align, pad, color="#E58AB4"):
    import cairocffi as cairo
    em = 60
    widths = [line_width(l, G, space) for l in lines]
    W = int(math.ceil(max(widths) * em + pad * em)) + 40; H = int(math.ceil((top + bot + lead * (len(lines) - 1)) * em)) + 40
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); ctx = cairo.Context(surf)
    ctx.set_source_rgb(0.13, 0.11, 0.13); ctx.paint()
    ctx.set_source_rgb(0.3, 0.3, 0.35); ctx.set_line_width(1); ctx.rectangle(20, 20, W - 40, H - 40); ctx.stroke()
    r, g, b = (int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    for li, line in enumerate(lines):
        x = 20 + ((W - 40 - widths[li] * em) / 2 if align == "center" else (pad / 2 * em if align == "leading" else W - 40 - pad / 2 * em - widths[li] * em))
        base = 20 + (top + lead * li) * em
        for ch in line:
            if ch in G:
                for poly in polylines(G[ch][1]):
                    ctx.move_to(x + poly[0][0] * em, base - poly[0][1] * em)
                    for q in poly[1:]:
                        ctx.line_to(x + q[0] * em, base - q[1] * em)
                    ctx.close_path()
            x += (G[ch][0] if ch in G else space) * em
    ctx.set_fill_rule(cairo.FILL_RULE_WINDING); ctx.set_source_rgb(r, g, b); ctx.fill()
    surf.write_to_png(path)


JS = r"""// __FAMILY__ drawn as outlines (made by font_to_paths.py). Each letter: [advance in em, outline coded 2 characters
// per number]. __NAME__.draw(lines, em, fill, label) gives a ZStack of filled Paths; __NAME__.size(lines, em) gives [w, h]
const __NAME__ = (() => {
  const GLYPHS = {
__TABLE__
  };
  const TOP = __TOP__, BOT = __BOT__, LEAD = __LEAD__, PAD = __PAD__, ALIGN = "__ALIGN__", SPACE = __SPACE__;
  const B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/", DIG = {}, ARGS = { M: 2, L: 2, Q: 4, C: 6, Z: 0 }, CACHE = {};
  [...B64].forEach((c, i) => DIG[c] = i);
  const decode = s => { const out = []; for (let i = 0; i < s.length;) { const c = s[i++], v = [];
    for (let k = 0; k < ARGS[c]; k++, i += 2) v.push((DIG[s[i]] * 64 + DIG[s[i + 1]] - 1500) / 1000); out.push([c, v]); } return out; };
  const shape = ch => GLYPHS[ch] ? (CACHE[ch] ??= decode(GLYPHS[ch][1])) : [];
  const advance = ch => GLYPHS[ch] ? GLYPHS[ch][0] : SPACE;
  const widthOf = line => [...line].reduce((s, ch) => s + advance(ch), 0);
  const r4 = v => Math.round(v * 10000) / 10000;
  const size = (lines, em) => [Math.ceil(Math.max(...lines.map(widthOf)) * em + PAD * em), Math.ceil((TOP + BOT + LEAD * (lines.length - 1)) * em)];
  // all letters in 1 frame; they go into Paths of at most 190 steps (a Path takes 200)
  const draw = (lines, em, fill, label, o = {}) => {
    const [W, H] = size(lines, em), paths = []; let cur = [];
    lines.forEach((line, li) => {
      const lw = widthOf(line) * em, base = (TOP + LEAD * li) * em;
      let x = ALIGN === "center" ? (W - lw) / 2 : ALIGN === "leading" ? PAD / 2 * em : W - PAD / 2 * em - lw;
      for (const ch of line) { const cmds = shape(ch);
        if (cur.length && cur.length + cmds.length > 190) { paths.push(cur); cur = []; }
        for (const [c, v] of cmds) cur.push([c, ...v.map((n, k) => k % 2 ? r4((base - n * em) / H) : r4((x + n * em) / W))]);
        x += advance(ch) * em; } });
    if (cur.length) paths.push(cur);
    return ZStack({ width: W, height: H, label, ...o }, paths.map(d => Path({ d, fill, width: W, height: H })));
  };
  return { draw, size, widthOf };
})();
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("font")
    ap.add_argument("--lines", nargs="+", required=True)
    ap.add_argument("--chars", default="")
    ap.add_argument("--simplify", type=float, default=0.003)
    ap.add_argument("--gap", type=float, default=0.06)
    ap.add_argument("--lead", type=float)
    ap.add_argument("--align", default="center", choices=["center", "leading", "trailing"])
    ap.add_argument("--name", default="SCRIPT")
    ap.add_argument("--out", default="glyphs.js")
    ap.add_argument("--png")
    a = ap.parse_args()

    chars = sorted(set("".join(a.lines) + a.chars + " "))
    raw, missing, meta = read_glyphs(a.font, chars)
    if [m for m in missing if m != " "]:
        print("not in this font, drawn as a space:", "".join(m for m in missing if m != " "), file=sys.stderr)
    space = raw[" "][0] if " " in raw else 0.3
    G = {ch: (adv, simplify(cmds, a.simplify)) for ch, (adv, cmds) in raw.items() if cmds}

    ys = [p[1] for ch in G for poly in polylines(G[ch][1]) for p in poly] or [meta["ascent"], meta["descent"]]
    top, bot, pad = round(max(ys) + 0.04, 3), round(-min(ys) + 0.04, 3), 0.4
    lead = a.lead
    if lead is None:
        if len(a.lines) > 1:
            try:
                lead = find_lead(a.lines, G, space, top, bot, a.align, pad, a.gap)
            except ImportError:
                lead = round(meta["ascent"] - meta["descent"], 2)
                print("no cairocffi/numpy: line spacing from the font's metrics", file=sys.stderr)
        else:
            lead = round(meta["ascent"] - meta["descent"], 2)

    table = ",\n".join(f'    {json.dumps(ch)}: [{round(adv, 3)}, "{code(cmds)}"]' for ch, (adv, cmds) in sorted(G.items()))
    js = (JS.replace("__NAME__", a.name).replace("__FAMILY__", meta.get("family") or "A font").replace("__TABLE__", table)
          .replace("__TOP__", str(top)).replace("__BOT__", str(bot)).replace("__LEAD__", str(lead)).replace("__PAD__", str(pad))
          .replace("__ALIGN__", a.align).replace("__SPACE__", str(round(space, 3))))
    open(a.out, "w").write(js)

    steps = {ch: len(cmds) for ch, (adv, cmds) in G.items()}
    total = sum(steps[ch] for line in a.lines for ch in line if ch in steps)
    print(f"wrote {a.out}: {len(G)} letters, {len(js)} characters of code")
    print(f"line spacing {lead} em, top {top} em, bottom {bot} em")
    print(f"the lines take {total} steps, about {total * 21} characters in each picture that draws them")
    print("steps per letter:", " ".join(f"{ch}:{n}" for ch, n in sorted(steps.items())))
    if a.png:
        try:
            preview(a.png, a.lines, G, space, top, bot, lead, a.align, pad)
            print(f"wrote {a.png}")
        except ImportError:
            print("no cairocffi: no preview", file=sys.stderr)


if __name__ == "__main__":
    main()
