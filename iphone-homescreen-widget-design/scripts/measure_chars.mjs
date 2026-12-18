// A quick count of how much of the 400,000-character budget a widget spends in each family, before running the
// checker (which is slower and is the real judge). Each timeline entry is a whole picture, so they add up.
// It also counts nodes (400 at most in 1 picture) and the longest Path (200 steps at most).
//
// Usage: node measure_chars.mjs /path/to/widget.js [hour] [dayOffset]
//   hour       the local hour to render at (default 21: late in the day, when day-driven art is fullest)
//   dayOffset  days from today (default 0)
// The count is close to the checker's but not the same: keep 5 to 10 percent of room.
import fs from "fs";

const src = fs.readFileSync(process.argv[2], "utf8");
const NAMES = ["VStack", "HStack", "ZStack", "Grid", "GridRow", "Group", "Spacer", "Divider", "Text", "Icon", "Image", "Rectangle",
  "RoundedRectangle", "Circle", "Ellipse", "Capsule", "Path", "Gauge", "Progress", "Chart", "Dots", "Button", "Toggle", "Link", "List", "Header"];
const make = type => (...args) => {
  const props = {}, children = [];
  const add = a => {
    if (a == null || a === false) return;
    if (Array.isArray(a)) a.forEach(add);
    else if (typeof a === "object" && a.__node) children.push(a);
    else if (typeof a === "object") Object.assign(props, a);
    else children.push({ __node: 1, type: "Text", props: { text: String(a) }, children: [] });
  };
  if (type === "Text" && typeof args[0] !== "object") { const [s, ...rest] = args; rest.forEach(add); return { __node: 1, type, props: { text: s, ...props }, children }; }
  if ((type === "Image" || type === "Icon" || type === "Link") && typeof args[0] === "string") { const [s, ...rest] = args; rest.forEach(add); return { __node: 1, type, props: { src: s, ...props }, children }; }
  args.forEach(add);
  return { __node: 1, type, props, children };
};
const stubs = NAMES.map(make);
const widget = new Function(...NAMES, "let widget;" + src + "; return widget;")(...stubs);

const FAMILIES = { small: [162, 162], medium: [342, 162], large: [342, 358], extraLarge: [342, 554] };
const base = new Date(Date.now() + (+process.argv[4] || 0) * 86400000);
base.setHours(process.argv[3] !== undefined ? +process.argv[3] : 21, 30, 0, 0);
const strip = n => ({ t: n.type, p: n.props, c: n.children.map(strip) });
const walk = (n, f) => { f(n); n.children.forEach(c => walk(c, f)); };

for (const [family, [width, height]] of Object.entries(FAMILIES)) {
  const ctx = (now, patch = {}) => ({ family, width, height, now, timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone, locale: "en-GB",
    units: { temperature: "celsius", system: "metric", hours: 24 }, process: "widget", isPreview: false,
    state: { ...JSON.parse(JSON.stringify(widget.initialState || {})), ...patch } });
  const entries = [{ at: base.getTime(), state: {} }, ...(widget.timeline ? widget.timeline(ctx(base.getTime())) : [])];
  let total = 0, nodes = 0, longest = 0;
  for (const e of entries) {
    const tree = widget.render(ctx(e.at, e.state));
    total += JSON.stringify(strip(tree)).length;
    let n = 0; walk(tree, x => { n++; if (x.type === "Path" && Array.isArray(x.props.d)) longest = Math.max(longest, x.props.d.length); });
    nodes = Math.max(nodes, n);
  }
  const flag = total > 400000 ? "  OVER 400k" : total > 370000 ? "  close to 400k" : "";
  console.log(`${family.padEnd(10)} pictures ${String(entries.length).padStart(2)}  characters ${String(total).padStart(7)}  most nodes ${String(nodes).padStart(3)}${nodes > 400 ? " OVER 400" : ""}  longest Path ${longest}${longest > 200 ? " OVER 200" : ""}${flag}`);
}
