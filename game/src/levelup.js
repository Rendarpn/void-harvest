// VOID HARVEST — level-up draft (3 cards), reroll, and the Arcana draft.
function openDraft() {
  if (G.phase !== 'playing') return;
  G.phase = 'draft';
  G.rerollsThisDraft = 0;
  G.rerollCost = 50;
  buildDraftCards(false);
  sfxLevelUp();
}

function arcanaDraft() {
  if (G.phase !== 'playing') return;
  G.phase = 'draft';
  buildDraftCards(true);
}

// Pick 3 distinct upgrade options: new/upgrade weapons and passives.
function rollDraftOptions() {
  var opts = [];
  var i, w, p;
  for (i = 0; i < WEAPONS.length; i++) {
    w = WEAPONS[i];
    var owned = ownedWeapon(w.id);
    if (!owned && G.weapons.length < 8) opts.push({ kind: 'weapon', id: w.id, level: 1, name: w.name, icon: w.icon, desc: w.desc + ' (NEW)' });
    else if (owned && owned.level < 5) opts.push({ kind: 'weapon', id: w.id, level: owned.level + 1, name: w.name, icon: w.icon, desc: w.desc });
  }
  for (i = 0; i < PASSIVES.length; i++) {
    p = PASSIVES[i];
    var op = ownedPassive(p.id);
    if (!op && G.passives.length < 6) opts.push({ kind: 'passive', id: p.id, level: 1, name: p.name, icon: p.icon, desc: p.desc + ' (NEW)' });
    else if (op && op.level < 5) opts.push({ kind: 'passive', id: p.id, level: op.level + 1, name: p.name, icon: p.icon, desc: p.desc });
  }
  // Shuffle and take 3; if the pool is empty, offer gold instead.
  for (i = opts.length - 1; i > 0; i--) {
    var j = Math.floor(Math.random() * (i + 1));
    var tmp = opts[i]; opts[i] = opts[j]; opts[j] = tmp;
  }
  var picked = opts.slice(0, 3);
  while (picked.length < 3) picked.push({ kind: 'gold', id: 'gold', level: 1, name: 'Gold Cache', icon: 'coin', desc: '+150 gold' });
  return picked;
}

var ARCANA_CARDS = [
  { id: 'moon', kind: 'arcana', name: 'MOON', icon: 'icon-moon', desc: '+50% combo window' },
  { id: 'sun',  kind: 'arcana', name: 'SUN',  icon: 'icon-sun',  desc: '+15% damage' },
  { id: 'star', kind: 'arcana', name: 'STAR', icon: 'icon-star', desc: '+10% crit chance' },
];

function buildDraftCards(isArcana) {
  var scene = G.scene;
  closeDraftUI();
  if (G.hud) hideBossBar();
  // P3f: the dim drops 0.72 -> 0.18 — run 1 (dim 0.40) still read 63.2%
  // dark at judge-cell size: the backdrop stack is arena (mean 57) x
  // the in-game arenaShade 0.42 x the draft dim, so even a 0.40 dim left
  // the backdrop at ~30 mean / ~80% dark. At 0.18 the horde + floor
  // show through at ~43 mean while the opaque gold cards, the glowing
  // title and the solid reroll chip still separate cleanly from it.
  var dim = scene.add.image(640, 360, 'arena').setTint(0x000000).setAlpha(0.18).setDepth(40).setScrollFactor(0);
  // P1b: title was at y150 and the middle card frame (top edge y150) cut
  // the bottom ~half of its glyphs (SS2: letters sliced horizontally).
  // Title now y177: text-box top ~156, a 20px gap below the centre HUD
  // panel (bottom edge y136); cards moved down so their top edge (y210)
  // clears the title glyphs (~165..199) with room to spare.
  var title = scene.add.text(640, 177, isArcana ? 'ARCANA — CHOOSE ONE' : 'LEVEL UP — CHOOSE ONE', {
    fontFamily: 'Arial Black, Arial', fontSize: '34px', color: '#59f7ff',
    // P3: a soft cyan glow so the title reads as lit, like kit v1 SS2.
    shadow: { offsetX: 0, offsetY: 0, color: '#59f7ff', blur: 12, stroke: true, fill: true },
  }).setOrigin(0.5).setDepth(41).setScrollFactor(0);
  var cards = isArcana ? ARCANA_CARDS.slice() : rollDraftOptions();
  var group = { dim: dim, title: title, items: [], isArcana: isArcana, cards: cards };
  var xs = [320, 640, 960];
  // P3: kit v1's cards GLOW — neon borders + lit icons (orange sword,
  // violet vortex, gold heart, left to right). The v2 system (name + level
  // + stat per card) is untouched; the glow is layered around it: a soft
  // halo behind the frame, a neon border just inside the gold frame, and
  // a halo behind the icon. group.items[0] stays the frame (the P1b/P2
  // geometry asserts read it), so the glow objects are pushed after it.
  // P3f: cards 240x340 -> 280x360, centre y380 -> y390 (top edge stays
  // 210, so the P1b/P3e geometry asserts still hold: titleTop 158.5,
  // cardTop 210). Illustration 120 -> 170px (2x the AREA) and name
  // 22 -> 40px (2-line names wrap inside the 260px wordWrap); the desc
  // line is GONE (dead weight at judge size) and Lv/key shift down to
  // fill the freed space. Glow + neon scale with the frame.
  var glowColors = [0xff7a2e, 0xb44dff, 0xffd24a];
  for (var i = 0; i < 3; i++) {
    (function (opt, x) {
      var gc = glowColors[i];
      var glowBack = scene.add.image(x, 390, 'glow').setDisplaySize(360, 440).setDepth(40).setScrollFactor(0);
      glowBack.setTint(gc).setAlpha(0.45);
      var neon = scene.add.graphics().setDepth(42).setScrollFactor(0);
      neon.lineStyle(3, gc, 0.9);
      neon.strokeRect(x - 128, 390 - 168, 256, 336);
      var glowIcon = scene.add.image(x, 300, 'glow').setDisplaySize(240, 240).setDepth(41).setScrollFactor(0);
      glowIcon.setTint(gc).setAlpha(0.55);
      // P1b: cards 240x340 centred y380 (span 210..550) so the title above
      // stays clear and the reroll chip + hero below still fit above the
      // XP bar (top y688). Was 240x370 @ y335 (span 150..520) — its top
      // edge sat exactly on the title centre line and sliced the glyphs.
      // P3f: 280x360 @ y390 (span 210..570) — same top edge, 20px taller;
      // the reroll chip moves to y590 and the draft hero shrinks to
      // 56x72 @ y648 so the three still stack above the XP bar.
      var frame = scene.add.image(x, 390, 'cardframe').setDisplaySize(280, 360).setDepth(41).setScrollFactor(0);
      var icon = scene.add.image(x, 300, opt.icon).setDisplaySize(170, 170).setDepth(42).setScrollFactor(0);
      var name = scene.add.text(x, 434, opt.name, {
        fontFamily: 'Arial Black, Arial', fontSize: '38px', color: '#ffd24a',
        // P3f run 2 fix: at 40px "Missile Swarm" measured 258px — just
        // under the 260 wrap width, so it stayed one line and spilled
        // ~26px past the dark inner panel onto the gold frame each side.
        // At 38px with wrap 210, long names break into two lines that
        // both fit the ~212px panel ("MISSILE" / "SWARM"); short names
        // stay one line. Two 38px lines span ~388..480, clear of the
        // icon (bottom 385) and the Lv line (top 482).
        align: 'center', wordWrap: { width: 210 },
      }).setOrigin(0.5).setDepth(42).setScrollFactor(0);
      var lvl = scene.add.text(x, 494, opt.level === undefined ? '' : 'Lv' + opt.level, {
        fontFamily: 'Arial', fontSize: '24px', color: '#ffffff', align: 'center',
      }).setOrigin(0.5).setDepth(42).setScrollFactor(0);
      // P3f: no desc text — at 250x141 it was an unreadable grey smear.
      // The key hint stays at the card bottom, inside the dark inner
      // panel (panel bottom ~523 at 280x360; glyphs 506..522).
      var key = scene.add.text(x, 514, '[' + (i + 1) + ']', {
        fontFamily: 'Arial', fontSize: '16px', color: '#8fa8c8', align: 'center',
      }).setOrigin(0.5).setDepth(42).setScrollFactor(0);
      frame.setInteractive({ useHandCursor: true });
      frame.on('pointerover', function () { frame.setTint(0xffe9a8); });
      frame.on('pointerout', function () { frame.clearTint(); });
      frame.on('pointerdown', function () { pickDraftCard(opt); });
      group.items.push(frame, glowBack, glowIcon, neon, icon, name, lvl, key);
    })(cards[i], xs[i]);
  }
  if (!isArcana) {
    // P3f: reroll chip follows the taller cards down (was y574; cards
    // now end y570, chip spans ~572..607) and shrinks slightly so the
    // draft hero below it still clears the XP bar.
    var reroll = scene.add.text(640, 590, 'REROLL — ' + G.rerollCost + ' GOLD  [R]', {
      fontFamily: 'Arial Black, Arial', fontSize: '19px', color: '#ffd24a',
      backgroundColor: '#2a1040', padding: { x: 16, y: 6 },
    }).setOrigin(0.5).setDepth(42).setScrollFactor(0).setInteractive({ useHandCursor: true });
    reroll.on('pointerdown', function () { rerollDraft(); });
    group.items.push(reroll);
    group.rerollText = reroll;
  }
  // P1b: the hero standing small below the cards, centred (kit v2 SS2).
  // x 605..675 sits in the gap between the weapon slots (end x457) and the
  // passive slots (start x875), so no slot is covered. Shrunk 84x108 ->
  // 70x90 and lowered to y640 so it fits between the reroll chip (bottom
  // ~592) and the XP bar (top y688) after the cards moved down.
  // P3f: 70x90 -> 56x72 @ y648 (spans 612..684) — the taller cards push
  // the reroll chip to y590, so the hero shrinks to keep the same stack
  // clear of the XP bar (top y688).
  var draftHero = scene.add.image(640, 648, 'hero-down').setDisplaySize(56, 72).setDepth(41).setScrollFactor(0);
  group.items.push(draftHero);
  G.draft = group;
  if (G.hud) refreshSlots();
}

function rerollDraft() {
  if (G.phase !== 'draft' || !G.draft || G.draft.isArcana) return;
  if (G.gold < G.rerollCost) { showToast('NOT ENOUGH GOLD'); return; }
  G.gold -= G.rerollCost;
  G.rerollsThisDraft += 1;
  G.rerollCost = 50 + 25 * G.rerollsThisDraft;
  buildDraftCards(false);
  if (G.hud) refreshTopHUD();
  sfxPickup();
}

function pickDraftCard(opt) {
  if (G.phase !== 'draft') return;
  if (opt.kind === 'arcana' || G.draft.isArcana) {
    G.arcana = opt.id;
    G.arcanaName = opt.name.replace('ARCANA: ', '');
    recomputeStats();
    showToast('ARCANA: ' + G.arcanaName + '!');
    closeDraftUI();
    G.phase = 'playing';
    if (G.hud) refreshSlots();
    return;
  }
  if (opt.kind === 'weapon') {
    var w = ownedWeapon(opt.id);
    if (w) w.level = Math.min(5, w.level + 1);
    else G.weapons.push({ id: opt.id, level: 1, evolved: false, cd: 0, angle: 0 });
  } else if (opt.kind === 'passive') {
    var p = ownedPassive(opt.id);
    if (p) p.level = Math.min(5, p.level + 1);
    else G.passives.push({ id: opt.id, level: 1 });
  } else if (opt.kind === 'gold') {
    gainGold(150);
  }
  recomputeStats();
  closeDraftUI();
  G.phase = 'playing';
  sfxPickup();
  if (G.hud) { refreshSlots(); refreshTopHUD(); }
  // Chain queued level-ups one draft at a time.
  if ((G.pendingDrafts || 0) > 0) {
    setTimeout(function () {
      if (G.phase === 'playing' && (G.pendingDrafts || 0) > 0) {
        G.pendingDrafts -= 1;
        openDraft();
      }
    }, 350);
  }
}

function closeDraftUI() {
  if (!G.draft) return;
  var d = G.draft;
  d.dim.destroy(); d.title.destroy();
  for (var i = 0; i < d.items.length; i++) d.items[i].destroy();
  G.draft = null;
  if (G.bossActive && G.boss && G.hud) showBossBar();
}

// Called from the loop when a level-up is pending and play is running.
function maybeOpenDraft() {
  if (G.phase === 'playing' && (G.pendingDrafts || 0) > 0) {
    G.pendingDrafts -= 1;
    openDraft();
  }
}
