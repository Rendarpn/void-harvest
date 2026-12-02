# VOID HARVEST — polish P3e: restage cover, lift light, death cause, boss bar (2 Des 2026)

Latar: analisis lawan (JUNKYARD BOT) + pengukuran cahaya menemukan 4 kekurangan P3d:
cover SS1 terbaca "cincin swarm neon" (hero bukan fokus), cover gelap (SS1 mean 39 /
median 12 / 76% piksel <40; lawan 59/45/45%), game over tanpa penyebab mati, dan
gaya neon-di-hitam generik. P3e memperbaiki keempatnya; SS2 level-up TIDAK disentuh
(sudah nyaris sempurna), begitu juga shop (tidak ada), palet, dan skala hero.

## Perubahan kode
- `game/src/main.js`: overlay arena `0x0a0514` alpha 0.80 -> `0x1a0a30` alpha **0.42**
  (ungu gelap; lantai kini diangkat DI ASET, overlay hanya menyelesaikan grid);
  `forceGameOver(src)` kini menerima nama pembunuh opsional.
- `game/src/state.js`: `G.lastKiller = null` (baru); `resetRun()` mengosongkannya.
- `game/src/loop.js`: `hurtPlayer(dmg, fromX, fromY, source)` mencatat
  `G.lastKiller = source || 'THE VOID'`; contact musuh mengirim
  `(elite? 'ELITE ' : '') + type.name.toUpperCase()`; peluru musuh mengirim
  `b.src`; orb spitter diberi `src: 'SPITTER'`.
- `game/src/boss.js`: burst orb boss diberi `src: 'VOID LEVIATHAN'` (boss tidak
  punya contact damage — orb inilah yang membunuh); `G.boss.eyeScale = 1` baru;
  `faceBoss()` kini me-rescale offset gaze DAN skala layer mata dengan eyeScale
  (pupil +/-133px di 660px -> +/-97px di 480px).
- `game/src/weapons.js`: busur scythe + Void Orbit diredupkan ~0.7x (core 0.85->0.60,
  glow 0.20->0.14, dst.); 6 bolt radial DISEBAR via `BOLT_DR = [0,38,-18,52,12,-30]`
  dan `BOLT_DA = [0,0.22,-0.18,0.35,-0.28,0.12]` (dulu 6 langkah 60 derajat di
  satu lingkaran — terbaca melingkar). Tetap busur sabit, bukan lingkaran
  (`strokeCircle` tetap 0 di `game/src/`).
- `game/src/hud.js`: boss bar 12 -> **20px** (back/fill y10, nama/phase y140->150,
  `bossText` diberi stroke gelap `#12081f` 4px supaya terbaca di atas duri mahkota);
  baris HUD atas digeser **+8px** (hearts 26->34, panel y6->14, dst. — draft title
  tetap lolos: titleTop 158.5 >= 156, cardTop 210); `buildGameOver()` menampilkan
  baris baru `g.slain` ("SLAIN BY " + lastKiller, 22px `#ff6a6a`, y118);
  `hideGameOver()` menghancurkannya.

## Perubahan aset (tools/make_p3e_assets.py, deterministik, dari file asli)
- **Mata blob adalah LUBANG**: interior mata di `blob.png` / `blob-left.png` /
  `blob-right.png` adalah piksel alpha-0 (sisa RGB ~102,1,102) di dalam cincin
  gelap + pupil hitam — di game, mata menampilkan lantai arena yang gelap.
  Perbaikan: flood-fill dari tepi lewat piksel alpha-0; piksel transparan yang
  tak terjangkau = lubang mata -> diisi gradien magenta panas (`#ff60e2` atas ->
  `#e026ba` bawah, alpha 255); pupil hitam (sudah opaque) tetap di atas; rim /
  highlight lavender diperterang x1.35. Mata blob kini pink terang, terbaca jelas.
  (Aset lain juga punya piksel transparan interior — mis. brute-left, icon-ember —
  tapi itu bentuk yang disengaja; HANYA aset blob yang diperbaiki.)
- **Arena** (`arena.png` 1280x720): grid cyan (lum<170) diskala x0.38; piksel bayangan
  (lum<88, lum>4, bukan grid) diangkat 70% menuju lum 88 dengan skala per-channel
  dibatasi 4.0. Arena akhir: **mean 57.1 / median 67 / gelap 24.1%** (dari
  23.3/18/88.4%). Grid di game kini ~11 lum lebih gelap dari lantai — samar,
  terbaca sebagai ubin lantai, bukan kertas grafik.

## Restage SS1 (cover) — tools/shots-p3e.py
Hero tetap di tengah (640,380) dengan halo kosong radius ~270px; horde 61 ekor ke
2/3 luar + bawah, BUKAN cincin penuh: cluster elite UR 7 (elite brute 860,250
sebagai target aim), tepi kanan 8, tepi kiri 8, band bawah 2x9, sudut 6, kantong
tengah-luar 13. Arc orbit difase ke belakang hero (scythe 2.24, orbit 1.49) dan
direduksi; pedang hero mengarah ke cluster elite (kanan-atas). Semua staging
diverifikasi geometri sebelum capture: 61 ekor, musuh terdekat non-elite >=270px
(elite 256px — aim tidak dicuri), tidak ada pasangan <30px.
- Tuning cahaya (3 run capture): run 1 (arena 45.9, overlay 0.50) SS1 51.9/34/64.1%
  — dark% meleset dari target <60%; run 2 (arena 57.1, overlay 0.32) 59.2/47/33.7%
  — terlalu vivid (ungu terang, bukan "ungu gelap"); run 3 (overlay **0.42**)
  **56.7/43/40.4%** — pas di profil lawan (59/45/45%).

## Luminance SS1 (Pillow, sebelum/sesudah)
- P3d: mean 38.5 / median 12 / gelap(<40) 75.9%
- P3e: mean **56.7** / median **43** / gelap **40.4%**
- Target P3e: median >25, gelap <60% — TERPENUHI dengan margin. SS3: 52.2/41/44.2%.

## Ukuran hero terukur (dari screenshot, BUKAN cuma angka setDisplaySize)
SS1 = 124x156, SS3 = 124x156 (displayWidth/Height di halaman saat shot) — TIDAK
berubah dari P3d. Brute 102x102 (pembanding). Hero tetap figur tertinggi di frame
selain boss.

## Screenshot (screenshots/, capture ulang tools/shots-p3e.py, run 3)
- 1-combat.jpg 253.303 byte — hero tengah dalam halo, horde ke tepi + bawah,
  mata blob pink terang, lantai ungu gelap, grid samar, pedang ke cluster elite,
  61 musuh, HUD 3 panel, damage numbers, slot, XP bar. Score 18000 / kills 372.
- 2-levelup.jpg 210.527 byte — TIDAK DIUBAH (staging sama seperti P3d; draft
  titleTop 158.5, cardTop 210).
- 3-boss.jpg 248.481 byte — boss 480px di (640,270): atas y30, bawah y510, hero
  atas y522 (celah 12px); kepala + mahkota TIDAK terpotong; boss bar merah tebal
  20px di tepi atas; label "VOID LEVIATHAN" terbaca (stroke gelap); mata magenta;
  18 minion menghadap hero. Boss HP 4152 (orbit sempat mengenainya saat staging).
- 4-gameover.jpg 148.963 byte — "GAME OVER / SLAIN BY VOID LEVIATHAN / RANK:
  LEGEND / FINAL SCORE 52620", hero terbaring [652,126,204].
Semua <256 KiB. 0 page error saat capture (3 run).

## Playtest (tools/playtest-p3e.py, docs/evidence/p3e/playtest-run.log)
- Run final (2 Des ~14:52 WIB, builder lanjutan — run ulang setelah builder
  sebelumnya mati kena restart): **91/91 PASS, 0 console error**. Stdout
  lengkap dengan nilai tiap check: `docs/evidence/p3e/playtest-run-final-stdout.log`.
- Run pertama P3e (89/91) punya 2 FAIL — keduanya **flake harness timing,
  BUKAN regresi game**. Tidak ada perubahan kode game antara kedua run;
  run ulang dengan kode yang sama lolos 91/91:
  1. `player moves down (S)`: gerakan bawah pakai jalur yang sama persis
     dengan kanan (input.js: down = KeyS; loop.js: ky dihitung simetris
     dengan kx; moveSpeed 210, dt clamp 0.05 -> maks 10,5px/frame). Di
     headless ~1 FPS, hold 1500ms = 1-2 frame; run pertama dapat <=5px
     (ambang +5), run final +21px ([661,380] -> [661,401] = 2 frame).
     Komentar harness sendiri mencatat run 2: D +10,5, S +7 — check ini
     memang marginal by design, bukan gerakan yang rusak.
  2. `arcana draft offered after first boss`: urutan boss-death -> chest ->
     arcana jalan di game-time; di ~1 FPS, poll 15x1s wall ~= 0,75 dtk
     game-time, kadang belum cukup — run pertama phase masih 'playing'
     saat dibaca, tapi draft TERBUKA sesaat sesudahnya (check berikut
     "arcana picked" lolos MOON di run yang SAMA — tombol "1" hanya
     bekerja kalau draft terbuka). Run final: phase 'draft' saat dicek,
     arcana MOON ter-pick.
- Luminance SS1 dikonfirmasi ulang (Pillow, venv imgtools): mean 56.7 /
  median 43 / gelap 40.4% — sama persis dengan klaim note, target
  median >25, gelap <60% TERPENUHI. SS3: 52.2/41/44.2% (cocok dengan note).

## Bug yang ketemu & diperbaiki selama P3e
1. **Playtest: check boss-top tidak men-stage Y boss (bug harness, bukan game).**
   Check eyeScale mengukur `top = sprite.y - displayHeight/2` tanpa memindah boss
   ke y270 dulu — boss masih di spawn y152, top -87, FAIL. Perbaikan: evaluate
   kini `setPosition(640, 270)` SEBELUM `faceBoss()`, persis seperti staging
   capture (top 30). EyeScale sendiri lolos (+/-97px, layer 0.727).
2. **Playtest: draft level-up tidak pernah terbuka di headless lambat (bug harness,
   bukan game).** Jam game merangkak ~1 FPS saat renderer sarat (TIME 00:01
   setelah 12 detik wall; 7 kill -> xp 5 dari 100), sehingga gem dari 6 blob
   tidak sampai ke pemain dalam 40x poll — draft tidak terbuka, lalu tombol "r"
   (reroll) malah me-RESTART run (R = restart di luar draft) dan mengosongkan
   gold 500->0; 6 check draft runtuh berantai. Mekanisme draft sendiri terbukti
   jalan (boss kill -> draft -> arcana MOON lolos). Perbaikan: setelah
   `setStats({xp: 98, xpNeed: 100})`, playtest memanggil `gainXp(5)` — jalur
   level-up ASLI game (pendingDrafts +1, draft dibuka loop update) — lalu poll
   15x. Kaitan kill -> XP sudah dibuktikan check sebelumnya.
3. **Capture run 1: elite liar + tumpukan blob bawah.** `eliteTimer` men-spawn elite
   dasher di tengah jeda RAF (62 musuh, score 18180), dan band bawah memakai
   filler yang menumpuk. Perbaikan: `G.spawnTimer = 5; G.eliteTimer = 30`
   diparkir dalam evaluate YANG SAMA dengan `VH_DEBUG.start()`; band bawah
   di-layout ulang sebagai grid 3x3 per sisi; kantong tengah diperluas ke 13.
   Run 2+: tepat 61 musuh, score 18000 / kills 372.
4. **Overlay 0.32 terlalu terang (bukan bug, tuning).** Lihat "Tuning cahaya" di
   atas — 0.42 adalah titik tengah antara P3d yang gelap dan run 2 yang vivid.

## Yang TIDAK berubah
- Monster count 61; HUD 3 panel; slot senjata/passive; XP bar; SS2 level-up;
  hero 124x156; PLAYER_RADIUS 52; orbit tetap busur sabit (strokeCircle 0);
  tidak ada shop; tidak ada ganti palet; tidak ada perubahan balance/damage
  (perubahan arc/bolt hanya visual).
