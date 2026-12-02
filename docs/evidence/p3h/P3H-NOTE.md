# P3h — polish TERAKHIR: hide live hero sprite in game over (SS4 only)

Scope SEMPIT: hanya `screenshots/4-gameover.jpg`. Tidak ada perubahan palet,
balance, atau fitur lain. Tidak ada submit.

## Cacat (dari zoom user, dikonfirmasi)

Di `screenshots/4-gameover.jpg` (P3g) ada DUA hero: hero BESAR yang rebah di
bawah (figur teal, helm besar di kanan, scythe biru di kiri bawah — visual
"fallen hero" yang disengaja) PLUS satu hero KECIL tambahan yang berdiri tegak
di tengah, tepat di atas hero besar (helm bundar teal + badan kecil, ~1/3
ukuran hero besar, sekitar x 550-700, y 480-600 di 1280x720).

## Akar masalah

`gameOver()` (loop.js) membersihkan enemies + boss, tapi TIDAK PERNAH
menyembunyikan `G.player`. `buildGameOver()` (hud.js) menaruh dim hanya
alpha 0.18, jadi sprite live player (124x156, di titik mati 640,515, depth 10)
tetap ke-render menembus dim sebagai hero kedua yang berdiri tegak — tepat di
atas fallen hero (depth 41).

## Perbaikan (1 baris kode game)

`game/src/hud.js`, `buildGameOver()`, di baris pertama setelah
`setHUDVisible(false)`:

```js
if (G.player) G.player.setVisible(false);
```

`startRun()` sudah me-`setVisible(true)` lagi, jadi hide ini tidak bisa bocor
ke run berikutnya (playtest membuktikannya: "P3h live player visible again
after restart" PASS). Ini perbaikan game sungguhan, bukan staging-only:
di permainan nyata pun player yang mati tidak lagi kelihatan berdiri di
belakang layar game over.

## File yang berubah

- `game/src/hud.js` — 1 baris + komentar P3h (8 baris diff).
- `screenshots/4-gameover.jpg` — re-capture dari staging harness yang sama
  (1280x720, 229.182 byte, ≤256 KiB). BUKAN edit JPG manual.
- `tools/shots-p3h.py` — salinan shots-p3g.py + assert P3h (live player
  `visible == False`, fallen hero `visible == True`).
- `tools/playtest-p3h.py` — salinan playtest-p3g.py + 3 cek P3h (hidden saat
  game over, fallen tetap terlihat, muncul lagi setelah restart R).
- `tools/judge-sheet-p3h.py` — salinan judge-sheet-p3g.py (path p3h).
- `docs/evidence/p3h/` (baru) — `judge-768.jpg`, `judge-sheet-p3h.jpg`,
  `1..4-300px.jpg`, `cell-1..4-250.jpg`, `ss4-center-crop.jpg`,
  `playtest-run.log`, `playtest/`, `P3H-NOTE.md` (file ini).

## Verifikasi

- **Hero kecil HILANG (mata sendiri):** `screenshots/4-gameover.jpg` ukuran
  penuh + crop tengah (`docs/evidence/p3h/ss4-center-crop.jpg`,
  x 450-950, y 330-720) — area tengah kini hanya latar arena + vortex redup;
  SATU hero tersisa: hero besar yang rebah di bawah. Assert harness juga
  lolos: live player `visible False`, fallen `visible True`.
- **Scope guard — byte-identik P3g:**
  - `1-boss.jpg` sha256 `5bd95607d976b7cfeaebc8b5fd9c2d83ef658ec9fa493f7db5eca84f516dc0b2`
    (harness sempat me-re-capture cover 261.580 byte karena drift fase arc;
    dikembalikan ke byte P3g via `git checkout HEAD` karena scope P3h
    hanya SS4).
  - `2-levelup.jpg` sha256 `2cf448b12eeff5336e006cf6d646e1ab51c2074cc08822125f4e5c0c95869c80`
  - `3-combat.jpg` sha256 `1763445922987f48ab864071d4cf874ad40c22aef232bf0e17b5b2e01868e414`
  - Assert sha di akhir `shots-p3h.py` lolos untuk SS2/SS3.
- **Playtest:** 108/108 PASS — dihitung sendiri dari
  `docs/evidence/p3h/playtest-run.log` (108 baris `PASS`, 0 baris `FAIL`),
  0 console error. Ketiga cek P3h PASS.
- **Luminance SS4 (sel juri 250x141, threshold dark = luminance <40):**
  mean 50,9 / median 39 / dark 51,3% — target gelap <60% TERPENUHI
  (P3f 62,0%). Full-size: mean 50,9 / median 39 / dark 51,1%.
- **Dossier:** `MAKEFUN_OUTPUT_DIR=$PWD/out node main.ts` 2x, byte-identik.
  sha256 `dossier.json`:
  `5c9ff3ad7840ee3729df9123f55c0b67442975d0689dad2802cf815ef4854570`
- **Staging:** `shots-p3h.py` `pageerrors: []`, gameover state `gameover`,
  `lastKiller: VOID LEVIATHAN`, slain line `SLAIN BY VOID LEVIATHAN`,
  geometri game over P3g tidak berubah (title 76px, slain 44px, stat box
  900x190 @ y303, restart y412, recap y436).

## Catatan proses

- Percobaan playtest pertama mati kena restart service di tengah jalan
  (tidak ada log, tidak ada proses tersisa) — dijalankan ulang dari awal
  sampai selesai, hasil di atas dari run kedua yang bersih.
- 5 file untracked lama di `docs/evidence/p3e/` (cell-ss2/3/4-256.jpg,
  compare-junkyard.jpg, judge-768.jpg) BUKAN milik P3h — tidak disentuh.
