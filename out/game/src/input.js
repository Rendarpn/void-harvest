// VOID HARVEST — input: WASD/arrows, mouse clicks, 1-3 draft picks, R restart,
// P pause, M mute. Also owns the tiny WebAudio synth SFX (no audio files).
function bindInput() {
  var scene = G.scene;
  G.keys = scene.input.keyboard.addKeys({
    up: Phaser.Input.Keyboard.KeyCodes.W, down: Phaser.Input.Keyboard.KeyCodes.S,
    left: Phaser.Input.Keyboard.KeyCodes.A, right: Phaser.Input.Keyboard.KeyCodes.D,
    up2: Phaser.Input.Keyboard.KeyCodes.UP, down2: Phaser.Input.Keyboard.KeyCodes.DOWN,
    left2: Phaser.Input.Keyboard.KeyCodes.LEFT, right2: Phaser.Input.Keyboard.KeyCodes.RIGHT,
    one: Phaser.Input.Keyboard.KeyCodes.ONE, two: Phaser.Input.Keyboard.KeyCodes.TWO,
    three: Phaser.Input.Keyboard.KeyCodes.THREE,
    r: Phaser.Input.Keyboard.KeyCodes.R, p: Phaser.Input.Keyboard.KeyCodes.P,
    m: Phaser.Input.Keyboard.KeyCodes.M, enter: Phaser.Input.Keyboard.KeyCodes.ENTER,
  });
  scene.input.keyboard.on('keydown-R', function () {
    if (G.phase === 'draft') rerollDraft();
    else if (G.phase === 'gameover' || G.phase === 'playing' || G.phase === 'paused') startRun();
  });
  scene.input.keyboard.on('keydown-P', function () {
    if (G.phase === 'playing') { G.phase = 'paused'; showToast('PAUSED — P TO RESUME'); }
    else if (G.phase === 'paused') { G.phase = 'playing'; }
  });
  scene.input.keyboard.on('keydown-M', function () {
    G.muted = !G.muted;
    showToast(G.muted ? 'MUTED' : 'SOUND ON');
  });
  scene.input.keyboard.on('keydown-ENTER', function () {
    if (G.phase === 'title') startRun();
  });
  scene.input.keyboard.on('keydown-ONE', function () { draftPick(0); });
  scene.input.keyboard.on('keydown-TWO', function () { draftPick(1); });
  scene.input.keyboard.on('keydown-THREE', function () { draftPick(2); });
  scene.input.on('pointerdown', function (pointer) {
    if (G.phase === 'title') startRun();
  });
}

function draftPick(i) {
  if (G.phase !== 'draft' || !G.draft) return;
  // Rebuild the option list in the same order buildDraftCards used.
  var cards = G.draft.isArcana ? ARCANA_CARDS : G.draft.cards;
  if (cards && cards[i]) pickDraftCard(cards[i]);
}

// ---- WebAudio synth SFX (oscillator only, no files) ----
var _audioCtx = null;
function audioCtx() {
  if (!_audioCtx) {
    try { _audioCtx = new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { _audioCtx = null; }
  }
  if (_audioCtx && _audioCtx.state === 'suspended') _audioCtx.resume();
  return _audioCtx;
}

function beep(freq, dur, type, vol, slideTo) {
  if (G.muted) return;
  var ctx = audioCtx();
  if (!ctx) return;
  var t = ctx.currentTime;
  var o = ctx.createOscillator(), g = ctx.createGain();
  o.type = type || 'square';
  o.frequency.setValueAtTime(freq, t);
  if (slideTo) o.frequency.exponentialRampToValueAtTime(Math.max(20, slideTo), t + dur);
  g.gain.setValueAtTime(vol || 0.08, t);
  g.gain.exponentialRampToValueAtTime(0.001, t + dur);
  o.connect(g); g.connect(ctx.destination);
  o.start(t); o.stop(t + dur + 0.02);
}

function sfxShoot() { beep(720 + Math.random() * 160, 0.07, 'square', 0.035, 320); }
function sfxHit() { beep(180, 0.06, 'sawtooth', 0.05, 90); }
function sfxPickup() { beep(880, 0.09, 'sine', 0.07, 1320); }
function sfxLevelUp() { beep(523, 0.12, 'sine', 0.09); setTimeout(function () { beep(659, 0.12, 'sine', 0.09); }, 90); setTimeout(function () { beep(784, 0.18, 'sine', 0.09); }, 180); }
function sfxStorm() { beep(1200, 0.12, 'sawtooth', 0.05, 120); }
function sfxBoss() { beep(110, 0.5, 'sawtooth', 0.12, 55); }
function sfxBossDown() { beep(392, 0.15, 'sine', 0.1); setTimeout(function () { beep(523, 0.15, 'sine', 0.1); }, 120); setTimeout(function () { beep(784, 0.3, 'sine', 0.1); }, 240); }
function sfxEvolve() { beep(660, 0.1, 'triangle', 0.1, 990); setTimeout(function () { beep(990, 0.2, 'triangle', 0.1, 1320); }, 100); }
function sfxGameOver() { beep(392, 0.25, 'sawtooth', 0.09, 196); setTimeout(function () { beep(311, 0.25, 'sawtooth', 0.09, 155); }, 220); setTimeout(function () { beep(233, 0.5, 'sawtooth', 0.09, 98); }, 440); }
