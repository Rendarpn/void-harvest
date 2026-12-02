// VOID HARVEST — run state. One global object; every other file reads/writes G.
// Hero display size 124x156. The four directional textures have different
// frame sizes (down 273x370, up 317x388, left 363x341, right 369x341) and
// Phaser keeps the scale on setTexture, so updateHeroFacing() re-applies
// this size on every texture change or the hero would render at a different
// size facing right or up.
var HERO_DISPLAY_W = 124, HERO_DISPLAY_H = 156;
// Hero collision radius, matching the 124px-wide hero display. Used for
// contact, bullets and pickups. Scaled with the visual on purpose: a smaller
// radius would let the hero's body visually overlap foes before contact registered.
var PLAYER_RADIUS = 52;

var G = {
  phase: 'title', // title | playing | draft | gameover | paused
  score: 0, gold: 0, goldEarned: 0, kills: 0,
  wave: 1, waveTime: 45, waveLength: 45, intermission: 0,
  time: 0, level: 1, xp: 0, xpNeed: 100,
  hp: 100, maxHp: 100,
  combo: 0, comboTimer: 0, bestCombo: 0,
  // VOID SURGE overdrive (surge.js): burning flag, seconds left, level
  // (1 pays x2, 2 pays x3), surges lit this run. resetRun clears all four.
  surgeActive: false, surgeTimer: 0, surgeLevel: 0, surgesThisRun: 0,
  evolutions: 0, arcana: null, arcanaName: 'NONE',
  feats: [], muted: false, rerollCost: 50, rerollsThisDraft: 0,
  weapons: [],   // { id, level, evolved, cd }
  passives: [],  // { id, level }
  enemies: [], shots: [], gems: [], coins: [], chests: [], ebullets: [],
  boss: null, bossActive: false, bossKilled: 0,
  spawnTimer: 0, eliteTimer: 0, shake: 0,
  // Staging flag: set only by the screenshot capture script (via
  // VH_DEBUG.setStaging). While true, hit-flashes and auto damage numbers
  // are suppressed so a still frame never catches an enemy mid white-flash
  // (a white-flashing brute/spitter reads as a broken white blob/starburst).
  // Normal gameplay never sets this; default false.
  staging: false,
  // Name of whatever dealt the killing blow ('VOID LEVIATHAN',
  // 'ELITE BRUTE', 'SPITTER', ...), shown on the game-over screen as
  // "SLAIN BY ...". Set by hurtPlayer from its source argument; a fresh
  // run clears it. Null = no death yet this run.
  lastKiller: null,
  // Facing: faceLock is capture-only (VH_DEBUG.setFaceLock), like
  // staging — a fresh run clears it. aimTarget/aimDist are the runtime
  // aim stickiness: the hero keeps facing the current attack target until
  // another foe gets clearly closer, so the sprite never flickers.
  faceLock: null, aimTarget: null, aimDist: 0,
  player: null, playerVx: 0, playerVy: 0, facing: 'down',
  scene: null, hud: null, draft: null, best: 0,
  moveSpeed: 210, magnet: 100, xpMult: 1, goldMult: 1, crit: 0.05,
  dmgMult: 1, comboWindow: 3,
  stats: { shotsFired: 0, chestsOpened: 0 },
};

function rankFor(score) {
  if (score >= 50000) return 'LEGEND';
  if (score >= 30000) return 'MASTER';
  if (score >= 15000) return 'EXPERT';
  if (score >= 5000) return 'HUNTER';
  return 'ROOKIE';
}

function fmtTime(sec) {
  sec = Math.max(0, Math.floor(sec));
  var m = Math.floor(sec / 60), s = sec % 60;
  return (m < 10 ? '0' : '') + m + ':' + (s < 10 ? '0' : '') + s;
}

function addFeat(name) {
  if (G.feats.indexOf(name) >= 0) return;
  G.feats.push(name);
  if (G.hud) showToast('FEAT: ' + name);
}

function addScore(n) {
  G.score += Math.round(n);
  if (G.hud) refreshTopHUD();
}

function gainGold(n) {
  // Surge pays on top of the crown multiplier: a burning surge doubles
  // (level 1) or triples (level 2) every coin picked up.
  n = Math.round(n * G.goldMult * surgeMult());
  G.gold += n; G.goldEarned += n;
  if (G.gold >= 1000) addFeat('GOLD RUSH');
  if (G.hud) refreshTopHUD();
}

function gainXp(n) {
  // Surge pays on top of the tome multiplier, same as gold.
  G.xp += Math.round(n * G.xpMult * surgeMult());
  while (G.xp >= G.xpNeed) {
    G.xp -= G.xpNeed;
    G.level += 1;
    G.xpNeed = 100 * G.level;
    queueLevelUp();
  }
  if (G.hud) refreshXpBar();
}

function queueLevelUp() {
  G.pendingDrafts = (G.pendingDrafts || 0) + 1;
}

function heartsShown() {
  return Math.max(0, Math.ceil(G.hp / (G.maxHp / 3)));
}

function resetRun() {
  var keepBest = G.best;
  G.score = 0; G.gold = 0; G.goldEarned = 0; G.kills = 0;
  G.wave = 1; G.waveTime = G.waveLength; G.intermission = 0;
  G.time = 0; G.level = 1; G.xp = 0; G.xpNeed = 100;
  G.maxHp = 100; G.hp = 100;
  G.combo = 0; G.comboTimer = 0; G.bestCombo = 0;
  G.surgeActive = false; G.surgeTimer = 0; G.surgeLevel = 0; G.surgesThisRun = 0;
  clearSurge(); // a fresh run never inherits the old run's wash, ring or counter
  G.evolutions = 0; G.arcana = null; G.arcanaName = 'NONE';
  G.feats = []; G.rerollCost = 50; G.rerollsThisDraft = 0;
  G.weapons = [{ id: 'scythe', level: 1, evolved: false, cd: 0, angle: 0 }];
  G.passives = [];
  G.enemies = []; G.shots = []; G.gems = []; G.coins = [];
  G.chests = []; G.ebullets = [];
  G.boss = null; G.bossActive = false; G.bossKilled = 0;
  G.spawnTimer = 0; G.eliteTimer = 0; G.pendingDrafts = 0;
  G.staging = false; // a fresh run is never staged (capture sets it per page)
  G.faceLock = null; G.aimTarget = null; G.aimDist = 0;
  G.lastKiller = null; // P3e: the death-cause line resets with the run
  G.moveSpeed = 210; G.magnet = 100; G.xpMult = 1; G.goldMult = 1;
  G.crit = 0.05; G.dmgMult = 1; G.comboWindow = 3;
  G.stats = { shotsFired: 0, chestsOpened: 0 };
  G.best = keepBest;
  G.phase = 'playing';
}
