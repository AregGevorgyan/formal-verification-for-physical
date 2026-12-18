import * as THREE from "three";
import { stage, part, line, circle, clear, BAD, GOOD, GREY, INK } from "./stage.js";

// Same model as verify/lander.py. The drawing integrates it; the verdicts do not.
const G = 12.81, C = 0.15, T = 16, DECEL = 3, KT = 2, KW = 2, H = 0.02, STEPS = T / H;
const START = [4.5, 0.3, 0.01], LIMIT = 8 * Math.PI / 180, PAD = 2;
// Height is compressed so the sideways motion is visible.
const high = (t) => DECEL * (T - t) ** 2 / 2 / 32;

function fly(wx, start, mass) {
  const K = [KT * wx * wx / G, KT * 1.8 * wx / G, KT, KW];
  const gimbal = (z) => K[0] * z[0] + K[1] * z[1] + K[2] * z[2] + K[3] * z[3];
  const f = (z) => {
    const d = gimbal(z), u = z[2] + d;
    return [z[1], mass * G * Math.tan(u), z[3], -mass * C * G * Math.sin(d) / Math.cos(u)];
  };
  const add = (z, k, h) => z.map((v, i) => v + h * k[i]);
  let z = [...start];
  const out = [];
  for (let i = 0; i <= STEPS; i++) {
    out.push([z[0], z[2], gimbal(z)]);
    const a = f(z), b = f(add(z, a, H / 2)), c = f(add(z, b, H / 2)), d = f(add(z, c, H));
    z = z.map((v, n) => v + H / 6 * (a[n] + 2 * b[n] + 2 * c[n] + d[n]));
  }
  return out;
}

function rocket() {
  const g = new THREE.Group(), body = new THREE.Group();
  const tube = part(new THREE.CylinderGeometry(0.19, 0.19, 2.5, 32), { angle: 30, round: true });
  tube.position.y = 1.45;
  const nose = part(new THREE.CylinderGeometry(0.19, 0.19, 0.28, 32), { angle: 30, fill: INK, round: true });
  nose.position.y = 2.84;
  body.add(tube, nose);
  for (let i = 0; i < 4; i++) {
    const a = i * Math.PI / 2 + Math.PI / 4, c = Math.cos(a), s = Math.sin(a);
    body.add(line([[c * .19, 0.75, s * .19], [c * .62, 0, s * .62], [c * .19, 0.3, s * .19]]));
    const fin = part(new THREE.BoxGeometry(0.2, 0.16, 0.02));
    fin.position.set(c * .29, 2.5, s * .29);
    fin.rotation.y = -a;
    body.add(fin);
  }
  const engine = new THREE.Group();
  engine.position.y = 0.22;
  const bell = part(new THREE.CylinderGeometry(0.06, 0.12, 0.18, 24), { angle: 30, round: true });
  bell.position.y = -0.07;
  const flame = line([[-.09, -.16, 0], [0, -1.3, 0], [.09, -.16, 0]]);
  engine.add(bell, flame);
  g.add(body, engine);
  g.scale.setScalar(1.35);
  return { g, engine, flame };
}

export function lander(el) {
  const s = stage(el, { eye: [6, 8.5, 33], target: [0, 6.6, 0], fov: 30 });
  const pad = part(new THREE.CylinderGeometry(PAD, PAD, 0.12, 96), { round: true });
  pad.position.y = -0.07;
  const cross = circle(PAD * 0.55);
  cross.position.y = 0.01;
  const ground = new THREE.GridHelper(16, 16, 0xe4e4e4, 0xe4e4e4);
  ground.position.y = -0.14;
  s.scene.add(ground, pad, cross);

  const ship = rocket(), drawn = new THREE.Group();
  s.scene.add(ship.g, drawn);
  let track = null, clock = 0, hit = null;

  function set(row) {
    clear(drawn);
    const wx = row.design / 100, bad = row.verdict === "counterexample" ? row.witness : null;
    hit = bad;
    const curve = (tr) => tr.filter((_, i) => i % 8 === 0).map(([x], i) => [x, high(i * 8 * H), 0]);

    let n = 1;
    const rnd = () => ((n = n * 16807 % 2147483647) / 2147483647) * 2 - 1;
    for (let i = 0; i < 28; i++) {
      const tr = fly(wx, [START[0] * rnd(), START[1] * rnd(), START[2] * rnd(), 0], 1 + 0.05 * rnd());
      drawn.add(line(curve(tr), row.verdict === "proved" ? GOOD : GREY, row.verdict === "proved" ? 0.3 : 0.75));
    }
    if (row.funnel) {
      // |x| <= r0 exp(-alpha t): the proved bound, so nothing can cross it
      const wall = (t) => row.funnel[0] * Math.exp(-row.alpha * t);
      for (const side of [1, -1])
        drawn.add(line(Array.from({ length: 161 }, (_, i) => i * T / 160).filter((t) => wall(t) < 7)
          .map((t) => [side * wall(t), high(t), 0]), GOOD));
    }
    track = fly(wx, bad ? bad.start : [START[0], START[1], -START[2], 0], bad ? bad.mass : 1);
    if (bad) {
      drawn.add(line(curve(track), BAD));
      const i = Math.min(STEPS, Math.round(bad.t / H));
      const ring = circle(0.45, BAD, 48);
      ring.rotation.x = Math.PI / 2;
      ring.position.set(track[i][0], high(bad.t), 0);
      drawn.add(ring);
    }
    clock = 0;
    if (s.still) show(T * 0.45);
  }

  function show(t) {
    const i = Math.min(STEPS, Math.round(t / H)), [x, tilt, gimbal] = track[i];
    ship.g.position.set(x, high(t), 0);
    ship.g.rotation.z = -tilt;
    // Engine angle drawn four times larger than life, or it would be invisible.
    ship.engine.rotation.z = -gimbal * 4;
    ship.flame.visible = t < T;
    ship.flame.scale.y = 0.85 + 0.15 * Math.sin(t * 40);
    ship.flame.material.color.set(Math.abs(gimbal) > LIMIT ? BAD : INK);
  }

  s.tick = (_, dt) => {
    if (s.still || !track) return;
    clock += dt * 1.6;
    if (clock > T + 4) clock = 0;
    show(Math.min(clock, T));
  };
  return { set };
}
