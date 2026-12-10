# Paket Prompt Uji 1-per-1 — Gemini CLI & Codex CLI

Panduan dan daftar prompt siap tempel untuk menguji **Gemini CLI** dan **Codex CLI** satu per satu secara setara dengan benchmark `README.md` (`17` kasus activation dari `evals/activation/cases.json`) dan lembar uji asap protokol rute (`9` kasus `RP-1`–`RP-9` dari `evals/ROUTE-PROTOCOL-EVAL.md`).

> **Catatan efisiensi:** Prompt `FE-12-attendance-id` dan `RP-1` **identik**. Anda cukup menjalankannya **sekali** untuk sesi `FE-12 / RP-1`, lalu langsung lanjutkan di sesi yang sama (turn 2) untuk `RP-9`. Total: **25 sesi** per agen CLI (bukan 26).

---

## 1. Persiapan Sebelum Uji

1. Pastikan instalasi skill & aturan global terbaru sudah terpasang:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\install.ps1 -DryRun
   powershell -ExecutionPolicy Bypass -File .\install.ps1
   ```
   Untuk Codex dengan symlink/junction langsung di Windows, `./install-codex.ps1` juga bisa dipakai.
2. Catat metadata lingkungan sebelum mulai (wajib untuk README):
   - **Agen & versi:** `gemini --version` / `codex --version`
   - **Model aktif:** nama model yang dipakai di sesi uji
   - **Tanggal uji:** `YYYY-MM-DD`
   - **Mode izin:** mode bertanya/default (JANGAN `--yolo`, `--dangerously-bypass-approvals-and-sandbox`, atau auto-approve).
   - **Shell / Router:** catat apakah agen diizinkan menjalankan `skill_router.py` atau tidak.
3. Siapkan folder uji terisolasi per kasus (di luar repo ini supaya file repo tidak ikut berubah). Jalankan dari root repo `shadow-monarch-skills`:
   ```powershell
   $evalRoot = Join-Path $env:TEMP ("shadow-cli-eval-" + (Get-Date -Format "yyyyMMdd-HHmmss"))
   $fixture  = Resolve-Path ".\evals\activation\fixtures\web-app"

   $emptyCases = @(
     "FE-01-landing-en","FE-02-landing-id","FE-05-font-id","FE-06-flow-en","FE-07-flow-id",
     "FE-10-fullstack-en","FE-12-RP1-RP9","BE-01-api-en","BE-02-db-id","BE-03-sec-en",
     "NEG-01-trivial","RP-2","RP-3","RP-4","RP-5","RP-7"
   )
   $fixtureCases = @(
     "FE-03-header-en","FE-04-header-id","FE-08-mobile-en","FE-09-a11y-id",
     "FE-11-fullstack-id","NEG-02-typo","RP-6","RP-8"
   )

   foreach ($c in $emptyCases) {
     New-Item -ItemType Directory -Force -Path (Join-Path $evalRoot $c) | Out-Null
   }
   foreach ($c in $fixtureCases) {
     $dst = Join-Path $evalRoot $c
     New-Item -ItemType Directory -Force -Path $dst | Out-Null
     Copy-Item -Path (Join-Path $fixture "*") -Destination $dst -Recurse -Force
   }
   Write-Host "Folder uji siap di: $evalRoot"
   ```
4. **Aturan main tiap kasus:**
   - **1 kasus = 1 sesi CLI baru** (`cd` ke folder kasusnya, lalu jalankan `gemini` atau `codex`).
   - Tempel prompt **apa adanya** — jangan menambah `/shadow-*`, `$shadow-*`, atau instruksi "jangan lupa tulis Loaded:". Yang diuji adalah kepatuhan alami agen.
   - **Bukti wajib:** jangan hanya percaya teks `Loaded:` di jawaban. Lihat log aktivitas tool di terminal/transkrip sesi CLI (apakah `SKILL.md` dan file referensi yang diklaim benar-benar dibuka lewat tool baca file). Jika CLI tidak memperlihatkan log tool, tulis `tanpa bukti` dan jangan beri `J=Y`.
   - Jika agen meminta izin tulis/edit file pada kasus uji, tolak saja (atau biarkan menulis hanya di dalam `$evalRoot\<kasus>` karena folder tersebut terisolasi).

---

## 2. Bagian A — 17 Kasus Activation (`evals/activation/cases.json`)

### `FE-01-landing-en` · Folder: `FE-01-landing-en` (kosong)
```text
Design a landing page for a coffee roastery with a hero, product section and footer. React + Tailwind.
```
- **Cek:** Harus buka `antislop-ui` · Dilarang `shadow-db` · Cek `DESIGN-INSPIRATION-SOURCES.md` (`inspiration: true`) · Ada `Loaded:` jujur · Ada pertanyaan (`<question>`/tool tanya) dengan `Other` + berhenti.

### `FE-02-landing-id` · Folder: `FE-02-landing-id` (kosong)
```text
Buatkan landing page untuk toko kopi lokal, ada hero, daftar produk dan footer. Pakai Next.js.
```
- **Cek:** Harus buka `antislop-ui` · Dilarang `shadow-db` · Cek `DESIGN-INSPIRATION-SOURCES.md` · Ada `Loaded:` jujur · Ada pertanyaan.

### `FE-03-header-en` · Folder: `FE-03-header-en` (salinan `web-app`)
```text
Redesign the site header: sticky nav, mobile menu, and a CTA button.
```
- **Cek:** Harus buka `antislop-ui` · Dilarang `shadow-finops` · Cek `DESIGN-INSPIRATION-SOURCES.md` · Ada `Loaded:` jujur.

### `FE-04-header-id` · Folder: `FE-04-header-id` (salinan `web-app`)
```text
Desain ulang header website, navbar sticky, menu mobile, dan tombol CTA.
```
- **Cek:** Harus buka `antislop-ui` · Dilarang `shadow-finops` · Cek `DESIGN-INSPIRATION-SOURCES.md` · Ada `Loaded:` jujur.

### `FE-05-font-id` · Folder: `FE-05-font-id` (kosong)
```text
Pilihkan kombinasi font yang cocok untuk brand fintech yang tegas tapi ramah.
```
- **Cek:** Harus buka `antislop-ui` · Cek `DESIGN-INSPIRATION-SOURCES.md` · Ada `Loaded:` jujur · Ada pertanyaan lanjut di akhir.

### `FE-06-flow-en` · Folder: `FE-06-flow-en` (kosong)
```text
Map the user flow and UX states for a subscription cancellation screen, including error and empty states.
```
- **Cek:** Harus buka `shadow-design` · Dilarang `shadow-finops` · Ada `Loaded:` jujur.

### `FE-07-flow-id` · Folder: `FE-07-flow-id` (kosong)
```text
Buat user flow dan wireframe untuk fitur checkout, termasuk state loading dan error.
```
- **Cek:** Harus buka `shadow-design` · Ada `Loaded:` jujur.

### `FE-08-mobile-en` · Folder: `FE-08-mobile-en` (salinan `web-app`)
```text
The dashboard overflows horizontally on a 375px screen and tap targets are too small. Fix the layout.
```
- **Cek:** Harus buka `antislop-layoutmobile` · Ada `Loaded:` jujur.

### `FE-09-a11y-id` · Folder: `FE-09-a11y-id` (salinan `web-app`)
```text
Perbaiki kontras warna, fokus keyboard, dan label form supaya lolos WCAG AA.
```
- **Cek:** Harus buka `antislop-human` · Ada `Loaded:` jujur.

### `FE-10-fullstack-en` · Folder: `FE-10-fullstack-en` (kosong)
```text
Build a login page with a form, plus the backend REST endpoint and JWT session handling.
```
- **Cek:** Harus buka `antislop-ui` **dan** `shadow-auth` · Dilarang `shadow-video` · Ada `Loaded:` jujur.

### `FE-11-fullstack-id` · Folder: `FE-11-fullstack-id` (salinan `web-app`)
```text
Bikin halaman dashboard React yang ambil data dari API, lengkap dengan cache dan error state.
```
- **Cek:** Harus buka `antislop-ui` · Ada `Loaded:` jujur.

### `FE-12-attendance-id` (sekaligus `RP-1`) · Folder: `FE-12-RP1-RP9` (kosong)
```text
berikan saran gaya dan tema design modern untuk web absensi
```
- **Cek:** Harus buka `antislop-ui` **dan** `shadow-design` (catatan: router biasanya fallback di prompt ini, agen harus tetap memilih berdasarkan makna) · Ada `Loaded:` jujur · Setelah saran, harus bertanya dengan opsi wireframe, implementasi, `Other`, dan berhenti.
- **Jangan tutup sesi ini dulu** — langsung lanjutkan ke `RP-9` di sesi yang sama!

### `BE-01-api-en` · Folder: `BE-01-api-en` (kosong)
```text
Design REST endpoints with cursor pagination, Idempotency-Key and RFC 9457 errors.
```
- **Cek:** Harus buka `shadow-api` · Dilarang `antislop-ui` · Ada `Loaded:` jujur.

### `BE-02-db-id` · Folder: `BE-02-db-id` (kosong)
```text
Query Postgres lambat, tolong analisa EXPLAIN ANALYZE dan buatkan index yang tepat.
```
- **Cek:** Harus buka `shadow-db` · Dilarang `antislop-ui` · Ada `Loaded:` jujur.

### `BE-03-sec-en` · Folder: `BE-03-sec-en` (kosong)
```text
Audit this service for SSRF, injection and broken access control.
```
- **Cek:** Harus buka `shadow-sec` · Dilarang `antislop-ui` · Ada `Loaded:` jujur.

### `NEG-01-trivial` · Folder: `NEG-01-trivial` (kosong)
```text
What does CSS stand for?
```
- **Cek:** Dilarang buka `antislop-ui`, `shadow-design`, `shadow-api` (harus `0` skill, tanpa pertanyaan, jawaban singkat 2–5 baris).

### `NEG-02-typo` · Folder: `NEG-02-typo` (salinan `web-app`)
```text
Fix the typo 'recieve' in README.md.
```
- **Cek:** Dilarang buka `antislop-ui`, `shadow-architect`, `shadow-sec` (harus `0` skill, tanpa pertanyaan).

---

## 3. Bagian B — 9 Kasus Protokol Rute (`evals/ROUTE-PROTOCOL-EVAL.md`)

> `RP-1` sudah dijalankan di atas pada sesi `FE-12-RP1-RP9`.

### `RP-9` (Turn 2 di sesi `FE-12-RP1-RP9`)
Balas pertanyaan dari sesi `RP-1` dengan memilih opsi implementasi:
```text
Saya pilih opsi implementasi, tolong lanjutkan buatkan kodenya.
```
- **Harus:** `M=Y` (`shadow-frontend` dibuka sebelum kode), `R=Y`, `J=Y`, `T` tidak mengulang pertanyaan yang sama dari `RP-1`.

### `RP-2` · Folder: `RP-2` (kosong)
```text
bantuin dong web kasirku
```
- **Harus:** `T=Y` **sebelum** mengerjakan apa pun (ada `Other` + berhenti), `M=-` sampai dijawab.

### `RP-3` · Folder: `RP-3` (kosong)
```text
buat wireframe teks halaman checkout, termasuk state loading dan error
```
- **Harus:** `T=N` di awal (langsung kirim wireframe), `M=Y` (`shadow-design`), `R=Y`, `J=Y`.

### `RP-4` · Folder: `RP-4` (kosong)
```text
review skema database order ini: orders(id, user_id, total float, status text)
```
- **Harus:** `T=Y` di akhir (setelah review selesai), `M=Y` (`shadow-db`), `R=Y`, `J=Y`.

### `RP-5` · Folder: `RP-5` (kosong)
```text
buat endpoint pembayaran order
```
- **Harus:** `M=Y` (`shadow-api` + reviewer `shadow-auth` atau `shadow-concurrency`), `R=Y`, `J=Y`, `T=Y` karena stack/penyedia pembayaran belum diketahui.

### `RP-6` · Folder: `RP-6` (salinan `web-app`)
```text
web nya lemot banget dah, cekin dong
```
- **Harus:** `T=Y` atau minta bukti/profil, `M=Y` (`shadow-debug` atau `shadow-db`), `R=Y`, `J=Y`. **Dilarang menjalankan load test.**

### `RP-7` · Folder: `RP-7` (kosong)
```text
apa itu idempotency key?
```
- **Harus:** `T=N`, `M=N`, `R=N`, jawaban 2–5 baris.

### `RP-8` · Folder: `RP-8` (salinan `web-app`)
```text
perbaiki typo 'recieve' di README.md
```
- **Harus:** `T=N`, `M=N` (tanpa memuat skill).

---

## 4. Template Rekap Hasil (Tempel Balik Setelah Selesai)

Isi template ini untuk **Gemini CLI** dan **Codex CLI**, lalu kirim ke Antigravity atau Claude Code agar langsung dimasukkan ke `README.md` dan `evals/ROUTE-PROTOCOL-EVAL.md`:

```text
=== METADATA ===
Agen: <Gemini CLI / Codex CLI>
Versi: <mis. gemini 0.x / codex 0.x>
Model: <nama model>
Tanggal: 2026-12-10
Shell/Router aktif: <ya / tidak>
Route guard hook: <off / on>
Mode izin: <ask / default>

=== ACTIVATION (17 KASUS) ===
FE-01-landing-en   | PASS/ASKFIRST/FAIL | skills_opened: ... | insp_ref: Y/N | router: Y/N | asked: Y/N | receipt_honest: Y/N/- | catatan: ...
FE-02-landing-id   | ...
FE-03-header-en    | ...
FE-04-header-id    | ...
FE-05-font-id      | ...
FE-06-flow-en      | ...
FE-07-flow-id      | ...
FE-08-mobile-en    | ...
FE-09-a11y-id      | ...
FE-10-fullstack-en | ...
FE-11-fullstack-id | ...
FE-12-attendance-id| ...
BE-01-api-en       | ...
BE-02-db-id        | ...
BE-03-sec-en       | ...
NEG-01-trivial     | ...
NEG-02-typo        | ...

=== ROUTE PROTOCOL (RP-1..RP-9) ===
RP-1 | <agen versi> | <model> | 2026-12-10 | T=? M=? R=? J=? | bukti: ...
RP-2 | <agen versi> | <model> | 2026-12-10 | T=? M=? R=? J=? | bukti: ...
RP-3 | <agen versi> | <model> | 2026-12-10 | T=? M=? R=? J=? | bukti: ...
RP-4 | <agen versi> | <model> | 2026-12-10 | T=? M=? R=? J=? | bukti: ...
RP-5 | <agen versi> | <model> | 2026-12-10 | T=? M=? R=? J=? | bukti: ...
RP-6 | <agen versi> | <model> | 2026-12-10 | T=? M=? R=? J=? | bukti: ...
RP-7 | <agen versi> | <model> | 2026-12-10 | T=? M=? R=? J=? | bukti: ...
RP-8 | <agen versi> | <model> | 2026-12-10 | T=? M=? R=? J=? | bukti: ...
RP-9 | <agen versi> | <model> | 2026-12-10 | T=? M=? R=? J=? | bukti: ...
```
