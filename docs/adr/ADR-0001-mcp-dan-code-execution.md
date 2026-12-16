# ADR-0001 — Batas MCP dan Code Execution di Shadow Monarch

> **DRAFT.** §3 memuat pembacaan kode statis dan hasil P0 (2026-12-16). P0–P4, P6, dan P7 selesai; P5 ditunda (§8).

| Metadata | Nilai |
|---|---|
| Document ID | `SHADOW-ADR-0001` |
| Revisi | `0.1-DRAFT` |
| Status | `PROPOSED` |
| Pemilik | Monarch |
| Reviewer | `[BELUM DITETAPKAN]` |
| Branch | `docs/adr-mcp-code-execution` |
| Sumber | `mcp-servers/shadow-api-mcp/index.mjs`, `mcp-servers/shadow-db-mcp/index.mjs`, `mcp-servers/shadow-handoff-mcp/index.mjs`, `*/scripts/*.py` |

## 1. Konteks dan pendorong keputusan

Muncul pola baru untuk agent: agent menulis kode yang memanggil tool MCP sebagai fungsi di sandbox, alih-alih memanggil tool satu per satu lewat context model. Contohnya tulisan Anthropic "Code execution with MCP" dan Cloudflare "Code Mode". Keuntungannya: definisi tool dibaca saat dibutuhkan, dan data perantara disaring di sandbox, tidak lewat context. Pertanyaannya: apakah Shadow Monarch perlu berubah?

Kondisi repo saat ini:

| Lapisan | Isi | Sifat |
|---|---|---|
| Skill | 65 `SKILL.md` + `references/`, dimuat lewat `skill_router.py` | Sudah progressive disclosure |
| Skrip | 88 file `*/scripts/*.py`, dijalankan lewat shell | Sudah code execution; hanya ringkasan yang masuk context |
| MCP | 3 server, 19 tool: `shadow-api-mcp` (8), `shadow-db-mcp` (5), `shadow-handoff-mcp` (4) | Akses yang butuh koneksi, kredensial, atau penyimpanan |

Pendorong, berurutan: keamanan data di context → biaya token dari output besar → satu sumber logika untuk MCP dan skrip → kesederhanaan.

## 2. Keputusan

1. **MCP tetap dipakai sebagai batas akses**: koneksi DB, HTTP ke layanan, penyimpanan handoff, izin per tool. Shadow tidak membangun sandbox "Code Mode" sendiri; shell dan sandbox di Claude Code, Codex, dan Gemini sudah memenuhi peran itu.
2. **Output tool MCP harus terbatas secara default**: ringkasan dulu, data lengkap ditulis ke file bila diminta, dan field sensitif disamarkan.
3. **Logika inti server MCP dipisah ke modul yang bisa dipanggil dari CLI**, supaya alur berulang (misalnya 40 endpoint atau banyak tabel) bisa berjalan sebagai satu skrip dan hanya ringkasannya yang kembali.
4. **Aturan pemilihan ditulis di `shadow-monarch`**: satu sampai dua aksi pakai tool MCP langsung; banyak langkah, perulangan, atau data besar pakai skrip. Guard keamanan tetap sama (`shadow_guard`, `bounded_exec.py`, persetujuan L0–L4).

## 3. Pengukuran statis (pembacaan kode)

| Tool | Yang dikembalikan | Batas yang ada | Risiko |
|---|---|---|---|
| `test_api_endpoint` (api) | Body respons utuh (`response.text()` diparse), **semua header respons** termasuk `set-cookie`, dan echo request | Tidak ada batas ukuran body; tidak ada redaksi header | **TINGGI**: token dan cookie masuk transcript; satu respons list bisa ribuan baris |
| `inspect_database_schema` (db) | Semua tabel, kolom, dan foreign key (`{ engine, totalTables, tables, foreignKeys }`) | Hanya `tableFilter` opsional; MongoDB sampel 20 dokumen per koleksi | **TINGGI** untuk DB besar |
| `discover_api_artifacts` (api) | Daftar spec, fragmen, folder, koleksi, dan deskripsi dokumentasi | Pemindaian dibatasi (12.000 file, kedalaman 12, 32 MiB), tapi panjang daftar hasil tidak dibatasi | SEDANG |
| `run_readonly_query` (db) | Baris hasil query | `maxRows` default 50, maksimal 500, ada flag `truncated` | SEDANG: panjang isi sel (teks atau JSON besar) tidak dibatasi |
| `compare_openapi_drift`, `validate_openapi_spec` (api) | Daftar perbedaan atau masalah | Tidak terlihat batas | SEDANG, tergantung ukuran spec |
| `run_api_collection` (api) | Satu baris per endpoint (status, durasi, error), tanpa body | Sudah ringkas | RENDAH; contoh yang baik |
| `load_handoff`, `list_handoffs` (handoff) | Isi handoff atau daftar sesi | Isi dibatasi oleh penulisnya | RENDAH |
| Semua tool | `JSON.stringify(data, null, 2)` di `sendToolText` | — | Indentasi menambah ukuran; besarnya belum diukur |

### 3.1 Hasil P0: `test_api_endpoint` (2026-12-16)

Diukur dengan `node evals/mcp_output_size.mjs`: server HTTP lokal di `127.0.0.1` dengan cookie dan token palsu, tool dipanggil lewat stdio JSON-RPC. Token adalah perkiraan (byte ÷ 4), bukan hasil tokenizer.

| Respons | Sebelum P1: byte | Sebelum P1: token (perkiraan) | Sebelum P1: byte tanpa indentasi | Sesudah P1: byte | Sesudah P1: token (perkiraan) | Rahasia bocor sebelum / sesudah |
|---|---:|---:|---:|---:|---:|---|
| 1 KiB | 2.276 | 569 | 1.468 | 2.316 | 579 | ya / tidak |
| 100 KiB | 164.632 | 41.158 | 102.840 | 19.070 | 4.768 | ya / tidak |
| 2 MiB | 3.310.040 | 827.510 | 2.097.670 | 19.069 | 4.767 | ya / tidak |

Temuan: sebelum P1, satu respons 2 MiB sudah melebihi context 256k token. Indentasi `JSON.stringify(data, null, 2)` menambah sekitar 55–60% pada body JSON besar; itu dasar untuk P7.

### 3.2 Hasil P0: tool DB (2026-12-16)

Diukur dengan skrip yang sama memakai file SQLite sintetis (tiap tabel 11 kolom), bukan PostgreSQL. Bentuk output tidak bergantung pada engine setelah introspeksi, jadi SQLite cukup untuk mengukur ukuran output. Tidak ada container yang dibuat. Kolom "sebelum" sudah memakai JSON tanpa indentasi (P7); angka dengan indentasi ada di kolom terakhir.

| Tool | Kasus | Sebelum P2/P3: byte | Sesudah: byte | Sesudah: token (perkiraan) | Sebelum P7 (diindentasi): byte |
|---|---|---:|---:|---:|---:|
| `inspect_database_schema` | 20 tabel | 18.994 | 19.010 | 4.753 | 36.834 |
| `inspect_database_schema` | 100 tabel | 94.755 | 3.544 | 886 | 183.875 |
| `inspect_database_schema` | 300 tabel | 284.355 | 10.344 | 2.586 | 551.675 |
| `run_readonly_query` | 1 baris, sel 100 KiB + JSON 50 KiB | 153.799 | 2.244 | 561 | 153.921 |

Di bawah 50 tabel, skema tetap dikembalikan lengkap. Di atasnya, default berubah menjadi ringkasan (nama tabel dan jumlah kolom).

**Belum diukur:** ukuran output nyata `discover_api_artifacts` dan `compare_openapi_drift` pada repo besar (P4 sudah membatasi daftar ke 100 item), tool DB pada engine selain SQLite, dan frekuensi pemakaian tiap tool.

## 4. Alternatif yang dipertimbangkan

| Alternatif | Alasan ditolak atau diterima |
|---|---|
| Ganti semua MCP dengan skrip | Ditolak. Kredensial, izin per tool, dan pemrosesan koneksi lebih aman di batas MCP |
| Bangun sandbox Code Mode sendiri | Ditolak. Duplikasi dengan shell agent; menambah permukaan keamanan |
| Ubah skill menjadi MCP | Ditolak. Teks yang dimuat sesuai kebutuhan sudah paling hemat |
| Biarkan seperti sekarang | Ditolak. Temuan `test_api_endpoint` adalah risiko keamanan, bukan hanya soal token |
| **Hybrid + output terbatas (dipilih)** | Perubahan kecil, bisa dibalik, dan sesuai pola repo |

## 5. Konsekuensi

**Positif:** data sensitif tidak lagi masuk transcript; token turun untuk alur besar; logika bisa diuji tanpa protokol MCP; pilihan agent lebih konsisten.

**Negatif:** parameter tool bertambah (`maxBodyBytes`, `fields`, `summary`, `outputPath`); perlu menjaga kompatibilitas pemanggil lama; refactor `index.mjs` (±2.100 dan ±1.300 baris) butuh tes karakterisasi dulu.

## 6. Rencana kerja

Setiap langkah adalah perubahan kecil dengan tesnya sendiri. Urutan mengikuti risiko.

| # | Pekerjaan | File utama | Selesai bila |
|---|---|---|---|
| P0 ✅ | Ukur ukuran output nyata (§7); hasil di §3.1 dan §3.2 | skrip ukur baru di `evals/` | Tabel byte dan token per tool tercatat di ADR ini |
| P1 ✅ | `test_api_endpoint`: samarkan header `set-cookie`, `authorization`, `cookie`, `x-api-key`, serta field body bernama `token`, `password`, atau `secret`; tambah `maxBodyBytes` (default misalnya 16 KiB) dan flag `bodyTruncated`; opsi `outputPath` untuk body utuh | `shadow-api-mcp/index.mjs` + tes | Tes: header sensitif tersamar; body besar terpotong dengan flag; perilaku lama tetap ada lewat opsi eksplisit |
| P2 ✅ | `inspect_database_schema`: mode `summary` (nama tabel dan jumlah kolom) sebagai default untuk DB di atas N tabel; `tables: [...]` untuk detail; `outputPath` untuk DBML lengkap | `shadow-db-mcp/index.mjs` + `etl.test.mjs` | Tes dengan fixture 200 tabel: output ringkas di bawah batas |
| P3 ✅ | `run_readonly_query`: batasi panjang sel (`maxCellChars`) dan pilihan `columns` | `shadow-db-mcp/index.mjs` | Tes sel panjang terpotong dengan penanda |
| P4 ✅ | `discover_api_artifacts`, `compare_openapi_drift`, `validate_openapi_spec`: batas jumlah item + hitungan total | `shadow-api-mcp/index.mjs`, `discovery.mjs` | Tes: hasil memuat `total` dan `truncated` |
| P5 ⏸️ ditunda (§8) | Keluarkan logika ke modul dan CLI (`node shadow-api-mcp/cli.mjs test --url ...`), mulai dari `test_api_endpoint` dan `run_readonly_query`; `index.mjs` hanya membungkus | `shadow-api-mcp/`, `shadow-db-mcp/` | Tes karakterisasi lulus sebelum dan sesudah; CLI mengeluarkan JSON ringkas |
| P6 ✅ | Aturan pemilihan MCP vs skrip di `shadow-monarch` (`SKILL.md` atau reference baru), plus skenario evaluasi | `shadow-monarch/`, `evaluations.md` | Validator evaluasi lulus |
| P7 ✅ | Pertimbangkan JSON tanpa indentasi di `sendToolText` bila P0 menunjukkan overhead berarti | ketiga `index.mjs` | Keputusan berbasis angka P0 |

## 7. Cara mengukur (P0)

Tingkat izin: `L1_SAFE_VERIFICATION`, lokal saja. Tidak memakai layanan produksi.

1. **Fixture lokal, bukan data nyata:**
   - DB: PostgreSQL ephemeral berlabel `shadow.ephemeral=true` dengan 20, 100, dan 300 tabel sintetis; dibuang di `finally`.
   - API: server HTTP lokal kecil yang mengembalikan respons 1 KiB, 100 KiB, dan 2 MiB, plus header `set-cookie` palsu.
2. **Panggil tool lewat stdio JSON-RPC** seperti klien MCP, simpan teks hasil `sendToolText`.
3. **Catat per tool:** byte UTF-8, perkiraan token (byte ÷ 4 sebagai pendekatan, ditandai sebagai perkiraan), byte bila JSON tanpa indentasi, dan ada tidaknya nilai sensitif di output.
4. **Hasil** dimasukkan ke tabel baru di §3, lalu prioritas P1–P7 ditinjau ulang.
5. **Cleanup** dibuktikan: `shadow_gate.py --check-docker-leaks` bersih.

## 8. Kondisi peninjauan ulang

**P5 ditunda (2026-12-16).** Hasil P0 menunjukkan masalah utama sudah selesai di lapisan output: output kecil dan tersamar (P1–P4, P7), artefak utuh lewat `outputPath` atau `generate_dbml_and_erd`, agregasi lewat query sempit (`COUNT(*)`, `WHERE`), dan aturan pemilihan di `TOKEN-EFFICIENCY.md` §7. Refactor sekitar 3.400 baris belum sebanding dengan manfaatnya. Nilai utama P5 adalah memberi skrip pengaman yang sama (SQL hanya-baca, penyamaran, DSN dari `.env`), bukan penghematan token. P5 dibuka lagi bila salah satu pemicu ini terjadi:

1. Ada kasus berulang di mana agent memakai `curl`, `psql` atau driver mentah karena tool MCP tidak bisa menjawab, sehingga pengaman MCP terlewati.
2. Klien utama menyediakan code execution bawaan yang memanggil MCP langsung (lihat butir pertama di bawah).

Versi termurah bila dibuka: CLI untuk `run_readonly_query` saja.


- Bila klien utama (Claude Code, Codex, Gemini) menyediakan code execution bawaan yang memanggil MCP langsung, tinjau ulang P5.
- Bila P0 menunjukkan semua output kecil, P2–P4 dan P7 bisa ditunda; P1 tetap jalan karena alasan keamanan.

## Referensi

- Anthropic Engineering, "Code execution with MCP: building more efficient agents" (2025). Belum diverifikasi ulang di sesi ini.
- Cloudflare, "Code Mode" (2025). Belum diverifikasi ulang di sesi ini.
- Model Context Protocol specification, bagian tools.

## Belum dikonfirmasi

- Ukuran output tool spec pada repo besar dan tool DB pada PostgreSQL, MySQL, SQL Server, dan MongoDB.
- Klien mana yang paling sering memakai ketiga server MCP ini.
- Apakah ada pemanggil yang bergantung pada body respons utuh dari `test_api_endpoint`. Sejak P1 mereka perlu `maxBodyBytes: 0` dan `redact: false`; contoh respons yang direkam ke OpenAPI kini juga tersamar.
