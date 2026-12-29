// Self-tests for the privacy scan. Only canary placeholders are used here, never a real term.
import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync, readFileSync, copyFileSync, mkdirSync, rmSync, readdirSync } from "node:fs";
import { execFileSync, spawnSync } from "node:child_process";
import { gzipSync, brotliCompressSync, deflateSync, crc32 } from "node:zlib";
import { tmpdir } from "node:os";
import { randomBytes } from "node:crypto";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { BINARY_PROFILES } from "./config.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const repo = join(here, "..", "..", "..");
const SCAN = join(here, "scan.mjs");
// Random per run, so the canaries never appear in this file (the whole-tree test scans it too).
const rand = (n) => [...randomBytes(n)].map((b) => "abcdefghjkmnpqrstuvwxyz"[b % 23]).join("");
const C = `MMCANARY-field-a${rand(6)}`;
const W = rand(7);
const C2 = `MMCANARY ${W}`;

const tmp = () => mkdtempSync(join(tmpdir(), "mm-scan-test-"));
function termsFile(content) {
  const d = tmp();
  const f = join(d, "terms");
  writeFileSync(f, content, { mode: 0o600 });
  return f;
}
const TERMS = termsFile(`${C},${C2}`);
function run(args, terms = TERMS) {
  const r = spawnSync(process.execPath, [SCAN, ...(terms === null ? [] : ["--terms", terms]), ...args], { encoding: "utf8" });
  const all = r.stdout + r.stderr;
  for (const t of [C, C2]) assert.ok(!all.toLowerCase().includes(t.toLowerCase()), "a term was printed");
  return { code: r.status, out: all };
}

function chunk(type, data) {
  const len = Buffer.alloc(4); len.writeUInt32BE(data.length);
  const td = Buffer.concat([Buffer.from(type, "latin1"), data]);
  const crc = Buffer.alloc(4); crc.writeUInt32BE(crc32(td) >>> 0);
  return Buffer.concat([len, td, crc]);
}
function png(extra = []) {
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(1, 0); ihdr.writeUInt32BE(1, 4); ihdr[8] = 8; ihdr[9] = 0;
  const idat = deflateSync(Buffer.from([0, 0]));
  return Buffer.concat([Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]), chunk("IHDR", ihdr), ...extra, chunk("IDAT", idat), chunk("IEND", Buffer.alloc(0))]);
}
// A directory whose binaries match the fixed "tree" profile exactly.
function treeLike({ jpgs = BINARY_PROFILES.tree.jpg } = {}) {
  const d = tmp();
  const assets = join(repo, "site/main/assets");
  const names = readdirSync(assets);
  for (const name of names) {
    if (/\.(jpg|webp|woff|mp4)$/i.test(name)) copyFileSync(join(assets, name), join(d, name));
  }
  const apps = join(repo, "site/apps/assets");
  for (const name of readdirSync(apps)) {
    if (/\.(jpg|webp|woff|mp4)$/i.test(name)) copyFileSync(join(apps, name), join(d, "apps-" + name));
  }
  const current = readdirSync(d).filter((name) => name.endsWith(".jpg"));
  for (let i = current.length; i < jpgs; i++) writeFileSync(join(d, `extra${i}.jpg`), Buffer.from([0xff, 0xd8, 0xff, 0xd9]));
  for (const name of current.slice(jpgs)) rmSync(join(d, name));
  writeFileSync(join(d, "readme.md"), "clean text\n");
  return d;
}
function textDir(content, name = "f.txt") {
  const d = tmp();
  writeFileSync(join(d, name), content);
  return d;
}

test("config: the tree profile matches the tracked binaries in this repo", () => {
  const files = execFileSync("git", ["-C", repo, "ls-files", "-z"]).toString().split("\0").filter(Boolean);
  const count = {};
  for (const f of files) {
    const e = f.split(".").pop().toLowerCase();
    if (Object.hasOwn(BINARY_PROFILES.tree, e)) count[e] = (count[e] || 0) + 1;
  }
  assert.deepEqual(count, { ...BINARY_PROFILES.tree });
  assert.ok(Object.isFrozen(BINARY_PROFILES.tree));
});

test("whole tree with canary terms: clean, every file counted", () => {
  const r = run(["--tree", repo]);
  assert.equal(r.code, 0, r.out);
  assert.match(r.out, /jpg 8\/8/);
  assert.match(r.out, /webp 7\/7/);
  assert.match(r.out, /woff 8\/8/);
  assert.match(r.out, /mp4 2\/2/);
  assert.match(r.out, /positive control ok/);
});

test("allowlisted binaries are counted and pass when the count matches", () => {
  const r = run(["--dir", treeLike(), "--profile", "tree"]);
  assert.equal(r.code, 0, r.out);
  assert.match(r.out, /jpg 8\/8/);
});

test("adding or removing one allowlisted binary without a config change fails", () => {
  let r = run(["--dir", treeLike({ jpgs: 9 }), "--profile", "tree"]);
  assert.equal(r.code, 2, r.out);
  assert.match(r.out, /binary count mismatch: \.jpg actual 9, expected 8/);
  r = run(["--dir", treeLike({ jpgs: 7 }), "--profile", "tree"]);
  assert.equal(r.code, 2, r.out);
  assert.match(r.out, /\.jpg actual 7, expected 8/);
});

test("a JPEG comment containing the canary fails", () => {
  const d = treeLike();
  const comment = Buffer.from(C, "latin1");
  const jpeg = Buffer.concat([
    Buffer.from([0xff, 0xd8, 0xff, 0xfe, (comment.length + 2) >> 8, (comment.length + 2) & 0xff]),
    comment,
    Buffer.from([0xff, 0xd9]),
  ]);
  writeFileSync(join(d, "card-summit.jpg"), jpeg);
  const r = run(["--dir", d, "--profile", "tree"]);
  assert.equal(r.code, 1, r.out);
  assert.match(r.out, /term #1 in card-summit\.jpg:0/);
});

test("an unknown binary type fails, and a malformed allowlisted binary fails closed", () => {
  const d = treeLike();
  writeFileSync(join(d, "blob.bin"), Buffer.from([0xde, 0xad, 0xbe, 0xef, 0xff, 0xfe, 0x00, 0x81]));
  let r = run(["--dir", d, "--profile", "tree"]);
  assert.equal(r.code, 2);
  assert.match(r.out, /term-scan error in blob\.bin/);
  const bad = treeLike();
  writeFileSync(join(bad, "card-summit.jpg"), Buffer.from("not a jpeg"));
  r = run(["--dir", bad, "--profile", "tree"]);
  assert.equal(r.code, 2);
  assert.match(r.out, /term-scan error in card-summit\.jpg/);
});

test("encoded variants are caught", () => {
  const ent = [...C].map((c) => `&#${c.codePointAt(0)};`).join("");
  const hex = [...C].map((c) => `&#x${c.codePointAt(0).toString(16)};`).join("");
  const url = [...C].map((c) => "%" + c.charCodeAt(0).toString(16).padStart(2, "0")).join("");
  const uesc = [...C].map((c) => "\\u" + c.charCodeAt(0).toString(16).padStart(4, "0")).join("");
  const b64 = `<img src="data:text/plain;base64,${Buffer.from(`x ${C} y`).toString("base64")}">`;
  const forms = [
    C, C.toLowerCase(), C.toUpperCase(), ent, hex, url, uesc, b64,
    [...C].join("\u200b"), [...C].join("\u00ad"), [...C].join("\u2060"), "\ufeff" + [...C].join("\u200d"),
    C.replace("A", "Á").replace("Y", "Ÿ"), C.replace("a", "a\u0301"),
    C.replace(/A/g, "\u0410").replace(/C/g, "\u0421").replace(/M/g, "\u041c"), // Cyrillic homoglyphs
    C.replace(/a/gi, "\u03b1"), // Greek alpha
    [...C].map((c) => (c >= "!" && c <= "~" ? String.fromCharCode(c.charCodeAt(0) + 0xfee0) : c)).join(""), // fullwidth
    C.replace(/-/g, " "), C.replace(/-/g, "_"), C.replace(/-/g, "."), C.replace(/-/g, "/"), C.replace(/-/g, "+"), C.replace(/-/g, "%20"), C.replace(/-/g, ""),
    C.replace("field", "<b>field</b>"), C.replace("NARY", "<!-- x -->NARY"), `"author": "${C}"`,
  ];
  for (const f of forms) {
    const r = run(["--dir", textDir(`line one\nprefix ${f} suffix\n`), "--profile", "none"]);
    assert.equal(r.code, 1, `not caught: ${JSON.stringify(f).slice(0, 60)}`);
    assert.match(r.out, /term #1 in f\.txt:2/);
  }
  for (const f of [`mmcanary_${W}`, `MMCANARY.${W.toUpperCase()}`, `mmcanary${W}`, `${W} mmcanary`, `MMCANARY%20${W}`, `mmcanary\n${W}`]) {
    const r = run(["--dir", textDir(`x ${f} y\n`), "--profile", "none"]);
    assert.equal(r.code, 1, f);
    assert.match(r.out, /term #2 in f\.txt/);
  }
  // .gz and .br are decompressed; UTF-16 text is decoded
  const d = tmp();
  writeFileSync(join(d, "a.js.gz"), gzipSync(Buffer.from(`var a="${C}"`)));
  writeFileSync(join(d, "b.js.br"), brotliCompressSync(Buffer.from(`var b="${C}"`)));
  writeFileSync(join(d, "c.txt"), Buffer.concat([Buffer.from("plain\n"), Buffer.from(`tail ${C}\n`, "utf16le")]));
  writeFileSync(join(d, "d.txt"), Buffer.concat([Buffer.from([0xff, 0xfe]), Buffer.from(`bom ${C}`, "utf16le")]));
  const r = run(["--dir", d, "--profile", "none"]);
  assert.equal(r.code, 1);
  for (const f of ["a.js", "b.js", "c.txt", "d.txt"]) assert.match(r.out, new RegExp(`term #1 in ${f.replace(".", "\\.")}:`));
});

test("clean text is not flagged", () => {
  const r = run(["--dir", textDir("MMCANARY-field-other and canary field alone\n"), "--profile", "none"]);
  assert.equal(r.code, 0, r.out);
});

test("a path that matches is reported without printing the path", () => {
  const d = tmp();
  writeFileSync(join(d, `${C}.md`), "clean\n");
  const r = run(["--dir", d, "--profile", "none"]);
  assert.equal(r.code, 1);
  assert.match(r.out, /term #1 in \[path withheld: file #1 in list order\]:0/);
});

test("fail closed: empty terms, missing terms, 0 files, forced crash, unknown profile", () => {
  const clean = textDir("ok\n");
  for (const t of [termsFile(""), termsFile(" , \n"), join(tmp(), "missing"), null]) {
    const r = run(["--dir", clean, "--profile", "none"], t);
    assert.equal(r.code, 2);
    assert.match(r.out, /DENYLIST NOT RUN – secret missing/);
  }
  assert.equal(run(["--dir", clean, "--profile", "none"], termsFile("ab")).code, 2, "too-short term");
  let r = run(["--dir", tmp(), "--profile", "none"]);
  assert.equal(r.code, 2);
  assert.match(r.out, /0 files scanned/);
  r = run(["--dir", clean, "--profile", "none", "--test-crash"]);
  assert.equal(r.code, 2);
  assert.match(r.out, /crashed \(fail closed\)/);
  assert.equal(run(["--dir", clean]).code, 2, "dir needs a profile");
  assert.equal(run(["--dir", clean, "--profile", "nope"]).code, 2);
  assert.equal(run(["--tarball", join(tmp(), "none.tgz"), "--profile", "none"]).code, 2);
});

test("tarball mode scans every entry", () => {
  const d = tmp();
  mkdirSync(join(d, "package"));
  writeFileSync(join(d, "package", "a.txt"), "ok\n");
  writeFileSync(join(d, "package", "b.css"), `/* ${C} */\n`);
  const tgz = join(d, "p.tgz");
  execFileSync("tar", ["czf", tgz, "-C", d, "package"]);
  const r = run(["--tarball", tgz, "--profile", "none"]);
  assert.equal(r.code, 1, r.out);
  assert.match(r.out, /term #1 in package\/b\.css:1/);
});

test("a zip member containing the canary fails", () => {
  const d = tmp();
  writeFileSync(join(d, "inside.html"), `<p>${C}</p>\n`);
  const zip = join(d, "site.zip");
  execFileSync("zip", ["-q", zip, "inside.html"], { cwd: d });
  const scanDir = tmp();
  copyFileSync(zip, join(scanDir, "site.zip"));
  const r = run(["--dir", scanDir, "--profile", "none"]);
  assert.equal(r.code, 1, r.out);
  assert.match(r.out, /term #1 in site\.zip:inside\.html:1/);
});
