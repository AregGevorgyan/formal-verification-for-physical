import * as THREE from "three";
import { stage, part, clear, BAD, INK } from "./stage.js";

// Same constants as verify/disk.py. Used only to colour the drawing.
const NU = 0.3, RHO = 8190, W2 = 1623 ** 2 / 1e6, A = 0.04, MU = 120, ARM = 0.03, YIELD = 860;
const BLADES = 48;

function hoop(r, b) {
  const centrifugal = RHO * W2 / 8 * ((3 + NU) * (A * A + b * b + (A * A * b * b) / (r * r)) - (1 + 3 * NU) * r * r);
  const p = MU * (b + ARM) * W2;
  return centrifugal + (p * b * b / (b * b - A * A)) * (1 + (A * A) / (r * r));
}

export function disk(el) {
  const s = stage(el, { eye: [0.42, 0.42, 0.86], target: [0, 0, 0] });
  const rotor = new THREE.Group();
  rotor.rotation.x = Math.PI / 2 - 0.25;
  const spin = new THREE.Group();
  rotor.add(spin);
  s.scene.add(rotor);
  let speed = 1;

  function set(row) {
    clear(spin);
    const b = row.design / 1000, half = 0.016;
    const shape = new THREE.Shape().absarc(0, 0, b, 0, 2 * Math.PI);
    shape.holes.push(new THREE.Path().absarc(0, 0, A, 0, 2 * Math.PI, true));
    const body = new THREE.ExtrudeGeometry(shape, { depth: 2 * half, bevelEnabled: false, curveSegments: 96 });
    body.rotateX(Math.PI / 2).translate(0, half, 0);
    spin.add(part(body, { angle: 30, round: true }));

    // Hoop stress on both faces: white when slack, full colour at yield.
    const failed = row.verdict === "counterexample";
    const hot = new THREE.Color(failed ? BAD : 0x0a4dff), white = new THREE.Color(0xffffff), c = new THREE.Color();
    for (const y of [half + 0.0004, -half - 0.0004]) {
      const ring = new THREE.RingGeometry(A, b, 96, 40).rotateX(-Math.PI / 2);
      const pos = ring.attributes.position, col = new Float32Array(pos.count * 3);
      for (let i = 0; i < pos.count; i++) {
        const u = hoop(Math.hypot(pos.getX(i), pos.getZ(i)), b) / YIELD;
        c.lerpColors(white, hot, Math.min(1, Math.max(0, (u - 0.45) / 0.55)) ** 1.3).toArray(col, i * 3);
      }
      ring.setAttribute("color", new THREE.BufferAttribute(col, 3));
      const m = new THREE.Mesh(ring, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide }));
      m.position.y = y;
      spin.add(m);
    }

    const blade = new THREE.BoxGeometry(0.06, 0.03, 0.0028, 6, 1, 1);
    const p = blade.attributes.position;
    for (let i = 0; i < p.count; i++) {   // twist from root to tip
      const a = 0.35 + (p.getX(i) + 0.03) / 0.06 * 0.6, y = p.getY(i), z = p.getZ(i);
      p.setY(i, y * Math.cos(a) - z * Math.sin(a));
      p.setZ(i, y * Math.sin(a) + z * Math.cos(a));
    }
    const edges = new THREE.EdgesGeometry(blade, 30);
    const face = new THREE.InstancedMesh(blade, new THREE.MeshBasicMaterial({ color: 0xffffff, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 }), BLADES);
    const m4 = new THREE.Matrix4(), all = [];
    for (let i = 0; i < BLADES; i++) {
      m4.makeRotationY(i / BLADES * 2 * Math.PI).multiply(new THREE.Matrix4().makeTranslation(b + 0.03, 0, 0));
      face.setMatrixAt(i, m4);
      all.push(...edges.clone().applyMatrix4(m4).attributes.position.array);
    }
    const lines = new THREE.BufferGeometry();
    lines.setAttribute("position", new THREE.Float32BufferAttribute(all, 3));
    spin.add(face, new THREE.LineSegments(lines, new THREE.LineBasicMaterial({ color: INK })));
  }
  s.tick = (t, dt) => { if (!s.still) spin.rotation.y += dt * 0.5 * speed; };
  return { set };
}
