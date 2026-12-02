// VOID HARVEST — 6 passives, 5 levels each. Applying one re-derives the run stats.
var PASSIVES = [
  { id: 'heart',  name: 'Iron Heart',  icon: 'icon-heart',  desc: '+20 max HP',          apply: 'hp' },
  { id: 'boots',  name: 'Swift Boots', icon: 'icon-boots',  desc: '+8% move speed',      apply: 'speed' },
  { id: 'magnet', name: 'Magnet',      icon: 'icon-magnet', desc: '+25% pickup radius',  apply: 'magnet' },
  { id: 'tome',   name: 'Tome',        icon: 'icon-tome',   desc: '+10% XP',             apply: 'xp' },
  { id: 'crown',  name: 'Crown',       icon: 'crown',       desc: '+10% gold, +5% crit', apply: 'gold' },
  { id: 'clover', name: 'Clover',      icon: 'icon-clover', desc: '+6% crit chance',     apply: 'crit' },
];

function passiveDef(id) {
  for (var i = 0; i < PASSIVES.length; i++) if (PASSIVES[i].id === id) return PASSIVES[i];
  return PASSIVES[0];
}

function ownedPassive(id) {
  for (var i = 0; i < G.passives.length; i++) if (G.passives[i].id === id) return G.passives[i];
  return null;
}

function passiveLevel(id) { var p = ownedPassive(id); return p ? p.level : 0; }

// Recompute derived stats from passive levels (called after every draft pick).
function recomputeStats() {
  G.moveSpeed = 210 * (1 + 0.08 * passiveLevel('boots'));
  G.magnet = 100 * (1 + 0.25 * passiveLevel('magnet'));
  G.xpMult = 1 + 0.10 * passiveLevel('tome');
  G.goldMult = 1 + 0.10 * passiveLevel('crown');
  G.crit = 0.05 + 0.06 * passiveLevel('clover') + 0.05 * passiveLevel('crown');
  var newMax = 100 + 20 * passiveLevel('heart');
  if (newMax !== G.maxHp) {
    var diff = newMax - G.maxHp;
    G.maxHp = newMax;
    G.hp = Math.min(G.maxHp, G.hp + Math.max(0, diff));
  }
  if (G.arcana === 'sun') G.dmgMult = 1.15; else G.dmgMult = 1;
  if (G.arcana === 'moon') G.comboWindow = 4.5; else G.comboWindow = 3;
}
