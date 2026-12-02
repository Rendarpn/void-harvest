# VOID HARVEST — polish P3g: cover re-stage + SS4 labels/slain/vortex (2 Des 2026)

Latar: perintah Rendi 2 Des 15:58 WIB ("Gas perbaiki semua") — RONDE POLISH
TERAKHIR. Tiga hal saja: (A) cover re-stage, hero besar + jelas bertarung,
minion dirapatkan; (B) SS4: label statistik + SLAIN BY dibesarkan, pusaran
api di belakang BUILD RECAP diredupkan; (C) TIDAK DISENTUH: palet, SS2, SS3,
hero re-scale global, shop/campaign, balance/damage.

## A. Cover re-stage (staging HARNESS saja, tools/shots-p3g.py — game code tidak berubah)
- Hero tp (640,600) -> **(640,515)**: berdiri point-blank di bawah dagu
  boss (sprite top 437, boss bawah 510; ujung helm menyentuh dagu, tidak
  ketutup — hero depth 10 di atas boss depth 6). Di P3f hero melayang
  58px di bawah boss dengan kaki di belakang bar slot; sekarang dia
  menempel di boss, menghadap ke atas (facing 'up', aimTarget boss),
  busur scythe/orbit difase menyapu KE ATAS ke arah boss (scythe -2.47,
  orbit -3.22, terukur -2.21/-2.96 sesudah drift), +1 angka damage
  staged '214' emas di (565,478) — tepat di tempat ayunannya mendarat
  di dagu boss. Boss TETAP 480px @ y270 (art tidak diubah), hero TETAP
  native 124x156 (bukan re-scale — staging hanya memindah posisi).
- 26 minion (16 anchor tepi P3f + **10 ring baru** di sekitar boss):
  brute (330,240)/(950,240), spitter (345,355)/(935,355), dasher
  (320,470)/(960,470), ghost (350,150)/(930,150), wisp (290,555)/
  (990,555). Aturan ring (semua terukur di capture): di luar kotak
  sprite boss (x400-880, y30-510 — minion depth 5 akan ditelan boss
  depth 6 kalau di dalam), >=323px dari hero (boss 245px tetap musuh
  terdekat, aim 'up' lolos try 0), >=90px dari minion tetangga.
  (360,280)/(920,280) P3f dihapus — ring menguasai zona itu (brute
  (330,240) cuma 39px dari wisp lama). Grid ungu tengah yang kosong
  di P3f kini terisi.
- Skor cover ikut staging live (bukan angka tetap): SCORE 48260,
  KILLS 892 (P3f: 48440/893 — selisih dari kill saat staging sebelum
  freeze; kriteria 1 cuma butuh HUD-nya kelihatan, nilainya hidup).

## B. SS4 game over (game/src/hud.js — SATU-SATUNYA file game yang berubah)
- SLAIN BY **22 -> 44px (tepat 2x)** @ y114, + stroke gelap 6px + glow
  blur 16. Terukur di piksel: baris merah 98..128 = 31px tinggi (P3f:
  14px) — di sel 250x141 jadi ~6px, kebaca.
- Header reflow di sekelilingnya: title 84 -> **76px** @ y50, rank
  26 -> **24px** @ y142, score tetap 44px @ y184. Stat box 900x170
  @ y290 -> **900x190 @ y303** (208..398); restart 398 -> **412**,
  recap label 428 -> **436**; feats (540) + fallen hero (640) tidak
  bergerak.
- Label statistik **17 -> 26px**, warna #8fa8c8 -> **#cfe8ff** +
  stroke gelap 3px (di sel 250x141: ~3px abu-abu tak terbaca ->
  ~5px tebal kontras tinggi). Angka tetap 56px. Baris: label
  y216/y306, nilai y246/y336 (pitch 90, pad bawah 6px).
- Box fill **0x1e1438 -> 0x322258** (keluarga ungu gelap yang sama,
  bukan ganti palet) supaya box yang lebih besar tidak menambah
  dark% di ukuran juri.
- Pusaran api diredupkan: sumbernya BUKAN arena — probe
  (/tmp/probe-vortex.py, dump objek di band recap y400..570)
  membuktikan pusaran itu FX senjata yang membeku di sekitar pemain
  (ringFx arcs, ringBolts, arcSparks, orbitSprites 'slash'/'orb',
  aura) — semuanya depth 6 di belakang UI. `buildGameOver()` kini
  mengeset alpha mereka ke **0.12** (aura 0.08). AMAN: `update()`
  berhenti men-tick senjata di fase 'gameover' (loop.js:5-10) jadi
  alpha beku; `startRun()` menghancurkan semua FX + `resetRun()`
  membangun senjata baru, jadi tidak bocor ke run berikutnya.
  (Playtest membuktikan: semua FX alpha 0.12 sesudah game over.)

## Luminance (Pillow, full + sel juri 250x141)
| shot | P3f sel juri | P3g full | P3g sel juri | target |
|---|---|---|---|---|
| 1-boss (cover) | 52,2/42/41,6% | 53,2/41/44,4% | **53,3/43/41,4%** | median >25, gelap <60% |
| 2-levelup | 56,3/37/54,2% | 56,3/37/54,2% | 56,3/37/54,2% | tak berubah |
| 3-combat (horde) | 56,7/45/36,2% | 56,7/45/36,2% | 56,7/45/36,2% | tak berubah |
| 4-gameover | 48,6/34/62,0% | 50,9/39/51,1% | **50,9/39/51,3%** | median >20, gelap <60% |
Angka = mean / median / % piksel <40. SS4 membaik **10,7 poin**
(62,0% -> 51,3%): label lebih besar + terang, fill box lebih
terang, pusaran diredupkan. Ambang ditetapkan SEBELUM capture run 1;
run 1 langsung lolos keduanya — tidak ada iterasi ambang.

## Screenshot (screenshots/, capture tools/shots-p3g.py, run 1)
- 1-boss.jpg 258.602 byte — BARU (capture nyata, bukan rename).
  Hero 124x156 @ y437..593, teal hero terukur 3.094px di kotak
  sprite-nya (kotak kontrol di wajah boss: 521px); boss 480px,
  SCORE 48260 / WAVE 5 — BOSS / KILLS 892 / COMBO x18, boss bar
  VOID LEVIATHAN, 26 minion, chest + gems. <256 KiB.
- 2-levelup.jpg 240.443 byte — P3f, byte-identik
  (sha `2cf448b1…`).
- 3-combat.jpg 253.303 byte — P3f, byte-identik
  (sha `17634459…`).
- 4-gameover.jpg 228.651 byte — BARU. "GAME OVER / SLAIN BY VOID
  LEVIATHAN (44px) / RANK: LEGEND / FINAL SCORE 52620", 6 angka
  56px + label 26px, recap 1 baris 12 ikon + ARCANA MOON, feats,
  fallen hero 150x240, pusaran api redup di belakang recap. <256 KiB.
- 0 page error saat capture. Geometri game-over ter-assert di
  capture: title 76 @ y50, slain 44 @ y114, rank 24 @ y142,
  score 44 @ y184, box 900x190 @ y303 fill 0x322258, label 26px,
  nilai 56px, restart 412, recap 436.
- Dilihat sendiri ukuran penuh + judge-768: cover 768x432 terbaca
  "aku sedang melawan boss" (hero + boss + swarm, bukan wallpaper
  boss); sel SS4 250x141: GAME OVER, SLAIN BY, FINAL SCORE 52620,
  6 angka raksasa + labelnya, dan baris recap terbaca.

## Capture (tools/shots-p3g.py)
- Alur P3e penuh tetap jalan (staging SS1 horde 61 ekor + SS3 boss +
  minion) supaya backdrop SS2/SS4 identik kondisinya dengan P3f,
  tapi shot SS1/SS2 hanya ke tmpdir — screenshots/ hanya menerima
  1-boss.jpg + 4-gameover.jpg yang baru. Scope guard di akhir
  skrip: sha SS2/SS3 HARUS sama dengan P3f, kalau berubah assert
  gagal.
- Trio SS2 tetap di-rig di harness (P3e); draft geometry tetap
  ter-assert (280x360, ikon 170, nama 38px, 26 item).

## Playtest (tools/playtest-p3g.py, docs/evidence/p3g/playtest-run.log)
- Run 1: **105/105 PASS, 0 console error**. Semua check P3g lolos:
  cover terang (53,2/41/44,4%), SS4 sel 50,9/39/51,3% (<60%),
  SS2/SS3 byte-identik, hero-box teal 3.094 (>2.000), vortex FX
  alpha 0.12 semua, box 900x190 @ y303 + title 76px, slain 44px
  @ y114, label 26px #cfe8ff, restart 412 / recap 436, fallen hero
  + feats + recap 1 baris tetap.
- Run 2 (konfirmasi, stdout lengkap:
  `docs/evidence/p3g/playtest-run-final-stdout.log`): **105/105
  PASS, 0 console error.**

## Dossier (main.ts, BUKAN CLI kit)
- `MAKEFUN_OUTPUT_DIR=$PWD/out node main.ts` 2x, exit 0 dua kali,
  byte-identik. sha256 `out/dossier.json`:
  `d81cb8956ac2c82fc061470e582e3635c23cdd21a2a8c5837754e3c5eae2192a`
  (1.420.066 byte). Warning node soal module type sudah ada
  sebelumnya, tidak berpengaruh.

## Kriteria 1
- Cover (boss): score 48260 + WAVE 5 — BOSS + hearts + KILLS 892 —
  terpenuhi (screenshot + check playtest).
- Game over: FINAL SCORE 52620 — terpenuhi (screenshot + check
  playtest `scoreText startswith 'FINAL SCORE '`).

## Yang TIDAK berubah
- Palet (ungu kit v1), hero 124x156 global + PLAYER_RADIUS 52,
  shop (tidak ada), balance/damage, isi SS2/SS3 (byte-identik),
  boss 480px @ y270 (art tidak diubah), orbit busur sabit
  (strokeCircle 0), draft acak di permainan asli tetap acak
  (rig hanya di harness capture), dim game-over tetap 0.18.
- Satu-satunya file game yang berubah: `game/src/hud.js`
  (buildGameOver saja). File baru: tools/shots-p3g.py,
  tools/playtest-p3g.py, tools/judge-sheet-p3g.py,
  docs/evidence/p3g/.

## Nit sisa
- SS4: sisa pusaran api SANGAT redup masih kelihatan di belakang
  ikon recap tengah (arena + FX 0.12) — ikon sudah terbaca jelas,
  bukan bubur lagi; meredupkan ke 0 tidak dicoba karena akan
  mematikan sisa konteks arena di belakang recap.
- SS4: label statistik di sel 250x141 terbaca sebagai kata-kata
  kecil yang terang (~5px) — itu batas fisik sel; di ukuran penuh
  semuanya tajam.
- Cover: helm hero menyentuh dagu boss (sengaja, point-blank) —
  ujung dagu bawah boss sedikit tertutup helm; mulut/gigi boss
  tetap kelihatan penuh.
- Cover: skor/kills staging hidup (48260/892 vs 48440/893 di P3f)
  karena kill saat staging sebelum freeze — bukan angka tetap.
