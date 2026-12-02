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

// P3b: tapered energy-arc ribbon. Kit v1 SS1's orbit is a sweeping
// CRESCENT with pointed ends, not a closed ring — the P3 double
// concentric circle read as a plain target ("kayak lingkaran"). A ribbon
// is a polygon: outer/inner edge points along the sweep with a
// half-width profile that is fat mid-arc and pinches to a point at both
// ends, so the trail reads as a scythe slash, never a circle. Two passes
// per arc (wide faint glow + narrow bright core) give the feathered edge.
function drawArcRibbon(gfx, cx, cy, r, a0, a1, wMax, color, alpha, rDrift) {
  var N = 24;
  rDrift = rDrift || 0;
  gfx.fillStyle(color, alpha);
  gfx.beginPath();
  for (var i = 0; i <= N; i++) {
    var t = i / N;
    var a = a0 + (a1 - a0) * t;
    // Spiral drift: the radius grows along the sweep, so the trail reads
    // as a vortex/slash spiralling outward, never as a ring segment.
    var rr = r + rDrift * (t - 0.5);
    var hw = (wMax / 2) * Math.pow(Math.sin(Math.PI * t), 0.75);
    var x = cx + Math.cos(a) * (rr + hw), y = cy + Math.sin(a) * (rr + hw);
    if (i === 0) gfx.moveTo(x, y); else gfx.lineTo(x, y);
  }
  for (var j = N; j >= 0; j--) {
    var t2 = j / N;
    var a2 = a0 + (a1 - a0) * t2;
    var rr2 = r + rDrift * (t2 - 0.5);
    var hw2 = (wMax / 2) * Math.pow(Math.sin(Math.PI * t2), 0.75);
    gfx.lineTo(cx + Math.cos(a2) * (rr2 - hw2), cy + Math.sin(a2) * (rr2 - hw2));
  }
  gfx.closePath();
  gfx.fillPath();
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
    // P3b: kit v1 SS1's orbit is a sweeping CRESCENT (~40% of frame
    // height) with cyan streaks radiating in every direction. The P3
    // double concentric FULL CIRCLE read as a plain target/hula-hoop
    // ("kayak lingkaran"), so there are NO full circles here anymore:
    // 2-3 tapered energy arcs, each far under 360deg, clustered in one
    // ~195deg sweep so a big clear gap remains and the trail reads as a
    // scythe slash / vortex, never a ring. Scythe owns the big cyan arcs;
    // the Void Orbit weapon owns smaller violet arcs at a different phase.
    // The damage orbit radius below is UNTOUCHED (balance); this is
    // purely visual. Radiating bolts + spark dots ride the arcs.
    if (!w.ringFx) {
      w.ringFx = G.scene.add.graphics().setDepth(6);
      w.ringBolts = [];
      w.arcSparks = [];
      if (w.id === 'scythe') {
        for (var rbi = 0; rbi < 6; rbi++) {
          var rbb = G.scene.add.image(p.x, p.y, 'bolt');
          rbb.setDisplaySize(32, 56).setDepth(6).setTint(0x59f7ff).setAlpha(0.9);
          w.ringBolts.push(rbb);
        }
        for (var spi = 0; spi < 3; spi++) {
          var sp = G.scene.add.image(p.x, p.y, 'glow');
          sp.setDisplaySize(22, 22).setDepth(6).setTint(0x59f7ff).setAlpha(0.8);
          w.arcSparks.push(sp);
        }
      } else {
        for (var spi2 = 0; spi2 < 2; spi2++) {
          var sp2 = G.scene.add.image(p.x, p.y, 'glow');
          sp2.setDisplaySize(16, 16).setDepth(6).setTint(0xc07bff).setAlpha(0.8);
          w.arcSparks.push(sp2);
        }
      }
    }
    // P3d: arc radii scale with the bigger hero (x1.24: scythe 148->183,
    // orbit 104->129) so the crescent keeps the same proportion around
    // the 124x156 hero — arcs still arc, never a full ring.
    var ringR = w.id === 'scythe' ? 183 + w.level * 7 : 129 + w.level * 5;
    var base = w.angle;
    w.ringFx.clear();
    if (w.id === 'scythe') {
      // Main arc: 149deg sweep, spiralling outward (+26px over the sweep).
      // Inner arc: 115deg, tucked inside the main sweep. Outer arc: 86deg,
      // leading the sweep. Union -0.9..2.5 rad = 195deg; the remaining
      // 165deg is empty sky.
      // P3e: dimmed ~0.7x — at 300px the P3d arcs read as a bright neon
      // ring around the hero and stole the cover from him. Still clearly
      // visible energy, no longer the brightest thing in the frame.
      drawArcRibbon(w.ringFx, p.x, p.y, ringR, base - 0.4, base + 2.2, 34, 0x59f7ff, 0.14, 26);
      drawArcRibbon(w.ringFx, p.x, p.y, ringR, base - 0.4, base + 2.2, 15, 0xbffbff, 0.60, 26);
      drawArcRibbon(w.ringFx, p.x, p.y, ringR - 24, base + 0.5, base + 2.5, 22, 0x59f7ff, 0.11, 14);
      drawArcRibbon(w.ringFx, p.x, p.y, ringR - 24, base + 0.5, base + 2.5, 9, 0x9fe8ff, 0.50, 14);
      drawArcRibbon(w.ringFx, p.x, p.y, ringR + 22, base - 0.9, base + 0.6, 16, 0x59f7ff, 0.10, 10);
      drawArcRibbon(w.ringFx, p.x, p.y, ringR + 22, base - 0.9, base + 0.6, 7, 0xbffbff, 0.38, 10);
      var sparkA = [base + 0.3, base + 1.2, base + 2.1];
      for (var si = 0; si < w.arcSparks.length; si++) {
        w.arcSparks[si].setPosition(p.x + Math.cos(sparkA[si]) * ringR, p.y + Math.sin(sparkA[si]) * ringR);
        w.arcSparks[si].setAlpha(0.5 + 0.4 * Math.sin(G.time * 7 + si * 2.1));
      }
    } else {
      // Void Orbit: one faint violet arc (120deg) + a smaller echo arc.
      // Phased only +0.6 rad from the scythe sweep — NOT +2.4, which put
      // the violet arc inside the scythe's empty gap and let the two
      // weapons jointly re-draw a near-full circle. Both weapons now
      // share the SAME ~150deg gap, so the union still reads as a
      // crescent, never a ring.
      var ob = w.angle + 0.6;
      // P3e: dimmed ~0.7x like the scythe arcs (see above).
      drawArcRibbon(w.ringFx, p.x, p.y, ringR, ob, ob + 2.1, 20, 0xc07bff, 0.13, 14);
      drawArcRibbon(w.ringFx, p.x, p.y, ringR, ob, ob + 2.1, 9, 0xe0b3ff, 0.50, 14);
      drawArcRibbon(w.ringFx, p.x, p.y, ringR - 15, ob + 0.4, ob + 1.5, 12, 0xc07bff, 0.10, 8);
      drawArcRibbon(w.ringFx, p.x, p.y, ringR - 15, ob + 0.4, ob + 1.5, 5, 0xe0b3ff, 0.36, 8);
      var sparkB = [ob + 0.5, ob + 1.6];
      for (var si2 = 0; si2 < w.arcSparks.length; si2++) {
        w.arcSparks[si2].setPosition(p.x + Math.cos(sparkB[si2]) * ringR, p.y + Math.sin(sparkB[si2]) * ringR);
        w.arcSparks[si2].setAlpha(0.5 + 0.4 * Math.sin(G.time * 7 + si2 * 2.4));
      }
    }
    // P3e: the 6 bolts used to sit at equal 60deg steps on ONE circle
    // (ringR+32) — at 300px they read as a dotted ring around the hero,
    // the same "cincin" complaint as the arcs. Now each bolt has a fixed
    // radial offset + angle jitter, so the six never form a neat circle.
    var BOLT_DR = [0, 38, -18, 52, 12, -30];
    var BOLT_DA = [0, 0.22, -0.18, 0.35, -0.28, 0.12];
    for (var bi2 = 0; bi2 < w.ringBolts.length; bi2++) {
      var ba = w.angle + (bi2 / w.ringBolts.length) * Math.PI * 2 + BOLT_DA[bi2];
      var br = ringR + 32 + BOLT_DR[bi2];
      w.ringBolts[bi2].setPosition(p.x + Math.cos(ba) * br, p.y + Math.sin(ba) * br);
      w.ringBolts[bi2].setAngle(ba * 180 / Math.PI + 90);
      w.ringBolts[bi2].setAlpha(0.7 + 0.3 * Math.sin(G.time * 6 + bi2));
    }
    // P3d: blade orbit radius scales with the hero (x1.24: 56->70) so the
    // blades still circle just outside the hero's body instead of being
    // swallowed by the 124x156 sprite. Damage check (+30px) untouched.
    var radius = 70 + w.level * 5;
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
