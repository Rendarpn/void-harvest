// VOID HARVEST — 12 evolutions. A Lv5 weapon + its paired Lv3+ passive + a
// chest from an elite or boss evolves the weapon into a stronger form.
var EVOLUTIONS = [
  { weapon: 'scythe',  passive: 'boots',  name: 'STORM REAPER',   icon: 'icon-scythe',  desc: 'Blades x2, damage x2' },
  { weapon: 'wand',    passive: 'tome',   name: 'ARC LIGHTNING',  icon: 'icon-wand',    desc: 'Chain lightning bolts' },
  { weapon: 'blaze',   passive: 'clover', name: 'INFERNO EDGE',   icon: 'icon-blaze',   desc: 'Huge burning arcs' },
  { weapon: 'frost',   passive: 'magnet', name: 'GLACIER LANCE',  icon: 'icon-frost',   desc: 'Pierces everything' },
  { weapon: 'storm',   passive: 'crown',  name: 'TEMPEST CROWN',  icon: 'icon-storm',   desc: 'Strikes 3 foes at once' },
  { weapon: 'orbit',   passive: 'boots',  name: 'EVENT HORIZON',  icon: 'icon-orbit',   desc: 'Massive orbiting void' },
  { weapon: 'aura',    passive: 'heart',  name: 'PHOENIX AURA',   icon: 'icon-ember',   desc: 'Wide burning aura' },
  { weapon: 'missile', passive: 'clover', name: 'DOOM BARRAGE',   icon: 'icon-missile', desc: 'Missile storm' },
  { weapon: 'wand',    passive: null,     union: 'storm',  name: 'SKYFALL',       icon: 'icon-storm',   desc: 'Bolt Wand + Storm Ring' },
  { weapon: 'scythe',  passive: null,     union: 'orbit',  name: 'GALAXY RING',   icon: 'icon-orbit',   desc: 'Scythe + Void Orbit' },
  { weapon: 'blaze',   passive: null,     union: 'frost',  name: 'THERMAL EDGE',  icon: 'icon-blaze',   desc: 'Blaze Edge + Frost Shard' },
  { weapon: 'aura',    passive: null,     union: 'missile', name: 'METEOR SHOWER', icon: 'icon-missile', desc: 'Ember Aura + Missiles' },
];

// Evolutions whose conditions are met right now (weapon owned, not evolved).
function readyEvolutions() {
  var out = [];
  for (var i = 0; i < EVOLUTIONS.length; i++) {
    var ev = EVOLUTIONS[i];
    var w = ownedWeapon(ev.weapon);
    if (!w || w.level < 5 || w.evolved) continue;
    if (ev.union) {
      var u = ownedWeapon(ev.union);
      if (!u || u.level < 5 || u.evolved) continue;
    } else if (passiveLevel(ev.passive) < 3) continue;
    out.push(ev);
  }
  return out;
}

function anyEvolutionReady() { return readyEvolutions().length > 0; }

// Open a chest: evolve the first ready evolution, else pay out gold.
function openChest(chest) {
  chest.sprite.destroy();
  var idx = G.chests.indexOf(chest);
  if (idx >= 0) G.chests.splice(idx, 1);
  G.stats.chestsOpened += 1;
  var ready = readyEvolutions();
  if (ready.length) {
    var ev = ready[0];
    var w = ownedWeapon(ev.weapon);
    w.evolved = true;
    w.evoName = ev.name;
    w.evoIcon = ev.icon;
    if (ev.union) {
      var u = ownedWeapon(ev.union);
      if (u) { u.evolved = true; u.evoName = ev.name; u.evoIcon = ev.icon; }
    }
    G.evolutions += 1;
    addFeat('EVOLUTION!');
    showToast('EVOLVED: ' + ev.name + '!');
    sfxEvolve();
    burstParticles(G.player.x, G.player.y, 0xffd24a, 22);
  } else {
    gainGold(60);
    showToast('CHEST: +60 GOLD');
    sfxPickup();
  }
  if (G.hud) refreshSlots();
}
