// Shows one result: the answer on the left, the page and its light on the right.
// Text from a PDF is untrusted, so it only ever becomes text (textContent), never HTML.

const $ = (id) => document.getElementById(id);
const SVG = "http://www.w3.org/2000/svg";
const LEVEL = { "No mismatch found": "clear", "Needs a look": "look", "Serious mismatch": "serious" };
const KIND = { id: "ID", text: "Text", order: "Order to an AI" };
const MOST_LISTED = 200; // the downloaded report has them all
const MOST_BYTES = 30 * 1024 * 1024;
const LIGHT = 84; // half the height of the light, in screen pixels
const phone = matchMedia("(max-width: 900px)");
const calm = matchMedia("(prefers-reduced-motion: reduce)");
const onServer = document.body.dataset.where === "server";

let shown = null; // { report, pages } on screen
let own = null; // the last uploaded file
let found = []; // its findings, serious ones first
let chosen = null;
let page = null;
let zoom = 1;
let whole = false;
let light = { x: 0.5, y: 0.3 }; // the middle of the light, as a share of the page

// --- Small helpers ---

function make(name, className, text) {
  const node = document.createElement(name);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function draw(name, values) {
  const node = document.createElementNS(SVG, name);
  for (const [key, value] of Object.entries(values)) node.setAttribute(key, value);
  return node;
}

function icon(name) {
  const svg = draw("svg", { "aria-hidden": "true" });
  svg.append(draw("use", { href: `#i-${name}` }));
  return svg;
}

const withUnit = (f, text) => (text && f.unit ? `${text} ${f.unit}` : text);
const short = (text, most) => (text.length > most ? `${text.slice(0, most - 3)}...` : text);

// --- The answer ---

function show(bundle) {
  shown = bundle;
  const { report } = bundle;
  const level = LEVEL[report.result];
  found = [...report.findings].sort((a, b) => (LEVEL[b.level] === "serious") - (LEVEL[a.level] === "serious"));

  $("verdict").className = level;
  $("verdict").replaceChildren(icon(level), report.result);
  $("summary").textContent = report.summary;
  $("proof").hidden = !found.length;
  $("more").hidden = found.length < 2;
  if (found.length > 1) listFindings();

  $("checks").replaceChildren(
    ...report.checks.map((check) => {
      const words = { done: "Done", skipped: "Not done", failed: "Failed" };
      const item = make("li", check.status);
      const text = make("span");
      text.append(`${words[check.status]}: ${check.name}`, make("small", "", check.note));
      item.append(icon(check.status), text);
      return item;
    }),
  );
  const harmless = report.pages.reduce((sum, p) => sum + p.harmless, 0);
  $("harmless").hidden = !harmless;
  $("harmless").textContent =
    harmless === 1
      ? "One small difference looks like an honest scanning mistake, so it isn't shown."
      : `${harmless} small differences look like honest scanning mistakes, so they aren't shown.`;

  const pages = bundle.pages.length;
  $("view").hidden = $("tools").hidden = !pages;
  $("nothing").hidden = Boolean(pages);
  $("nothing-text").textContent = "There is no page to show, because Shield couldn't open this file.";
  $("pages").hidden = pages < 2;
  page = null;
  whole = false;
  zoom = phone.matches ? 1.9 : 1;
  if (!pages) return;
  if (found.length) {
    openPage(found[0].page);
    choose(found[0], true);
  } else {
    openPage(1);
    rest(true);
  }
}

function listFindings() {
  const listed = found.slice(0, MOST_LISTED);
  $("count").textContent =
    found.length > MOST_LISTED ? `${found.length} places, the first ${MOST_LISTED} are here` : `${found.length} places to check`;
  $("list").replaceChildren(
    ...listed.map((f) => {
      const item = make("li");
      const button = make("button");
      button.type = "button";
      const text = make("span");
      const kind = KIND[f.kind] ?? f.kind[0].toUpperCase() + f.kind.slice(1);
      const seen = short(withUnit(f, f.on_page) || "nothing", 60);
      const stored = short(withUnit(f, f.stored) || "nothing", 60);
      const what = f.on_page || f.stored ? `${seen} → ${stored}` : "The whole page";
      text.append(make("b", "", what), make("small", "", `${f.level}. ${kind}, page ${f.page}`));
      const sign = make("span", LEVEL[f.level]);
      sign.append(icon(LEVEL[f.level]));
      button.append(sign, text);
      button.addEventListener("click", () => choose(f));
      item.append(button);
      return item;
    }),
  );
}

function choose(finding, first = false) {
  chosen = finding;
  if (page?.number !== finding.page) openPage(finding.page);
  value($("seen"), withUnit(finding, finding.on_page), "Nothing is printed here");
  value($("stored"), withUnit(finding, finding.stored), "Nothing is stored here");
  $("readings").hidden = !finding.on_page && !finding.stored; // about the page, not a word
  inkOf(finding);
  $("reason").textContent = `Page ${finding.page}. ${finding.reason}`;
  $("reason").hidden = shown.report.summary.startsWith(finding.reason); // said already
  [...$("list").children].forEach((item, at) =>
    item.firstChild.setAttribute("aria-current", String(found[at] === finding)),
  );
  const [left, top, right, bottom] = finding.box;
  whole = (right - left) * (bottom - top) > 0.5;
  rest(first);
  if (!first && phone.matches) $("room").scrollIntoView({ behavior: calm.matches ? "instant" : "smooth" });
}

function value(node, text, nothing) {
  node.className = `value${text ? (text.length > 22 ? " long" : "") : " none"}`;
  node.textContent = text ? short(text, 260) : nothing;
}

// The real print, cut out of the page. Long passages are easier to read as text.
function inkOf(f) {
  $("ink").replaceChildren();
  if (!f.on_page || f.on_page.length > 22 || !page) return;
  const [left, top, , bottom] = f.box;
  let right = f.box[2];
  // The word after an amount, such as "Cr", belongs to the picture too.
  const unit = f.unit && page.words.find(([text, b]) => text === f.unit && b[0] > right - 0.01 && b[0] < right + 0.04 && b[1] < bottom && b[3] > top);
  if (unit) right = unit[1][2];
  const w = (right - left) * page.width;
  const h = (bottom - top) * page.height;
  if (w < 4 || h < 4 || w > 14 * h) return;
  const view = [left * page.width - 0.25 * h, top * page.height - 0.12 * h, w + 0.5 * h, 1.24 * h];
  const svg = draw("svg", { viewBox: view.join(" "), role: "img", "aria-label": "The print on the page" });
  svg.append(draw("image", { href: $("paper").src, width: page.width, height: page.height }));
  $("ink").append(svg);
}

// --- The page ---

function openPage(number) {
  page = shown.pages.find((p) => p.number === number);
  const bytes = Uint8Array.from(atob(page.jpeg), (c) => c.charCodeAt(0));
  if ($("paper").src) URL.revokeObjectURL($("paper").src);
  $("paper").src = URL.createObjectURL(new Blob([bytes], { type: "image/jpeg" }));
  $("paper").alt = `Page ${number} as you see it`;
  $("where").textContent = `Page ${number} of ${shown.pages.length}`;
  $("before").disabled = number === 1;
  $("after").disabled = number === shown.pages.length;

  const here = found.filter((f) => f.page === number).slice(0, MOST_LISTED);
  const box = `0 0 ${page.width} ${page.height}`;
  $("paper-marks").setAttribute("viewBox", box);
  $("paper-marks").replaceChildren(...here.map(outline));
  const film = draw("svg", { viewBox: box });
  const lines = layout(page);
  film.append(...page.words.map(([text, place], at) => word(text, place, here, lines[at])), ...here.map(outline));
  $("film").replaceChildren(film);
  size();
}

function outline(f) {
  const [left, top, right, bottom] = f.box;
  return draw("rect", {
    class: LEVEL[f.level],
    x: left * page.width - 7,
    y: top * page.height - 6,
    width: (right - left) * page.width + 14,
    height: (bottom - top) * page.height + 12,
    rx: 4,
  });
}

// How far the letters of a word go above and below the line, as shares of the font size.
const above = (text) => (/[^acemnorsuvwxzgpqy.,:;_-]/.test(text) ? 0.7 : 0.53);
const below = (text) => (/[gjpqy(),;]/.test(text) ? 0.2 : 0);

// The box of a word hugs its letters, so "was" has a lower box than "requested". This
// finds the font size behind the boxes and the line that the words stand on.
function layout({ words, height }) {
  const raw = words.map(([text, b]) => ((b[3] - b[1]) * height) / (above(text) + below(text)));
  const result = [];
  let line = [];
  const close = () => {
    const sorted = line.map((at) => raw[at]).sort((a, b) => a - b);
    const size = Math.max(6, sorted[sorted.length >> 1]);
    const firm = line.filter((at) => !below(words[at][0])); // no tails, such as in "y"
    line.forEach((at) => {
      const near = [...firm].sort((a, b) => Math.abs(a - at) - Math.abs(b - at)).slice(0, 3);
      const feet = near.map((n) => words[n][1][3] * height).sort((a, b) => a - b);
      const own = words[at][1][3] * height - below(words[at][0]) * size;
      result[at] = { size, foot: feet.length ? feet[feet.length >> 1] : own };
    });
  };
  words.forEach(([, b], at) => {
    const last = line.length && words[line[line.length - 1]][1];
    if (last && (b[1] >= last[3] || b[3] <= last[1])) {
      close();
      line = [];
    }
    line.push(at);
  });
  close();
  return result;
}

function word(text, [left, top, right, bottom], marks, { size: font, foot }) {
  const x = (left + right) / 2;
  const y = (top + bottom) / 2;
  const hit = marks.some(({ box: b }) => b[0] - 0.01 < x && x < b[2] + 0.01 && b[1] - 0.005 < y && y < b[3] + 0.005);
  const node = draw("text", {
    x: left * page.width,
    y: foot,
    textLength: Math.max(1, (right - left) * page.width),
    lengthAdjust: "spacingAndGlyphs",
  });
  node.style.fontSize = `${font}px`;
  if (hit) node.setAttribute("class", "hit");
  node.textContent = text;
  return node;
}

function size() {
  if (!page) return;
  const room = $("view");
  const side = 2 * parseFloat(getComputedStyle(room).paddingLeft);
  const width = Math.min(room.clientWidth - side, 880) * zoom;
  $("sheet").style.width = `${width}px`;
  $("sheet").style.height = `${(width * page.height) / page.width}px`;
  $("smaller").disabled = zoom <= 0.6;
  $("larger").disabled = zoom >= 3;
}

// --- The light ---

function shine(box = null) {
  const sheet = $("sheet");
  const w = sheet.clientWidth;
  const h = sheet.clientHeight;
  let half = LIGHT;
  let tall = LIGHT;
  if (box) {
    half = Math.max(LIGHT, ((box[2] - box[0]) * w) / 2 + 26);
    tall = Math.max(LIGHT, ((box[3] - box[1]) * h) / 2 + 26);
  }
  // Resting on a place, the light stays inside the page. In a hand it goes anywhere.
  const inside = (at, reach, full) => (box && 2 * reach < full ? Math.min(full - reach, Math.max(reach, at)) : at);
  const x = inside(light.x * w, half, w);
  const y = inside(light.y * h, tall, h);
  const edge = [y - tall, w - x - half, h - y - tall, x - half];
  $("film").style.clipPath = whole
    ? "inset(0px 0px 0px 0px round 0px)"
    : `inset(${edge.map((v) => `${v}px`).join(" ")} round ${Math.min(half, tall)}px)`;
  Object.assign($("torch").style, {
    left: `${x - half}px`, top: `${y - tall}px`, width: `${2 * half}px`, height: `${2 * tall}px`,
    borderRadius: `${Math.min(half, tall)}px`,
  });
  sheet.classList.toggle("whole", whole);
  $("all").setAttribute("aria-pressed", String(whole));
}

// Puts the light back on the chosen place, and scrolls there.
function rest(first = false) {
  const here = chosen && chosen.page === page.number && found.includes(chosen) ? chosen.box : null;
  const sheet = $("sheet");
  if (first && !calm.matches) {
    light = { x: 0.12, y: 0.05 };
    sheet.classList.remove("moving");
    shine();
    sheet.getBoundingClientRect(); // draws the start, so that the light can travel
  }
  sheet.classList.add("moving");
  // Hidden text can lie outside the page. The light then waits at the nearest edge.
  const place = (here ?? middleLine()).map((v) => Math.min(1, Math.max(0, v)));
  light = { x: (place[0] + place[2]) / 2, y: (place[1] + place[3]) / 2 };
  shine(place);
  scrollToLight(first);
  setHelp(here);
}

// With nothing to point at, the light rests on a line of text in the upper half.
function middleLine() {
  const from = ([, b]) => Math.hypot((b[0] + b[2]) / 2 - 0.45, 2 * ((b[1] + b[3]) / 2 - 0.3));
  const near = page.words.reduce((best, w) => (!best || from(w) < from(best) ? w : best), null);
  const y = near ? near[1] : [0, 0.3, 0, 0.3];
  return [0.28, y[1], 0.62, y[3]];
}

function scrollToLight(first) {
  const room = $("view");
  const sheet = $("sheet");
  room.scrollTo({
    left: sheet.offsetLeft - room.offsetLeft + light.x * sheet.clientWidth - room.clientWidth / 2,
    top: sheet.offsetTop - room.offsetTop + light.y * sheet.clientHeight - room.clientHeight / 2,
    behavior: first || calm.matches ? "instant" : "smooth",
  });
}

function setHelp(here) {
  const how = matchMedia("(hover: none)").matches ? "Tap the page to move the light." : "Move the light over the page.";
  $("help").textContent = here ? `The light shows what the AI reads. ${how}` : `${how} It shows what the AI reads.`;
}

function moveTo(event) {
  const area = $("sheet").getBoundingClientRect();
  light = {
    x: Math.min(1, Math.max(0, (event.clientX - area.left) / area.width)),
    y: Math.min(1, Math.max(0, (event.clientY - area.top) / area.height)),
  };
  shine();
}

let waiting = 0;
$("sheet").addEventListener("pointermove", (event) => {
  if (event.pointerType === "touch" || whole) return;
  $("sheet").classList.remove("moving");
  cancelAnimationFrame(waiting);
  waiting = requestAnimationFrame(() => moveTo(event));
});
$("sheet").addEventListener("pointerleave", (event) => {
  if (event.pointerType === "touch" || whole || !page) return;
  cancelAnimationFrame(waiting);
  const here = chosen?.page === page.number ? chosen.box : null;
  if (!here) return;
  rest();
});
$("sheet").addEventListener("click", (event) => {
  const area = $("sheet").getBoundingClientRect();
  const x = (event.clientX - area.left) / area.width;
  const y = (event.clientY - area.top) / area.height;
  const hit = found.find(({ page: p, box: b }) => p === page.number && b[0] - 0.01 < x && x < b[2] + 0.01 && b[1] - 0.01 < y && y < b[3] + 0.01);
  if (hit && hit !== chosen) return choose(hit);
  $("sheet").classList.add("moving");
  whole = false;
  moveTo(event);
});
$("sheet").addEventListener("keydown", (event) => {
  const step = { ArrowLeft: [-0.03, 0], ArrowRight: [0.03, 0], ArrowUp: [0, -0.02], ArrowDown: [0, 0.02] }[event.key];
  if (event.key === "Escape") {
    whole = false;
    return rest();
  }
  if (!step) return;
  event.preventDefault();
  $("sheet").classList.remove("moving");
  light = { x: Math.min(1, Math.max(0, light.x + step[0])), y: Math.min(1, Math.max(0, light.y + step[1])) };
  whole = false;
  shine();
  scrollToLight(false);
});

$("all").addEventListener("click", () => {
  whole = !whole;
  if (!whole) return rest();
  $("sheet").classList.add("moving");
  shine();
});

function setZoom(next) {
  zoom = Math.min(3, Math.max(0.6, next));
  $("sheet").classList.remove("moving");
  size();
  const here = chosen?.page === page.number ? chosen.box : null;
  shine(here);
  scrollToLight(true);
}
$("smaller").addEventListener("click", () => setZoom(zoom - 0.3));
$("larger").addEventListener("click", () => setZoom(zoom + 0.3));

function turn(by) {
  openPage(page.number + by);
  const here = found.find((f) => f.page === page.number);
  if (here) choose(here);
  else rest();
}
$("before").addEventListener("click", () => turn(-1));
$("after").addEventListener("click", () => turn(1));

new ResizeObserver(() => {
  if (!page) return;
  size();
  shine(chosen?.page === page.number ? chosen.box : null);
}).observe($("view"));

// --- Examples and own files ---

function press(button) {
  for (const other of document.querySelectorAll(".examples button")) other.setAttribute("aria-pressed", String(other === button));
}

function problem(text) {
  $("problem").hidden = !text;
  $("problem").textContent = text;
}

for (const button of document.querySelectorAll("[data-sample]")) button.addEventListener("click", () => openSample(button));

async function openSample(button) {
  problem("");
  try {
    const answer = await fetch(`/samples/${button.dataset.sample}`);
    if (!answer.ok) throw new Error();
    chosen = null;
    const bundle = await answer.json();
    press(button);
    show(bundle);
  } catch {
    problem("The example didn't load. Is Shield still running?");
  }
}

$("own").addEventListener("click", () => {
  chosen = null;
  press($("own"));
  show(own);
});

async function check(file) {
  problem("");
  if (file.size > MOST_BYTES) return problem("This file is larger than 30 MB. Shield can't check it.");
  busy(file.name);
  try {
    const answer = await fetch("/check", { method: "POST", headers: { "X-Shield": "1" }, body: file });
    const result = await answer.json();
    if (!answer.ok) throw new Error(result.error);
    result.report.file = file.name;
    own = result;
    chosen = null;
    $("own").hidden = false;
    $("own").textContent = file.name;
    $("own").title = file.name;
    busy(null);
    press($("own"));
    show(own);
  } catch (error) {
    busy(null);
    if (shown) show(shown);
    const known = error instanceof TypeError || error instanceof SyntaxError ? "" : error.message;
    problem(known || "Shield didn't answer. Is it still running?");
  }
}

let clock = 0;
function busy(name) {
  clearInterval(clock);
  document.body.classList.toggle("busy", Boolean(name));
  $("wait").hidden = !name;
  $("pick").disabled = Boolean(name);
  for (const button of document.querySelectorAll(".examples button")) button.disabled = Boolean(name);
  if (!name) return;
  $("view").hidden = $("tools").hidden = $("nothing").hidden = true;
  $("wait-name").textContent = `Checking ${name}`;
  const start = Date.now();
  const tell = () => ($("wait-time").textContent = `About 5 seconds a page. ${Math.round((Date.now() - start) / 1000)} s so far.`);
  tell();
  clock = setInterval(tell, 1000);
}

$("pick").addEventListener("click", () => $("file").click());
$("file").addEventListener("change", () => {
  if ($("file").files[0]) check($("file").files[0]);
  $("file").value = "";
});

const hasFile = (event) => event.dataTransfer?.types.includes("Files");
addEventListener("dragover", (event) => {
  if (!hasFile(event)) return;
  event.preventDefault();
  document.body.classList.add("dropping");
});
addEventListener("dragleave", (event) => {
  if (!event.relatedTarget) document.body.classList.remove("dropping");
});
addEventListener("drop", (event) => {
  if (!hasFile(event)) return;
  event.preventDefault();
  document.body.classList.remove("dropping");
  if (event.dataTransfer.files[0] && !$("pick").disabled) check(event.dataTransfer.files[0]);
});

$("save").addEventListener("click", () => {
  const link = make("a");
  link.href = URL.createObjectURL(new Blob([JSON.stringify(shown.report, null, 2)], { type: "application/json" }));
  link.download = "shield-report.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
});

$("privacy").textContent = onServer
  ? "This public copy runs on a server. Please don't upload private files. The copy on your own computer keeps every file there."
  : "Your file stays on this computer, and Shield deletes its copy after the check.";

openSample(document.querySelector("[data-sample]"));
