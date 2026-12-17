import { LANGUAGE_NAMES, SCRIPT_NAMES, STRINGS } from "./strings.js";

const $ = (id) => document.getElementById(id);
const params = new URLSearchParams(location.search);
let library, lang, events = [], result = null, modelState = "starting";

const t = (key, values = {}) => STRINGS[lang][key].replace(/\{(\w+)\}/g, (_, k) => values[k]);
const pick = (text) => text[lang] ?? text.en;
const script = (id) => library.scripts.find((s) => s.id === id);

/** Build an element. All user and library text goes in as text nodes, never as HTML. */
function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === undefined || v === false) continue;
    k.startsWith("on") ? node.addEventListener(k.slice(2), v) : node.setAttribute(k, v === true ? "" : v);
  }
  node.append(...children.flat().filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

/* -- talking to the server ------------------------------------------------ */

async function read() {
  problem(null);
  busy(true);
  try {
    const r = await fetch("api/read", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ events }),
    });
    if (r.status === 503) { await checkModel(); problem("offline"); return false; }
    if (!r.ok) throw new Error(r.status);
    result = await r.json();
    labels(); // hide the examples first, so the scroll below lands in the right place
    draw();
    const sheet = $("sheet");
    sheet.focus({ preventScroll: true });
    if (matchMedia("(max-width: 60rem)").matches) sheet.scrollIntoView({ block: "start" });
    else sheet.querySelector(".next")?.scrollIntoView({ block: "nearest" });
    return true;
  } catch {
    problem("failed");
    return false;
  } finally {
    busy(false);
  }
}

async function say(text) {
  if (!text.trim()) { problem("empty"); $("said").focus(); return; }
  events.push({ text });
  if (await read()) $("said").value = ""; else events.pop();
  labels();
}

async function tap(scriptId, move) {
  events.push({ script: scriptId, move });
  if (!await read()) events.pop();
  labels();
}

function restart() {
  events = []; result = null;
  $("said").value = "";
  problem(null); labels(); draw();
  $("said").focus();
}

async function checkModel() {
  try { modelState = (await (await fetch("api/status")).json()).model; } catch { modelState = "saved-only"; }
  const note = { starting: "starting", "saved-only": "offline" }[modelState];
  $("model").hidden = !note;
  if (note) $("model").textContent = t(note);
  if (modelState === "starting") setTimeout(checkModel, 2500);
}

/* -- small pieces of the page --------------------------------------------- */

function problem(key) { $("problem").hidden = !key; $("problem").textContent = key ? t(key) : ""; }

function busy(on) { $("read").disabled = on; $("read").textContent = t(on ? "reading" : "read"); }

function toast(text) {
  $("toast").textContent = text; $("toast").hidden = false;
  clearTimeout(toast.timer); toast.timer = setTimeout(() => { $("toast").hidden = true; }, 3500);
}

async function share(name, say, act) {
  const text = t("shareText", { name, say, do: act });
  if (navigator.share) { try { await navigator.share({ text }); return; } catch (e) { if (e.name === "AbortError") return; } }
  await navigator.clipboard.writeText(text);
  toast(t("copied"));
}

function labels() {
  document.documentElement.lang = lang;
  document.querySelectorAll("[data-t]").forEach((n) => { n.textContent = t(n.dataset.t); });
  $("call").setAttribute("aria-label", t("call"));
  $("said").placeholder = t("placeholder");
  const going = events.length > 0;
  if (going) document.querySelector("label[for=said]").textContent = t("askMore");
  $("restart").hidden = !going;
  $("examples").hidden = going;
  document.querySelector(".tagline").hidden = going;
  $("example-list").replaceChildren(...library.examples.map((x) => el("li", {},
    el("button", { type: "button", class: "example", onclick: () => { $("said").value = x.text; say(x.text); } },
      el("span", { class: "chip", lang: x.lang }, SCRIPT_NAMES[x.lang] ?? x.lang),
      el("span", { class: "example-text", lang: x.lang, dir: "auto" }, x.text)))));
}

/* -- the scoresheet ------------------------------------------------------- */

const heads = () => el("div", { class: "heads" }, el("span", { class: "they" }, t("they")), el("span", { class: "you" }, t("you")));
const callButton = () => el("a", { class: "big", href: "tel:1930" }, t("call"));

function draw() {
  const sheet = $("sheet");
  if (!result || result.status === "empty") {
    sheet.replaceChildren(welcome());
  } else if (result.status === "none") {
    sheet.replaceChildren(
      el("div", { class: "verdict" }, pill("none"), el("h2", {}, t("none"))),
      el("p", { class: "none-body" }, t("noneBody")),
      ...result.events.map((e) => el("p", { class: "told" }, el("b", {}, t("told"), ": "), e.text)),
      el("div", { class: "after" }, el("div", { class: "helpline" }, callButton(), el("p", {}, t("callNote")))));
  } else {
    drawMatch(sheet);
  }
}

const pill = (status) => el("p", { class: `pill ${status}` }, t({ match: "pillMatch", unsure: "pillUnsure", none: "pillNone" }[status]));

/** The empty sheet: three steps, and one real move from the library as a sample. */
function welcome() {
  const s = script("arrest"), m = s?.moves[2];
  return el("div", { class: "welcome" },
    el("h2", {}, t("howTitle")),
    el("ol", { class: "steps" }, ["how1", "how2", "how3"].map((k, i) =>
      el("li", {}, el("span", { class: "step-num" }, String(i + 1)), el("p", {}, t(k))))),
    m && el("div", { class: "sample", "aria-hidden": "true" },
      el("p", { class: "sample-label" }, t("sample")),
      el("div", { class: "next still" },
        el("span", { class: "num" }, "3"),
        el("div", {},
          el("h3", {}, t("next")),
          el("blockquote", {}, `“${pick(m.say)}”`),
          el("p", { class: "do" }, el("b", {}, t("you"), ": "), pick(library.counterMoves[m.do]))))));
}

/** One segment per move: played, the next one, and the rest. */
function progress(s, next) {
  return el("div", { class: "progress", "aria-hidden": "true" }, s.moves.map((m, i) =>
    el("span", { class: i === next ? "seg next-seg" : result.seen.includes(m.id) ? "seg done" : "seg" })));
}

function drawMatch(sheet) {
  const s = script(result.script), index = (id) => s.moves.findIndex((m) => m.id === id);
  const now = index(result.now), next = result.next.length ? index(result.next[0].move) : -1;
  const other = result.candidates[1];
  const told = (id) => result.events.filter((e) => e.move === id && e.text).map((e) =>
    el("p", { class: "told", dir: "auto" }, el("b", {}, t("told"), ": "), e.text));

  const row = (m, i, kind) => el("li", { class: `row ${kind}` },
    el("span", { class: "num" }, String(i + 1)),
    el("div", {}, el("p", { class: "say" }, `“${pick(m.say)}”`), kind === "passed" && el("p", { class: "state" }, t("passed")), told(m.id)),
    el("p", { class: "do" }, pick(library.counterMoves[m.do])));

  const before = s.moves.map((m, i) => [m, i]).filter(([, i]) => i <= now && i !== next)
    .map(([m, i]) => row(m, i, result.seen.includes(m.id) ? "played" : "passed"));
  const after = s.moves.map((m, i) => [m, i]).filter(([, i]) => i > now && i !== next).map(([m, i]) => row(m, i, "ahead"));

  const nextBlock = next >= 0
    ? el("div", { class: "next" },
      el("span", { class: "num" }, String(next + 1)),
      el("div", {},
        el("h3", {}, t("next")),
        el("blockquote", {}, `“${pick(s.moves[next].say)}”`),
        el("p", { class: "do" }, el("b", {}, t("you"), ": "), pick(library.counterMoves[s.moves[next].do])),
        el("div", { class: "actions" },
          el("button", { class: "primary", type: "button", onclick: () => tap(s.id, s.moves[next].id) }, t("yes")),
          el("button", { type: "button", onclick: () => { $("said").focus(); $("said").scrollIntoView({ block: "center" }); } }, t("other")))))
    : el("div", { class: "next" }, el("span", {}), el("h3", {}, t("end")));

  const warn = s.moves[next >= 0 ? next : now];
  sheet.replaceChildren(
    el("div", { class: "verdict" },
      pill(result.status),
      el("h2", {}, t(result.status, { name: pick(s.name) })),
      el("p", { class: "place" }, t("place", { n: now + 1, total: s.moves.length })),
      progress(s, next),
      other && other.share > 0.15 && el("p", { class: "also" }, `${t("also")}: ${pick(script(other.script).name)}`)),
    heads(),
    el("ol", {}, before),
    nextBlock,
    after.length ? el("p", { class: "aheads" }, t("ahead")) : "",
    el("ol", {}, after),
    el("div", { class: "after" },
      el("div", { class: "helpline" }, callButton(), el("p", {}, t("callNote")),
        el("button", { type: "button", onclick: () => share(pick(s.name), pick(warn.say), pick(library.counterMoves[warn.do])) }, t("share"))),
      noticeBlock(s)),
    workingBlock(s));
}

function noticeBlock(s) {
  const n = library.notices[s.notice];
  if (!n) {
    return el("div", { class: "notice" }, el("h3", {}, t("notice")),
      s.basis.map((b) => el("p", {}, el("a", { href: b.url, target: "_blank", rel: "noopener" }, b.title))));
  }
  // Show the official translation in the display language if the government published one.
  const l = n.text[lang] ? lang : "en";
  return el("div", { class: "notice" }, el("h3", {}, t("notice")),
    el("blockquote", { lang: l, dir: "auto", tabindex: "0" }, n.text[l].text),
    el("p", { class: "from" }, `${n.issuer}, ${new Date(n.date).toLocaleDateString(`${lang}-IN`, { dateStyle: "long" })}. `,
      l !== lang && `${t("noticeEnglish")} `,
      el("a", { href: n.text[l].url, target: "_blank", rel: "noopener" }, t("original"))));
}

function workingBlock(s) {
  const { similarity, path, onScript } = result.working;
  const values = similarity.flat(), low = Math.min(...values), high = Math.max(...values, low + 0.01);
  return el("details", { class: "working" }, el("summary", {}, t("working")),
    el("p", {}, t("workingBody")),
    el("div", { class: "grid-scroll", tabindex: "0" }, el("table", {},
      el("thead", {}, el("tr", {}, el("td", {}), s.moves.map((m, i) => el("th", { scope: "col", title: pick(m.say) }, String(i + 1))))),
      el("tbody", {}, similarity.map((cells, r) => {
        const e = result.events[r];
        const label = e.text ?? `“${pick(s.moves.find((m) => m.id === e.move)?.say ?? { en: e.move })}”`;
        return el("tr", {}, el("th", { scope: "row", dir: "auto" }, label), cells.map((v, c) => {
          const depth = (v - low) / (high - low);
          return el("td", {
            class: path[r] === c && onScript[r] ? "path" : undefined,
            style: `background: color-mix(in srgb, #262262 ${Math.round(depth * 85)}%, #e8edf6); color: ${depth > 0.5 ? "#fff" : "#262262"}`,
          }, v.toFixed(2));
        }));
      })))));
}

/* -- start ---------------------------------------------------------------- */

async function start() {
  const wanted = params.get("lang") || localStorage.getItem("lang") || navigator.language.slice(0, 2);
  lang = STRINGS[wanted] ? wanted : "en";
  library = await (await fetch("api/library")).json();
  $("lang").append(...Object.entries(LANGUAGE_NAMES).map(([k, v]) => el("option", { value: k, lang: k }, v)));
  $("lang").value = lang;
  $("lang").addEventListener("change", () => { lang = $("lang").value; localStorage.setItem("lang", lang); problem(null); labels(); draw(); checkModel(); });
  $("form").addEventListener("submit", (e) => { e.preventDefault(); say($("said").value); });
  $("said").addEventListener("keydown", (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) $("form").requestSubmit(); });
  $("restart").addEventListener("click", restart);
  labels(); draw(); checkModel();
  const demo = library.examples[Number(params.get("demo")) - 1]; // ?demo=1 opens on the first example
  if (demo) say(demo.text);
}
start();
