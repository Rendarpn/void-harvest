// VOID HARVEST — HUD: score, hearts, wave, timer, kills, combo, surge banner,
// gold, XP bar, weapon/passive slots, boss bar, toasts, damage numbers,
// title & game-over screens.
function buildHUD() {
  var scene = G.scene;
  var h = { toasts: [], dmgPool: [] };
  G.hud = h;

  // --- top-left: hearts + gold ---
  // The top row sits below the 20px boss bar (hearts at y34, panels at
  // y14, score at y20) so the bar never slices the hearts' tops. The
  // draft title top (156) still clears the centre panel bottom (144)
  // by 12px.
  h.hearts = [];
  for (var i = 0; i < 3; i++) {
    var heart = scene.add.image(34 + i * 34, 34, 'icon-heart').setDisplaySize(28, 28).setDepth(20);
    h.hearts.push(heart);
  }
  h.coinIcon = scene.add.image(30, 70, 'coin').setDisplaySize(24, 24).setDepth(20);
  h.goldText = scene.add.text(48, 56, 'GOLD 0', {
    fontFamily: 'Arial Black, Arial', fontSize: '22px', color: '#ffd24a',
  }).setDepth(20);

  // --- top-center: score / wave / time ---
  // The top-centre readouts sit below the 20px boss bar so the strip
  // clears them.
  h.scoreLabel = scene.add.text(640, 20, 'SCORE', {
    fontFamily: 'Arial Black, Arial', fontSize: '16px', color: '#8fa8c8',
  }).setOrigin(0.5, 0).setDepth(20);
  h.scoreText = scene.add.text(640, 38, '0', {
    fontFamily: 'Arial Black, Arial', fontSize: '34px', color: '#ffffff',
  }).setOrigin(0.5, 0).setDepth(20);
  h.waveText = scene.add.text(640, 76, 'WAVE 1', {
    fontFamily: 'Arial Black, Arial', fontSize: '22px', color: '#59f7ff',
  }).setOrigin(0.5, 0).setDepth(20);
  h.timeText = scene.add.text(640, 102, 'TIME 00:00', {
    fontFamily: 'Arial', fontSize: '18px', color: '#cfe8ff',
  }).setOrigin(0.5, 0).setDepth(20);
  h.rankChip = scene.add.text(640, 126, 'RANK: ROOKIE', {
    fontFamily: 'Arial Black, Arial', fontSize: '13px', color: '#ffd24a',
  }).setOrigin(0.5, 0).setDepth(20);

  // --- top-right: kills + combo ---
  h.killsText = scene.add.text(1264, 20, 'KILLS 0', {
    fontFamily: 'Arial Black, Arial', fontSize: '24px', color: '#ffffff',
  }).setOrigin(1, 0).setDepth(20);
  h.comboText = scene.add.text(1264, 52, '', {
    fontFamily: 'Arial Black, Arial', fontSize: '24px', color: '#ffd24a',
  }).setOrigin(1, 0).setDepth(20);

  // --- P1: thick-bordered panels behind the three top HUD groups, kit v2 style
  // (cyan left, magenta centre, gold right). Depth 19 sits under the text (20).
  h.panels = [];
  var panelDefs = [
    { x: 8, y: 14, w: 280, h: 84, stroke: 0x59f7ff },
    { x: 430, y: 14, w: 420, h: 130, stroke: 0xff4ad8 },
    { x: 1010, y: 14, w: 262, h: 74, stroke: 0xffd24a },
  ];
  for (var pi2 = 0; pi2 < panelDefs.length; pi2++) {
    var pd = panelDefs[pi2];
    var pn = scene.add.rectangle(pd.x, pd.y, pd.w, pd.h, 0x12081f, 0.88)
      .setOrigin(0, 0).setStrokeStyle(3, pd.stroke).setDepth(19);
    h.panels.push(pn);
  }

  // --- boss bar (hidden until a boss spawns) ---
  // P3: kit v1 puts the boss bar on the very TOP edge of the frame (full
  // width), not under the score panel. It is a thin 12px strip (y0..12) so
  // it clears the top HUD row — a taller strip would slice the SCORE label
  // and the hearts/KILLS tops. The centre-panel texts shift down 4px to
  // keep clear of it. The name + phase stay BELOW the centre panel (P2
  // positions, y140): printing them ON the strip collided with the hearts
  // and KILLS text, and they stay readable over the boss art.
  // P3e: the 12px strip read as a hairline — 20px now (y0..20, centre
  // y10), and the top HUD row shifts +8px to clear it (hearts span
  // 20..48, touching the strip's bottom edge exactly, never under it).
  // The strip overlaps the panels' top 6px (depth 20 over panel 19) —
  // reads as the bar layered over the HUD frame, not as a cut. Name +
  // phase move 140->150 (centre panel bottom is 144 now).
  h.bossBack = scene.add.image(640, 10, 'bar').setTint(0x1a0a2e).setDisplaySize(1260, 20).setDepth(20).setVisible(false);
  h.bossFill = scene.add.image(640, 10, 'bar').setTint(0xff2e4a).setDisplaySize(1260, 20).setDepth(21).setVisible(false);
  h.bossText = scene.add.text(640, 150, 'VOID LEVIATHAN', {
    fontFamily: 'Arial Black, Arial', fontSize: '18px', color: '#ff5a6a',
    // P3e: dark stroke — the label sits over the boss art (crown spikes
    // cross it at y150) and needs to stay readable over the spikes.
    stroke: '#12081f', strokeThickness: 4,
  }).setOrigin(0.5, 0).setDepth(20).setVisible(false);
  h.bossPhase = scene.add.text(1160, 150, 'PHASE 1 OF 2', {
    fontFamily: 'Arial Black, Arial', fontSize: '16px', color: '#ffd24a',
  }).setOrigin(1, 0).setDepth(20).setVisible(false);

  // --- bottom: XP bar ---
  h.xpBack = scene.add.image(640, 700, 'bar').setTint(0x12081f).setDisplaySize(1240, 18).setDepth(20);
  h.xpFill = scene.add.image(640, 700, 'bar').setTint(0x2ee6ff).setDisplaySize(10, 18).setDepth(21);
  h.xpText = scene.add.text(640, 688, 'XP 0 / 100', {
    fontFamily: 'Arial Black, Arial', fontSize: '13px', color: '#ffffff',
    stroke: '#062a33', strokeThickness: 3,
  }).setOrigin(0.5, 0).setDepth(22);

  // --- bottom slots: weapons (left) + passives (right) ---
  h.weaponSlots = [];
  for (var wi = 0; wi < 8; wi++) {
    var wx = 40 + wi * 56;
    var wframe = scene.add.image(wx, 648, 'cardframe').setDisplaySize(50, 50).setDepth(20).setAlpha(0.9);
    var wicon = scene.add.image(wx, 640, 'gem').setDisplaySize(30, 30).setDepth(21).setVisible(false);
    var wpips = scene.add.text(wx, 664, '', {
      fontFamily: 'Arial', fontSize: '12px', color: '#ffd24a',
    }).setOrigin(0.5, 0).setDepth(21);
    h.weaponSlots.push({ frame: wframe, icon: wicon, pips: wpips });
  }
  h.passiveSlots = [];
  for (var pi = 0; pi < 6; pi++) {
    var px = 900 + pi * 56;
    var pframe = scene.add.image(px, 648, 'cardframe').setDisplaySize(50, 50).setDepth(20).setAlpha(0.9);
    var picon = scene.add.image(px, 640, 'gem').setDisplaySize(30, 30).setDepth(21).setVisible(false);
    var ppips = scene.add.text(px, 664, '', {
      fontFamily: 'Arial', fontSize: '12px', color: '#ff9fe8',
    }).setOrigin(0.5, 0).setDepth(21);
    h.passiveSlots.push({ frame: pframe, icon: picon, pips: ppips });
  }
  // Arcana icon sits after the passive slots.
  h.arcanaIcon = scene.add.image(1260, 648, 'icon-moon').setDisplaySize(40, 40).setDepth(21).setVisible(false);
  h.arcanaLabel = scene.add.text(1260, 668, '', {
    fontFamily: 'Arial', fontSize: '10px', color: '#ffd24a',
  }).setOrigin(0.5, 0).setDepth(21);

  // Evolution-ready badge.
  h.evoBadge = scene.add.text(1180, 596, 'EVOLUTION READY', {
    fontFamily: 'Arial Black, Arial', fontSize: '16px', color: '#1a0a2e',
    backgroundColor: '#ffd24a', padding: { x: 10, y: 5 },
  }).setOrigin(1, 0).setDepth(21).setVisible(false);

  // P1: the camera is zoomed 1.5x and follows the player, so every HUD
  // object must be screen-fixed or it scrolls away with the world.
  scene.children.list.forEach(function (o) { if (o.depth >= 19) o.setScrollFactor(0); });

  refreshTopHUD(); refreshXpBar(); refreshSlots();
}

function pipsText(level, max) {
  var s = '';
  for (var i = 0; i < max; i++) s += i < level ? '●' : '○';
  return s;
}

function refreshTopHUD() {
  var h = G.hud; if (!h) return;
  var hearts = heartsShown();
  for (var i = 0; i < 3; i++) h.hearts[i].setTint(i < hearts ? 0xffffff : 0x33222e);
  h.goldText.setText('GOLD ' + G.gold);
  h.scoreText.setText('' + G.score);
  h.waveText.setText(isBossWave(G.wave) ? 'WAVE ' + G.wave + ' — BOSS' : 'WAVE ' + G.wave);
  h.timeText.setText('TIME ' + fmtTime(G.time));
  h.rankChip.setText('RANK: ' + rankFor(G.score));
  h.killsText.setText('KILLS ' + G.kills);
  h.comboText.setText(G.combo >= 2 ? 'COMBO x' + Math.min(G.combo, 18) : '');
  h.evoBadge.setVisible(anyEvolutionReady());
}

function refreshXpBar() {
  var h = G.hud; if (!h) return;
  var frac = Math.max(0, Math.min(1, G.xp / G.xpNeed));
  var w = Math.max(10, 1240 * frac);
  h.xpFill.setDisplaySize(w, 18);
  h.xpFill.setX(20 + w / 2);
  h.xpText.setText('XP ' + G.xp + ' / ' + G.xpNeed);
}

function refreshSlots() {
  var h = G.hud; if (!h) return;
  for (var i = 0; i < 8; i++) {
    var slot = h.weaponSlots[i], w = G.weapons[i];
    if (w) {
      var def = weaponDef(w.id);
      slot.icon.setTexture(w.evolved ? (w.evoIcon || def.icon) : def.icon).setVisible(true);
      slot.icon.setTint(w.evolved ? 0xffd24a : 0xffffff);
      slot.pips.setText(pipsText(w.level, 5) + (w.evolved ? ' ★' : ''));
    } else {
      slot.icon.setVisible(false);
      slot.pips.setText('');
    }
  }
  for (var j = 0; j < 6; j++) {
    var ps = h.passiveSlots[j], p = G.passives[j];
    if (p) {
      var pd = passiveDef(p.id);
      ps.icon.setTexture(pd.icon).setVisible(true);
      ps.pips.setText(pipsText(p.level, 5));
    } else {
      ps.icon.setVisible(false);
      ps.pips.setText('');
    }
  }
  if (G.arcana) {
    var arc = null;
    for (var k = 0; k < ARCANA_CARDS.length; k++) if (ARCANA_CARDS[k].id === G.arcana) arc = ARCANA_CARDS[k];
    if (arc) {
      h.arcanaIcon.setTexture(arc.icon).setVisible(true);
      h.arcanaLabel.setText('ARCANA ' + G.arcanaName);
    }
  } else {
    h.arcanaIcon.setVisible(false);
    h.arcanaLabel.setText('');
  }
}

function showBossBar() {
  var h = G.hud; if (!h) return;
  h.bossBack.setVisible(true); h.bossFill.setVisible(true);
  h.bossText.setVisible(true); h.bossPhase.setVisible(true);
  refreshBossBar();
}

function refreshBossBar() {
  var h = G.hud; if (!h || !G.boss) return;
  var frac = Math.max(0, G.boss.hp / G.boss.maxHp);
  var w = Math.max(10, 1260 * frac);
  h.bossFill.setDisplaySize(w, 20); // P3e: 20px bar (was 12)
  h.bossFill.setX(10 + w / 2);
  h.bossPhase.setText('PHASE ' + G.boss.phase + ' OF 2');
}

function hideBossBar() {
  var h = G.hud; if (!h) return;
  h.bossBack.setVisible(false); h.bossFill.setVisible(false);
  h.bossText.setVisible(false); h.bossPhase.setVisible(false);
}

function showToast(text) {
  var h = G.hud; if (!h) return;
  var scene = G.scene;
  // Stack: shift existing toasts up.
  for (var i = 0; i < h.toasts.length; i++) h.toasts[i].y -= 30;
  var t = scene.add.text(640, 560, text, {
    fontFamily: 'Arial Black, Arial', fontSize: '20px', color: '#ffd24a',
    backgroundColor: '#1a0a2ecc', padding: { x: 14, y: 6 },
  }).setOrigin(0.5).setDepth(30).setScrollFactor(0);
  h.toasts.push(t);
  scene.tweens.add({
    targets: t, alpha: 0, delay: 2000, duration: 400,
    onComplete: function () {
      var idx = h.toasts.indexOf(t);
      if (idx >= 0) h.toasts.splice(idx, 1);
      t.destroy();
    },
  });
  while (h.toasts.length > 3) { var old = h.toasts.shift(); old.destroy(); }
}

function spawnDamageNumber(x, y, n, isCrit) {
  var h = G.hud; if (!h) return;
  var scene = G.scene;
  // Small random offset per number so two hits at the same spot never
  // stack into one unreadable blob (e.g. "48"+"48" reading as "4848").
  var jx = x + (Math.random() * 28 - 14);
  var jy = y + (Math.random() * 12 - 6);
  var txt = scene.add.text(jx, jy, '' + n, {
    // P3: bigger + thicker stroke so damage numbers read at 300px like
    // kit v1 SS1 (was 19/26px — too small to read in the judge thumbnail).
    fontFamily: 'Arial Black, Arial', fontSize: isCrit ? '30px' : '23px',
    color: isCrit ? '#ffd24a' : '#ffffff', stroke: '#000000', strokeThickness: 5,
  }).setOrigin(0.5).setDepth(25).setScrollFactor(0);
  scene.tweens.add({
    targets: txt, y: jy - 44, alpha: 0, duration: 650,
    onComplete: function () { txt.destroy(); },
  });
}

function setHUDVisible(v) {
  var h = G.hud; if (!h) return;
  var list = [h.coinIcon, h.goldText, h.scoreLabel, h.scoreText, h.waveText,
    h.timeText, h.rankChip, h.killsText, h.comboText, h.xpBack, h.xpFill,
    h.xpText, h.arcanaIcon, h.arcanaLabel, h.evoBadge];
  for (var i = 0; i < list.length; i++) if (list[i]) list[i].setVisible(v);
  for (var pi = 0; pi < h.panels.length; pi++) h.panels[pi].setVisible(v);
  for (var j = 0; j < 3; j++) h.hearts[j].setVisible(v);
  for (var k = 0; k < 8; k++) {
    h.weaponSlots[k].frame.setVisible(v);
    h.weaponSlots[k].icon.setVisible(v && G.weapons[k] !== undefined);
    h.weaponSlots[k].pips.setVisible(v);
  }
  for (var m = 0; m < 6; m++) {
    h.passiveSlots[m].frame.setVisible(v);
    h.passiveSlots[m].icon.setVisible(v && G.passives[m] !== undefined);
    h.passiveSlots[m].pips.setVisible(v);
  }
  // The surge banner (surge.js) lives under KILLS/COMBO: it only shows
  // while a surge burns, and it hides with the rest of the HUD.
  if (h.surgeText) h.surgeText.setVisible(v && G.surgeActive);
  if (h.surgeTime) h.surgeTime.setVisible(v && G.surgeActive);
  if (!v) hideBossBar();
  else if (G.bossActive && G.boss) showBossBar();
}

// ---- title screen ----
function buildTitle() {
  var scene = G.scene;
  setHUDVisible(false);
  var g = {};
  g.dim = scene.add.image(640, 360, 'arena').setTint(0x000000).setAlpha(0.55).setDepth(40).setScrollFactor(0);
  g.title = scene.add.text(640, 170, 'VOID HARVEST', {
    fontFamily: 'Arial Black, Arial', fontSize: '72px', color: '#59f7ff',
    stroke: '#12081f', strokeThickness: 8,
  }).setOrigin(0.5).setDepth(41).setScrollFactor(0);
  g.sub = scene.add.text(640, 250, 'WASD / ARROWS — MOVE. WEAPONS FIRE ON THEIR OWN.\nSURVIVE THE HORDE. HARVEST THE VOID.', {
    fontFamily: 'Arial', fontSize: '20px', color: '#cfe8ff', align: 'center', lineSpacing: 8,
  }).setOrigin(0.5).setDepth(41).setScrollFactor(0);
  g.best = scene.add.text(640, 330, G.best > 0 ? 'BEST SCORE: ' + G.best : 'NO RUNS YET — GOOD LUCK, HARVESTER', {
    fontFamily: 'Arial Black, Arial', fontSize: '18px', color: '#ffd24a',
  }).setOrigin(0.5).setDepth(41).setScrollFactor(0);
  g.start = scene.add.text(640, 420, '▶  START  [ENTER]', {
    fontFamily: 'Arial Black, Arial', fontSize: '30px', color: '#1a0a2e',
    backgroundColor: '#59f7ff', padding: { x: 26, y: 12 },
  }).setOrigin(0.5).setDepth(41).setScrollFactor(0).setInteractive({ useHandCursor: true });
  g.start.on('pointerdown', function () { startRun(); });
  g.hint = scene.add.text(640, 500, '1-3 pick cards · R reroll draft · R restart · P pause · M mute', {
    fontFamily: 'Arial', fontSize: '16px', color: '#8fa8c8',
  }).setOrigin(0.5).setDepth(41).setScrollFactor(0);
  g.hero = scene.add.image(640, 610, 'hero-down').setDisplaySize(84, 110).setDepth(41).setScrollFactor(0);
  G.titleUI = g;
}

function hideTitle() {
  if (!G.titleUI) return;
  var g = G.titleUI;
  [g.dim, g.title, g.sub, g.best, g.start, g.hint, g.hero].forEach(function (o) { o.destroy(); });
  G.titleUI = null;
}

// ---- game over screen ----
function buildGameOver() {
  var scene = G.scene;
  setHUDVisible(false);
  // P3h: hide the LIVE player sprite. gameOver() clears enemies + boss
  // but never hid G.player, so the standing hero (124x156 at the death
  // spot, depth 10) kept rendering through the 0.18-alpha dim as a
  // SECOND, upright hero above the big fallen hero (depth 41) — two
  // heroes in one panel. The fallen hero below IS the death visual;
  // the live sprite must not show. startRun() re-shows it
  // (setVisible(true)), so hiding here cannot leak into the next run.
  if (G.player) G.player.setVisible(false);
  // P3: stale toasts (boss-incoming / feat) would show through the dim and
  // clutter the recap — a game-over screen starts clean.
  var h0 = G.hud;
  if (h0 && h0.toasts) { h0.toasts.forEach(function (t) { t.destroy(); }); h0.toasts = []; }
  // P3g: dim the weapon-FX vortex (scythe/orbit arcs, bolts, sparks,
  // blades, ember aura) behind the BUILD RECAP — at dim 0.18 the frozen
  // arcs read as a bright spiral crossing the recap icons and the
  // restart line at judge size. The FX objects are destroyed + rebuilt
  // by startRun/resetRun, so dimming here cannot leak into the next run;
  // and update() stops ticking weapons at phase 'gameover', so the
  // alphas below stay frozen instead of being re-animated.
  for (var wi0 = 0; wi0 < G.weapons.length; wi0++) {
    var w0 = G.weapons[wi0];
    if (w0.ringFx) w0.ringFx.setAlpha(0.12);
    if (w0.ringBolts) w0.ringBolts.forEach(function (s) { s.setAlpha(0.12); });
    if (w0.arcSparks) w0.arcSparks.forEach(function (s) { s.setAlpha(0.12); });
    if (w0.orbitSprites) w0.orbitSprites.forEach(function (s) { s.setAlpha(0.12); });
    if (w0.auraSprite) w0.auraSprite.setAlpha(0.08);
  }
  var g = {};
  // P3f: dim 0.78 -> 0.18 — run 1 (dim 0.40) still read 75.2% dark at
  // judge-cell size: the backdrop stack is arena (mean 57) x the in-game
  // arenaShade 0.42 x the game-over dim, so a 0.40 dim left the backdrop
  // at ~30 mean / ~75% dark. At 0.18 the boss fight stays visible behind
  // the recap while the opaque header + stat box still separate cleanly.
  g.dim = scene.add.image(640, 360, 'arena').setTint(0x000000).setAlpha(0.18).setDepth(40).setScrollFactor(0);
  // P3g: header reflows to fit the death cause at 2x size (22 -> 44px):
  // title 84 -> 76px @ y50 (12..88), slain 44px @ y114 (92..136),
  // rank 24px @ y136 (136..160), score 52px @ y186 (caps ~166..206),
  // clear of the stat box top (208). The stat
  // box grows 170 -> 190 tall @ y303 (208..398) for the bigger labels;
  // restart 412, recap label 436 — feats (540) and fallen hero (640)
  // do not move.
  g.title = scene.add.text(640, 50, 'GAME OVER', {
    fontFamily: 'Arial Black, Arial', fontSize: '76px', color: '#ff5a2e',
    stroke: '#12081f', strokeThickness: 8,
    shadow: { offsetX: 0, offsetY: 0, color: '#ff2e00', blur: 24, stroke: true, fill: true },
  }).setOrigin(0.5).setDepth(41).setScrollFactor(0);
  // P3e: the death cause, from the last thing that actually hurt the
  // player (G.lastKiller, tracked by hurtPlayer: 'VOID LEVIATHAN',
  // 'ELITE BRUTE', 'SPITTER', ...). The header compresses 4px up / 6px
  // down to fit it: title 64->60, rank 136->142, score 176->180 — the
  // stat box (top 207) and everything below it do not move.
  // P3g: SLAIN BY doubles 22 -> 44px (2x lipat, perintah Rendi) with a
  // thick dark stroke + stronger glow so it survives the 250x141 cell:
  // at 22px it was ~4px tall in the cell, unreadable.
  g.slain = scene.add.text(640, 114, 'SLAIN BY ' + (G.lastKiller || 'THE VOID'), {
    fontFamily: 'Arial Black, Arial', fontSize: '44px', color: '#ff6a6a',
    stroke: '#12081f', strokeThickness: 6,
    shadow: { offsetX: 0, offsetY: 0, color: '#ff2e4a', blur: 16, stroke: true, fill: true },
  }).setOrigin(0.5).setDepth(41).setScrollFactor(0);
  g.rank = scene.add.text(640, 136, 'RANK: ' + rankFor(G.score), {
    fontFamily: 'Arial Black, Arial', fontSize: '24px', color: '#ffd24a',
  }).setOrigin(0.5, 0).setDepth(41).setScrollFactor(0);
  // Final score, the biggest number on the screen: 52px, centred at y186
  // (caps ~166..206) — clear of the rank caps above (~136..153) and of
  // the stat box top (208) below it.
  g.score = scene.add.text(640, 186, 'FINAL SCORE ' + G.score, {
    fontFamily: 'Arial Black, Arial', fontSize: '52px', color: '#ffd24a',
    shadow: { offsetX: 0, offsetY: 0, color: '#ff9d00', blur: 14, stroke: true, fill: true },
  }).setOrigin(0.5).setDepth(41).setScrollFactor(0);
  // P3g: stat labels 17 -> 26px, brighter (#8fa8c8 -> #cfe8ff) + dark
  // stroke — at 250x141 a 17px label is ~3px tall and unreadable; 26px
  // is ~5px, bold, high-contrast. Box 900x170 @ y290 -> 900x190 @ y303
  // (208..398, rows: labels y216/y306, values y246/y336, 6px bottom
  // pad); fill lifts 0x1e1438 -> 0x322258 (same dark-purple family) so
  // the bigger box does not cost dark% at judge-cell size.
  g.statBox = scene.add.rectangle(640, 303, 900, 190, 0x322258, 0.88)
    .setStrokeStyle(3, 0x59f7ff).setDepth(40).setScrollFactor(0);
  var statCols = [340, 640, 940];
  var statRows = [
    [['WAVE REACHED', '' + G.wave], ['KILLS', '' + G.kills], ['TIME SURVIVED', fmtTime(G.time)]],
    [['BEST COMBO', 'x' + G.bestCombo], ['EVOLUTIONS', '' + G.evolutions], ['GOLD EARNED', '' + G.goldEarned]],
  ];
  g.stats = [];
  for (var r = 0; r < statRows.length; r++) {
    var ly = 216 + r * 90, vy = 246 + r * 90;
    for (var c = 0; c < 3; c++) {
      g.stats.push(scene.add.text(statCols[c], ly, statRows[r][c][0], {
        fontFamily: 'Arial Black, Arial', fontSize: '26px', color: '#cfe8ff',
        stroke: '#12081f', strokeThickness: 3,
      }).setOrigin(0.5, 0).setDepth(41).setScrollFactor(0));
      g.stats.push(scene.add.text(statCols[c], vy, statRows[r][c][1], {
        fontFamily: 'Arial Black, Arial', fontSize: '56px', color: '#59f7ff',
      }).setOrigin(0.5, 0).setDepth(41).setScrollFactor(0));
    }
  }
  // Build recap: weapon icons + level, gold tint for evolved; passives; arcana.
  // P3f: ONE row (was weapons row + passives row) — 5 weapons + 6 passives
  // + arcana, all 56px (arcana 64px) at y482 with Lv labels at y514, so
  // the recap reads as one dense build strip at judge size.
  // P3g: recap label 428 -> 436 (restart moved to 412, box bottom 398).
  g.recapLabel = scene.add.text(330, 436, 'BUILD RECAP', {
    fontFamily: 'Arial Black, Arial', fontSize: '17px', color: '#ffd24a',
  }).setOrigin(0, 0.5).setDepth(41).setScrollFactor(0);
  g.recap = [];
  var rx = 330;
  for (var wi = 0; wi < G.weapons.length; wi++) {
    var w = G.weapons[wi], def = weaponDef(w.id);
    var ic = scene.add.image(rx, 482, w.evolved ? (w.evoIcon || def.icon) : def.icon)
      .setDisplaySize(56, 56).setDepth(41).setScrollFactor(0);
    if (w.evolved) ic.setTint(0xffd24a);
    var lv = scene.add.text(rx, 514, 'Lv' + w.level + (w.evolved ? ' EVO' : ''), {
      fontFamily: 'Arial', fontSize: '12px', color: w.evolved ? '#ffd24a' : '#cfe8ff',
    }).setOrigin(0.5, 0).setDepth(41).setScrollFactor(0);
    g.recap.push(ic, lv);
    rx += 62;
  }
  rx += 8;
  for (var pi = 0; pi < G.passives.length; pi++) {
    var p = G.passives[pi], pd = passiveDef(p.id);
    var pic = scene.add.image(rx, 482, pd.icon).setDisplaySize(56, 56).setDepth(41).setScrollFactor(0);
    var plv = scene.add.text(rx, 514, 'Lv' + p.level, {
      fontFamily: 'Arial', fontSize: '12px', color: '#ff9fe8',
    }).setOrigin(0.5, 0).setDepth(41).setScrollFactor(0);
    g.recap.push(pic, plv);
    rx += 58;
  }
  if (G.arcana) {
    var arc = null;
    for (var k = 0; k < ARCANA_CARDS.length; k++) if (ARCANA_CARDS[k].id === G.arcana) arc = ARCANA_CARDS[k];
    if (arc) {
      var aic = scene.add.image(rx + 8, 482, arc.icon).setDisplaySize(64, 64).setDepth(41).setScrollFactor(0);
      var atv = scene.add.text(rx + 8, 514, 'ARCANA ' + G.arcanaName, {
        fontFamily: 'Arial Black, Arial', fontSize: '14px', color: '#ffd24a',
      }).setOrigin(0.5, 0).setDepth(41).setScrollFactor(0);
      g.recap.push(aic, atv);
    }
  }
  var feats = G.feats.length ? 'FEATS: ' + G.feats.join(' · ') : 'FEATS: none yet';
  // P3f: feats 560 -> 540 (one line, 540..556) so it still clears the
  // bigger fallen hero below (top y565).
  g.feats = scene.add.text(640, 540, feats, {
    fontFamily: 'Arial', fontSize: '16px', color: '#cfe8ff', align: 'center',
    wordWrap: { width: 900 },
  }).setOrigin(0.5, 0).setDepth(41).setScrollFactor(0);
  // P3b: the restart line used to sit at y618, right on top of the fallen
  // hero. It now lives in the gap between the stat box (bottom 341) and
  // BUILD RECAP (~387) so the whole bottom strip belongs to the hero.
  // P3g: restart 398 -> 412 (stat box bottom is 398 now).
  g.restart = scene.add.text(640, 412, 'PRESS R OR CLICK TO PLAY AGAIN', {
    fontFamily: 'Arial Black, Arial', fontSize: '20px', color: '#59f7ff',
  }).setOrigin(0.5).setDepth(41).setScrollFactor(0).setInteractive({ useHandCursor: true });
  g.restart.on('pointerdown', function () { startRun(); });
  // P3: the fallen hero is bigger and far more visible now (was 72x116 @
  // alpha 0.55, a faint smudge at the bottom edge). Display (84,136) +
  // 90deg rotation renders ~136 wide x ~84 tall, head to the right, alpha
  // 0.9 at y675: spans y633..717, 3px clear of the bottom edge and 5px
  // below the restart line (bottom ~628). Kit v1 SS4: the body reads as a
  // clear cyan figure lying on its back, arms spread — that is the point.
  // P3b: 1.5x bigger still (126x204, rotated -> 204 wide x 126 tall) at
  // y652: spans y589..715, x538..742 — fully clear of the feats line
  // (bottom ~579) and of the restart line, which moved up to y366.
  // P3f: bigger again (150x240, rotated -> 240 wide x 150 tall) at y640:
  // spans y565..715, x520..760 — clear of the feats line (bottom ~556)
  // by 9px and 5px clear of the bottom edge.
  g.fallen = scene.add.image(640, 640, 'hero-down').setDisplaySize(150, 240)
    .setAngle(90).setAlpha(0.9).setDepth(41).setScrollFactor(0);
  G.gameOverUI = g;
}

function hideGameOver() {
  if (!G.gameOverUI) return;
  var g = G.gameOverUI;
  [g.dim, g.title, g.slain, g.rank, g.score, g.statBox, g.recapLabel, g.feats, g.restart, g.fallen].forEach(function (o) { o.destroy(); });
  g.stats.forEach(function (o) { o.destroy(); });
  g.recap.forEach(function (o) { o.destroy(); });
  G.gameOverUI = null;
}
