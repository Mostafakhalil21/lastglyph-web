// Shared 3D bits for the Last Glyph website: the three.js stage with bloom, the game's
// Blender models, stars, glowing glyph letters, word labels and scroll progress.
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {EffectComposer} from 'three/addons/postprocessing/EffectComposer.js';
import {RenderPass} from 'three/addons/postprocessing/RenderPass.js';
import {UnrealBloomPass} from 'three/addons/postprocessing/UnrealBloomPass.js';
import {OutputPass} from 'three/addons/postprocessing/OutputPass.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
export {THREE};

export const ROOT = document.documentElement.dataset.root || '';  // the way back to the site's top folder
export const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
export const phone = matchMedia('(max-width: 700px)').matches;

export function stage(canvas, {bloom = 0.9, radius = 0.55, threshold = 0.15, fov = 40, bg = 0x05040d, exposure = 1.05, env = 0.55} = {}) {
  const renderer = new THREE.WebGLRenderer({canvas, antialias: true, powerPreference: 'high-performance'});
  renderer.setPixelRatio(Math.min(devicePixelRatio, phone ? 1.5 : 1.75));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = exposure;
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(bg);
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = env;
  const camera = new THREE.PerspectiveCamera(fov, 1, 0.1, 600);
  const composer = new EffectComposer(renderer);
  composer.addPass(new RenderPass(scene, camera));
  const glow = new UnrealBloomPass(new THREE.Vector2(256, 256), bloom, radius, threshold);
  composer.addPass(glow);
  composer.addPass(new OutputPass());
  const fit = () => {
    const w = canvas.clientWidth || innerWidth, h = canvas.clientHeight || innerHeight;
    renderer.setSize(w, h, false);
    composer.setSize(w, h);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  };
  const watch = new ResizeObserver(fit);
  watch.observe(canvas);
  fit();
  return {renderer, scene, camera, composer, glow};
}

const loader = new GLTFLoader();
const cache = {};
// A model file: .glb on the site; on hosts that serve no .glb (the claude.ai preview,
// <html data-models="json">) the same bytes as base64 in a .json file, decoded here.
async function fetchModel(path) {
  if (document.documentElement.dataset.models !== 'json') return loader.loadAsync(path + '.glb');
  const {glb} = await (await fetch(path + '.json')).json();
  const bytes = Uint8Array.from(atob(glb), c => c.charCodeAt(0));
  return loader.parseAsync(bytes.buffer, '');
}

// One of the game's models (exported from its Blender scripts); neon parts glow harder.
export async function model(name, glow = 2.2) {
  cache[name] ||= fetchModel(ROOT + 'models/' + name).then(g => {
    g.scene.traverse(o => {
      if (!o.isMesh) return;
      if (o.userData.glow_only) {  // engine flames: soft and see-through, as in the game
        o.material = o.material.clone();
        Object.assign(o.material, {transparent: true, opacity: 0.75, depthWrite: false, blending: THREE.AdditiveBlending});
        o.material.emissiveIntensity *= 0.45;
      }
      const m = o.material;
      if (!m.emissive || m.emissive.r + m.emissive.g + m.emissive.b < 0.01) return;
      // (Blender's gold comes out with a wild strength: those parts get a soft glow instead)
      m.emissiveIntensity = (m.emissiveIntensity > 20 ? 0.35 : m.emissiveIntensity) * glow;
    });
    return g.scene;
  });
  const s = (await cache[name]).clone(true);
  const box = new THREE.Box3().setFromObject(s), mid = box.getCenter(new THREE.Vector3());
  s.position.sub(mid);
  const holder = new THREE.Group();
  holder.add(s);
  holder.userData.size = box.getSize(new THREE.Vector3()).length();
  return holder;
}

function dot(px = 64, inner = 'rgba(255,255,255,1)') {
  const c = document.createElement('canvas');
  c.width = c.height = px;
  const g = c.getContext('2d'), r = px / 2;
  const grad = g.createRadialGradient(r, r, 0, r, r, r);
  grad.addColorStop(0, inner);
  grad.addColorStop(0.25, 'rgba(255,255,255,.55)');
  grad.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = grad;
  g.fillRect(0, 0, px, px);
  return new THREE.CanvasTexture(c);
}
export const softDot = dot();

// A shell of stars, tinted white, blue and pink.
export function stars(count = 2600, near = 40, far = 260, size = 1.4) {
  const pos = new Float32Array(count * 3), col = new Float32Array(count * 3);
  const tints = [[1, 1, 1], [0.7, 0.8, 1], [1, 0.6, 0.9], [0.6, 1, 1]];
  for (let i = 0; i < count; i++) {
    const v = new THREE.Vector3().randomDirection().multiplyScalar(near + Math.random() * (far - near));
    pos.set([v.x, v.y, v.z], i * 3);
    const t = tints[Math.random() < 0.7 ? 0 : 1 + Math.floor(Math.random() * 3)], b = 0.4 + Math.random() * 0.8;
    col.set([t[0] * b, t[1] * b, t[2] * b], i * 3);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
  return new THREE.Points(geo, new THREE.PointsMaterial({size, map: softDot, vertexColors: true, transparent: true,
    depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: true}));
}

// A glowing letter, as a sprite.
export function glyph(letter, color = '#ff4fd8', px = 128) {
  const c = document.createElement('canvas');
  c.width = c.height = px;
  const g = c.getContext('2d');
  g.font = `900 italic ${px * 0.62}px "Exo 2", system-ui, sans-serif`;
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.shadowColor = color;
  g.shadowBlur = px * 0.18;
  g.fillStyle = color;
  g.fillText(letter, px / 2, px / 2 + px * 0.03);
  g.shadowBlur = 0;
  g.fillStyle = '#fff';
  g.fillText(letter, px / 2, px / 2 + px * 0.03);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return new THREE.Sprite(new THREE.SpriteMaterial({map: t, transparent: true, depthWrite: false}));
}

// The game's word tag over an enemy: the typed part lit, the rest white.
export function wordTag(word) {
  const c = document.createElement('canvas');
  c.width = 512;
  c.height = 128;
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({map: t, transparent: true, depthWrite: false, depthTest: false}));
  s.renderOrder = 10;
  s.scale.set(2.4, 0.6, 1);
  s.userData.set = (w, typed) => {
    const g = c.getContext('2d');
    g.clearRect(0, 0, 512, 128);
    g.font = '700 58px "Exo 2", system-ui, sans-serif';
    const wd = g.measureText(w).width + 44, x = 256 - wd / 2;
    g.fillStyle = 'rgba(8,8,24,.78)';
    g.strokeStyle = typed ? '#ffd23f' : 'rgba(255,255,255,.35)';
    g.lineWidth = 4;
    g.beginPath();
    g.roundRect(x, 22, wd, 84, 18);
    g.fill();
    g.stroke();
    g.textBaseline = 'middle';
    const a = w.slice(0, typed), b = w.slice(typed);
    let tx = x + 22;
    g.fillStyle = '#ffd23f';
    g.fillText(a, tx, 66);
    tx += g.measureText(a).width;
    g.fillStyle = '#fff';
    g.fillText(b, tx, 66);
    t.needsUpdate = true;
  };
  s.userData.set(word, 0);
  return s;
}

// A burst of sparks that fades; call .tick(dt) each frame until it returns false.
export function burst(scene, at, color = 0xff5fd2, n = 70) {
  const pos = new Float32Array(n * 3), vel = [];
  for (let i = 0; i < n; i++) {
    pos.set([at.x, at.y, at.z], i * 3);
    vel.push(new THREE.Vector3().randomDirection().multiplyScalar(2 + Math.random() * 6));
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  const mat = new THREE.PointsMaterial({color, size: 0.45, map: softDot, transparent: true, depthWrite: false,
    blending: THREE.AdditiveBlending});
  const pts = new THREE.Points(geo, mat);
  scene.add(pts);
  let life = 1;
  return {tick(dt) {
    life -= dt * 1.4;
    for (let i = 0; i < n; i++) {
      vel[i].multiplyScalar(0.96);
      pos[i * 3] += vel[i].x * dt;
      pos[i * 3 + 1] += vel[i].y * dt;
      pos[i * 3 + 2] += vel[i].z * dt;
    }
    geo.attributes.position.needsUpdate = true;
    mat.opacity = Math.max(life, 0);
    if (life <= 0) { scene.remove(pts); geo.dispose(); mat.dispose(); return false; }
    return true;
  }};
}

// 0 at the top of the page, 1 at the bottom; and the pointer, -1..1.
export const view = {p: 0, mx: 0, my: 0};
const onScroll = () => {
  const max = document.documentElement.scrollHeight - innerHeight;
  view.p = max > 0 ? Math.min(1, Math.max(0, scrollY / max)) : 0;
};
addEventListener('scroll', onScroll, {passive: true});
addEventListener('resize', onScroll);
addEventListener('pointermove', e => { view.mx = e.clientX / innerWidth * 2 - 1; view.my = e.clientY / innerHeight * 2 - 1; });
onScroll();

// (sections rising into view is done by site.js, so the page works without 3D)
export function reveal() {}

export const lerp = (a, b, t) => a + (b - a) * t;
export const ease = t => t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2;
export const band = (p, a, b) => Math.min(1, Math.max(0, (p - a) / (b - a)));
