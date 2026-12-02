// VOID HARVEST — the main loop: spawn director, movement, weapons, collisions,
// pickups, combo decay, surge timer, wave timer, boss ticks, draft triggers.
function update(time, delta) {
  var dt = Math.min(0.05, delta / 1000);
  if (G.phase === 'title' || G.phase === 'gameover') {
    idleDrift(dt);
    return;
  }
  if (G.phase === 'paused' || G.phase === 'draft') return;
  if (G.phase !== 'playing') return;

  G.time += dt;
  var p = G.player;
  if (!p) return;

  // --- player movement (WASD / arrows) ---
  var kx = (G.keys.right.isDown || G.keys.right2.isDown ? 1 : 0) - (G.keys.left.isDown || G.keys.left2.isDown ? 1 : 0);
  var ky = (G.keys.down.isDown || G.keys.down2.isDown ? 1 : 0) - (G.keys.up.isDown || G.keys.up2.isDown ? 1 : 0);
  var len = Math.hypot(kx, ky) || 1;
  G.playerVx = (kx / len) * G.moveSpeed * (kx || ky ? 1 : 0);
  G.playerVy = (ky / len) * G.moveSpeed * (kx || ky ? 1 : 0);
  p.x = Math.max(50, Math.min(1230, p.x + G.playerVx * dt));
  p.y = Math.max(150, Math.min(600, p.y + G.playerVy * dt));
  updateHeroFacing(kx, ky);
  p.setAngle(Math.sin(G.time * 6) * (kx || ky ? 2 : 0));

  // --- wave timer / intermission ---
  if (G.intermission > 0) {
    G.intermission -= dt;
    if (G.intermission <= 0) startWave(G.wave);
  } else {
    G.waveTime -= dt;
    if (G.waveTime <= 0) endWave();
  }

  // --- spawn director ---
  G.spawnTimer -= dt;
  if (G.spawnTimer <= 0 && G.enemies.length < 60) {
    G.spawnTimer = spawnInterval(G.wave);
    var pt = spawnEdgePoint();
    spawnEnemy(pickSpawnType(G.wave).id, pt.x, pt.y, false);
  }
  G.eliteTimer -= dt;
  if (G.eliteTimer <= 0 && G.wave >= 3) {
    G.eliteTimer = 18 + Math.random() * 8;
    var ep = spawnEdgePoint();
    spawnEnemy(pickSpawnType(G.wave).id, ep.x, ep.y, true);
    showToast('ELITE SPAWNED!');
  }

  // --- weapons auto-fire ---
  for (var w = 0; w < G.weapons.length; w++) tickWeapon(G.weapons[w], dt);

  // --- boss ---
  if (G.bossActive && G.boss) tickBoss(dt);

  // --- enemies: move + behaviours + contact damage ---
  updateEnemies(dt);
  if (G.phase !== 'playing') return; // hurtPlayer may have ended the run

  // --- projectiles ---
  updateShots(dt);
  updateEnemyBullets(dt);

  // --- pickups: magnet + collect ---
  updatePickups(dt);

  // --- combo decay ---
  if (G.combo > 0) {
    G.comboTimer -= dt;
    if (G.comboTimer <= 0) { G.combo = 0; if (G.hud) refreshTopHUD(); }
  }

  // --- VOID SURGE timer (surge.js): burns down on its own clock, ends itself ---
  tickSurge(dt);

  // --- HUD time refresh (once per second-ish) ---
  if (Math.floor(G.time * 2) !== Math.floor((G.time - dt) * 2)) {
    if (G.hud) { hTimeTick(); }
  }

  // --- level-up draft trigger ---
  maybeOpenDraft();
}

function aimTargetAlive(t) {
  if (!t) return false;
  if (t === G.boss) return !!G.bossActive && !!G.boss; // boss has no .type
  return G.enemies.indexOf(t) >= 0;
}

// P2: the hero faces the attack — the nearest foe the auto-fire weapons
// are shooting at — instead of the last movement key. faceLock (capture
// only, VH_DEBUG.setFaceLock) forces one direction for a staged shot.
// With no foe in range, movement direction decides, as before; with no
// movement either, the last facing stands. The 30px stickiness keeps the
// sprite from flickering when two foes are about equally near.
function updateHeroFacing(kx, ky) {
  var p = G.player;
  if (G.faceLock) {
    G.facing = G.faceLock;
  } else {
    var t = nearestEnemy(p.x, p.y, 700);
    if (t) {
      if (t.boss) t = G.boss; // stable identity (nearestEnemy builds a fresh wrapper)
      var d = Math.hypot(t.sprite.x - p.x, t.sprite.y - p.y);
      if (!aimTargetAlive(G.aimTarget) || (t !== G.aimTarget && d < G.aimDist - 30)) {
        G.aimTarget = t; G.aimDist = d;
      }
      var at = G.aimTarget || t;
      var dx = at.sprite.x - p.x, dy = at.sprite.y - p.y;
      G.facing = Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? 'right' : 'left') : (dy > 0 ? 'down' : 'up');
      G.aimDist = Math.hypot(dx, dy);
    } else {
      G.aimTarget = null;
      if (Math.abs(kx) > Math.abs(ky)) G.facing = kx > 0 ? 'right' : 'left';
      else if (ky !== 0) G.facing = ky > 0 ? 'down' : 'up';
    }
  }
  // P3d: re-apply the display size on a texture change — the four hero
  // textures have different frame sizes (down 273x370, up 317x388, left
  // 363x341, right 369x341) and Phaser keeps the scale on setTexture, so
  // without this the hero rendered 135x116 facing right / 144x164 facing
  // up instead of 124x156. Same pattern as setEnemyTexture below.
  var wantTex = 'hero-' + G.facing;
  if (p.texture.key !== wantTex) {
    p.setTexture(wantTex);
    p.setDisplaySize(HERO_DISPLAY_W, HERO_DISPLAY_H);
  }
}

// P3c: every enemy REALLY faces the hero — its target. P2's flipX only
// mirrored front-facing art: the brute's shield swapped sides while its
// face still stared at the camera (Rendi's P3b rejection). Now:
// - brute/charger/healer: true side-profile textures (left/right by hero
//   side) + a small lean so the nose tips toward the hero's height.
// - spitter/spiker: a face-shifted ball texture whose face sits on the
//   texture's LEFT side (180 deg), rotated to the EXACT aim angle, so the
//   face points at the hero from any direction. P3c-2: this is only true
//   because tools/make_p3c2_assets.py rebuilt spitter-face.png as a TRUE
//   side face (compact feature cluster on the left, green-mouth centroid
//   measured at rest 179.1 deg). The P3c asset only shifted the face box
//   -0.13W, leaving the mouth at rest ~94 deg (bottom), so theta-180 put
//   the mouth ~85 deg off the hero in-game. Never regenerate spitter-face
//   with the P3c face_shift -- it reintroduces the bug. Spiker's yellow
//   eyes already sat at rest -177.8 deg, so spiker-face.png is unchanged.
// - blob/ghost: face-shifted left/right textures by dominant axis; when
//   the hero is mostly above/below, the LEFT variant rotates +-90 deg so
//   the face goes to the top/bottom.
// - dasher/splitter: native profile art (nose at 0 deg, right), rotated
//   to the exact aim angle; flipX keeps the body upright when the hero
//   is on the left (angle stays in [-90, 90], nose direction exact).
// - wisp: no readable face — the whole cluster rotates to the aim angle.
// - boss: unchanged (faceBoss gaze + tilt in boss.js).
function faceEnemy(e) {
  var p = G.player, sp = e.sprite;
  if (!p || !sp || !sp.active) return;
  var dx = p.x - sp.x, dy = p.y - sp.y;
  var theta = Math.atan2(dy, dx) * 180 / Math.PI; // deg, 0 = right, 90 = down
  var id = e.type.id;
  if (id === 'brute' || id === 'charger' || id === 'healer') {
    var right = dx >= 0;
    setEnemyTexture(e, id + (right ? '-right' : '-left'));
    sp.setFlipX(false);
    sp.setAngle(Math.max(-10, Math.min(10, dy * 0.02)) * (right ? 1 : -1));
  } else if (id === 'spitter' || id === 'spiker') {
    setEnemyTexture(e, id + '-face');
    sp.setFlipX(false);
    sp.setAngle(wrapAngle(theta - 180));
  } else if (id === 'blob' || id === 'ghost') {
    if (Math.abs(dx) >= Math.abs(dy)) {
      var r = dx >= 0;
      setEnemyTexture(e, id + (r ? '-right' : '-left'));
      sp.setFlipX(false);
      sp.setAngle(Math.max(-8, Math.min(8, dy * 0.02)) * (r ? 1 : -1));
    } else {
      // Hero mostly above/below: the LEFT variant's face sits at 180 deg,
      // so +90 puts it on top (hero above) and -90 on the bottom.
      setEnemyTexture(e, id + '-left');
      sp.setFlipX(false);
      sp.setAngle(dy < 0 ? 90 : -90);
    }
  } else if (id === 'dasher' || id === 'splitter') {
    if (dx >= 0) { sp.setFlipX(false); sp.setAngle(theta); }
    else { sp.setFlipX(true); sp.setAngle(wrapAngle(theta - 180)); }
  } else if (id === 'wisp') {
    sp.setFlipX(false);
    sp.setAngle(theta);
  } else {
    sp.setFlipX(dx < 0);
    sp.setAngle(Math.max(-5, Math.min(5, dx * 0.02)));
  }
}

function wrapAngle(a) {
  while (a > 180) a -= 360;
  while (a < -180) a += 360;
  return a;
}

// Swap texture only when it changes, and restore the spawn display size
// (Phaser keeps the scale, so a differently-sized frame would otherwise
// render at the wrong size).
function setEnemyTexture(e, tex) {
  if (e._faceTex === tex) return;
  e._faceTex = tex;
  e.sprite.setTexture(tex);
  var s = e.dispSize || e.sprite.displayWidth;
  e.sprite.setDisplaySize(s, s);
}

function hTimeTick() {
  G.hud.timeText.setText('TIME ' + fmtTime(G.time));
  G.hud.waveText.setText(isBossWave(G.wave)
    ? 'WAVE ' + G.wave + ' — BOSS'
    : (G.intermission > 0 ? 'WAVE ' + G.wave + ' CLEAR!' : 'WAVE ' + G.wave));
}

function idleDrift(dt) {
  // Gentle ambient motion on title / game-over so the scene never looks dead.
  if (!G.scene) return;
  var t = (G.scene.time.now || 0) / 1000;
  if (G.titleUI && G.titleUI.hero) G.titleUI.hero.y = 610 + Math.sin(t * 2) * 4;
}

function startWave(n) {
  G.wave = n;
  G.waveTime = G.waveLength;
  showToast('WAVE ' + n + (isBossWave(n) ? ' — BOSS INCOMING' : ''));
  if (isBossWave(n)) spawnBoss();
  if (n >= 7) addFeat('UNSTOPPABLE');
  if (G.hud) refreshTopHUD();
}

function endWave() {
  addScore(100 * G.wave);
  showToast('WAVE ' + G.wave + ' CLEAR! +' + (100 * G.wave) + ' SCORE');
  sfxPickup();
  G.wave += 1;
  G.intermission = 3;
  if (G.hud) refreshTopHUD();
}

function updateEnemies(dt) {
  var p = G.player;
  for (var i = G.enemies.length - 1; i >= 0; i--) {
    var e = G.enemies[i];
    if (!e) continue; // gameOver() may clear the array mid-iteration
    var sp = e.sprite;
    var dx = p.x - sp.x, dy = p.y - sp.y;
    var d = Math.hypot(dx, dy) || 1;
    var nx = dx / d, ny = dy / d;
    if (e.flashT > 0) { e.flashT -= dt; if (e.flashT <= 0) sp.clearTint(); }
    if (e.hitCd > 0) e.hitCd -= dt;

    // --- behaviour per type ---
    if (e.type.id === 'spitter') {
      // Keep distance, spit projectiles.
      if (d < 220) { sp.x -= nx * e.speed * dt; sp.y -= ny * e.speed * dt; }
      else if (d > 320) { sp.x += nx * e.speed * dt; sp.y += ny * e.speed * dt; }
      e.shootCd -= dt;
      if (e.shootCd <= 0 && d < 420) {
        e.shootCd = 2.6;
        var b = G.scene.add.image(sp.x, sp.y, 'orb');
        b.setDisplaySize(18, 18); b.setDepth(7); b.setTint(0x7dff5a);
        // P3e: src tags the shooter for the game-over death-cause line.
        G.ebullets.push({ sprite: b, vx: nx * 170, vy: ny * 170, life: 3, dmg: 8, radius: 9, src: 'SPITTER' });
      }
    } else if (e.type.id === 'dasher') {
      e.dashCd -= dt;
      if (e.dashCd <= 0) { e.dashCd = 2.5 + Math.random(); e.dashing = 0.45; sp.setTint(0xff6a3d); }
      if (e.dashing > 0) {
        e.dashing -= dt;
        sp.x += nx * e.speed * 3.4 * dt; sp.y += ny * e.speed * 3.4 * dt;
        if (e.dashing <= 0) sp.clearTint();
      } else { sp.x += nx * e.speed * dt; sp.y += ny * e.speed * dt; }
    } else if (e.type.id === 'charger') {
      e.chargeCd -= dt;
      if (e.chargeState === 0 && e.chargeCd <= 0 && d < 380) {
        e.chargeState = 1; e.chargeT = 0.6; e.chargeNx = nx; e.chargeNy = ny;
        sp.setTint(0xff2e4a);
      } else if (e.chargeState === 1) {
        e.chargeT -= dt;
        if (e.chargeT <= 0) { e.chargeState = 2; e.chargeT = 0.5; sp.clearTint(); }
      } else if (e.chargeState === 2) {
        e.chargeT -= dt;
        sp.x += e.chargeNx * e.speed * 4.2 * dt; sp.y += e.chargeNy * e.speed * 4.2 * dt;
        if (e.chargeT <= 0) { e.chargeState = 0; e.chargeCd = 3 + Math.random() * 2; }
      } else { sp.x += nx * e.speed * dt; sp.y += ny * e.speed * dt; }
    } else if (e.type.id === 'ghost') {
      e.phaseT += dt;
      var cyc = e.phaseT % 4;
      sp.setAlpha(cyc < 1.2 ? 0.35 : 1);
      sp.x += nx * e.speed * dt; sp.y += ny * e.speed * dt;
    } else if (e.type.id === 'healer') {
      sp.x += nx * e.speed * dt; sp.y += ny * e.speed * dt;
      e.healT -= dt;
      if (e.healT <= 0) {
        e.healT = 1;
        for (var h = 0; h < G.enemies.length; h++) {
          var ally = G.enemies[h];
          if (ally !== e && Math.hypot(ally.sprite.x - sp.x, ally.sprite.y - sp.y) < 130 && ally.hp < ally.maxHp) {
            ally.hp = Math.min(ally.maxHp, ally.hp + 2);
          }
        }
      }
    } else {
      sp.x += nx * e.speed * dt; sp.y += ny * e.speed * dt;
    }
    if (e.crown) e.crown.setPosition(sp.x, sp.y - e.radius - 8);
    faceEnemy(e); // P2: turn toward the hero, every frame, every type

    // --- contact damage ---
    if (d < e.radius + PLAYER_RADIUS && e.hitCd <= 0) {
      e.hitCd = 0.9;
      // P3e: the killer's name rides along so game over can say who did
      // it ('ELITE BRUTE' / 'VOID BLOB' / ... — e.type.name, uppercased).
      hurtPlayer(e.dmg, sp.x, sp.y, (e.elite ? 'ELITE ' : '') + e.type.name.toUpperCase());
    }
  }
}

function hurtPlayer(dmg, fromX, fromY, source) {
  if (G.phase !== 'playing') return;
  // P3e: remember the last thing that hurt the player — if this hit
  // kills, buildGameOver prints "SLAIN BY <source>". A hit with no
  // source (shouldn't happen in play) falls back to 'THE VOID'.
  G.lastKiller = source || 'THE VOID';
  G.hp -= dmg;
  sfxHit();
  var p = G.player;
  p.setTintFill(0xff2e4a);
  G.scene.time.delayedCall(120, function () { if (p.active) p.clearTint(); });
  // Knockback away from the hit.
  var dx = p.x - fromX, dy = p.y - fromY, d = Math.hypot(dx, dy) || 1;
  p.x = Math.max(50, Math.min(1230, p.x + (dx / d) * 42));
  p.y = Math.max(150, Math.min(600, p.y + (dy / d) * 42));
  if (G.hud) refreshTopHUD();
  if (G.hp <= 0) gameOver();
}

function updateShots(dt) {
  for (var i = G.shots.length - 1; i >= 0; i--) {
    var s = G.shots[i];
    s.life -= dt;
    if (s.homing) {
      var t = s.target && s.target.sprite && s.target.sprite.active ? s.target : nearestEnemy(s.sprite.x, s.sprite.y, 700);
      if (t && !t.boss) {
        var a = Math.atan2(t.sprite.y - s.sprite.y, t.sprite.x - s.sprite.x);
        var cur = Math.atan2(s.vy, s.vx);
        var diff = a - cur;
        while (diff > Math.PI) diff -= Math.PI * 2;
        while (diff < -Math.PI) diff += Math.PI * 2;
        var na = cur + Math.max(-4.5 * dt, Math.min(4.5 * dt, diff));
        var spd = Math.hypot(s.vx, s.vy);
        s.vx = Math.cos(na) * spd; s.vy = Math.sin(na) * spd;
        s.sprite.setAngle(na * 180 / Math.PI);
      }
    }
    s.sprite.x += s.vx * dt;
    s.sprite.y += s.vy * dt;
    var dead = s.life <= 0 || s.sprite.x < -40 || s.sprite.x > 1320 || s.sprite.y < -40 || s.sprite.y > 760;
    if (!dead) {
      for (var j = G.enemies.length - 1; j >= 0; j--) {
        var e = G.enemies[j];
        if (s.hitSet[e.uid]) continue;
        if (Math.hypot(e.sprite.x - s.sprite.x, e.sprite.y - s.sprite.y) < e.radius + s.radius) {
          var r = { dmg: s.dmg, crit: false };
          damageEnemy(e, r.dmg, false);
          s.hitSet[e.uid] = true;
          if (s.pierce > 0) { s.pierce -= 1; }
          else { dead = true; break; }
        }
      }
      if (!dead && G.bossActive && G.boss) {
        var b = G.boss;
        if (Math.hypot(b.sprite.x - s.sprite.x, b.sprite.y - s.sprite.y) < b.radius + s.radius) {
          damageBoss(s.dmg, false);
          if (s.pierce > 0) s.pierce -= 1; else dead = true;
        }
      }
    }
    if (dead) {
      s.sprite.destroy();
      G.shots.splice(i, 1);
    }
  }
}

function updateEnemyBullets(dt) {
  var p = G.player;
  for (var i = G.ebullets.length - 1; i >= 0; i--) {
    var b = G.ebullets[i];
    b.life -= dt;
    b.sprite.x += b.vx * dt;
    b.sprite.y += b.vy * dt;
    var dead = b.life <= 0 || b.sprite.x < -30 || b.sprite.x > 1310 || b.sprite.y < -30 || b.sprite.y > 750;
    if (!dead && Math.hypot(p.x - b.sprite.x, p.y - b.sprite.y) < PLAYER_RADIUS + b.radius) {
      // P3e: bullets carry their shooter ('SPITTER' / 'VOID LEVIATHAN').
      hurtPlayer(b.dmg, b.sprite.x, b.sprite.y, b.src);
      dead = true;
    }
    if (dead) { b.sprite.destroy(); G.ebullets.splice(i, 1); }
  }
}

function updatePickups(dt) {
  var p = G.player;
  var i, it, d;
  for (i = G.gems.length - 1; i >= 0; i--) {
    it = G.gems[i];
    d = Math.hypot(p.x - it.sprite.x, p.y - it.sprite.y);
    if (d < G.magnet) {
      it.sprite.x += ((p.x - it.sprite.x) / (d || 1)) * 420 * dt;
      it.sprite.y += ((p.y - it.sprite.y) / (d || 1)) * 420 * dt;
    }
    if (d < 48) {
      gainXp(it.value);
      sfxPickup();
      it.sprite.destroy();
      G.gems.splice(i, 1);
    }
  }
  for (i = G.coins.length - 1; i >= 0; i--) {
    it = G.coins[i];
    d = Math.hypot(p.x - it.sprite.x, p.y - it.sprite.y);
    if (d < G.magnet) {
      it.sprite.x += ((p.x - it.sprite.x) / (d || 1)) * 420 * dt;
      it.sprite.y += ((p.y - it.sprite.y) / (d || 1)) * 420 * dt;
    }
    if (d < 48) {
      gainGold(it.value);
      sfxPickup();
      it.sprite.destroy();
      G.coins.splice(i, 1);
    }
  }
  for (i = G.chests.length - 1; i >= 0; i--) {
    it = G.chests[i];
    d = Math.hypot(p.x - it.sprite.x, p.y - it.sprite.y);
    if (d < 56) openChest(it);
  }
}

function gameOver() {
  G.phase = 'gameover';
  G.hp = 0;
  // The surge dies with the run — its wash, ring and counter must not
  // bleed onto the game-over screen.
  endSurge();
  // Clear the field visuals.
  for (var i = 0; i < G.enemies.length; i++) { if (G.enemies[i].crown) G.enemies[i].crown.destroy(); G.enemies[i].sprite.destroy(); }
  G.enemies = [];
  if (G.boss) { destroyBossSprites(G.boss); G.boss = null; G.bossActive = false; }
  if (G.hud) hideBossBar();
  try {
    if (G.score > G.best) {
      G.best = G.score;
      localStorage.setItem('void-harvest-best', '' + G.best);
    }
  } catch (e) { /* storage unavailable */ }
  sfxGameOver();
  buildGameOver();
  if (G.hud) refreshTopHUD();
}

function startRun() {
  var scene = G.scene;
  hideTitle();
  hideGameOver();
  closeDraftUI();
  // Destroy leftover field objects from the previous run.
  var i;
  for (i = 0; i < G.enemies.length; i++) { if (G.enemies[i].crown) G.enemies[i].crown.destroy(); G.enemies[i].sprite.destroy(); }
  for (i = 0; i < G.shots.length; i++) G.shots[i].sprite.destroy();
  for (i = 0; i < G.gems.length; i++) G.gems[i].sprite.destroy();
  for (i = 0; i < G.coins.length; i++) G.coins[i].sprite.destroy();
  for (i = 0; i < G.chests.length; i++) G.chests[i].sprite.destroy();
  for (i = 0; i < G.ebullets.length; i++) G.ebullets[i].sprite.destroy();
  for (i = 0; i < G.weapons.length; i++) {
    var w = G.weapons[i];
    if (w.orbitSprites) w.orbitSprites.forEach(function (s) { s.destroy(); });
    // P3: destroy the visual orbit ring + radiating bolts with the blades.
    // P3b: same for the arc sparks (energy dots riding the arcs).
    if (w.ringFx) w.ringFx.destroy();
    if (w.ringBolts) w.ringBolts.forEach(function (s) { s.destroy(); });
    if (w.arcSparks) w.arcSparks.forEach(function (s) { s.destroy(); });
    if (w.auraSprite) w.auraSprite.destroy();
  }
  if (G.boss) { destroyBossSprites(G.boss); }
  resetRun();
  if (G.player) G.player.setPosition(640, 380).clearTint().setVisible(true);
  setHUDVisible(true);
  if (G.hud) { refreshTopHUD(); refreshXpBar(); refreshSlots(); hideBossBar(); }
  showToast('WAVE 1 — SURVIVE!');
}
