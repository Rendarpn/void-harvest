// VOID HARVEST — entrypoint: copy game/ + screenshots/ into the output dir and
// write dossier.json with the kit's buildDossier. Node 22 stdlib only.
// Deterministic: two runs over the same repo write byte-identical output.
import { cpSync, existsSync, mkdirSync, writeFileSync, closeSync, lstatSync, openSync, readdirSync, readSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  buildDossier, DOSSIER_MAX_BYTES, DOSSIER_MAX_IMAGES, DossierError,
  GAME_PATH_MAX_BYTES, INDEX_HTML_MAX_BYTES,
} from './vendor/makefun-game.ts';
import type { DossierCaps } from './vendor/makefun-game.ts';

const REPO_ROOT = fileURLToPath(new URL('.', import.meta.url));
const OUT_DIR = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';

const CAPS: DossierCaps = {
  text_max_bytes: 163840,
  screenshots: { max: 4, max_bytes: 262144 },
  game_max_files: 993,
  game_max_bytes: 50331648,
  game_path_max_bytes: 1000,
};

const PNG_MAGIC = [0x89, 0x50, 0x4e, 0x47];
const JPEG_MAGIC = [0xff, 0xd8, 0xff];
const SHOT_NAME = /^[A-Za-z0-9._-]{1,128}$/;

function walkFiles(dir: string, base: string, out: string[]): void {
  for (const name of readdirSync(dir).sort()) {
    const full = join(dir, name);
    const rel = base ? base + '/' + name : name;
    const st = lstatSync(full);
    if (st.isDirectory()) {
      out.push(rel + '/');
      walkFiles(full, rel, out);
    } else if (st.isFile()) {
      out.push(rel);
    } else {
      out.push(rel + ' (not a plain file)');
    }
  }
}

function readMagic(path: string, n: number): number[] {
  const fd = openSync(path, 'r');
  try {
    const buf = Buffer.alloc(n);
    const got = readSync(fd, buf, 0, n, 0);
    return Array.from(buf.subarray(0, got));
  } finally {
    closeSync(fd);
  }
}

function startsWith(bytes: number[], magic: number[]): boolean {
  return magic.every((b, i) => bytes[i] === b);
}

// My own refusal report: re-check every gate limit from disk and list each
// violation on its own line, so a failed run says exactly what to fix.
function refusalReport(outDir: string): string[] {
  const reasons: string[] = [];
  const gameDir = join(outDir, 'game');
  const shotDir = join(outDir, 'screenshots');
  const entries: string[] = [];
  if (!existsSync(gameDir)) {
    reasons.push('game/: missing directory');
  } else {
    walkFiles(gameDir, '', entries);
    let totalBytes = 0;
    let indexBytes = -1;
    for (const rel of entries) {
      if (rel.endsWith('/')) continue;
      const full = join(gameDir, rel);
      const st = lstatSync(full);
      totalBytes += st.size;
      const pathBytes = Buffer.byteLength(rel, 'utf8');
      if (pathBytes > GAME_PATH_MAX_BYTES) {
        reasons.push(`game/${rel}: path is ${pathBytes} UTF-8 bytes, over ${GAME_PATH_MAX_BYTES}`);
      }
      if (rel === 'index.html') indexBytes = st.size;
    }
    if (entries.length > 993) {
      reasons.push(`game/: ${entries.length} files and directories, over 993`);
    }
    if (totalBytes > 50331648) reasons.push(`game/: ${totalBytes} bytes in all, over 50331648`);
    if (indexBytes < 0) reasons.push('game/index.html: missing regular file');
    else if (indexBytes > INDEX_HTML_MAX_BYTES) reasons.push(`game/index.html: ${indexBytes} bytes, over ${INDEX_HTML_MAX_BYTES}`);
  }
  if (!existsSync(shotDir)) {
    reasons.push('screenshots/: missing directory');
  } else {
    const shots = readdirSync(shotDir).filter((n) => !n.startsWith('.')).sort();
    if (shots.length < 3) reasons.push(`screenshots/: ${shots.length} images, need 3 to 4`);
    if (shots.length > 4) reasons.push(`screenshots/: ${shots.length} images, over 4`);
    if (shots.length > DOSSIER_MAX_IMAGES) reasons.push(`screenshots/: ${shots.length} images, over the ${DOSSIER_MAX_IMAGES} a dossier holds`);
    for (const name of shots) {
      const full = join(shotDir, name);
      const st = lstatSync(full);
      if (!st.isFile()) { reasons.push(`screenshots/${name}: not a regular file`); continue; }
      if (!SHOT_NAME.test(name) || name.startsWith('-')) reasons.push(`screenshots/${name}: bad file name`);
      if (st.size > 262144) reasons.push(`screenshots/${name}: ${st.size} bytes, over 262144`);
      const magic = readMagic(full, 4);
      const isPng = startsWith(magic, PNG_MAGIC);
      const isJpeg = startsWith(magic, JPEG_MAGIC);
      if (!isPng && !isJpeg) reasons.push(`screenshots/${name}: not a whole PNG or JPEG (bad magic bytes)`);
    }
  }
  return reasons;
}

function main(): void {
  const gameSrc = join(REPO_ROOT, 'game');
  const shotsSrc = join(REPO_ROOT, 'screenshots');
  mkdirSync(OUT_DIR, { recursive: true });
  cpSync(gameSrc, join(OUT_DIR, 'game'), { recursive: true });
  mkdirSync(join(OUT_DIR, 'screenshots'), { recursive: true });
  if (existsSync(shotsSrc)) cpSync(shotsSrc, join(OUT_DIR, 'screenshots'), { recursive: true });
  try {
    const dossier = buildDossier(OUT_DIR, CAPS);
    if (dossier.length > DOSSIER_MAX_BYTES) {
      throw new DossierError(`dossier is ${dossier.length} bytes, over ${DOSSIER_MAX_BYTES}`);
    }
    writeFileSync(join(OUT_DIR, 'dossier.json'), dossier);
  } catch (err) {
    if (err instanceof DossierError) {
      console.error(`REFUSED: ${err.message}`);
      for (const line of refusalReport(OUT_DIR)) console.error(`REFUSED: ${line}`);
      process.exitCode = 1;
      return;
    }
    throw err;
  }
}

main();
