# VOID HARVEST — polish P3d: hero +20-25% bigger (Rendi 2 Dec 12:03 WIB)

Perintah: "Posisi hero kita nya di buat agak besaran dikit bisa ga, kayak terlalu kecil".
Hero berdiri (SS1 + SS3) 100x126 -> 124x156 (x1.24). Hero kecil SS2 (70x90)
dan hero terbaring SS4 (126x204) TIDAK diubah.

## Perubahan kode
- `game/src/main.js`: hero `setDisplaySize(124, 156)` (via konstanta baru).
- `game/src/state.js`: `HERO_DISPLAY_W/H = 124/156`; `PLAYER_RADIUS` 42 -> 52
  (diskalakan BERSAMA visual — kalau tetap 42, badan hero yang membesar akan
  terlihat menabrak musuh ~10px sebelum contact damage terdaftar).
- `game/src/weapons.js`: radius busur x1.24 (scythe 148->183, orbit 104->129,
  baut ringR+26 -> +32); radius orbit blade 56+Lv*4 -> 70+Lv*5. Damage check
  (+30px) dan radius damage aura TIDAK diubah. Tetap busur sabit, bukan
  lingkaran (`strokeCircle` tetap 0 di `game/src/`).
- `game/src/loop.js`: `updateHeroFacing()` kini menerapkan ulang display size
  tiap ganti tekstur (lihat "Bug 1" di bawah).

## Ukuran hero terukur (dari screenshot, BUKAN cuma angka setDisplaySize)
Sprite box (yang dirender engine, diverifikasi live saat capture):
SS1 = 124x156, SS3 = 124x156 (displayWidth/Height di halaman saat shot).
Badan terlihat (dari crop zoom 3x + alpha-bbox aset):
- SS1 (hadap kanan): badan ~50px lebar x ~150px tinggi; pedang plasma
  memenuhi sisa frame sampai lebar penuh 124px.
- SS3 (hadap atas): badan ~77px lebar x ~100px tinggi.
- Brute (pembanding): badan ~94x101px, elite ~127x137px.
Jadi hero kini figur TERTINGGI di frame selain boss (150px vs elite 137,
brute 101) dan sprite box terlebar non-boss (124 vs 102). Nuansa: badan hero
SS1 lebih sempit dari badan brute (50 vs 94px) karena pedang menempati ~60%
lebar frame hero-right — kalau Rendi masih merasa hero "kecil" dari segi
lebar badan, perbaikan berikutnya adalah komposisi aset (pedang jadi sprite
terpisah), bukan scaling lagi.

## Screenshot (screenshots/, capture ulang tools/shots-p3d.py)
- 1-combat.jpg 251.715 byte — 61 musuh, hero hadap kanan ke elite, busur
  sabit + api mengelilingi hero, HUD/panel/angka damage bersih.
- 2-levelup.jpg 194.377 byte — kartu frame emas, hero kecil di bawah kartu
  tidak berubah.
- 3-boss.jpg 205.079 byte — boss di y190 (staging), celah 2px ke puncak hero
  (boss bawah 520, hero atas 522); hero hadap atas; 18 minion; mata magenta.
- 4-gameover.jpg 126.015 byte — hero terbaring 126x204 tidak berubah.
Semua <256 KiB. 0 page error saat capture.

## Playtest (tools/playtest-p3d.py, docs/evidence/p3d/playtest-run.log)
81/81 PASS, 0 console error. Termasuk check baru P3d: hero 124x156 +
PLAYER_RADIUS 52; hero tetap 124x156 di keempat arah hadap; radius orbit
blade scythe ~75px (Lv1).

## Bug yang ketemu & diperbaiki selama P3d
1. **Ukuran hero berubah tiap hadap (bug nyata, pra-P3d).** Keempat tekstur
   hero beda ukuran frame (down 273x370, up 317x388, left 363x341, right
   369x341) dan Phaser mempertahankan scale saat setTexture — jadi hero
   ter-render 167,6x143,8 menghadap kanan dan 144x163,6 menghadap atas,
   bukan 100x126 (P3c) / 124x156 (P3d). Ketahuan karena check playtest
   membaca displayWidth 167,6. Perbaikan: loop.js menerapkan ulang
   setDisplaySize tiap ganti tekstur (pola yang sama dengan setEnemyTexture).
2. **Boot race di harness (bukan bug game).** `VH_DEBUG.start()` yang
   dipanggil sebelum Phaser createGame jalan akan ditimpa kembali ke phase
   'title' oleh createGame — capture gagal 2x dengan aim 'down'/None tanpa
   error apa pun. Perbaikan harness: shots-p3d.py + playtest-p3d.py menunggu
   `G.player` ada sebelum start. Bonus: playtest menunggu draft terbuka
   (poll, bukan fixed 12 detik) setelah run 3 crash di `G.draft == null`
   karena jam game merangkak saat renderer lambat (xp 98/100).

## Catatan balance
- PLAYER_RADIUS 42 -> 52: contact damage ~10px lebih awal (jujur terhadap
  visual yang membesar).
- Blade orbit +14px ke luar: jangkauan damage orbit ikut +14px (posisi
  sprite = pusat hit check). Aura, blaze, wand, dsb. tidak berubah.
