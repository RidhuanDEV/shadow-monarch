# Implementasi review 12 Desember 2026

Status keseluruhan **IMPLEMENTED**. Perubahan ada di working tree repo pada branch main, HEAD `5d2bffd9a71e7591c63d45ae6694124ed98fba80`. Review awal memakai `1ecb336`. Sebelum melanjutkan, pemeriksaan status dan SHA-256 cocok untuk seluruh 145 entri handoff. File lama `grep.exe.stackdump` tetap utuh.

[Baseline](enhancement-baseline-20261212.md) mencakup 180 temuan dari 64 proposal. Jumlah dan penomoran dicocokkan per proposal. Seluruh 155 path acuan dan batas baris diperiksa terhadap HEAD. Setiap pemilik proposal memiliki perubahan lokal. Kolom STILL_PRESENT menjelaskan kondisi awal. Penutupan semua skenario penerimaan belum terbukti.

## Hasil lintas kelompok

| Kelompok | Skill | Python | Node test | Probe TypeScript lewat Node | PowerShell |
|---|---:|---:|---:|---:|---:|
| [Transaksi dan keputusan proyek](enhancement-transactions.md) | 14 | 228 | 0 | 10 | 0 |
| [Operasi, keamanan dan rilis](enhancement-operations.md) | 12 | 100 | 4 | 0 | 7 |
| [Data, AI dan UI](enhancement-data.md) | 15 | 48 | 0 | 13 | 0 |
| Aturan bersama dan kelompok di bawah | 23 | 76 | 1 | 3 | 0 |
| **Total lulus** | **64** | **452** | **5** | **26** | **7** |

Pemeriksaan katalog mencakup 65 skill utama, termasuk shadow-idds yang tidak memiliki proposal mandiri. Validator struktur menemukan 533 skenario dan nol kesalahan. Router lulus 154 dari 154 probe. Menu memiliki 29 pertanyaan. Probe TypeScript memeriksa perilaku fungsi dengan Node tanpa typecheck penuh. Angka Python mencakup 15 pengujian kontrak katalog, menu dan keamanan skrip. Hasil dari eksekusi ulang suite yang sama dihitung sekali.

## Bukti 23 skill lainnya

| Skill | Yang diubah dan diperiksa | Not measured |
|---|---|---|
| antislop | Mode ask, input rusak dan override sesi diuji. Laporan audit boleh menyertakan temuan terbuka. | Persistensi pengaturan lintas host |
| antislop-code | Inspeksi aturan perlindungan directive, anotasi dan syarat pelepasan workaround. | Build lintas bahasa |
| antislop-copywriting | Pesan timeout mengakui status belum diketahui. Kontrak placeholder dan cabang pesan ditinjau. | Render seluruh locale dan ICU |
| antislop-human | Inspeksi contoh roving focus, fokus programatik dan pengecualian kontras. | Keyboard dan screen reader |
| antislop-layoutmobile | Inspeksi aturan urutan fokus, text resize dan zoom. | Perangkat dan browser |
| antislop-ui | Contoh CSS tidak memerlukan handler inline. Kriteria SVG dipersempit. | CSP dan LCP lapangan |
| context7 | Uji resolver dengan metadata tiruan untuk hoisting, lock-only dan nama paket tidak valid. | Resolver PnP, pnpm dan Bun |
| handoff | Node dengan sistem file simulasi menguji ID unik, history, interupsi sebelum publikasi, snapshot tanpa Git, pemisahan izin dan hint tidak tepercaya. | Crash proses nyata dan dua writer independen |
| modern-web-guidance | Probe chunk valid dan lima nilai tidak valid. Inspeksi preload serta semantik popover. | INP, LCP dan browser nyata |
| shadow-architect | Empat tes untuk driver terukur, batas ACID dan input invalid. Klaim kapasitas tanpa workload dihapus. | Kapasitas aplikasi nyata |
| shadow-bootstrap | Preview positif dan simulasi ancestor symlink ditolak. Instruksi staging diselaraskan dengan kebijakan file. | Generator dan adopsi remote |
| shadow-browser | Delapan tes action, termasuk exception, health kosong, akun bersama dan jumlah intersepsi. | Playwright live |
| shadow-compat | Enam belas tes terarah dan probe tambahan untuk tipe request, schema kosong dan fase deprecation. | Seluruh decoder konsumen eksternal |
| shadow-debug | Tiga tes dan probe tambahan untuk identitas testcase, pytest exit 5 dan mitigasi. | Insiden layanan nyata |
| shadow-discovery | Lima tes dan probe tenggat berulang dengan basis kalender campuran. | Bahasa selain Indonesia dan Inggris |
| shadow-doc | Probe registry kosong, CR tidak terdaftar, bukti stale, hash riwayat dan konflik penulis. Publikasi dan kegagalan replace disimulasikan. | Render dokumen, contention dan crash disk nyata |
| shadow-git | Probe metadata rusak, batas direktori dan penolakan preview dengan SHA lama. Review independen terhadap lock dan cleanup. | Merge, rebase, pembuatan dan penghapusan worktree |
| shadow-init | Parsing dependensi deklaratif diuji dengan komentar, metadata, grup dev dan requirements. Writer berbagi pemeriksaan revisi. | Penulisan pada proyek pengguna |
| shadow-monarch | Validasi deskripsi, struktur katalog, guard file dan 154 probe routing. | Evaluasi LLM live |
| shadow-perf | Contoh window menghasilkan GENERATOR_PRESSURE. Interval tidak valid menghasilkan INSUFFICIENT_EVIDENCE. | Load test dan atribusi kausal |
| shadow-prompt | Seluruh jalur menu diperiksa. Dokumen dan UI pemerintah terpisah. Pilihan bertentangan dan referensi hilang ditolak. | Percakapan interaktif lintas host |
| shadow-quality | Tiga belas tes kontrak baru dan sembilan tes bukti lintas skill. Scope Git, rename dan compiler receipt menggunakan fixture. | Checkout CI nyata, compiler negatif nyata dan Docker |
| shadow-refactor | Tiga tes gate dan probe TypeScript untuk urutan selesai commit serta commit gagal. | Rollback pada working tree pengguna |

## Dampak penggunaan

- Gate statis membatasi rekomendasi pada IMPLEMENTED. Gunakan --base dan --head pada checkout bersih atau --working-tree untuk perubahan lokal. Bukti compiler negatif wajib berasal dari runner tepercaya dan cocok dengan revisi serta digest file.
- Preview Git mengembalikan pasangan SHA yang harus disertakan untuk integrasi atau sinkronisasi berizin. Registry dan penulis dokumen menggunakan helper bersama di shadow-monarch/scripts/atomic_publish.py. Lock hanya mengoordinasikan penulis lokal yang memakai protokol tersebut.
- Handoff menyimpan JSON atomik dan riwayat unik. Crash dapat meninggalkan writer.lock dan indeks global yang perlu direkonsiliasi. Riwayat tidak dipangkas otomatis. Metadata lama tanpa digest perlu diverifikasi ulang.
- Helper versi membedakan LOCKED_NOT_INSTALLED dari RESOLVED. Pembandingan aksi browser tanpa health lengkap menghasilkan ACTION_ONLY. Template video satu origin memblokir redirect dan WebSocket. Lihat laporan per kelompok untuk perubahan kontrak tambahan.
- Temuan MEDIUM INCONSISTENT_NAMING pada shadow-resilience/scripts/circuit_breaker.ts dicatat sebagai waiver dan nama file dipertahankan (keputusan Monarch, 13 Desember 2026). Aturan di shadow-quality/scripts/codebase_intelligence.py menilai konvensi kebab-case dari seluruh repo dan hanya memeriksa .js/.ts. Seluruh file di folder scripts/ skill memakai snake_case, contohnya diagnose_window.mjs, openapi_to_k6_scaffold.mjs, pixelfx_engine.mjs, verify_lottie_gallery.cjs dan semua file .py. Mengganti nama justru melanggar konvensi folder tersebut. Gate tetap melaporkan temuan ini sampai aturannya mempertimbangkan konvensi per folder. Tidak ada pemindahan file, publikasi Git atau sinkronisasi skill terpasang.

## Verifikasi yang dijalankan

Perintah dijalankan dari root repo. Eksekusi suite memakai bounded_exec.py dengan timeout dan idle timeout. Perintah kelompok lain tercatat di tiga laporan tertaut.

```powershell
python -B evals/validate_skill_evaluations.py --summary-only
python -B shadow-monarch/scripts/skill_router.py --audit-descriptions
python -B shadow-monarch/scripts/skill_router.py --self-test
python -B shadow-prompt/scripts/prompt_menu.py check
python -B antislop/scripts/antislop_settings.py --self-test
python -B -m unittest evals.test_shadow_prompt_and_idds.MenuTests evals.test_skill_content_contracts evals.test_no_recursive_delete_in_scripts
python -B -m unittest discover -s shadow-architect/tests -p test_boundary_levels.py
python -B -m unittest discover -s shadow-discovery/tests -p test_ambiguity_single_question.py
python -B -m unittest discover -s shadow-compat/tests -p 'test_*.py' -k ConsumerReplayDiffTests -k DeprecationHeaderTests -k EmptyAndWrongTypeSpecTests -k CompatDeprecationVerifierTests
python -B -m unittest discover -s shadow-debug/tests -p 'test_*gate.py'
python -B -m unittest discover -s shadow-refactor/tests -p 'test_*gate.py'
python -B -m unittest discover -s shadow-browser/tests -p test_compare_action.py
python -B -m unittest discover -s shadow-quality/tests -p test_review_contracts.py
python -B -m unittest discover -s shadow-quality/tests -p test_wave1_evidence.py
node --test mcp-servers/shadow-handoff-mcp/snapshot.test.mjs
git diff --check
python -B shadow-quality/scripts/shadow_gate.py --repo . --probes-verified
```

### Eksekusi ulang penuh, 13 Desember 2026

Seluruh folder tests setiap skill, evals, tes Node mcp-servers, git diff --check dan gate dijalankan ulang dari root repo. Run pertama menemukan enam regresi yang tidak tercakup subset terarah di atas. Semua tes tersebut lulus pada HEAD 5d2bffd yang diekspor dengan git archive. Satu kegagalan evals lain sudah ada di HEAD.

| Tes | Akar masalah | Perbaikan |
|---|---|---|
| shadow-browser test_auth_and_host_boundaries (3) | Fixture tidak menyertakan bukti health, sehingga kontrak baru menghasilkan ACTION_ONLY | Fixture memakai health bersih. Tes baru memastikan health hilang menghasilkan ACTION_ONLY |
| shadow-quality test_docker_ownership (2) | Mock mengganti subprocess.run secara global, padahal gate kini memanggil git rev-parse. Scope kosong kini sengaja gagal (EMPTY_SCOPE) | Mock dipersempit ke docker_command. Tes CLI memindai satu file bersih |
| shadow-bootstrap test_preview_boundaries (1) | Segmen `..` kini sengaja ditolak sebelum resolusi link | Tes mengharapkan penolakan dan memeriksa path konkret |
| shadow-handoff-mcp handoff.test.mjs C03/E15 (1) | Merge menambah entri revalidasi untuk sesi yang disimpan pada branch atau HEAD lama | Jumlah diharapkan 3 dan entri `[plan] Revalidate evidence against the current checkout` diperiksa |
| evals test_owner_model akurasi blind-m (460 < 461) | Kata "enum" yang baru ditambahkan di SKILL.md shadow-plan dan shadow-modernize menurunkan IDF BM25 body index. shadow-compat terdorong keluar shortlist untuk kasus #149 | Dua kalimat validasi ditulis ulang tanpa kata "enum". Akurasi kembali 461/472 |

Hasil run kedua: 66 dari 67 kelompok lulus. Gate menghasilkan SCAN_PASS dengan nol blocker dan satu MEDIUM (waiver circuit_breaker.ts). Kegagalan tersisa adalah evals test_contrasts_match_the_descriptions (shadow-discovery), yang juga gagal pada HEAD dan berada di luar cakupan perbaikan ini.

Tiga probe tambahan memakai potongan kode first-party dari modern-web-guidance/02, shadow-refactor/04 dan contoh JSON shadow-perf/02 melalui stdin Node. Pengujian simulasi membuktikan cabang logika yang dijalankan. Kesiapan produksi, keamanan deployment dan hasil seluruh skenario belum diukur.
