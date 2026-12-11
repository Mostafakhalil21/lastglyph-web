// The site's 3D background, "Warp run". On the home page (data-mode="full") the hero ship flies
// at warp speed, enemies come in carrying words, the words get typed and the ship shoots them;
// scrolling swings the camera to the side, then up into the game's own top-down view.
// Inner pages (data-mode="ambient") get the warp streaks and stars only, slower.
import {THREE, stage, model, stars, wordTag, burst, view, reveal, lerp, ease, band, calm, phone} from './common.js';

const canvas = document.getElementById('bg');
const full = canvas.dataset.mode === 'full';
const load = document.getElementById('load');
// Without WebGL (or if anything here breaks) the page keeps a still background instead.
function off(why) {
  document.documentElement.classList.add('no3d');
  if (load) load.style.opacity = 0;
  console.warn('3D background off:', why);
}
let scene, camera, composer;
try {
  ({scene, camera, composer} = stage(canvas, {bloom: 0.95, radius: 0.5, threshold: 0.85, fov: 55, exposure: 0.95, env: 0.35}));
} catch (err) {
  off(err);
  throw err;
}
reveal();

scene.fog = new THREE.Fog(0x05040d, 45, 130);
scene.add(new THREE.AmbientLight(0x5a6cff, 0.3), new THREE.HemisphereLight(0x9fb4ff, 0x220a2a, 1.1));
const key = new THREE.DirectionalLight(0xffffff, 1.3);
key.position.set(3, 6, 4);
scene.add(key);
const under = new THREE.PointLight(0x43e8ff, 14, 12);
under.position.set(0, -2.5, 1);
scene.add(under);
const sky = stars(phone ? 1200 : 2200, 120, 300, 2.2);
scene.add(sky);

// warp streaks: short lines rushing past the camera
const N = phone ? 380 : full ? 700 : 500;
const pos = new Float32Array(N * 6), col = new Float32Array(N * 6), seg = [];
const tints = [[0.3, 1.6, 2], [2, 0.4, 1.7], [1.4, 1.4, 1.6]];
const dim = full ? 1 : 0.55;
for (let i = 0; i < N; i++) {
  const a = Math.random() * Math.PI * 2, r = 3 + Math.random() ** 0.6 * 30;
  seg.push({x: Math.cos(a) * r, y: Math.sin(a) * r * 0.7, z: -Math.random() * 200, len: 2 + Math.random() * 6});
  const t = tints[i % 3];
  col.set([t[0] * dim, t[1] * dim, t[2] * dim, t[0] * 0.1, t[1] * 0.1, t[2] * 0.1], i * 6);
}
const lineGeo = new THREE.BufferGeometry();
lineGeo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
lineGeo.setAttribute('color', new THREE.BufferAttribute(col, 3));
scene.add(new THREE.LineSegments(lineGeo, new THREE.LineBasicMaterial({vertexColors: true, transparent: true,
  blending: THREE.AdditiveBlending, depthWrite: false})));

const WORDS = ['nova', 'glyph', 'comet', 'plasma', 'vortex', 'quasar', 'nebula', 'photon', 'orbit', 'zenith',
  'ember', 'pulsar', 'warp', 'meteor', 'ion', 'flare', 'cosmos', 'rocket', 'stellar', 'void'];
const TYPES = full ? ['drifter', 'runner', 'mini', 'carrier', 'ghost', 'shield'] : [];
let steps = 0;
const step = () => {
  steps++;
  if (!load) return;
  load.style.transform = `scaleX(${0.08 + 0.92 * steps / (TYPES.length + 1)})`;
  if (steps > TYPES.length) load.style.opacity = 0;
};

const ship = new THREE.Group();
scene.add(ship);
if (full) model('hero').then(m => { m.scale.setScalar(3.3 / m.userData.size); ship.add(m); }).catch(err => console.warn('hero model:', err)).finally(step);
else if (load) load.style.opacity = 0;

const enemies = [];
function spawn(e, far = true) {
  e.word = WORDS[Math.floor(Math.random() * WORDS.length)];
  e.typed = 0;
  e.tag.userData.set(e.word, 0);
  e.g.position.set((Math.random() * 2 - 1) * 5.5, -0.6 + Math.random() * 2.6, far ? -48 - Math.random() * 26 : -14 - Math.random() * 30);
  e.speed = 5 + Math.random() * 3;
  e.g.visible = true;
}
TYPES.forEach((t, i) => model(t, 1.8).then(m => {
  const size = t === 'carrier' ? 3.2 : t === 'mini' ? 1.8 : 2.4;
  m.scale.setScalar(size / m.userData.size);
  m.rotation.y = Math.PI;  // nose towards the player
  const g = new THREE.Group();
  g.add(m);
  const tag = wordTag('nova');
  tag.position.y = size * 0.5 + 0.55;
  tag.scale.set(3.2, 0.8, 1);
  g.add(tag);
  scene.add(g);
  const e = {g, tag, ship: m};
  spawn(e, i > 3);
  enemies.push(e);
}).catch(err => console.warn(t + ' model:', err)).finally(step));

// the laser: a thin glowing bar from the nose to the target
const laser = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.06, 1), new THREE.MeshBasicMaterial({color: new THREE.Color(2.4, 0.6, 2.1), transparent: true}));
laser.visible = false;
scene.add(laser);
const bursts = [];
let target = null, typeClock = 0, laserLife = 0;

function pickTarget() {
  let best = null;
  for (const e of enemies) if (e.g.visible && e.g.position.z > -26 && e.g.position.z < 1 && (!best || e.g.position.z > best.g.position.z)) best = e;
  return best;
}

// stop drawing while the tab is hidden; draw a still frame for reduced motion
let running = true;
document.addEventListener('visibilitychange', () => { running = !document.hidden; if (running) { clock.getDelta(); frame(); } });

const clock = new THREE.Clock();
let smooth = 0, mx = 0, my = 0;
const tmp = new THREE.Vector3(), nose = new THREE.Vector3();
const behind = new THREE.Vector3(0, 2.2, 6), side = new THREE.Vector3(7.5, 1.2, 1.5), top = new THREE.Vector3(0, 16, 0.01);
const lookA = new THREE.Vector3(0, -1.2, -8), lookPhone = new THREE.Vector3(0, -1.5, -8), lookB = new THREE.Vector3(0, -0.8, -4), lookC = new THREE.Vector3(0, -1.3, -6);
const upTop = new THREE.Vector3(0, 0, -1);
function frame() {
  if (!running || stopped) return;
  try {
    step3d();
  } catch (err) {
    stopped = true;
    off(err);
    return;
  }
  requestAnimationFrame(frame);
}
let stopped = false;
function step3d() {
  const dt = Math.min(clock.getDelta(), 0.05), t = clock.elapsedTime;
  smooth = lerp(smooth, view.p, calm ? 1 : 0.08);
  mx = lerp(mx, view.mx, 0.05);
  my = lerp(my, view.my, 0.05);
  const p1 = full ? ease(band(smooth, 0, 0.3)) : 0, p2 = full ? ease(band(smooth, 0.3, 0.62)) : 0;
  const wide = camera.aspect > 1.05;
  const pace = calm ? 0.15 : full ? 1 + p1 * 1.4 : 0.55;

  for (let i = 0; i < N; i++) {
    const s = seg[i];
    s.z += 70 * pace * dt;
    if (s.z > 12) s.z -= 212;
    const tail = s.len * (0.6 + pace * 0.6);
    pos.set([s.x, s.y, s.z, s.x, s.y, s.z - tail], i * 6);
  }
  lineGeo.attributes.position.needsUpdate = true;

  if (full) {
    // the ship drifts toward its target and banks
    const sx = (wide ? lerp(1.6, 0, p2) : 0) + (target ? target.g.position.x * 0.12 : 0) + mx * 0.4;
    ship.position.x = lerp(ship.position.x, sx, 0.05);
    ship.position.y = -1.3 + (calm ? 0 : Math.sin(t * 1.4) * 0.12);
    ship.rotation.z = lerp(ship.rotation.z, (ship.position.x - sx) * 1.6 + (calm ? 0 : Math.sin(t * 0.9) * 0.05), 0.08);

    // enemies come in; the nearest one gets typed, then shot
    for (const e of enemies) {
      if (!e.g.visible) continue;
      e.g.position.z += e.speed * pace * dt;
      e.ship.rotation.z = Math.sin(t * 1.3 + e.speed) * 0.2;
      if (e.g.position.z > 6) spawn(e);
    }
    if (!target || !target.g.visible) target = pickTarget();
    typeClock += dt;
    if (target && typeClock > (calm ? 0.4 : 0.11)) {
      typeClock = 0;
      target.typed++;
      target.tag.userData.set(target.word, target.typed);
      if (target.typed >= target.word.length) {
        nose.set(ship.position.x, ship.position.y + 0.1, ship.position.z - 1.4);
        tmp.copy(target.g.position);
        laser.position.copy(nose).add(tmp).multiplyScalar(0.5);
        laser.scale.set(1, 1, nose.distanceTo(tmp));
        laser.lookAt(tmp);
        laserLife = 0.14;
        if (!calm) bursts.push(burst(scene, tmp.clone(), Math.random() < 0.5 ? 0xff5fd2 : 0x43e8ff));
        target.g.visible = false;
        const dead = target;
        setTimeout(() => spawn(dead), 600);
        target = null;
      }
    }
    laserLife -= dt;
    laser.visible = laserLife > 0;
    laser.material.opacity = Math.max(0, laserLife / 0.14);
    for (let i = bursts.length - 1; i >= 0; i--) if (!bursts[i].tick(dt)) bursts.splice(i, 1);
  }

  // camera: behind the ship, then to the side, then straight above like the game
  const cam = behind.clone().lerp(side, p1).lerp(top, p2);
  camera.position.set(cam.x + mx * 0.5, cam.y - my * 0.3, cam.z);
  camera.up.set(0, 1, 0).lerp(upTop, p2).normalize();
  camera.lookAt((wide ? lookA : lookPhone).clone().lerp(lookB, p1).lerp(lookC, p2));
  camera.fov = 55 + (pace - 1) * 8;
  camera.updateProjectionMatrix();
  sky.rotation.z = t * 0.01;
  composer.render(dt);
}
frame();
