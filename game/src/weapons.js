// VOID HARVEST — 8 auto-fire weapons, 5 levels each. Every weapon fires itself.
var WEAPONS = [
  { id: 'scythe',  name: 'Plasma Scythe', icon: 'icon-scythe', desc: 'Orbiting plasma blades',   baseDmg: 14, cd: 1.1, color: 0x59f7ff, orbit: true,  blades: 2 },
  { id: 'wand',    name: 'Bolt Wand',     icon: 'icon-wand',   desc: 'Bolts at nearest foe',      baseDmg: 12, cd: 0.9, color: 0x7fb4ff, orbit: false },
  { id: 'blaze',   name: 'Blaze Edge',    icon: 'icon-blaze',  desc: 'Fire arc slash',            baseDmg: 20, cd: 1.4, color: 0xff8c2e, orbit: false },
  { id: 'frost',   name: 'Frost Shard',   icon: 'icon-frost',  desc: 'Piercing ice line',         baseDmg: 16, cd: 1.2, color: 0x9fe8ff, orbit: false },
  { id: 'storm',   name: 'Storm Ring',    icon: 'icon-storm',  desc: 'Lightning strikes random foes', baseDmg: 26, cd: 2.2, color: 0xffe14a, orbit: false },
  { id: 'orbit',   name: 'Void Orbit',    icon: 'icon-orbit',  desc: 'Orbiting void orbs',        baseDmg: 10, cd: 1.0, color: 0xc07bff, orbit: true,  blades: 1 },
  { id: 'aura',    name: 'Ember Aura',    icon: 'icon-ember',  desc: 'Burning aura around you',   baseDmg: 8,  cd: 0.5, color: 0xff5a2e, orbit: false, aura: true },
  { id: 'missile', name: 'Missile Swarm', icon: 'icon-missile', desc: 'Homing missiles',          baseDmg: 11, cd: 1.6, color: 0xffd24a, orbit: false },
];

function weaponDef(id) {
  for (var i = 0; i < WEAPONS.length; i++) if (WEAPONS[i].id === id) return WEAPONS[i];
  return WEAPONS[0];
}

function ownedWeapon(id) {
  for (var i = 0; i < G.weapons.length; i++) if (G.weapons[i].id === id) return G.weapons[i];
  return null;
}

function weaponLevel(id) { var w = ownedWeapon(id); return w ? w.level : 0; }

// Damage of one hit, with crit roll. crit = double damage.
function rollDamage(base) {
  var crit = Math.random() < G.crit;
  return { dmg: base * G.dmgMult * (crit ? 2 : 1), crit: crit };
}

function nearestEnemy(x, y, maxDist) {
  var best = null, bd = maxDist || 1e9;
  for (var i = 0; i < G.enemies.length; i++) {
    var e = G.enemies[i];
    if (e.type.id === 'ghost' && e.phaseT % 4 < 1.2) continue; // phased ghost untargetable
    var d = Math.hypot(e.sprite.x - x, e.sprite.y - y);
    if (d < bd) { bd = d; best = e; }
  }
  if (G.bossActive && G.boss) {
    var d2 = Math.hypot(G.boss.sprite.x - x, G.boss.sprite.y - y);
    if (d2 < bd) return { boss: true, sprite: G.boss.sprite };
  }
  return best;
}

function fireShot(spriteKey, x, y, vx, vy, dmg, opts) {
  opts = opts || {};
  var s = G.scene.add.image(x, y, spriteKey);
  s.setDisplaySize(opts.size || 26, opts.size || 26);
  s.setDepth(7);
  if (opts.tint) s.setTint(opts.tint);
  if (opts.angle !== undefined) s.setAngle(opts.angle);
  G.shots.push({
    sprite: s, vx: vx, vy: vy, dmg: dmg, life: opts.life || 1.6,
    pierce: opts.pierce || 0, homing: !!opts.homing, target: opts.target || null,
    radius: (opts.size || 26) / 2 + 6, hitSet: {}, kind: opts.kind || 'bolt',
  });
  G.stats.shotsFired += 1;
}

// One tick of a weapon's auto-fire. Called from the main loop per owned weapon.
function tickWeapon(w, dt) {
  var def = weaponDef(w.id);
  var p = G.player;
  if (!p) return;
  w.cd -= dt;
  if (def.orbit) {
    // Orbiting blades / orbs: angle advances, sprites follow a circle.
    w.angle = (w.angle || 0) + dt * 2.6;
    var n = def.blades + Math.floor((w.level - 1) / 2) + (w.evolved ? 2 : 0);
    if (!w.orbitSprites) w.orbitSprites = [];
    while (w.orbitSprites.length < n) {
      var im = G.scene.add.image(p.x, p.y, w.id === 'orbit' ? 'orb' : 'slash');
      // P1: blades/orbs scale with the bigger hero (was 44 / 30).
      // P3: thicker still (72 / 48) — the hit check is a fixed +30px,
      // so the bigger sprite is purely visual, never a balance change.
      im.setDisplaySize(w.id === 'orbit' ? 48 : 72, w.id === 'orbit' ? 48 : 72);
      im.setDepth(6);
      if (w.id === 'orbit') im.setTint(0xc07bff);
      w.orbitSprites.push(im);
    }
    // P3: kit v1 SS1's orbit ring is HUGE (~40% of frame height) with
    // cyan bolts radiating in every direction. The damage orbit radius
    // below is UNTOUCHED (balance); this is a purely visual energy ring
    // + radiating bolts drawn around the hero. Scythe owns the big cyan
    // ring; the Void Orbit weapon owns a smaller violet ring, so the two
    // read as kit's double concentric ring instead of one doubled ring.
    if (!w.ringFx) {
      w.ringFx = G.scene.add.graphics().setDepth(6);
      w.ringBolts = [];
      if (w.id === 'scythe') {
        for (var rbi = 0; rbi < 6; rbi++) {
          var rbb = G.scene.add.image(p.x, p.y, 'bolt');
          rbb.setDisplaySize(32, 56).setDepth(6).setTint(0x59f7ff).setAlpha(0.9);
          w.ringBolts.push(rbb);
        }
      }
    }
    var ringR = w.id === 'scythe' ? 148 + w.level * 6 : 104 + w.level * 4;
    var ringCol = w.id === 'scythe' ? 0x59f7ff : 0xc07bff;
    w.ringFx.clear();
    w.ringFx.lineStyle(11, ringCol, 0.55);
    w.ringFx.strokeCircle(p.x, p.y, ringR);
    w.ringFx.lineStyle(4, 0x9fe8ff, 0.8);
    w.ringFx.strokeCircle(p.x, p.y, ringR - 9);
    // Rotating bright arc segments so the ring reads as live energy.
    w.ringFx.lineStyle(8, 0xbffbff, 0.9);
    var arc0 = w.angle * 1.4;
    for (var ai = 0; ai < 3; ai++) {
      var sa = arc0 + ai * (Math.PI * 2 / 3);
      w.ringFx.beginPath();
      w.ringFx.arc(p.x, p.y, ringR, sa, sa + 0.9);
      w.ringFx.strokePath();
    }
    for (var bi2 = 0; bi2 < w.ringBolts.length; bi2++) {
      var ba = w.angle + (bi2 / w.ringBolts.length) * Math.PI * 2;
      w.ringBolts[bi2].setPosition(p.x + Math.cos(ba) * (ringR + 26), p.y + Math.sin(ba) * (ringR + 26));
      w.ringBolts[bi2].setAngle(ba * 180 / Math.PI + 90);
      w.ringBolts[bi2].setAlpha(0.7 + 0.3 * Math.sin(G.time * 6 + bi2));
    }
    var radius = 56 + w.level * 4;
    for (var i = 0; i < w.orbitSprites.length; i++) {
      var a = w.angle + (i / w.orbitSprites.length) * Math.PI * 2;
      var ox = p.x + Math.cos(a) * radius, oy = p.y + Math.sin(a) * radius;
      w.orbitSprites[i].setPosition(ox, oy);
      w.orbitSprites[i].setAngle(a * 180 / Math.PI + 90);
      // contact damage, once per 0.35s per enemy
      for (var j = G.enemies.length - 1; j >= 0; j--) {
        var e = G.enemies[j];
        if (e._orbitHit && e._orbitHit > G.time - 0.35) continue;
        if (Math.hypot(e.sprite.x - ox, e.sprite.y - oy) < e.radius + 30) {
          e._orbitHit = G.time;
          var r = rollDamage(def.baseDmg * (1 + 0.25 * (w.level - 1)) * (w.evolved ? 2 : 1));
          damageEnemy(e, r.dmg, r.crit);
        }
      }
      if (G.bossActive && G.boss && Math.hypot(G.boss.sprite.x - ox, G.boss.sprite.y - oy) < G.boss.radius + 30) {
        if (!G.boss._orbitHit || G.boss._orbitHit <= G.time - 0.35) {
          G.boss._orbitHit = G.time;
          var rb = rollDamage(def.baseDmg * (1 + 0.25 * (w.level - 1)) * (w.evolved ? 2 : 1));
          damageBoss(rb.dmg, rb.crit);
        }
      }
    }
    return;
  }
  if (def.aura) {
    // Ember aura: pulsing glow that ticks damage to everything close.
    if (!w.auraSprite) {
      w.auraSprite = G.scene.add.image(p.x, p.y, 'glow');
      w.auraSprite.setTint(0xff5a2e); w.auraSprite.setDepth(2); w.auraSprite.setAlpha(0.35);
    }
    var ar = 90 + w.level * 14;
    w.auraSprite.setPosition(p.x, p.y);
    w.auraSprite.setDisplaySize(ar * 2, ar * 2);
    if (w.cd <= 0) {
      w.cd = def.cd;
      for (var k = G.enemies.length - 1; k >= 0; k--) {
        var ek = G.enemies[k];
        if (Math.hypot(ek.sprite.x - p.x, ek.sprite.y - p.y) < ar + ek.radius) {
          var ra = rollDamage(def.baseDmg * (1 + 0.3 * (w.level - 1)) * (w.evolved ? 2 : 1));
          damageEnemy(ek, ra.dmg, ra.crit);
        }
      }
      if (G.bossActive && G.boss && Math.hypot(G.boss.sprite.x - p.x, G.boss.sprite.y - p.y) < ar + G.boss.radius) {
        var rab = rollDamage(def.baseDmg * (1 + 0.3 * (w.level - 1)) * (w.evolved ? 2 : 1));
        damageBoss(rab.dmg, rab.crit);
      }
    }
    return;
  }
  if (w.cd > 0) return;
  w.cd = def.cd * (1 - 0.04 * (w.level - 1));
  var lvl = w.level, dmg = def.baseDmg * (1 + 0.25 * (lvl - 1)) * (w.evolved ? 2 : 1);
  if (w.id === 'wand') {
    var t = nearestEnemy(p.x, p.y, 520);
    if (!t) { w.cd = 0.25; return; }
    var a = Math.atan2(t.sprite.y - p.y, t.sprite.x - p.x);
    var r1 = rollDamage(dmg);
    fireShot('bolt', p.x, p.y, Math.cos(a) * 520, Math.sin(a) * 520, r1.dmg,
      { size: 30, tint: 0x9fd4ff, angle: a * 180 / Math.PI, kind: 'bolt', crit: r1.crit });
    sfxShoot();
  } else if (w.id === 'blaze') {
    var tb = nearestEnemy(p.x, p.y, 260);
    if (!tb) { w.cd = 0.3; return; }
    var sl = G.scene.add.image(tb.sprite.x, tb.sprite.y, 'slash');
    sl.setDisplaySize(120, 120); sl.setDepth(7); sl.setAngle(Math.random() * 360);
    G.scene.tweens.add({ targets: sl, alpha: 0, scaleX: 1.4, scaleY: 1.4, duration: 220,
      onComplete: function () { this.targets[0].destroy(); } });
    for (var b = G.enemies.length - 1; b >= 0; b--) {
      var eb = G.enemies[b];
      if (Math.hypot(eb.sprite.x - tb.sprite.x, eb.sprite.y - tb.sprite.y) < 110 + eb.radius) {
        var rb2 = rollDamage(dmg);
        damageEnemy(eb, rb2.dmg, rb2.crit);
      }
    }
    if (G.bossActive && G.boss && Math.hypot(G.boss.sprite.x - tb.sprite.x, G.boss.sprite.y - tb.sprite.y) < 110 + G.boss.radius) {
      var rb3 = rollDamage(dmg);
      damageBoss(rb3.dmg, rb3.crit);
    }
    sfxShoot();
  } else if (w.id === 'frost') {
    var tf = nearestEnemy(p.x, p.y, 700);
    if (!tf) { w.cd = 0.25; return; }
    var af = Math.atan2(tf.sprite.y - p.y, tf.sprite.x - p.x);
    var rf = rollDamage(dmg);
    fireShot('gem', p.x, p.y, Math.cos(af) * 640, Math.sin(af) * 640, rf.dmg,
      { size: 34, tint: 0xbfefff, angle: af * 180 / Math.PI, pierce: 2 + lvl, kind: 'frost', life: 1.2 });
    sfxShoot();
  } else if (w.id === 'storm') {
    var hits = 1 + Math.floor(lvl / 2);
    for (var s2 = 0; s2 < hits; s2++) {
      var pool = G.enemies.slice();
      if (G.bossActive && G.boss) pool.push({ boss: true, sprite: G.boss.sprite });
      if (!pool.length) break;
      var victim = pool[Math.floor(Math.random() * pool.length)];
      var bolt = G.scene.add.image(victim.sprite.x, victim.sprite.y - 20, 'bolt');
      bolt.setDisplaySize(54, 90); bolt.setDepth(7); bolt.setTint(0xffe14a);
      G.scene.tweens.add({ targets: bolt, alpha: 0, duration: 260,
        onComplete: function () { this.targets[0].destroy(); } });
      var rs = rollDamage(dmg);
      if (victim.boss) damageBoss(rs.dmg, rs.crit);
      else damageEnemy(victim, rs.dmg, rs.crit);
    }
    sfxStorm();
  } else if (w.id === 'missile') {
    var count = 1 + Math.floor((lvl - 1) / 2);
    for (var m = 0; m < count; m++) {
      var tm = nearestEnemy(p.x, p.y, 640);
      var rm = rollDamage(dmg);
      fireShot('icon-missile', p.x, p.y, (Math.random() - 0.5) * 200, -260 - Math.random() * 80, rm.dmg,
        { size: 30, homing: true, target: tm && !tm.boss ? tm : null, kind: 'missile', life: 2.2 });
    }
    sfxShoot();
  }
}
