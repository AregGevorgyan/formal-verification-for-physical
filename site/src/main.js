import data from "./data.json";
import { disk } from "./disk.js";
import { cell } from "./cell.js";
import { lander } from "./lander.js";

const n = (v, d = 0) => v.toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
const N = n(data.samples);

const scenes = [
  {
    id: "disk", draw: disk, start: 196,
    title: "Turbine disk",
    claim: "At any speed up to 15,500 rpm, with mass off by up to 3% and the bore by up to 0.1 mm, stress at the bore stays below yield.",
    knob: "Rim radius", show: (d) => `${d} mm`,
    nominal: (r) => `${r.nominal.pass ? "passes" : "fails"}, ${n(r.nominal.value)} of 860 MPa`,
    proved: (r) => `Worst case is ${n(r.value)} MPa, under the 860 MPa yield. The certificate is an exact sum of squares, checked independently by Lean.`,
    broken: (r) => `Full speed, mass 3% high, bore 0.1 mm wide: ${n(r.value, 1)} MPa, over the 860 MPa yield.`,
  },
  {
    id: "cell", draw: cell, start: 56,
    title: "Robot cell",
    claim: "In every pose the joint limits allow, the tool stays on its side of the fence.",
    knob: "Elbow stop", show: (d) => `${d}°`,
    nominal: (r) => `${r.nominal.pass ? "passes" : "fails"}, ${n(r.nominal.value * 1000)} mm clear`,
    proved: (r) => `The closest pose still clears the fence by ${n(r.value * 1000, 1)} mm. The proof holds for every shoulder and base angle, and Lean checks its polynomial steps.`,
    broken: (r) => `Shoulder at ${n(r.witness.shoulder * 180 / Math.PI, 1)}°, elbow on its stop: the tool is ${n(-r.value * 1000, 1)} mm through the fence.`,
  },
  {
    id: "lander", draw: lander, start: 14,
    title: "Booster landing",
    claim: "From any start within 4.5 m of the centreline, drifting up to 0.3 m/s and tilted up to 0.5°, with thrust off by up to 5%, the booster lands on a 2 m radius pad and never asks for more than 8° of gimbal.",
    knob: "Guidance bandwidth", show: (d) => `${(d / 100).toFixed(2)} rad/s`,
    nominal: (r) => `${r.nominal.pass ? "passes" : "fails"}, ${n(r.nominal.miss, 2)} m off centre`,
    proved: (r) => `Every trajectory stays in the funnel and lands within ${n(r.funnel[1], 2)} m of centre. The sum-of-squares steps are checked by Lean.`,
    broken: (r) => r.witness.kind === "pad"
      ? `One start, with thrust ${r.witness.mass > 1 ? "5% high" : "5% low"}, lands ${n(r.witness.value, 2)} m off centre and misses the pad.`
      : `One start, with thrust ${r.witness.mass > 1 ? "5% high" : "5% low"}, asks for ${n(r.witness.value, 1)}° of gimbal. The engine has 8°.`,
  },
];

// Loaded only when a dropdown is first opened.
const lean = import.meta.glob("../../lean/Certificates/*.lean", { query: "?raw", import: "default" });
const listings = () => import("./listings.json").then((m) => m.default);
const REPO = "https://github.com/AregGevorgyan/formal-verification-for-physical/blob/main/";

const WORD = { proved: "proved", counterexample: "counterexample", undecided: "undecided" };
const spent = (r) => r.ms + (r.search_ms ?? 0);   // proof time plus the numerical search before it
const time = (ms) => (ms < 1 ? "under 1 ms" : ms < 1000 ? `${n(ms)} ms` : `${n(ms / 1000, 1)} s`);

document.getElementById("scenes").innerHTML = scenes.map((s) => {
  const rows = data[s.id];
  return `<section class="scene" id="${s.id}">
    <div>
      <h2>${s.title}</h2>
      <p class="claim">${s.claim}</p>
      <label for="${s.id}-in"><span>${s.knob}</span><output id="${s.id}-out" for="${s.id}-in"></output></label>
      <input type="range" id="${s.id}-in" min="0" max="${rows.length - 1}" value="${rows.findIndex((r) => r.design === s.start)}">
      <div class="strip" aria-hidden="true">${rows.map((r) => `<i class="${r.verdict}"></i>`).join("")}</div>
      <dl aria-live="polite">
        <div><dt>Nominal check</dt><dd data-k="nominal"></dd></div>
        <div><dt>${N} random cases</dt><dd data-k="samples"></dd></div>
        <div class="verdict"><dt>Alkahest</dt><dd data-k="verdict"></dd></div>
      </dl>
      <p class="why"></p>
    </div>
    <div class="view" role="img" aria-label="${s.title}, animated line drawing"></div>
    <details>
      <summary>Code, output and Lean certificate</summary>
      <div class="listing">
        <div><h3>Alkahest</h3><pre tabindex="0" data-k="code"></pre></div>
        <div>
          <h3>Output</h3><pre tabindex="0" data-k="out"></pre>
          <h3>Lean certificate</h3><pre tabindex="0" data-k="lean"></pre>
          <p class="note" data-k="note"></p>
          <button type="button" hidden>Show the nearest proved design</button>
        </div>
      </div>
    </details>
  </section>`;
}).join("");

for (const s of scenes) {
  const el = document.getElementById(s.id), rows = data[s.id], input = el.querySelector("input");
  const put = (k, v) => { el.querySelector(`[data-k=${k}]`).textContent = v; };
  let view = null;
  const details = el.querySelector("details"), jump = el.querySelector("button");

  async function list() {
    if (!details.open) return;
    const at = input.value, r = rows[+at];
    let item, cert;
    try {
      [item, cert] = await Promise.all([
        listings().then((l) => l[s.id][r.design]),
        r.lean ? lean[`../../lean/Certificates/${r.lean}.lean`]() : null,
      ]);
    } catch (e) {
      console.error(e);
      put("note", "This listing did not load. Reload the page to try again.");
      return;
    }
    if (input.value !== at) return;   // the slider moved while this was loading
    put("code", item?.code ?? "No funnel passed every check, and no simulated start failed, so there is no proof or counterexample to run.");
    put("out", item?.out ?? "undecided");
    const pre = el.querySelector("[data-k=lean]"), note = el.querySelector("[data-k=note]");
    pre.hidden = !cert;
    pre.textContent = cert ?? "";
    note.textContent = cert ? "" : r.verdict === "counterexample"
      ? "None. This design is refuted, so there is no proof to certify. The output above is the failing case."
      : "None. This design is undecided.";
    if (cert) {
      const a = document.createElement("a");
      a.href = `${REPO}lean/Certificates/${r.lean}.lean`;
      a.textContent = `${r.lean}.lean`;
      note.append(a, s.id === "disk" ? ", checked by Lean." : ", checked by Lean. It covers the polynomial steps of the proof.");
    }
    jump.hidden = !!cert;
  }
  details.addEventListener("toggle", list);
  jump.addEventListener("click", () => {
    const near = rows.map((r, i) => [Math.abs(i - input.value), i]).filter(([, i]) => rows[i].lean).sort((a, b) => a[0] - b[0]);
    input.value = near[0][1];
    update();
  });
  function update() {
    const r = rows[+input.value], text = s.show(r.design);
    el.querySelector("output").textContent = text;
    input.setAttribute("aria-valuetext", `${text}, ${WORD[r.verdict]}`);
    put("nominal", s.nominal(r));
    put("samples", r.samples.failures ? `${n(r.samples.failures)} fail` : "all pass");
    put("verdict", `${WORD[r.verdict]}, ${time(spent(r))}`);
    el.querySelector(".verdict").className = `verdict ${r.verdict}`;
    el.querySelector(".why").textContent = r.verdict === "proved" ? s.proved(r)
      : r.verdict === "counterexample" ? s.broken(r)
      : "No proof found and no failing case found. The verifier says so instead of guessing.";
    view?.set(r);
    list();
  }
  input.addEventListener("input", update);
  update();
  try {
    view = s.draw(el.querySelector(".view"));
    update();
  } catch (e) {
    console.error(e);
    el.querySelector(".view").textContent = "This drawing needs WebGL.";
  }
}

const all = scenes.flatMap((s) => data[s.id]), count = (v) => all.filter((r) => r.verdict === v).length;
const missed = all.filter((r) => r.verdict === "counterexample" && r.nominal.pass && !r.samples.failures).length;
document.getElementById("loop").innerHTML = [
  `Fast: ${all.length} designs, at most ${n(Math.max(...all.map(spent)) / 1000, 1)} s each.`,
  `Hard to game: ${missed} broken designs passed the nominal check and all ${N} random cases. None passed the verifier.`,
  "Informative: a failure comes back as the exact case to fix.",
  `Honest: ${count("undecided")} designs came back undecided, not guessed.`,
].map((t) => `<li>${t}</li>`).join("");
document.getElementById("version").textContent = data.alkahest;
