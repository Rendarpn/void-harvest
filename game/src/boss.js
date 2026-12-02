// VOID HARVEST — the Void Leviathan: boss of waves 5, 10, 15. Two phases.
var BOSS = {
  name: 'VOID LEVIATHAN',
  sprite: 'boss',
  baseHp: 900,
  speed: 34,
  dmg: 30,
  radius: 270, // P1: matches the 660px display (was 95 @ 230px) so shots/orbit/aura hit the visual head
};

function spawnBoss() {
  var scene = G.scene;
  var hp = Math.round(BOSS.baseHp * (1 + 0.5 * (Math.floor(G.wave / 5) - 1)));
  var sp = scene.add.image(640, 150, BOSS.sprite);
  // P1: Leviathan head 660px on screen, ~52% of frame width (kit v2 SS3),
  // up from 230px (~18% in v1's 25%-of-frame render).
  sp.setDisplaySize(660, 660);
  sp.setDepth(6);
  // P3: kit v1's eyes are HUGE glowing magenta slanted almonds, not small
  // slits. Three layers per eye, all slanted toward the nose (left +22deg,
  // right -22deg) so the Leviathan glares DOWN at the hero: a soft halo,
  // the magenta almond, and a white-hot core. Eye centres measured from
  // boss.png (388x386): left (116,183), right (273,183) -> display offsets
  // at 660px below. faceBoss() repositions the whole stack every tick, so
  // the P2 downward gaze is kept; b.pupils stays the main layer so the
  // existing facing checks still read it. All three layers are destroyed
  // with the boss (destroyBossSprites: killBoss / gameOver / startRun).
  // NOTE: the eyes are drawn with Graphics, NOT the 'glow' texture — a
  // tinted texture multiplies its (cyan) base colour, so a magenta tint
  // rendered BLUE. Graphics fill is the exact colour (true #ff2fd8).
  var pupils = [], eyeCores = [], eyeHalos = [];
  [[-133, -17, 22], [134, -17, -22]].forEach(function (ed) {
    var halo = scene.add.graphics().setDepth(7);
    halo.fillStyle(0xff2fd8, 0.35);
    halo.fillEllipse(0, 0, 210, 140);
    halo.setPosition(sp.x + ed[0], sp.y + ed[1]).setAngle(ed[2]);
    var main = scene.add.graphics().setDepth(7);
    main.fillStyle(0xff2fd8, 0.95);
    main.fillEllipse(0, 0, 128, 84);
    main.setPosition(sp.x + ed[0], sp.y + ed[1]).setAngle(ed[2]);
    var core = scene.add.graphics().setDepth(8);
    core.fillStyle(0xffffff, 0.95);
    core.fillEllipse(0, 0, 64, 36);
    core.setPosition(sp.x + ed[0], sp.y + ed[1]).setAngle(ed[2]);
    eyeHalos.push(halo); pupils.push(main); eyeCores.push(core);
  });
  G.boss = {
    sprite: sp, hp: hp, maxHp: hp, phase: 1, speed: BOSS.speed,
    dmg: BOSS.dmg, radius: BOSS.radius, pupils: pupils, eyeCores: eyeCores, eyeHalos: eyeHalos,
    burstCd: 2.5, summonCd: 5, hitCd: 0, flashT: 0,
    // P3e: eyeScale rescales the gaze offsets when the sprite is staged
    // smaller (SS3: 480px instead of 660) — BOSS_EYES is calibrated for
    // 660. Real play never changes it (stays 1).
    eyeScale: 1,
  };
  G.bossActive = true;
  showToast('BOSS: VOID LEVIATHAN');
  sfxBoss();
  if (G.hud) showBossBar();
}

function damageBoss(dmg, isCrit) {
  var b = G.boss;
  if (!b) return;
  b.hp -= dmg;
  // P1b: same staging rule as damageEnemy — no flash, no auto number
  // while the capture script stages the shot.
  if (!G.staging) {
    b.flashT = 0.05;
    b.sprite.setTint(0xff6a6a); // red flash that keeps the sprite readable, never a white blob
    spawnDamageNumber(b.sprite.x + (Math.random() * 80 - 40), b.sprite.y - b.radius, Math.round(dmg), isCrit);
  }
  if (b.phase === 1 && b.hp <= b.maxHp * 0.5) {
    b.phase = 2;
    b.speed = BOSS.speed * 1.6;
    showToast('LEVIATHAN PHASE 2!');
    burstParticles(b.sprite.x, b.sprite.y, 0xff5a2e, 26);
  }
  if (b.hp <= 0) killBoss();
  if (G.hud) refreshBossBar();
}

function destroyBossSprites(b) {
  if (!b) return;
  if (b.pupils) b.pupils.forEach(function (pu) { pu.destroy(); });
  if (b.eyeCores) b.eyeCores.forEach(function (pu) { pu.destroy(); });
  if (b.eyeHalos) b.eyeHalos.forEach(function (pu) { pu.destroy(); });
  b.sprite.destroy();
}

function killBoss() {
  var b = G.boss;
  if (!b) return;
  burstParticles(b.sprite.x, b.sprite.y, 0xffd24a, 40);
  burstParticles(b.sprite.x, b.sprite.y, 0xb44dff, 30);
  destroyBossSprites(b);
  G.boss = null;
  G.bossActive = false;
  G.bossKilled += 1;
  addScore(500);
  addFeat('BOSS SLAYER');
  gainGold(120);
  // Boss drops a chest and a shower of gems.
  var ch = G.scene.add.image(640, 360, 'chest');
  ch.setDisplaySize(70, 58); ch.setDepth(3);
  G.chests.push({ sprite: ch });
  for (var i = 0; i < 8; i++) {
    var g = G.scene.add.image(640 + (Math.random() * 160 - 80), 360 + (Math.random() * 120 - 60), 'gem');
    g.setDisplaySize(30, 30); g.setDepth(3);
    G.gems.push({ sprite: g, value: 3, vx: 0, vy: 0 });
  }
  if (G.hud) hideBossBar();
  sfxBossDown();
  if (G.bossKilled === 1) {
    // First boss down: offer an Arcana card.
    setTimeout(function () {
      if (G.phase === 'playing') arcanaDraft();
    }, 900);
  }
}

// P2: the Leviathan faces the hero. The head tilts a few degrees toward
// the hero's side (on top of the idle sway), and the gaze pupils shift
// inside the eyes toward the hero — down when the hero is below the head,
// sideways when the hero is off to one side — so the boss reads as
// staring DOWN at the hero instead of out at the camera.
var BOSS_EYES = [{ x: -133, y: -17 }, { x: 134, y: -17 }];
function faceBoss(b) {
  var p = G.player, sp = b.sprite;
  if (!p || !sp || !sp.active) return;
  var dx = p.x - sp.x, dy = p.y - sp.y;
  var tilt = Math.max(-6, Math.min(6, dx * 0.01));
  sp.setAngle(Math.sin(G.time * 1.5) * 3 + tilt);
  if (!b.pupils) return;
  var th = sp.angle * Math.PI / 180, co = Math.cos(th), si = Math.sin(th);
  var gx = Math.max(-12, Math.min(12, dx * 0.04));
  var gy = Math.max(-8, Math.min(18, dy * 0.04));
  // P3: the gaze stack is three layers per eye (halo / magenta almond /
  // white core) — shift all of them by the same gaze offset so the whole
  // eye looks at the hero, not just a slit. P3e: eyeScale rescales the
  // base offsets for a staged smaller sprite (SS3 480px: 480/660).
  var es = b.eyeScale || 1;
  var layers = [b.pupils, b.eyeCores, b.eyeHalos];
  for (var li = 0; li < layers.length; li++) {
    var arr = layers[li];
    if (!arr) continue;
    for (var i = 0; i < 2; i++) {
      var e = BOSS_EYES[i], pu = arr[i];
      if (!pu || !pu.active) continue;
      // P3e: scale the eye layers too — the almond ellipses were sized
      // for the 660px head; on a staged 480px head they must shrink or
      // they overflow the sockets.
      pu.setScale(es);
      pu.setPosition(sp.x + (e.x * es * co - e.y * es * si) + gx, sp.y + (e.x * es * si + e.y * es * co) + gy);
    }
  }
}

// Radial bullet burst + wisp summons, driven from the main loop.
function tickBoss(dt) {
  var b = G.boss;
  if (!b) return;
  if (b.flashT > 0) { b.flashT -= dt; if (b.flashT <= 0) b.sprite.clearTint(); }
  var p = G.player;
  var dx = p.x - b.sprite.x, dy = p.y - b.sprite.y;
  var d = Math.hypot(dx, dy) || 1;
  b.sprite.x += (dx / d) * b.speed * dt;
  b.sprite.y += (dy / d) * b.speed * dt;
  faceBoss(b); // P2: head tilt + gaze pupils track the hero
  b.burstCd -= dt;
  if (b.burstCd <= 0) {
    b.burstCd = b.phase === 2 ? 2.0 : 3.0;
    var n = b.phase === 2 ? 12 : 8;
    for (var i = 0; i < n; i++) {
      var a = (i / n) * Math.PI * 2 + G.time;
      var orb = G.scene.add.image(b.sprite.x, b.sprite.y, 'orb');
      orb.setDisplaySize(26, 26); orb.setDepth(7); orb.setTint(0xff4ad8);
      // P3e: src tags the shooter for the game-over death-cause line.
      G.ebullets.push({ sprite: orb, vx: Math.cos(a) * 150, vy: Math.sin(a) * 150, life: 4, dmg: 12, radius: 11, src: 'VOID LEVIATHAN' });
    }
    sfxStorm();
  }
  if (b.phase === 2) {
    b.summonCd -= dt;
    if (b.summonCd <= 0) {
      b.summonCd = 5;
      for (var j = 0; j < 3; j++) {
        spawnEnemy('wisp', b.sprite.x + (Math.random() * 120 - 60), b.sprite.y + (Math.random() * 120 - 60), false);
      }
      showToast('LEVIATHAN SUMMONS WISPS');
    }
  }
}
