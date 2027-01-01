// الروبوت نجمة: سائقة القطار. قطع معدنية على الرأس والصدر والمعصمين، ونجمة تنبض حين تتكلم، ويداها على المقود
import * as THREE from 'three'; import { damp, V3 } from './util.js';
const steel = () => new THREE.MeshStandardMaterial({ color: '#c9d4ee', metalness: .95, roughness: .22, envMapIntensity: 1.7 }), glowM = (r, g, b) => new THREE.MeshBasicMaterial({ color: new THREE.Color(r, g, b) });
const mesh = (g, m, x = 0, y = 0, z = 0) => { const q = new THREE.Mesh(g, m); q.position.set(x, y, z); return q; };
const starGeo = (R, r) => { const s = new THREE.Shape(); for (let i = 0; i < 10; i++) { const a = i / 10 * Math.PI * 2, k = i % 2 ? r : R; s[i ? 'lineTo' : 'moveTo'](Math.sin(a) * k, Math.cos(a) * k); } return new THREE.ExtrudeGeometry(s, { depth: .006, bevelEnabled: true, bevelSize: .003, bevelThickness: .003, bevelSegments: 1 }); };
export function dress(p, env, car, wheelZ) {
  const m = steel(); m.envMap = env; const lit = glowM(.5, 1.7, 2.6), gold = glowM(2.4, 1.7, .6), f = p.fit, W = Math.max(.085, f.w + .004);
  const head = new THREE.Group(), neck = new THREE.Group(), chest = new THREE.Group(), hands = [new THREE.Group(), new THREE.Group()];
  for (const s of [1, -1]) { head.add(mesh(new THREE.CylinderGeometry(.034, .040, .024, 20).rotateZ(Math.PI / 2), m, s * W, f.eyeY - .005, -.012), mesh(new THREE.TorusGeometry(.024, .004, 8, 24).rotateY(Math.PI / 2), lit, s * (W + .013), f.eyeY - .005, -.012), mesh(new THREE.CylinderGeometry(.003, .004, .10, 8), m, s * (W + .004), f.eyeY + .055, -.03), mesh(new THREE.SphereGeometry(.010, 12, 8), gold, s * (W + .004), f.eyeY + .11, -.03)); }
  neck.add(mesh(new THREE.TorusGeometry(.046, .007, 10, 36).rotateX(Math.PI / 2), m, 0, .02, 0), mesh(new THREE.TorusGeometry(.047, .002, 8, 36).rotateX(Math.PI / 2), lit, 0, .032, 0));
  const star = mesh(starGeo(.034, .015), gold, 0, .02, .105); chest.add(star, mesh(new THREE.TorusGeometry(.046, .004, 8, 40), m, 0, .02, .107));
  hands.forEach(h => h.add(mesh(new THREE.TorusGeometry(.028, .007, 10, 30).rotateY(Math.PI / 2), m), mesh(new THREE.TorusGeometry(.030, .002, 8, 30).rotateY(Math.PI / 2), lit)));
  p.body.add(head, neck, chest, ...hands);
  // المقود أمام كرسي القيادة
  const wheel = new THREE.Group(), rim = mesh(new THREE.TorusGeometry(.20, .020, 12, 48), new THREE.MeshStandardMaterial({ color: '#d9a94f', metalness: 1, roughness: .28, envMap: env, envMapIntensity: 1.6 })); wheel.add(rim, mesh(starGeo(.06, .027), gold, 0, 0, -.004)); for (let i = 0; i < 5; i++) { const a = i / 5 * Math.PI * 2, q = mesh(new THREE.CylinderGeometry(.007, .007, .16, 8), m, Math.sin(a) * .12, Math.cos(a) * .12, 0); q.rotation.z = -a; wheel.add(q); }
  const col = mesh(new THREE.CylinderGeometry(.022, .045, .95, 14), m, 0, .48, wheelZ + .07); wheel.position.set(0, .98, wheelZ); wheel.rotation.x = .38; car.add(wheel, col);
  const q = new THREE.Quaternion(), base = new THREE.Euler(), tips = [V3(), V3()]; let turn = 0, t = 0;
  return { wheel, extra: 0, tick(dt, lean, carPos) { t += dt; const show = p.root.visible && p.root.parent != null; head.visible = neck.visible = chest.visible = hands[0].visible = hands[1].visible = show; const drive = show && p.seat?.k === 'captain' && p.sitting && !p.sl;
      turn = damp(turn, Math.max(-.6, Math.min(.6, lean * .5)) + Math.sin(t * .37) * .10 + this.extra, 4, dt); wheel.rotation.set(.38, 0, turn);
      // اليدان على المقود (إحداثيات الجسم)
      if (drive) { p.ik ??= { left: { p: V3(), q: new THREE.Quaternion(), pole: V3(.8, -.6, -.1) }, right: { p: V3(), q: new THREE.Quaternion(), pole: V3(-.8, -.6, -.1) } }; for (const [i, side] of [[0, 'left'], [1, 'right']]) { const s = i ? -1 : 1, a = s * 1.25 - turn, wx = -Math.sin(a) * -.19, wy = Math.cos(a) * .19, k = p.ik[side], c = Math.cos(p.yaw), sn = Math.sin(p.yaw), dx = wx - p.pos.x, dz = wheelZ + wy * Math.sin(.38) - (p.pos.z - carPos); k.p.set((dx * c - dz * sn) / p.scale, (.98 + wy * Math.cos(.38) - p.pos.y) / p.scale, (dx * sn + dz * c) / p.scale - .045); k.q.setFromAxisAngle(tips[i].set(0, 1, 0), i ? Math.PI / 2 : -Math.PI / 2); } } else p.ik = null;
      if (!show) return; p.bone('head', head); p.bone('neck', neck); p.bone('upperChest', chest); p.bone('leftHand', hands[0]); p.bone('rightHand', hands[1]);
      const beat = 1 + (p.talking ? Math.abs(Math.sin(t * 11)) * .45 : Math.max(0, Math.sin(t * 2.1)) * .10); star.scale.setScalar(beat); } };
}
