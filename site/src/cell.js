import * as THREE from "three";
import { stage, part, line, clear, BAD, GOOD, GREY, INK } from "./stage.js";

const L1 = 0.9, L2 = 0.8, TOOL = 0.08, FENCE = 1.58, BASE = 0.55, OUT = 2.4;
const rad = (d) => d * Math.PI / 180;
const ease = (x) => x * x * (3 - 2 * x);

// x points at the fence, y is up, yaw turns about y
function wrist([yaw, sh, el]) {
  const r = L1 * Math.cos(sh) + L2 * Math.cos(sh - el);
  return [r * Math.cos(yaw), BASE + L1 * Math.sin(sh) + L2 * Math.sin(sh - el), r * Math.sin(yaw)];
}

function link(len, w) {
  const g = new THREE.Group(), beam = part(new THREE.BoxGeometry(len, w, w * 0.8));
  beam.position.x = len / 2;
  g.add(beam);
  return g;
}
function joint(r, h) { return part(new THREE.CylinderGeometry(r, r, h, 40).rotateX(Math.PI / 2), { round: true }); }

export function cell(el) {
  const s = stage(el, { eye: [-3.0, 3.0, 6.0], target: [0.5, 0.8, 0], fov: 31 });

  const grid = new THREE.GridHelper(4, 16, 0xe4e4e4, 0xe4e4e4);
  grid.position.set(-0.42, -0.002, 0);
  s.scene.add(grid);

  const fence = new THREE.Group();
  for (let z = -1.5; z <= 1.5001; z += 0.125) fence.add(line([[FENCE, 0, z], [FENCE, 1.9, z]], GREY));
  for (let y = 0; y <= 1.9001; y += 0.19) fence.add(line([[FENCE, y, -1.5], [FENCE, y, 1.5]], GREY));
  for (const z of [-1.5, 0, 1.5]) {
    const post = part(new THREE.BoxGeometry(0.05, 1.95, 0.05));
    post.position.set(FENCE + 0.03, 0.975, z);
    fence.add(post);
  }
  s.scene.add(fence);

  // Arm
  const base = part(new THREE.CylinderGeometry(0.17, 0.22, BASE - 0.1, 48), { round: true });
  base.position.y = (BASE - 0.1) / 2;
  const yaw = new THREE.Group(), sh = new THREE.Group(), el2 = new THREE.Group();
  yaw.position.y = BASE;
  yaw.add(joint(0.12, 0.26), sh);
  sh.add(link(L1, 0.12), el2);
  el2.position.x = L1;
  el2.add(joint(0.085, 0.2), link(L2, 0.085));
  const tool = part(new THREE.SphereGeometry(TOOL, 24, 16), { angle: 90, round: true });
  tool.position.x = L2;
  el2.add(tool);
  s.scene.add(base, yaw);

  const reach = new THREE.Group();
  s.scene.add(reach);
  const mark = new THREE.Mesh(new THREE.RingGeometry(0.1, 0.115, 48).rotateY(Math.PI / 2), new THREE.MeshBasicMaterial({ color: BAD, side: THREE.DoubleSide, depthTest: false }));
  s.scene.add(mark);

  let path = [[0, 1, 1]], bad = null, clock = 0;
  const pose = (q) => { yaw.rotation.y = -q[0]; sh.rotation.z = q[1]; el2.rotation.z = -q[2]; };

  function set(row) {
    const stop = rad(row.design);
    bad = row.verdict === "counterexample" ? [row.witness.yaw, row.witness.shoulder, row.witness.elbow] : null;
    clear(reach);
    // Outer surface of everything the tool can touch: elbow at its stop.
    const color = bad ? BAD : row.verdict === "proved" ? GOOD : INK;
    const N = 36, M = 18, pts = [];
    const at = (i, j) => {
      const q = [-1.2 + 2.4 * i / N, 0.2 + 1.3 * j / M, stop], p = wrist(q);
      // push out by the tool radius along the outward direction from the shoulder
      const d = [p[0], p[1] - BASE, p[2]], n = Math.hypot(...d);
      return [p[0] + d[0] / n * TOOL, p[1] + d[1] / n * TOOL, p[2] + d[2] / n * TOOL];
    };
    for (let j = 0; j <= M; j += 2) for (let i = 0; i < N; i++) pts.push(...at(i, j), ...at(i + 1, j));
    for (let i = 0; i <= N; i += 3) for (let j = 0; j < M; j++) pts.push(...at(i, j), ...at(i, j + 1));
    const geo = new THREE.BufferGeometry().setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
    reach.add(new THREE.LineSegments(geo, new THREE.LineBasicMaterial({ color, transparent: true, opacity: 0.4 })));

    mark.visible = !!bad;
    if (bad) { const w = wrist(bad); mark.position.set(FENCE, w[1], w[2]); }
    const worst = bad ?? [row.witness.yaw, row.witness.shoulder, row.witness.elbow];
    path = [[-0.9, 0.5, stop], [-0.4, 1.2, 2.0], worst, [0.5, 0.9, 1.7], [1.0, 0.35, stop + 0.1], [0.3, 1.35, 1.5]];
    if (s.still) { pose(worst); clock = 0; }
  }

  s.tick = (_, dt) => {
    if (s.still) return;
    clock += dt;
    // move for 1.4 s, rest for 0.5 s; rest longer on the worst pose
    const beat = [1.9, 1.9, 3.4, 1.9, 1.9, 1.9], total = beat.reduce((a, b) => a + b);
    let u = clock % total, i = 0;
    while (i < beat.length - 1 && u > beat[i]) u -= beat[i++];
    const a = path[(i + path.length - 1) % path.length], b = path[i], k = ease(Math.min(1, u / 1.4));
    pose(a.map((v, n) => v + (b[n] - v) * k));
  };
  return { set };
}
