# VOID HARVEST — polish P3f: density SS2/SS4, boss cover (2 Des 2026)

Latar: perintah Rendi 2 Des 15:03 WIB ("Gas perbaiki panel 2 dan 4") +
15:04 WIB ("panel 1 gantikan dengan panel 3 jadi bos nya ada di panel 1").
Prinsip Rendi: di ukuran juri 250×141 teks kecil tidak kebaca walau kontras
bagus — yang selamat cuma bentuk/ikon/angka besar; yang menang DENSITAS,
bukan terang. P3e mengukur: SS2 sel juri median 13 / 77,0% gelap, SS4 sel
juri median 10 / 86,6% gelap — kedua panel nyaris hitam di ukuran juri.

## Perubahan kode
- `game/src/levelup.js` — draft (SS2):
  - dim 0.72 -> **0.18** (dua langkah: 0.40 di run 1 masih 63,2% gelap di
    sel juri; 0.18 di run 2 = 54,2%). Akar masalahnya bukan dim-nya saja:
    backdrop = arena (mean 57) x arenaShade 0.42 x dim, jadi dim 0.40 pun
    masih meninggalkan backdrop ~30 mean / ~80% gelap.
  - kartu 240x340 -> **280x360** @ y390 (tepi atas TETAP 210: titleTop
    158,5 + cardTop 210 tidak regresi); ilustrasi 120 -> **170px**
    (luas 2x), nama 22 -> **38px**; glow + neon ikut membesar.
  - **deskripsi dihapus** (teks 17px mati di ukuran juri); Lv 24px @ y494,
    key [1] 16px @ y512 (tetap di dalam panel gelap kartu, bawah ~523).
  - reroll chip y574 -> y590 (19px, padding y6); draft hero 70x90 -> 56x72
    @ y648 — tumpukan kartu/chip/hero tetap muat di atas XP bar (atas y688).
  - Perbaikan run 3: nama 40px + wrap 260 TIDAK membungkus "Missile Swarm"
    (terukur 258px, di bawah 260) — satu baris 258px meluber ~26px melewati
    panel dalam kartu (~212px) ke bingkai emas kiri-kanan (diukur presisi
    dari piksel emas di screenshot). Jadi nama 38px + wrap **210**: nama
    panjang jadi 2 baris ("MISSILE" / "SWARM") yang muat di panel; nama
    pendek tetap 1 baris. Nama y432 -> y434.
- `game/src/hud.js` — game over (SS4):
  - dim 0.78 -> **0.18** (run 1: 0.40 masih 75,2% gelap di sel juri).
  - stat box 680x134 -> **900x170** @ y290 (205..375); 6 statistik jadi
    **angka raksasa 56px** (2 baris x 3 kolom: WAVE 7 / KILLS 1285 /
    TIME 06:42 / COMBO x18 / EVOLUTIONS 3 / GOLD 2450), label 17px di
    atas tiap angka. Fill box diangkat 0x0d0618 -> **0x1e1438** (keluarga
    ungu gelap yang sama, bukan ganti palet) — fill nyaris hitam saja
    sudah 90,3% gelap dan menelan ~5 poin dark% frame.
  - restart 366 -> **398**, recap label 396 -> **428**, recap jadi **SATU
    baris** 12 ikon 56px (5 senjata + 6 passive + arcana 64px) @ y482
    + label Lv @ y514, feats 560 -> **540**, fallen hero 126x204 @ y652
    -> **150x240 @ y640** (rentang y565..715, 5px dari tepi bawah, 9px
    di bawah feats). Header tidak berubah (title y60, slain y118,
    rank y142, score y180).

## Cover swap (reorder, BUKAN recapture)
- `git mv screenshots/3-boss.jpg` -> `screenshots/1-boss.jpg`;
  `git mv screenshots/1-combat.jpg` -> `screenshots/3-combat.jpg`.
- sha256 SEBELUM = SESUDAH (bukti isi tak berubah):
  - boss: `6dba61feec97d8d4becfc1a508e9a8fbdca5cf521af003dd27002ae398f18cc9`
  - horde: `1763445922987f48ab864071d4cf874ad40c22aef232bf0e17b5b2e01868e414`
- Urutan baru: 1 = boss (cover), 2 = level-up (baru), 3 = horde,
  4 = game over (baru).

## Luminance (Pillow, full + sel juri 250x141)
| shot | P3e sel juri | P3f full | P3f sel juri | target |
|---|---|---|---|---|
| 1-boss (cover) | 52,2/42/41,6% | 52,2/41/44,2% | 52,2/42/41,6% | median >25, gelap <60% |
| 2-levelup | 32,9/13/77,0% | 56,3/34/59,0% | **56,3/37/54,2%** | median >25, gelap <60% |
| 3-combat (horde) | 56,7/45/36,2% | 56,7/43/40,4% | 56,7/45/36,2% | — (P3e, tak berubah) |
| 4-gameover | 21,1/10/86,6% | 48,6/34/64,0% | **48,6/34/62,0%** | median >20, gelap <70% |
Angka = mean / median / % piksel <40. Ambang ditetapkan SEBELUM capture
run 1; yang diiterasi adalah desain (dim 0.40 -> 0.18, fill stat box),
bukan ambang. Run 1 (dim 0.40): SS2 sel 63,2%, SS4 sel 75,2% — keduanya
meleset; run 2 (dim 0.18): SS2 54,4%, SS4 61,8% — lolos; run 3 (nama 38px
+ wrap 210 + reroll 125): SS2 54,2%, SS4 62,0% — lolos, final.

## Screenshot (screenshots/, capture tools/shots-p3f.py, run 3)
- 1-boss.jpg 248.481 byte — P3e, byte-identik (rename saja). Boss 480px,
  score 48440 / WAVE 5 — BOSS / hearts / KILLS 893 di HUD atas — kriteria
  1 cover terpenuhi (dicek playtest: bright px di panel score 6,2% +
  panel hearts 8,8%).
- 2-levelup.jpg 240.443 byte — trio TETAP Missile Swarm Lv1, Bolt Wand
  Lv3, Tome Lv1 (di-rig di harness, lihat bawah); REROLL 125 GOLD,
  GOLD 1775; kartu 280x360, ikon 170, nama 38px 2-baris ("MISSILE" /
  "SWARM"); arena + horde kelihatan di belakang; hero kecil, slot, XP bar.
- 3-combat.jpg 253.303 byte — P3e, byte-identik (rename saja).
- 4-gameover.jpg 223.929 byte — "GAME OVER / SLAIN BY VOID LEVIATHAN /
  RANK: LEGEND / FINAL SCORE 52620", 6 angka 56px (7, 1285, 06:42, x18,
  3, 2450), recap 1 baris 12 ikon + ARCANA MOON, feats 1 baris,
  hero terbaring 150x240, arena + boss-fight (gems, chest, orbit api)
  kelihatan di belakang. Semua <256 KiB. 0 page error saat capture (3 run).

## Capture (tools/shots-p3f.py)
- Menjalankan ALUR P3e penuh (staging SS1 horde 61 ekor + SS3 boss +
  minion) supaya backdrop SS2/SS4 identik kondisinya dengan P3e, tapi
  shot SS1/SS3 hanya disimpan ke tmpdir (sanity check) — screenshots/
  hanya menerima 2-levelup.jpg + 4-gameover.jpg yang baru.
- Trio SS2 di-rig di harness: `rollDraftOptions` di-override SEBELUM
  `forceDraft()` ke trio P3e persis — roll acak hanya mengenai trio itu
  ~1/286 kali. Game code tidak disentuh; playtest tetap menguji roll acak.
- REROLL 125 GOLD + GOLD 1775 dibuat lewat 3x `rerollDraft()` asli
  sesudah forceDraft (50+75+100 = 225 gold; trio sama karena rig) —
  angka TETAP P3e.
- Geometri draft ter-assert di capture: titleTop 158,5, cardTop 210,
  cardBottom 570, cardW 280, cardH 360, iconW 170, nameSize 38,
  items 26 (3x8 + reroll + hero; desc hilang).

## Playtest (tools/playtest-p3f.py, docs/evidence/p3f/playtest-run.log)
- Run 1: 0 FAIL sebelum crash harness — bug SAYA di check baru
  (`str.indexOf` gaya JS dipakai di Python, line 541) + ambang recap
  `>= 11` salah untuk alur playtest (run itu cuma punya 1 senjata +
  1 passive + arcana = 3 ikon). Keduanya diperbaiki (`.startswith()`,
  recap dibandingkan dengan jumlah milik run itu) lalu run ulang.
- Run 2: **97/99 PASS, 0 console error** — 2 FAIL keduanya evolusi
  ("evolution triggers from chest", "evolution feat recorded"). BUKAN
  regresi: kode game TIDAK BERUBAH antara run 1 dan run 2, dan kedua
  check itu LOLOS di run 1 — flake timing harness (kill elite -> chest
  -> jalan ke chest butuh tick game; di headless ~1 FPS, tunggu 2500ms
  kadang belum cukup untuk pickup ter-register). Didokumentasikan,
  run ulang.
- Run 3 (final): **99/99 PASS, 0 console error**. Stdout lengkap:
  `docs/evidence/p3f/playtest-run-final-stdout.log`. Semua check P3f
  lolos: cover boss terang (52,2/41/44,2%), SS2 sel 56,3/37/54,2%,
  SS4 sel 48,6/34/62,0%, HUD cover kelihatan, kartu 280x360/ikon 170/
  nama 38px/tanpa desc, stat 6x 56px, recap 1 baris, feats, fallen
  hero 150x240 @ y640, restart y398.

## Kriteria 1 di urutan baru
- Cover (boss): score 48440 di atas + WAVE 5 — BOSS + hearts + KILLS 893
  — terpenuhi (screenshot + check playtest).
- Game over: FINAL SCORE 52620 — terpenuhi (screenshot + check playtest
  `scoreText startswith 'FINAL SCORE '`).

## Yang TIDAK berubah
- Palet, hero 124x156 di SS1/SS3, shop (tidak ada), balance/damage,
  isi SS1/SS3 (byte-identik), PLAYER_RADIUS 52, orbit busur sabit
  (strokeCircle 0), boss 480px @ y270, eyeScale 480/660.
- Draft acak di permainan asli tetap acak (rig hanya di harness capture);
  desc kartu tetap ada di DATA kartu (cuma objek teksnya yang tidak
  dibuat) — pick/reroll tidak berubah.

## Nit sisa
- SS4: garis "PRESS R OR CLICK TO PLAY AGAIN" bersilangan dengan pusaran
  api orbit di belakangnya — masih terbaca (cyan di atas oranye) tapi
  bukan latar bersih.
- SS2: judul "LEVEL UP — CHOOSE ONE" bersinggungan dengan gem/wisp di
  belakangnya di ujung kiri — terbaca berkat glow cyan.
- SS4: boss tidak tampak di belakang dim (forceGameOver membersihkan
  boss; perilaku P3e yang sama) — yang kelihatan arena + gems + chest +
  pusaran api orbit, bukan kepala boss.
