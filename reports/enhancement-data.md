# Bukti perubahan data, AI dan UI

Basis `main` pada `5d2bffd9a71e7591c63d45ae6694124ed98fba80`, termasuk perubahan lokal sesi handoff. Status kelompok **IMPLEMENTED**. Bukti berikut hanya berlaku untuk kasus yang dijalankan pada source lokal. Tidak ada sinkronisasi instalasi.

| Owner | Perubahan dan hasil lokal | Not measured |
|---|---|---|
| shadow-cache | Probe TS 02 PASS. Key tenant tetap unik, invalidasi pertama dan hilangnya metadata menghasilkan epoch berbeda. | Redis, restore, lag dan stale fills saat kompetisi |
| shadow-realtime | Probe TS 03 dan 04 PASS. Lease kedaluwarsa memblokir kiriman, queue menegakkan batas byte dan jumlah dengan beberapa eviction. | Partisi gateway, buffer transport, snapshot di bawah write bersamaan |
| shadow-data | Dua tes SQLite PASS untuk replay checkpoint dan drift legacy. Panduan memakai urutan commit dan fence sampai cutover. | PostgreSQL, WAL hilang, transaksi terlambat, rollback langsung |
| shadow-search | Inspeksi SQL PASS untuk dua kandidat dengan urutan eksplisit, filter tenant, ACL dan tombstone. Panduan membedakan PIT per engine dan syarat rollback. | Planner, ANN recall, PIT dan reindex langsung |
| shadow-email | Dua tes Python dan probe TS 09 PASS. Kegagalan pesan dipisahkan dari alamat invalid. Secondary hanya dipanggil sekali untuk penolakan retryable yang terkonfirmasi. | ESP, DNS, penyimpanan durable dan worker bersamaan |
| shadow-ai-eng | Tiga tes Python dan probe TS 02/06 PASS untuk idempotensi, dispatch dengan izin dan parent yang keluar root melalui mock realpath. | Symlink fisik, balapan filesystem, transaksi approval, replay provider |
| shadow-eval | Empat tes Python dan probe TS 03/04 PASS. Profil v1 memisahkan RAG, kalibrasi dan konsistensi trace. Satu kelas, grant berbeda dan efek setelah penolakan terdeteksi. | Provenance trace, otorisasi runtime, model langsung |
| shadow-analytics | Tujuh tes Python dan probe TS 12 PASS. Kuantil, kovarians, sel jarang, profil desain, SRM dan guardrail. | Keaslian praregistrasi, eksperimen langsung, estimator di luar profil dua lengan |
| shadow-accessibility | Tiga belas tes Python dan probe TS 02 PASS. Rasio mentah menentukan hasil per kategori, ID label harus unik, trigger yang hilang memakai fallback. | DOM browser, focus trap nyata dan screen reader |
| shadow-frontend | Probe TS 08 PASS untuk epoch berganti dan pembatalan. Panduan memisahkan penolakan dan hasil write yang belum diketahui. | Hydration, browser, balapan mutation dengan backend |
| shadow-design | Dua belas tes Python PASS termasuk ancestor inert, nested alarm dan role tanpa tabindex. Output mendefinisikan kandidat statis dan keyboard runtime NOT_RUN. | CSS terhitung dan navigasi dengan keyboard |
| shadow-seo | Lima tes Python PASS. Intent indexing eksplisit, batas editorial berupa peringatan, casing hreflang dinormalisasi. Script di luar daftar offline perlu diverifikasi terpisah. | Crawl, render dan hasil pencarian nyata |
| shadow-illustration | Probe TS PASS untuk canvas fallback dengan mock dan statistik frame kosong atau tidak valid. Contoh React mempertahankan intersection saat tab kembali. | Build TSX, render GPU, listener setelah unmount dan metrik perangkat |
| shadow-mobile | Inspeksi statis PASS pada aturan NDK dan AASA. Panduan memisahkan ELF, ZIP dan tes perangkat. | APK, AAB, entitlement dan perangkat |
| shadow-marketing | Kedua target lokal ditemukan. Pemeriksaan aritmetika 70+20+10=100 PASS. Patch lokal pada pricing, marketing plan dan budget planning dicatat di wrapper. | CAC, retensi, kapasitas tim dan pengiriman kampanye |

## Eksekusi

Sebanyak 48 tes unittest unik lulus. Pemanggilan ulang tidak menambah hitungan.
Setiap baris berikut memakai awalan `python shadow-monarch/scripts/bounded_exec.py --timeout 30 --idle-timeout 12 --` atau batas lebih ketat 25/10 detik.

```text
python -B -m unittest discover -s shadow-analytics/tests -v
python -B -m unittest discover -s shadow-accessibility/tests -v -k Label -k Contrast -k contrast -k unrounded
python -B -m unittest discover -s shadow-ai-eng/tests -v
python -B -m unittest discover -s shadow-eval/tests -p test_evidence_profile.py -v
python -B -m unittest discover -s shadow-seo/tests -v
python -B -m unittest discover -s shadow-design/tests -v -k des -k static_candidates
python -B -m unittest discover -s shadow-email/tests -v -k Bounce -k self_test
python -B -m unittest discover -s shadow-data/tests -v -k ExpandBackfillScenario
```

Sebanyak 13 probe sementara memakai `python -B -` yang membaca blok TypeScript first-party dari referensi, menambah assertion di memori dan memanggil `node --input-type=module-typescript` dengan timeout enam detik per contoh. Node v26.14.0 menjalankan fungsi tanpa typecheck. Probe cache mengecualikan kelas LRU dan probe MCP hanya memuat resolver path. Skrip sementara tidak disimpan. Pemeriksaan tambahan membaca shape SQL, aturan mobile dan tautan marketing melalui Python.

`git diff --check` pada 15 owner menghasilkan exit 0. `python shadow-quality/scripts/shadow_gate.py --repo . --probes-verified --files` dengan daftar 72 path source dan tes menghasilkan SCAN_PASS, nol pelanggaran dan nol peringatan. Gate melaporkan achieved_readiness NOT_MEASURED dan recommended_max_readiness IMPLEMENTED.

## Rujukan platform

Ketentuan default NDK dan pengemasan mengikuti [Android 16 KB](https://developer.android.com/guide/practices/page-sizes). Konfigurasi domain aplikasi merujuk [Apple associated domains](https://developer.apple.com/documentation/xcode/supporting-associated-domains). Pemeriksaan bahasa dan wilayah merujuk [Google localized versions](https://developers.google.com/search/docs/specialty/international/localized-versions).
