// VOID HARVEST — bootstrap only: Phaser config, asset preload, scene wiring.
var VH_CONFIG = {
  type: Phaser.AUTO,
  parent: 'game',
  width: 1280,
  height: 720,
  backgroundColor: '#12081f',
  scene: {
    preload: preloadAssets,
    create: createGame,
    update: update,
  },
};

function preloadAssets() {
  var assets = [
    'arena', 'hero-down', 'hero-up', 'hero-left', 'hero-right',
    'blob', 'spitter', 'dasher', 'brute', 'spiker', 'ghost', 'charger',
    'healer', 'splitter', 'wisp', 'elite', 'boss',
    // True side profiles + face-shifted ball variants (see faceEnemy).
    'brute-left', 'brute-right', 'charger-left', 'charger-right',
    'healer-left', 'healer-right', 'spitter-face', 'spiker-face',
    'blob-left', 'blob-right', 'ghost-left', 'ghost-right',
    'gem', 'coin', 'chest', 'glow', 'slash', 'bolt', 'orb', 'crown', 'bar',
    'icon-scythe', 'icon-wand', 'icon-blaze', 'icon-frost', 'icon-storm',
    'icon-orbit', 'icon-ember', 'icon-missile', 'icon-heart', 'icon-boots',
    'icon-magnet', 'icon-tome', 'icon-clover', 'icon-moon', 'icon-sun',
    'icon-star', 'cardframe',
  ];
  for (var i = 0; i < assets.length; i++) {
    this.load.image(assets[i], 'assets/' + assets[i] + '.png');
  }
}

function createGame() {
  G.scene = this;
  try {
    G.best = parseInt(localStorage.getItem('void-harvest-best') || '0', 10) || 0;
  } catch (e) { G.best = 0; }
  // The arena texture is drawn 1.5x upscaled (1920x1080) so its grid
  // cells render ~135px, and the camera stays at zoom 1, which keeps
  // every HUD/title/draft/game-over object exactly screen-fixed.
  this.add.image(640, 360, 'arena').setDisplaySize(1920, 1080).setDepth(0);
  // The baked-in cyan grid reads as graph paper, so the arena is darkened
  // at runtime (depth 1, under every sprite: gems are depth 3, enemies 5):
  // a dark overlay kills the grid's brightness while the purple texture
  // still shows through, and deterministic dark blobs add the mottled
  // void-floor variation. Pure runtime code, no asset edit.
  // The floor is lifted in the asset itself (brighter base, dimmed grid
  // lines), so the runtime overlay only finishes the grid off: alpha 0.42,
  // dark purple (0x1a0a30) so the floor reads purple, not black.
  G.arenaShade = this.add.rectangle(640, 360, 1920, 1080, 0x1a0a30).setAlpha(0.42).setDepth(1);
  var mot = this.add.graphics().setDepth(1);
  var blobs = [
    [180, 220, 300, 170], [520, 540, 340, 190], [900, 180, 300, 150],
    [1140, 480, 340, 200], [640, 340, 380, 210], [300, 620, 260, 130],
    [1010, 650, 280, 140], [760, 80, 320, 120],
    [80, 90, 280, 150], [1200, 90, 280, 150], [80, 640, 280, 150], [1200, 640, 280, 150],
  ];
  for (var bi = 0; bi < blobs.length; bi++) {
    mot.fillStyle(0x05030a, 0.22);
    mot.fillEllipse(blobs[bi][0], blobs[bi][1], blobs[bi][2], blobs[bi][3]);
  }
  var pblobs = [[420, 140, 220, 120], [1080, 300, 240, 130], [220, 440, 200, 120], [840, 580, 260, 130]];
  for (var pb = 0; pb < pblobs.length; pb++) {
    mot.fillStyle(0x241040, 0.10);
    mot.fillEllipse(pblobs[pb][0], pblobs[pb][1], pblobs[pb][2], pblobs[pb][3]);
  }
  // P3d: hero 124x156 world -> 124x156 on screen, ~21.7% of frame height
  // (kit v2 SS1), up from 100x126 (P1) — Rendi 2 Dec 12:03: the hero
  // read too small next to the ~102px brutes. PLAYER_RADIUS in state.js
  // and the orbit radii in weapons.js scale with it (x1.24).
  G.player = this.add.image(640, 380, 'hero-down').setDisplaySize(HERO_DISPLAY_W, HERO_DISPLAY_H).setDepth(10);
  G.player.setVisible(false);
  buildHUD();
  bindInput();
  buildTitle();
  G.phase = 'title';
}

window.addEventListener('load', function () {
  new Phaser.Game(VH_CONFIG);
});

// ---- deterministic debug hooks for screenshots + playtests ----
window.VH_DEBUG = {
  state: function () {
    return {
      phase: G.phase, score: G.score, gold: G.gold, goldEarned: G.goldEarned,
      kills: G.kills, pendingDrafts: G.pendingDrafts || 0,
      wave: G.wave, time: G.time, level: G.level, xp: G.xp, xpNeed: G.xpNeed,
      hp: G.hp, maxHp: G.maxHp, combo: G.combo, bestCombo: G.bestCombo,
      enemies: G.enemies.length, weapons: G.weapons.map(function (w) { return w.id + ':Lv' + w.level + (w.evolved ? ':EVO' : ''); }),
      staging: !!G.staging, facing: G.facing, faceLock: G.faceLock,
      aimTarget: G.aimTarget ? (G.aimTarget === G.boss ? 'boss' : (G.aimTarget.type ? G.aimTarget.type.id : '?')) : null,
      passives: G.passives.map(function (p) { return p.id + ':Lv' + p.level; }),
      feats: G.feats, arcana: G.arcanaName, bossActive: G.bossActive,
      bossHp: G.boss ? G.boss.hp : null, evolutions: G.evolutions,
      surgeActive: G.surgeActive, surgeLevel: G.surgeLevel,
      surgeTimer: G.surgeTimer, surgesThisRun: G.surgesThisRun,
    };
  },
  start: function () { startRun(); },
  tp: function (x, y) { if (G.player) G.player.setPosition(x, y); },
  setStats: function (o) {
    if (o.score !== undefined) G.score = o.score;
    if (o.gold !== undefined) G.gold = o.gold;
    if (o.kills !== undefined) G.kills = o.kills;
    if (o.time !== undefined) G.time = o.time;
    if (o.wave !== undefined) { G.wave = o.wave; G.waveTime = 45; }
    if (o.xp !== undefined) G.xp = o.xp;
    if (o.xpNeed !== undefined) G.xpNeed = o.xpNeed;
    if (o.level !== undefined) G.level = o.level;
    if (o.hp !== undefined) G.hp = o.hp;
    if (o.combo !== undefined) { G.combo = o.combo; G.comboTimer = 3; if (o.combo > G.bestCombo) G.bestCombo = o.combo; }
    if (o.bestCombo !== undefined) G.bestCombo = o.bestCombo;
    if (o.weapons) G.weapons = o.weapons;
    if (o.passives) G.passives = o.passives;
    if (o.feats) G.feats = o.feats;
    if (o.arcana) { G.arcana = o.arcana; G.arcanaName = o.arcana.toUpperCase(); }
    if (o.evolutions !== undefined) G.evolutions = o.evolutions;
    if (o.goldEarned !== undefined) G.goldEarned = o.goldEarned;
    recomputeStats();
    if (G.hud) { refreshTopHUD(); refreshXpBar(); refreshSlots(); }
  },
  setWave: function (n) { startWave(n); },
  spawnBoss: function () { if (!G.bossActive) spawnBoss(); },
  spawnEnemies: function (typeId, n) {
    for (var i = 0; i < n; i++) {
      var pt = spawnEdgePoint();
      spawnEnemy(typeId, 200 + Math.random() * 880, 180 + Math.random() * 380, false);
    }
  },
  forceDraft: function () { G.pendingDrafts = 1; maybeOpenDraft(); },
  // P1b: staging switch, capture-script only. True suppresses hit-flashes
  // + auto damage numbers (see damageEnemy/damageBoss); false is normal
  // play. resetRun() clears it on every fresh run.
  setStaging: function (v) { G.staging = !!v; },
  // P2: capture-only hero facing override ('up'|'down'|'left'|'right'|null).
  // The runtime aim logic (nearest foe) already picks the direction; the
  // lock only pins it for a staged shot so the frame is deterministic.
  // resetRun() clears it on every fresh run; normal play never sets it.
  setFaceLock: function (dir) { G.faceLock = dir || null; },
  forceArcana: function () { arcanaDraft(); },
  // P3e: optional killer name — the SS4 staging passes 'VOID LEVIATHAN'
  // so the game-over screen can show the real cause of death; real play
  // passes it through hurtPlayer's source (enemy / bullet src).
  forceGameOver: function (src) { G.hp = 1; hurtPlayer(999, 640, 380, src || null); },
  killAll: function () { while (G.enemies.length) killEnemy(G.enemies[0], true); },
  // Light the VOID SURGE on demand (capture + playtest): level 1 pays x2,
  // level 2 pays x3. Quiet mode skips the centre flash and the toast.
  triggerSurge: function (level, quiet) { triggerSurge(level || 1, !!quiet); },
};
