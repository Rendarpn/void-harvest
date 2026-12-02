// VOID HARVEST — VOID SURGE: kill-streak overdrive. Twelve kills inside one
// combo ignite the surge: XP and gold pay double, score pays double, a
// soft magenta wash tints the whole arena and a glow ring rides the hero. Kills
// during the surge stretch it; a full 18-combo lifts it to level 2, paying
// triple. The surge is the run's risk window — the streak that feeds it dies
// the moment the combo breaks, so holding it means staying in the thick of
// the horde instead of kiting away.
var SURGE_TRIGGER_COMBO = 12;
var SURGE_MAX_COMBO = 18;
var SURGE_DURATION = 8;
var SURGE_EXTEND_PER_KILL = 0.5;
var SURGE_MAX_TIMER = 12;
var SURGE_MAX_LEVEL = 2;

// Pay multiplier while the surge burns: level 1 pays x2, level 2 pays x3.
// Inactive pays x1, so every payer (XP, gold, kill score) can call this
// blindly without branching.
function surgeMult() {
  if (!G.surgeActive) return 1;
  return G.surgeLevel + 1;
}

// Called on every kill, after the combo counter moves. A fresh surge lights
// at 12 combo; a burning surge stretches per kill and climbs to level 2 at
// a full 18 combo.
function surgeOnKill() {
  if (!G.surgeActive) {
    if (G.combo >= SURGE_TRIGGER_COMBO) triggerSurge(1, false);
    return;
  }
  G.surgeTimer = Math.min(SURGE_MAX_TIMER, G.surgeTimer + SURGE_EXTEND_PER_KILL);
  if (G.combo >= SURGE_MAX_COMBO && G.surgeLevel < SURGE_MAX_LEVEL) {
    G.surgeLevel = SURGE_MAX_LEVEL;
    showToast('VOID SURGE x2!');
    refreshSurgeHUD();
  }
  refreshSurgeHUD();
}

// Light the surge. Quiet mode (cover staging) skips the centre flash and
// the toast — the counter, the screen wash and the hero ring still show.
function triggerSurge(level, quiet) {
  G.surgeActive = true;
  G.surgeLevel = level || 1;
  G.surgeTimer = SURGE_DURATION;
  G.surgesThisRun = (G.surgesThisRun || 0) + 1;
  // First surge of the run earns the feat. Quiet staging records it
  // without the feat toast — a toast would sit on the hero in the shot.
  if (G.surgesThisRun === 1) {
    if (quiet) { if (G.feats.indexOf('VOID SURGE') < 0) G.feats.push('VOID SURGE'); }
    else addFeat('VOID SURGE');
  }
  buildSurgeFX(quiet);
  refreshSurgeHUD();
  if (!quiet) {
    showToast('VOID SURGE!');
    sfxPickup();
  }
}

// One frame of surge life: burn the timer down, pulse the wash and the ring,
// keep the ring on the hero, end cleanly at zero.
function tickSurge(dt) {
  if (!G.surgeActive) return;
  G.surgeTimer -= dt;
  var fx = G.surgeFx;
  if (fx) {
    var pulse = 0.5 + 0.2 * Math.sin(G.time * 6);
    if (fx.wash) fx.wash.setAlpha(0.04 + 0.03 * pulse);
    if (fx.ring && G.player) {
      fx.ring.setPosition(G.player.x, G.player.y);
      fx.ring.setAlpha(0.3 + 0.2 * pulse);
      fx.ring.setAngle((fx.ring.angle + 90 * dt) % 360);
    }
  }
  refreshSurgeHUD();
  if (G.surgeTimer <= 0) endSurge();
}

function endSurge() {
  G.surgeActive = false;
  G.surgeLevel = 0;
  G.surgeTimer = 0;
  destroySurgeFX();
  refreshSurgeHUD();
}

// Full-screen wash + hero ring. The wash is a soft magenta tint at ~6%
// alpha — the same full-screen tint technique the arena shade (depth 1)
// and the game-over dim already use, so it reads as the arena itself
// burning, not a layer pasted on top. There is deliberately NO hard edge
// frame: a solid outline around the screen would read as a flat sticker
// on top of the scene. The ring reuses the 'glow' texture the kill
// bursts and card halos already use, at depth 9 — inside the scene's own
// depth stack (enemies 5, hero 10), riding the hero like the orbit
// blades do. Both sit under the HUD (19+), so the readouts stay crisp.
function buildSurgeFX(quiet) {
  destroySurgeFX();
  var scene = G.scene;
  var fx = {};
  fx.wash = scene.add.rectangle(640, 360, 1280, 720, 0xff4ad8, 0.06)
    .setDepth(18).setScrollFactor(0);
  fx.ring = scene.add.image(G.player.x, G.player.y, 'glow')
    .setTint(0xff4ad8).setDisplaySize(340, 340).setAlpha(0.4)
    .setDepth(9).setScrollFactor(0);
  G.surgeFx = fx;
  if (!quiet) {
    fx.flash = scene.add.text(640, 210, 'VOID SURGE x' + G.surgeLevel, {
      fontFamily: 'Arial Black, Arial', fontSize: '64px', color: '#ff4ad8',
      stroke: '#12081f', strokeThickness: 8,
      shadow: { offsetX: 0, offsetY: 0, color: '#ff2e9e', blur: 24, stroke: true, fill: true },
    }).setOrigin(0.5).setDepth(26).setScrollFactor(0);
    scene.tweens.add({
      targets: fx.flash, alpha: 0, delay: 900, duration: 500,
      onComplete: function () { if (fx.flash) { fx.flash.destroy(); fx.flash = null; } },
    });
  }
}

function destroySurgeFX() {
  var fx = G.surgeFx;
  if (!fx) return;
  if (fx.wash) fx.wash.destroy();
  if (fx.ring) fx.ring.destroy();
  if (fx.flash) fx.flash.destroy();
  G.surgeFx = null;
}

// Kill every surge visual (run end, fresh run) without touching the state
// fields — resetRun owns the fields, this owns the objects.
function clearSurge() {
  destroySurgeFX();
  if (G.hud && G.hud.surgeText) { G.hud.surgeText.setVisible(false); G.hud.surgeTime.setVisible(false); }
}

// Big counter top-right under KILLS/COMBO, plus the seconds left. Created
// lazily on the first surge so the HUD build never has to know about it.
function refreshSurgeHUD() {
  var h = G.hud;
  if (!h) return;
  if (!h.surgeText) {
    h.surgeText = G.scene.add.text(1264, 92, '', {
      fontFamily: 'Arial Black, Arial', fontSize: '36px', color: '#ff4ad8',
      stroke: '#12081f', strokeThickness: 5,
    }).setOrigin(1, 0).setDepth(20).setScrollFactor(0).setVisible(false);
    // The seconds line sits at y170, below the boss PHASE label (y150)
    // when a boss is up — y134 collided with it on the cover.
    h.surgeTime = G.scene.add.text(1264, 170, '', {
      fontFamily: 'Arial Black, Arial', fontSize: '20px', color: '#ffd24a',
      stroke: '#12081f', strokeThickness: 4,
    }).setOrigin(1, 0).setDepth(20).setScrollFactor(0).setVisible(false);
  }
  var on = !!G.surgeActive;
  h.surgeText.setVisible(on);
  h.surgeTime.setVisible(on);
  if (on) {
    h.surgeText.setText('SURGE x' + G.surgeLevel);
    h.surgeTime.setText(G.surgeTimer.toFixed(1) + 's  ·  x' + surgeMult() + ' XP+GOLD');
  }
}
