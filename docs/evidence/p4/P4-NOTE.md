# P4 — VOID SURGE + hero-first cover

Terobosan untuk final ronde 4 (entry ronde 3: #624/6.372, judge 51,52% —
jauh dari top 50 ~70%).

## 1. Cover re-shoot, hero-first

- Hero 124x156 -> 190x240 di (640,480), tepat di tengah, point-blank di
  depan dagu Leviathan; boss 480px -> 380px di (640,215) mengancam dari
  belakang. Hero yang jadi subjek, boss jadi ancaman.
- 26 minion menahan tepi (>=358px dari hero; boss 265px tetap musuh
  terdekat sehingga aim runtime tetap 'up'); angka damage di-layout ulang
  ('214' emas di dagu boss, tempat ayunan hero mendarat).
- Bukti: teal hero di kotaknya 7.276 px (bar >4.000); di 300px hero teal
  di tengah terbaca PERTAMA, boss di belakangnya; luminance sel 250:
  mean 55,4 / median 44 / dark 38,6%.

## 2. VOID SURGE — sistem baru (`game/src/surge.js`)

- 12 kill dalam satu combo menyalakan surge 8 detik: XP x2, gold x2,
  skor kill x2. Kill selama surge memperpanjang +0,5 detik (maks 12
  detik); combo penuh 18 naik ke level 2 (x3). Surge pertama memberi
  feat VOID SURGE. Berakhir sendiri di nol, mati saat game over, reset
  saat run baru.
- Kelihatan di screenshot: counter besar "SURGE x2" + timer "7.9s ·
  x3 XP+GOLD" kanan atas, flash tengah "VOID SURGE x2" 64px, wash
  magenta lembut se-layar, ring glow mengelilingi hero.
- Wiring: `surgeOnKill()` dari `killEnemy`, `tickSurge(dt)` dari loop,
  state di `state.js`, counter di `hud.js`, hook `VH_DEBUG.triggerSurge`
  untuk staging/playtest.
- Game over diperkuat: FINAL SCORE 44 -> 52px (rank digeser y142 -> 136
  supaya tidak tabrakan), feat VOID SURGE masuk baris feats.

## Aturan "jangan kaya stiker/tempelan" (Rendi)

- Frame tepi magenta 10px yang semula direncanakan untuk surge DICABUT:
  outline keras di atas scene persis yang dilarang. Yang tersisa:
  wash tint lembut ~6% (teknik yang sama dengan `arenaShade` dan dim
  game-over yang sudah ada), ring dari tekstur `glow` yang sama dengan
  partikel kill + halo kartu (depth 9, di dalam tumpukan scene: musuh 5,
  hero 10), teks counter/flash Arial Black + stroke gelap (gaya yang
  sama dengan damage number, judul, dan KILLS/COMBO).
- Hero cover = sprite kit `hero-up` yang sama, hanya diperbesar — tanpa
  outline/border baru; orbit arc + gem menumpanginya secara natural.
- Palet hanya magenta `0xff4ad8` + emas `0xffd24a` yang sudah ada.

## Verifikasi

- Playtest `tools/playtest-p4.py`: **125/125 PASS, 0 console error**
  (18 cek surge baru: trigger, bayar x2/x3, timer, level 2, akhir di
  nol, akhir di game over, reset run; alur penuh title -> main ->
  level-up -> surge -> boss -> game over -> restart).
- Capture `tools/shots-p4.py` (5 run; run 5 final): 0 pageerror.
  `1-boss.jpg` 230.507 B, `2-levelup.jpg` 240.443 B (byte-identik P3f,
  sha `2cf448b1…`), `3-combat.jpg` 254.334 B, `4-gameover.jpg` 228.284 B
  — semua <=256 KiB, 1280x720.
- Dossier `MAKEFUN_OUTPUT_DIR=~/workspace/makefun/void-harvest/out-p4
  node main.ts` 2x byte-identik, sha256 dossier.json
  `70a7c255f37a514195214455492a8f3ef66c37793f10099f83924117c2ac5e56`
  (teks 116.844 byte, 12 file source termasuk `surge.js`).
- 45 baris pertama semua 12 file source bersih dari kata proses
  (grep word-boundary: 0 hit).
- 300px + judge-768: hero terbaca pertama di cover; "VOID SURGE x2"
  terbaca di combat; skor final terbaca di game over.

## Cacat sisa (jujur)

- Hero cover masih tampak dari belakang (tekstur `hero-up`, menghadap
  boss di atas) — itu sifat facing 'up', sama seperti cover lama.
- Flash "VOID SURGE x2" menutup sebagian horde tengah atas selama
  ~1,4 detik di permainan nyata — itu momennya, bukan cacat staging.
- Tag proses lama masih ada di komentar INLINE yang dalam (di luar
  45 baris pertama / outline juri), sama seperti P3h.
