import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

export const INK = 0x111111, GOOD = 0x0a4dff, BAD = 0xe0321c, GREY = 0xbdbdbd;
export const COLOR = { proved: GOOD, counterexample: BAD, undecided: 0x999999 };

const still = matchMedia("(prefers-reduced-motion: reduce)").matches;

/** One canvas. Draws only while it is on screen. */
export function stage(el, { eye, target, fov = 30 }) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  el.append(renderer.domElement);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(fov, 1, 0.01, 2000);
  const at = new THREE.Vector3(...target), from = new THREE.Vector3(...eye);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.target.copy(at);
  controls.enableZoom = controls.enablePan = false;
  controls.enableDamping = true;
  controls.maxPolarAngle = 1.65;
  renderer.domElement.style.touchAction = "pan-y";

  function size() {
    const w = el.clientWidth, h = el.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.fov = w < h ? 2 * Math.atan(Math.tan(fov * Math.PI / 360) * Math.min(h / w, 1.5)) * 180 / Math.PI : fov;
    camera.updateProjectionMatrix();
  }
  camera.position.copy(from);
  size();
  const onSize = new ResizeObserver(size);
  onSize.observe(el);

  const api = { scene, camera, tick: () => {}, still };
  let on = false, last = 0, t = 0;
  function frame(now) {
    if (!on) return;
    // A frame can be stamped slightly before the scroll event that started it.
    const dt = Math.min(Math.max(now - last, 0) / 1000, 0.05);
    last = now;
    t += dt;
    api.tick(t, dt);
    controls.update();
    renderer.render(scene, camera);
    requestAnimationFrame(frame);
  }
  const onView = new IntersectionObserver(([e]) => {
    const was = on;
    on = e.isIntersecting;
    if (on && !was) { last = performance.now(); requestAnimationFrame(frame); }
  });
  onView.observe(el);
  return api;
}

// Silhouette: the back faces, pushed outward by about a pixel and filled with ink.
const outline = new THREE.ShaderMaterial({
  side: THREE.BackSide,
  uniforms: { ink: { value: new THREE.Color(INK) } },
  vertexShader: `void main() {
    vec4 p = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    vec2 n = (projectionMatrix * vec4(normalize(normalMatrix * normal), 0.0)).xy;
    p.xy += normalize(n + 1e-6) * 0.0032 * p.w;
    gl_Position = p;
  }`,
  fragmentShader: `uniform vec3 ink; void main() { gl_FragColor = vec4(ink, 1.0); }`,
});

/** White solid with black feature edges: reads as an engineering drawing. */
export function part(geometry, { angle = 25, color = INK, fill = 0xffffff, round = false } = {}) {
  const g = new THREE.Group();
  if (round) g.add(new THREE.Mesh(geometry, outline));
  const face = new THREE.MeshBasicMaterial({ color: fill, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 });
  g.add(new THREE.Mesh(geometry, face));
  g.add(new THREE.LineSegments(new THREE.EdgesGeometry(geometry, angle), new THREE.LineBasicMaterial({ color })));
  return g;
}

export function line(points, color = INK, opacity = 1) {
  const geo = new THREE.BufferGeometry().setFromPoints(points.map((p) => new THREE.Vector3(...p)));
  return new THREE.Line(geo, new THREE.LineBasicMaterial({ color, transparent: opacity < 1, opacity }));
}

export function circle(r, color = INK, n = 128) {
  return line(Array.from({ length: n + 1 }, (_, i) => [r * Math.cos(i / n * 2 * Math.PI), 0, r * Math.sin(i / n * 2 * Math.PI)]), color);
}

export function clear(group) {
  group.traverse((o) => { o.geometry?.dispose(); if (o.material !== outline) o.material?.dispose(); });
  group.clear();
}
