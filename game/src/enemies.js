// VOID HARVEST — enemy roster (10 types + elite + boss) and the spawn director.
var ENEMY_TYPES = [
  { id: 'blob',     name: 'Void Blob',  sprite: 'blob',     hp: 10, speed: 42, dmg: 10, radius: 39, xp: 1, gold: 1, weight: 10, minWave: 1 },
  { id: 'wisp',     name: 'Wisp',       sprite: 'wisp',     hp: 4,  speed: 120, dmg: 5, radius: 21, xp: 1, gold: 1, weight: 6,  minWave: 1 },
  { id: 'spitter',  name: 'Spitter',    sprite: 'spitter',  hp: 14, speed: 38, dmg: 8, radius: 39, xp: 2, gold: 1, weight: 5,  minWave: 2 },
  { id: 'dasher',   name: 'Dasher',     sprite: 'dasher',   hp: 8,  speed: 70, dmg: 15, radius: 30, xp: 2, gold: 2, weight: 5,  minWave: 2 },
  { id: 'spiker',   name: 'Spiker',     sprite: 'spiker',   hp: 20, speed: 36, dmg: 12, radius: 39, xp: 2, gold: 2, weight: 4,  minWave: 3 },
  { id: 'ghost',    name: 'Ghost',      sprite: 'ghost',    hp: 12, speed: 66, dmg: 10, radius: 33, xp: 2, gold: 2, weight: 4,  minWave: 3 },
  { id: 'charger',  name: 'Charger',    sprite: 'charger',  hp: 16, speed: 55, dmg: 20, radius: 36, xp: 3, gold: 2, weight: 4,  minWave: 4 },
  { id: 'healer',   name: 'Healer',     sprite: 'healer',   hp: 18, speed: 40, dmg: 8, radius: 36, xp: 3, gold: 3, weight: 3,  minWave: 4 },
  { id: 'splitter', name: 'Splitter',   sprite: 'splitter', hp: 22, speed: 44, dmg: 12, radius: 39, xp: 3, gold: 2, weight: 3,  minWave: 5 },
  { id: 'brute',    name: 'Brute',      sprite: 'brute',    hp: 60, speed: 30, dmg: 25, radius: 51, xp: 5, gold: 5, weight: 3,  minWave: 5 },
];

function enemyType(id) {
  for (var i = 0; i < ENEMY_TYPES.length; i++) if (ENEMY_TYPES[i].id === id) return ENEMY_TYPES[i];
  return ENEMY_TYPES[0];
}

function waveHpMult(wave) { return 1 + 0.12 * (wave - 1); }
function waveSpeedMult(wave) { return 1 + 0.03 * (wave - 1); }
function isBossWave(wave) { return wave % 5 === 0; }

// Spawn interval shrinks as waves rise; boss waves spawn fewer grunts.
function spawnInterval(wave) {
  var base = Math.max(0.35, 1.15 - wave * 0.07);
  return isBossWave(wave) ? base * 2.2 : base;
}

function pickSpawnType(wave) {
  var pool = [], total = 0, i, t;
  for (i = 0; i < ENEMY_TYPES.length; i++) {
    t = ENEMY_TYPES[i];
    if (t.minWave > wave) continue;
    var w = t.weight * (wave >= 6 && (t.id === 'brute' || t.id === 'charger') ? 1.6 : 1);
    pool.push([t, w]); total += w;
  }
  var r = Math.random() * total;
  for (i = 0; i < pool.length; i++) {
    r -= pool[i][1];
    if (r <= 0) return pool[i][0];
  }
  return pool[pool.length - 1][0];
}

function spawnEdgePoint() {
  var scene = G.scene, m = 30;
  var side = Math.floor(Math.random() * 4);
  if (side === 0) return { x: -m + Math.random() * 60, y: 130 + Math.random() * 480 };
  if (side === 1) return { x: 1280 + m - Math.random() * 60, y: 130 + Math.random() * 480 };
  if (side === 2) return { x: 40 + Math.random() * 1200, y: 120 - Math.random() * 30 };
  return { x: 40 + Math.random() * 1200, y: 620 + Math.random() * 30 };
}

function spawnEnemy(typeId, x, y, elite) {
  var t = enemyType(typeId);
  var hp = Math.round(t.hp * waveHpMult(G.wave) * (elite ? 5 : 1));
  var sp = G.scene.add.image(x, y, t.sprite);
  var size = t.radius * 2 * (elite ? 1.35 : 1);
  sp.setDisplaySize(size, size);
  sp.setDepth(5);
  if (t.id === 'ghost') sp.setTint(0xc5d2ff); // keep the ghost readable, never a white blob
  var crown = null;
  if (elite) {
    crown = G.scene.add.image(x, y - t.radius - 8, 'crown');
    crown.setDisplaySize(40, 30); crown.setDepth(6);
  }
  var e = {
    type: t, sprite: sp, crown: crown, elite: !!elite,
    // P3c: the display size faceEnemy restores after a texture swap
    // (Phaser keeps the scale, so a differently-sized frame would
    // otherwise render at the wrong size).
    dispSize: size, _faceTex: t.sprite,
    uid: (G._uid = (G._uid || 0) + 1),
    hp: hp, maxHp: hp, speed: t.speed * waveSpeedMult(G.wave),
    dmg: t.dmg, radius: t.radius * (elite ? 1.35 : 1),
    hitCd: 0, shootCd: 1 + Math.random() * 2, dashCd: 2 + Math.random() * 2,
    dashing: 0, chargeState: 0, chargeCd: 3 + Math.random() * 2,
    phaseT: Math.random() * 4, healT: 0, flashT: 0, vx: 0, vy: 0,
  };
  G.enemies.push(e);
  return e;
}

function killEnemy(e, awardScore) {
  var idx = G.enemies.indexOf(e);
  if (idx < 0) return;
  G.enemies.splice(idx, 1);
  if (e.crown) e.crown.destroy();
  var x = e.sprite.x, y = e.sprite.y;
  burstParticles(x, y, e.elite ? 0xffd24a : 0xb44dff, e.elite ? 14 : 7);
  e.sprite.destroy();
  if (e.type.id === 'splitter') {
    for (var i = 0; i < 2; i++) {
      var m = spawnEnemy('blob', x + (Math.random() * 40 - 20), y + (Math.random() * 40 - 20), false);
      m.hp = 5; m.maxHp = 5; m.sprite.setDisplaySize(40, 40); m.radius = 20; m.dispSize = 40;
    }
  }
  dropLoot(x, y, e);
  if (awardScore === false) return;
  G.kills += 1;
  if (G.kills === 1) addFeat('FIRST BLOOD');
  G.combo = Math.min(18, G.combo + 1);
  G.comboTimer = G.comboWindow;
  if (G.combo > G.bestCombo) G.bestCombo = G.combo;
  if (G.combo >= 10) addFeat('COMBO x10');
  // A 12-kill combo ignites the VOID SURGE (surge.js); while it burns,
  // every kill pays the surge multiplier on top of the combo multiplier.
  surgeOnKill();
  var mult = Math.min(G.combo, 18);
  addScore((10 * mult + (e.elite ? 100 : 0)) * surgeMult());
  if (G.hud) refreshTopHUD();
}

function dropLoot(x, y, e) {
  var gems = e.elite ? 3 : 1;
  for (var i = 0; i < gems; i++) {
    var g = G.scene.add.image(x + (Math.random() * 36 - 18), y + (Math.random() * 36 - 18), 'gem');
    g.setDisplaySize(30, 30); g.setDepth(3);
    G.gems.push({ sprite: g, value: e.type.xp, vx: 0, vy: 0 });
  }
  var coins = e.elite ? 5 : (Math.random() < 0.45 ? 1 : 0);
  for (var j = 0; j < coins; j++) {
    var c = G.scene.add.image(x + (Math.random() * 44 - 22), y + (Math.random() * 44 - 22), 'coin');
    c.setDisplaySize(26, 26); c.setDepth(3);
    G.coins.push({ sprite: c, value: e.type.gold, vx: 0, vy: 0 });
  }
  if (e.elite) {
    var ch = G.scene.add.image(x, y, 'chest');
    ch.setDisplaySize(60, 48); ch.setDepth(3);
    G.chests.push({ sprite: ch });
  }
}

function damageEnemy(e, dmg, isCrit) {
  e.hp -= dmg;
  // P1b: staging kills the white hit-flash AT THE SOURCE. Clearing the
  // tint once per shot could not hold: auto-fire weapons re-hit and
  // re-flash within the 0.08s window, so a still always caught some enemy
  // mid-flash (SS1 white brute blob, SS3 white spitter starburst).
  // While staging, hits still deal damage and kill — only the flash and
  // the auto damage number are suppressed (the capture script adds its
  // own persistent numbers). Normal play is untouched (staging false).
  if (!G.staging) {
    e.flashT = 0.08;
    e.sprite.setTintFill(0xffffff);
    spawnDamageNumber(e.sprite.x, e.sprite.y - e.radius, Math.round(dmg), isCrit);
  }
  if (e.hp <= 0) killEnemy(e, true);
}

function burstParticles(x, y, color, n) {
  var scene = G.scene;
  for (var i = 0; i < n; i++) {
    var p = scene.add.image(x, y, 'glow');
    p.setDisplaySize(10 + Math.random() * 10, 10 + Math.random() * 10);
    p.setTint(color); p.setDepth(8);
    var a = Math.random() * Math.PI * 2, sp = 60 + Math.random() * 140;
    scene.tweens.add({
      targets: p, x: x + Math.cos(a) * sp * 0.35, y: y + Math.sin(a) * sp * 0.35,
      alpha: 0, scaleX: 0.2, scaleY: 0.2, duration: 320 + Math.random() * 200,
      onComplete: function () { this.targets[0].destroy(); },
    });
  }
}
