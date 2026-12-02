# VOID HARVEST — P3c-2: spitter/spiker benar-benar menghadap hero

## Bug (temuan koordinator, zoom 4x atas screenshot P3c)
Muka spitter di P3c TIDAK di sisi hero: mulut hijau meleset ~78-90° di ketiga
spitter yang di-zoom (mata di atas/mulut di bawah, mulut di atas, mulut di
kanan-atas — arah putar sama). Penyebab: `face_shift` P3c hanya menggeser
kotak muka -0,13W secara horizontal, jadi muka tetap DI TENGAH bola.
Terukur dari `spitter-face.png` P3c: sudut diam mulut (hijau) = 94,5°
(BAWAH, jam 6), mata = ~-107° (ATAS) — BUKAN 180° (KIRI) seperti asumsi
`faceEnemy` (`setAngle(theta-180)`). Rotasi itu memutar mulut ke
theta-85,5°: #1 theta 168° -> mulut 82,5° (bawah) ✓ cocok bukti;
#2 theta 20° -> mulut -65,5° (atas) ✓; #3 theta 32° -> mulut -53,5°
(kanan-atas) ✓. Tidak ada rumus rotasi yang bisa memperbaiki muka yang
posisinya di tengah — asetnya yang harus dibangun ulang.

## Perbaikan (aset, BUKAN rumus — rumus theta-180 sudah benar)
`tools/make_p3c2_assets.py` membangun ulang `game/assets/spitter-face.png`
dari `spitter.png` asli:
- Hanya fitur muka yang dipindah (mata hitam + highlight putih, mulut
  hitam, gigi putih, slime hijau + drip): di-scale (0,75 x, 0,70 y) lalu
  ditempel sebagai gugus kompak di KIRI, di tengah garis horizontal bola,
  dengan centroid mulut hijau TEPAT di 180°.
- Terukur dari aset baru: mulut hijau sudut diam 179,1° (meleset 0,9°);
  mata di atas sumbu bidik (~+15-25°, wajar: mata memang di atas mulut).
- Bekas muka lama di-inpaint difusi. Disiplin mask (3x iterasi): predikat
  gelap menangkap SEMUA outline (duri + siluet) dan mulut terhubung ke
  tepi bawah lewat drip — jadi mask dibatasi geometri (cakram mata,
  kotak mulut, zona drip) + komponen gelap yang centroid-nya di dalam
  inti muka; fragmen duri/tepi bawah di-drop. Hasil: tidak ada outline
  yang terhapus (pita hitam dasar bola utuh), tidak ada sisa hijau di
  paruh kanan (0 px), tidak ada smear hitam di atas bola. Bintik gelap
  kecil di kanan-atas adalah art asli (identik piksel-per-piksel dengan
  `spitter.png`).
- `spiker-face.png` TIDAK dibangun ulang: mata kuningnya sudah di sudut
  diam -177,8° (terukur) — hanya diverifikasi zoom.
- `game/src/loop.js`: rumus TIDAK berubah; komentar diperbarui (P3c-2 +
  angka terukur + larangan regenerate). `tools/make_p3c_assets.py`:
  baris `face_shift` spitter dikomentari + peringatan (re-run = bug balik).

## Verifikasi zoom 4x (semua crop di docs/evidence/p3c2/verify-crops/)
Hero SS1 (640,380), SS3 (640,600). "Mulut di sisi hero" = PASS.

### Spitter — mulut hijau di sisi hero (7 dicek)
| crop | hero dari spitter | mulut terlihat | hasil |
|---|---|---|---|
| ss1-spitter-287-250 | kanan-bawah ~20° | kanan-bawah (jam 4) | PASS |
| ss1-spitter-1178-240 | kiri-bawah ~165° | kiri (jam 8-9) | PASS |
| ss1-spitter-117-330 | kanan ~5° | kanan (jam 3) | PASS |
| ss1-spitter-1143-480 | kiri-atas ~191° | kiri-atas (jam 10-11) | PASS |
| ss1-spitter-306-470 | kanan-atas ~-15° | kanan-atas (jam 2) | PASS |
| ss3-spitter-140-300 | kanan-bawah ~31° | kanan-bawah (jam 4-5) | PASS |
| probe-spitter-leftup (880,560) | kiri-atas ~217° | kiri-atas (jam 10-11) | PASS |
Tidak bisa di-zoom: SS1 (900,340) tertutup charger/healer/splitter;
SS3 (1040,640) tertutup panel slot bawah. Semua arah sudah terwakili
oleh 7 di atas.

### Spiker — mata kuning di sisi hero (2 dicek, tanpa rebuild)
| crop | hero dari spiker | mata terlihat | hasil |
|---|---|---|---|
| ss1-spiker-200-380 | kanan 0° | kanan, setinggi tengah | PASS |
| ss3-spiker-1120-560 | kiri ~175° | kiri, setinggi tengah | PASS |

### Blob rotasi ±90° (probe, 2 dicek)
| crop | sudut runtime | muka terlihat | hasil |
|---|---|---|---|
| probe-blob-below-hero (640,180) | -90 (hero di bawah) | mata + drip di BAWAH, atas polos | PASS |
| probe-blob-above-hero (640,590) | +90 (hero di atas) | mata di ATAS, bawah polos | PASS |
Catatan: muka blob kontras rendah (ungu gelap di atas ungu gelap), tapi
cakram mata + drip jelas di sisi hero di keduanya; sisi lawan polos.

### Splitter — sumbu panjang menunjuk hero (probe, 2 dicek)
| crop | sudut runtime | sumbu terlihat | hasil |
|---|---|---|---|
| probe-splitter-right (400,380) | 0° (hero kanan) | horizontal 0° | PASS |
| probe-splitter-leftdown (880,180) | -40° + flipX (hero kiri-bawah ~140°) | diagonal ~140° | PASS |
Tambahan: PCA fragmen hijau SS1: err 0° dan 4° pada 2 fragmen terbersih.

### Wisp — tidak ada muka (probe, 1 dicek)
| crop | sudut runtime | terlihat | hasil |
|---|---|---|---|
| probe-wisp-left (900,380) | -180° | gugus bulat simetris, tanpa muka | PASS |
Terukur dari aset: centroid terang hanya 5,1 px dari pusat (dari 287 px)
— rotasi memang tidak teramati, sesuai desain.

## Yang TIDAK disentuh (verifikasi koordinator P3c tetap berlaku)
Brute/elite profil + perisai, hantu, dasher, charger, healer, blob
kiri/kanan, isi sudut, orbit busur (strokeCircle tetap 0), grid redup,
HUD, kartu, mata boss, game over. SS2/SS4 dilihat ulang: utuh.

## Gates
- `tools/shots-p3c.py`: 4 shot, semua <256 KiB (247.985 / 191.452 /
  199.242 / 123.692 byte), 0 pageerror.
- `main.ts`: exit 0 dua kali, dossier byte-identik,
  sha256 53a93011a37b4e1b7c9fd0a9a667b533d4eff3e992aaef38a66571147ab664c4.
- `tools/playtest-p3c.py`: 75/75 PASS, CONSOLE ERRORS: 0
  (log `docs/evidence/p3c/playtest-run.log`).

## Sisa nit (saya lihat sendiri)
- Muka blob kontrasnya rendah: mata blob nyaris tidak terbaca di ukuran
  penuh (ungu gelap di atas ungu gelap); yang terbaca adalah drip +
  siluet. Bukan bug P3c-2 (aset blob tidak diubah), tapi kalau koordinator
  mau, mata blob bisa dibuat sedikit lebih terang di polish berikut.
- Di SS1, spitter (900,340) dan di SS3, spitter (1040,640) + blob
  (920,280) + wisp (360,280) tertutup boss / panel HUD / monster lain
  pada posisi staging-nya — posisi staging itu sendiri yang menutupi,
  bukan menghadap yang salah; probe terpisah menutupi kasus-kasus itu.
