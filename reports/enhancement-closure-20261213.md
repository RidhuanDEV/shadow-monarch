# Ledger penutupan 180 temuan, 13 Desember 2026

Basis `main` pada `5d2bffd9a71e7591c63d45ae6694124ed98fba80` dengan perubahan working tree yang belum di-commit. Status readiness tetap **IMPLEMENTED**. Ledger ini memetakan setiap temuan pada [baseline](enhancement-baseline-20261212.md) ke bukti perubahan. Ledger ini **tidak** menyatakan temuan tertutup. Penutupan tetap memerlukan konfirmasi per acceptance case.

## Cara membaca

- **Baris dikutip berubah** menghitung rentang baris pada baseline yang tumpang tindih dengan hunk `git diff -U0 HEAD`. Nilainya hanya sinyal mekanis. Perubahan pada baris tersebut belum tentu memperbaiki temuan, dan perbaikan dapat berada di file lain.
- **Tes owner berubah** menghitung file tes milik skill (atau tes MCP untuk handoff) yang berubah atau baru di working tree. Angka ini tidak membuktikan bahwa tes tersebut menguji temuan yang bersangkutan.
- **KANDIDAT_TERUJI**: ada perubahan terkait dan tes owner berubah, serta seluruh suite lokal lulus pada eksekusi ulang 13 Desember. Pemetaan tes ke acceptance case belum diverifikasi per baris.
- **KANDIDAT_INSPEKSI**: perubahan hanya pada dokumen, referensi atau evaluasi, tanpa tes yang dapat dijalankan. Penutupan hanya dapat dinilai lewat inspeksi.
- **BATAS_DIDOKUMENTASIKAN**: temuan ditangani dengan menyatakan batas kemampuan, bukan dengan mekanisme penegakan.
- Sepuluh temuan yang baris kutipannya tidak berubah diperiksa manual pada baris tambahan diff. Semuanya ditangani di lokasi lain, seperti tertulis di kolom catatan.

## Ringkasan

| Status | Jumlah |
|---|---:|
| KANDIDAT_TERUJI | 126 |
| KANDIDAT_INSPEKSI | 53 |
| BATAS_DIDOKUMENTASIKAN | 1 |
| Total | 180 |

| Prioritas | KANDIDAT_TERUJI | KANDIDAT_INSPEKSI | BATAS_DIDOKUMENTASIKAN |
|---|---:|---:|---:|
| P1 | 48 | 0 | 0 |
| P2 | 36 | 15 | 1 |
| tanpa | 42 | 38 | 0 |

## Belum diukur

- Kecocokan setiap acceptance case dengan tes atau inspeksi tertentu.
- Pengujian live: browser, perangkat, screen reader, Docker, provider, broker, database produksi dan evaluasi LLM.
- Crash proses nyata, contention penulis independen, typecheck TypeScript penuh dan CI.

## Ledger

| Skill | # | Prio | Temuan | Baris dikutip berubah | Tes owner berubah | Status kandidat | Catatan |
|---|---:|---|---|---:|---:|---|---|
| antislop-code | 1 | - | Komentar yang tampak seperti teks dapat memiliki efek pada program atau toolchain | 2/2 | 0 | KANDIDAT_INSPEKSI |  |
| antislop-code | 2 | - | Batas dua baris dapat menghapus syarat penting untuk menghapus workaround | 2/2 | 0 | KANDIDAT_INSPEKSI |  |
| antislop-copywriting | 1 | - | Contoh error jaringan mengklaim hasil operasi yang belum diketahui | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| antislop-copywriting | 2 | - | Preservasi fakta belum mencakup kontrak placeholder dan pesan terstruktur | 0/1 | 0 | KANDIDAT_INSPEKSI | Kontrak placeholder ICU dan kasus `{count}` di INDONESIAN-COPY.md dan evaluations.md |
| antislop-human | 1 | - | Larangan umum `tabindex=-1` merusak composite widget dan target fokus programatik | 1/4 | 0 | KANDIDAT_INSPEKSI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| antislop-human | 2 | - | Kontras dekorasi dan disabled state dinyatakan sebagai kewajiban universal | 2/2 | 0 | KANDIDAT_INSPEKSI |  |
| antislop-layoutmobile | 1 | - | Perintah re-order belum mengikat urutan visual pada urutan baca dan fokus | 0/1 | 0 | KANDIDAT_INSPEKSI | Aturan urutan baca dan fokus di baris lain SKILL.md serta kasus CSS `order` |
| antislop-layoutmobile | 2 | - | Uji lebar viewport belum cukup untuk menilai zoom dan text resize | 1/2 | 0 | KANDIDAT_INSPEKSI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| antislop-ui | 1 | - | Contoh defer CSS tidak mempunyai jalur aman untuk CSP dan JavaScript nonaktif | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| antislop-ui | 2 | - | Kandidat LCP menyebut seluruh elemen SVG secara tidak tepat | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| antislop | 1 | - | Kontrak mode `ask` berbeda dari implementasi helper | 2/3 | 1 | KANDIDAT_TERUJI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| antislop | 2 | - | Delivery gate membuat laporan audit dengan temuan tidak dapat disampaikan | 2/3 | 1 | KANDIDAT_TERUJI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| context7 | 1 | - | Resolver belum mengikuti resolusi dependency yang di-hoist | 1/1 | 1 | KANDIDAT_TERUJI |  |
| context7 | 2 | - | Evaluasi menganggap upgrade eksplisit sebagai permintaan yang tidak diberikan | 1/1 | 1 | KANDIDAT_TERUJI |  |
| handoff | 1 | - | Snapshot beberapa file belum dipublikasikan sebagai satu revisi konsisten | 1/1 | 2 | KANDIDAT_TERUJI |  |
| handoff | 2 | - | Drift pada working tree bisa lolos ketika HEAD dan branch tetap | 1/1 | 2 | KANDIDAT_TERUJI |  |
| handoff | 3 | - | Merge otorisasi masih berupa union operasi tanpa bukti scope yang lengkap | 1/1 | 2 | KANDIDAT_TERUJI |  |
| modern-web-guidance | 1 | - | Popover dipresentasikan terlalu dekat dengan pengganti menu/tooltip lengkap | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| modern-web-guidance | 2 | - | URL preload hero berbeda dari semua kandidat gambar yang dipakai | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| modern-web-guidance | 3 | - | Chunk processor menerima ukuran nol atau negatif dan tidak membatasi durasi kerja | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-accessibility | 1 | - | Rasio kontras dibulatkan sebelum dibandingkan dengan ambang kelulusan | 2/2 | 1 | KANDIDAT_TERUJI |  |
| shadow-accessibility | 2 | - | Label dianggap ada hanya karena atribut menunjuk teks yang belum diverifikasi | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-accessibility | 3 | - | Contoh close dialog memilih pemicu yang sudah terlepas dari DOM | 1/2 | 1 | KANDIDAT_TERUJI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-ai-eng | 1 | P1 | Path jail gagal untuk file baru di bawah parent symlink | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-ai-eng | 2 | P1 | Approval boolean tidak mengikat persetujuan pada intent yang dijalankan | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-ai-eng | 3 | P2 | Verifier tidak boleh meluluskan mandatory mutation safeguard sebagai warning | 2/2 | 1 | KANDIDAT_TERUJI |  |
| shadow-analytics | 1 | P1 | Covariance mustahil tetap dapat menghasilkan SHIP_CANDIDATE | 2/2 | 1 | KANDIDAT_TERUJI |  |
| shadow-analytics | 2 | P2 | Power calculation memakai dua konstanta untuk semua alpha/power | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-analytics | 3 | P2 | Boundary binary counts menghasilkan p-value dan CI yang kontradiktif | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-analytics | 4 | P2 | Jadikan ship verdict bergantung pada evidence design, bukan hanya angka lift | 2/2 | 1 | KANDIDAT_TERUJI |  |
| shadow-api | 1 | P1 | Jadikan atomicity kontrak eksekusi, termasuk commit yang hasilnya belum diketahui | 2/2 | 2 | KANDIDAT_TERUJI |  |
| shadow-api | 2 | P1 | Ajarkan konflik unique dan isolation sesuai invariant | 2/2 | 2 | KANDIDAT_TERUJI |  |
| shadow-api | 3 | P1 | Verifier breaking change harus membaca OpenAPI yang sebenarnya | 1/1 | 2 | KANDIDAT_TERUJI |  |
| shadow-api | 4 | P2 | Pisahkan validasi standar dari profil internal | 2/2 | 2 | KANDIDAT_TERUJI |  |
| shadow-architect | 1 | - | Helper menyatakan ada driver pemisahan padahal input menyatakan tidak ada | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-architect | 2 | - | Angka kapasitas dan penghematan disajikan tanpa basis workload | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-auth | 1 | P1 | Regex `returnTo` belum menjamin same-origin | 1/1 | 1 | KANDIDAT_TERUJI | tests/test_p1_findings.py: perilaku returnPath, gagal pada HEAD |
| shadow-auth | 2 | P2 | Selaraskan Origin, Fetch Metadata, dan cakupan cookie | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-auth | 3 | P1 | Jadikan family revocation bagian atomik dari refresh rotation | 1/2 | 1 | KANDIDAT_TERUJI | tests/test_p1_findings.py: kontrak dokumen saja, tidak ada store yang dapat dijalankan |
| shadow-bootstrap | 1 | - | Preview melewatkan symlink pada ancestor tujuan | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-bootstrap | 2 | - | Contoh cleanup bertentangan langsung dengan kebijakan penghapusan global | 1/2 | 1 | KANDIDAT_TERUJI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-bootstrap | 3 | - | Contoh generator @latest melemahkan audit versi yang diminta | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-browser | 1 | P2 | Comparator dapat PASS meski halaman mengalami exception | 1/3 | 2 | KANDIDAT_TERUJI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-browser | 2 | P2 | Reuse login per role belum membedakan akun baca dan akun mutasi paralel | 0/1 | 2 | KANDIDAT_TERUJI | fixtureIsolated dan BLOCKED_FIXTURE_ISOLATION di compare_action.py serta referensi 03 |
| shadow-browser | 3 | P2 | Fault injection perlu membuktikan request benar-benar terintersepsi | 0/1 | 2 | KANDIDAT_TERUJI | hitCount wajib tepat satu di compare_action.py dan contoh referensi 03 |
| shadow-cache | 1 | P1 | Invalidasi pertama tidak mengubah generation, dan generation hilang dapat menghidupkan cache lama | 1/1 | 1 | KANDIDAT_TERUJI | tests/test_p1_findings.py: perilaku epoch, gagal pada HEAD |
| shadow-cache | 2 | P1 | Sanitasi lossy membuat key tenant berbeda bertabrakan | 1/1 | 1 | KANDIDAT_TERUJI | tests/test_p1_findings.py: perilaku key tenant, gagal pada HEAD |
| shadow-cache | 3 | P2 | Redis logical databases tidak memisahkan eviction policy | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-compat | 1 | P2 | Perubahan tipe request lolos pemeriksaan kontrak | 1/2 | 1 | KANDIDAT_TERUJI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-compat | 2 | P2 | Bukti kosong dapat dianggap tidak ada masalah | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-compat | 3 | P2 | Deprecation disamakan dengan penghentian layanan terjadwal | 1/2 | 1 | KANDIDAT_TERUJI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-concurrency | 1 | P1 | Claim outbox harus memiliki identitas generasi dan jalur completion yang terjaga | 1/3 | 1 | KANDIDAT_TERUJI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-concurrency | 2 | P1 | Observed trace mengabaikan owner pada ACK | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-concurrency | 3 | P1 | `Retry-After` bukan nilai yang boleh dipotong oleh exponential-backoff cap | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-concurrency | 4 | P2 | Pisahkan snapshot event, delta event, dan namespace idempotensi | 2/2 | 1 | KANDIDAT_TERUJI |  |
| shadow-data | 1 | P1 | Sequence ID tidak otomatis mengikuti urutan commit | 1/1 | 1 | KANDIDAT_TERUJI | tests/test_p1_findings.py: kontrak dokumen gagal pada HEAD. Tes upsert SQLite hanya penjaga regresi |
| shadow-data | 2 | P1 | Sweep tidak menutup cutover race selama legacy writer masih aktif | 2/2 | 1 | KANDIDAT_TERUJI | tests/test_p1_findings.py: kontrak dokumen gagal pada HEAD. Tes checkpoint hanya penjaga regresi |
| shadow-data | 3 | P2 | `max_slot_wal_keep_size` adalah batas retention slot pada checkpoint, bukan hard disk ceiling | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-db | 1 | P1 | SECURITY DEFINER perlu privilege deployment yang atomik dan pemeriksaan per function | 2/2 | 1 | KANDIDAT_TERUJI |  |
| shadow-db | 2 | P2 | Verifier DDL harus memahami phase, transaction mode, dan policy timeout | 2/2 | 1 | KANDIDAT_TERUJI |  |
| shadow-db | 3 | P2 | Bukti RLS harus mencakup effective role dan pool lifecycle | 2/2 | 1 | KANDIDAT_TERUJI |  |
| shadow-debug | 1 | P2 | Kegagalan runner dapat menjadi red-before palsu | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-debug | 2 | P2 | Exception reproduksi menghasilkan status kepastian yang sama | 2/2 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-debug | 3 | P2 | Hipotesis belum terikat pada observasi diskriminatif | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-design | 1 | - | Audit statis mengklaim keyboard reachable untuk elemen yang tidak tabbable | 2/2 | 1 | KANDIDAT_TERUJI |  |
| shadow-design | 2 | - | Teks pada anak elemen tidak dihitung sebagai teks alarm | 2/2 | 1 | KANDIDAT_TERUJI |  |
| shadow-design | 3 | - | Hard gate menolak `tabindex=-1` tanpa konteks pola fokus | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-discovery | 1 | - | Satu basis kalender menghapus ambiguitas semua tenggat | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-discovery | 2 | - | Identitas tenggat diganti menjadi angka, sehingga dua kewajiban dapat tercampur | 1/2 | 0 | KANDIDAT_INSPEKSI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-doc | 1 | - | Strict validation menerima PASS dengan sumber yang tidak terdaftar | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-doc | 2 | - | Optimistic hash diperiksa sebelum save, sehingga lost update tetap mungkin | 2/2 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-doc | 3 | - | Temporary file dan rollback belum aman untuk beberapa writer | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-domain | 1 | P1 | Integer JavaScript belum tentu nilai uang yang presisi | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-domain | 2 | P2 | “One aggregate per transaction” perlu menjadi default desain dengan pengecualian yang jelas | 2/2 | 1 | KANDIDAT_TERUJI |  |
| shadow-domain | 3 | P2 | Verifier belum membuktikan cakupan state machine yang dijanjikan | 2/2 | 1 | KANDIDAT_TERUJI |  |
| shadow-ea | 1 | - | Aplikasi tanpa capability dianggap memiliki capability yang sama | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-ea | 2 | - | Anggota kedua suatu grup langsung ditandai redundant dan ELIMINATE | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-email | 1 | P1 | Failover harus allowlist confirmed pre-accept failure | 3/3 | 1 | KANDIDAT_TERUJI |  |
| shadow-email | 2 | P2 | Permanent failure sebuah pesan tidak selalu berarti alamat penerima harus diblokir permanen | 2/2 | 1 | KANDIDAT_TERUJI |  |
| shadow-email | 3 | P2 | Suppression marketing perlu scope yang berbeda dari delivery safety | 3/3 | 1 | KANDIDAT_TERUJI |  |
| shadow-eval | 1 | P2 | Judge dengan satu kelas dan satu sample dapat dinyatakan calibrated | 1/2 | 1 | KANDIDAT_TERUJI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-eval | 2 | P1 | Approval text marker bukan bukti authorization dan trace grader belum konsisten | 4/4 | 1 | KANDIDAT_TERUJI |  |
| shadow-eval | 3 | P2 | Satukan kontrak evidence untuk example grader dan CLI | 0/1 | 1 | KANDIDAT_TERUJI | Profil evidence di ai_eval_gate.py dan tes baru test_evidence_profile.py |
| shadow-finops | 1 | P2 | Model cache menghitung diskon atas seluruh input | 1/2 | 1 | KANDIDAT_TERUJI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-finops | 2 | P2 | Nilai negatif diterima dan mata uang diasumsikan USD | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-finops | 3 | P2 | Vocabulary telemetry dan referensi kontrol perlu dibakukan | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-frontend | 1 | - | Perubahan identitas belum dihubungkan dengan namespace dan lifecycle cache sensitif | 0/1 | 0 | KANDIDAT_INSPEKSI | Referensi baru 08-client-identity-and-mutations.md |
| shadow-frontend | 2 | - | Optimistic update belum mempunyai kontrak untuk konflik dan hasil mutation yang tidak diketahui | 0/2 | 0 | KANDIDAT_INSPEKSI | Referensi baru 08-client-identity-and-mutations.md (konflik dan hasil unknown) |
| shadow-git | 1 | P1 | Read-modify-write registry dapat kehilangan owner aktif | 1/2 | 1 | KANDIDAT_TERUJI | tests/test_p1_findings.py: penulis basi ditolak, gagal pada HEAD |
| shadow-git | 2 | P1 | Registry rusak dianggap kosong | 1/1 | 1 | KANDIDAT_TERUJI | tests/test_p1_findings.py: registry rusak diblokir, gagal pada HEAD |
| shadow-git | 3 | P2 | Integrasi dapat menggunakan branch yang berubah setelah preview | 2/2 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-git | 4 | P2 | Scope file memakai prefix string, bukan batas path | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-grc | 1 | - | Scope objective yang hilang tidak menghalangi maturity dan assurance_ready | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-grc | 2 | - | Jumlah 93 kontrol dapat dipenuhi oleh 93 salinan satu ID | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-handover | 1 | - | Contoh evaluator cutover tidak mengetahui inventory yang seharusnya lengkap | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-handover | 2 | - | Semua deliverable dipaksa memiliki jenis bukti yang sama | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-handover | 3 | - | Tabel warranty mengeluarkan keputusan kategori tanpa kontrak aktual | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-illustration | 1 | - | Fallback WebGL ke Canvas 2D memakai canvas yang sudah memiliki context berbeda | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-illustration | 2 | - | Visibility handler menghapus informasi bahwa canvas berada di luar viewport | 1/2 | 0 | KANDIDAT_INSPEKSI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-illustration | 3 | - | Sampel performa kosong dilaporkan sebagai frame time nol | 1/2 | 0 | KANDIDAT_INSPEKSI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-init | 1 | - | Komentar dependency dianggap sebagai stack yang benar-benar terpasang | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-init | 2 | - | Writer rules file belum melakukan publish atomik dan version check | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-integrate | 1 | P1 | Signature harus mengautentikasi data yang dipakai untuk mengambil keputusan | 2/2 | 1 | KANDIDAT_TERUJI |  |
| shadow-integrate | 2 | P1 | State transition pembayaran tidak dapat diwakili total ordering numerik | 2/2 | 1 | KANDIDAT_TERUJI |  |
| shadow-integrate | 3 | P1 | HALF_OPEN tidak membatasi satu probe | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-maintain | 1 | P1 | Expand-only tidak cukup untuk mengizinkan binary rollback | 1/2 | 1 | KANDIDAT_TERUJI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-maintain | 2 | P1 | Availability flag disamakan dengan containment yang efektif | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-marketing | 1 | - | Handoff di vendor tidak seluruhnya mengarah ke materi atau skill yang tersedia | 1/2 | 0 | KANDIDAT_INSPEKSI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-marketing | 2 | - | Instruksi menambah budget eksperimen di atas total bertentangan dengan batas tetap dan alokasi internal | 2/3 | 0 | KANDIDAT_INSPEKSI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-mobile | 1 | - | NDK r27 disederhanakan sebagai jalur default 16 KB | 3/4 | 0 | KANDIDAT_INSPEKSI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-mobile | 2 | - | Aturan utama meminta AASA bertanda tangan, sementara pola modern memakai JSON melalui HTTPS | 2/2 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-modernize | 1 | - | Satu dimensi berbukti meloloskan lima dimensi tanpa evidence | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-modernize | 2 | - | Koefisien TCO/risk tersembunyi memengaruhi pemenang strategi | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-modernize | 3 | - | Kontrak skor dan confidence perlu lebih ketat | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-monarch | 1 | - | Instruksi load reference memiliki batas yang saling bertentangan | 1/2 | 0 | KANDIDAT_INSPEKSI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-monarch | 2 | - | Status NOT_RUN/BLOCKED ikut disyaratkan memiliki command yang dieksekusi | 1/2 | 0 | KANDIDAT_INSPEKSI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-monarch | 3 | - | Kebijakan global dan contoh specialist tidak tersinkronisasi | 1/2 | 0 | KANDIDAT_INSPEKSI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-observe | 1 | P1 | Head sampling 10% diterima bersama klaim menyimpan seluruh error | 3/3 | 1 | KANDIDAT_TERUJI |  |
| shadow-observe | 2 | P1 | Floor denominator satu request/detik mendistorsi layanan sepi | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-observe | 3 | P2 | Budget request, downtime, dan window 28/30 hari tercampur | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-ops | 1 | P1 | USER pada builder menyembunyikan root pada final stage | 1/1 | 2 | KANDIDAT_TERUJI |  |
| shadow-ops | 2 | P1 | Satu service berkonfigurasi baik menutupi service lain | 1/1 | 2 | KANDIDAT_TERUJI |  |
| shadow-ops | 3 | P2 | Contoh Compose memiliki dependency yang tidak didefinisikan | 1/2 | 2 | KANDIDAT_TERUJI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-pentest | 1 | P1 | Loopback dilewatkan sebelum pemeriksaan window dan allowlist | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-pentest | 2 | P1 | Normalisasi host membuang batas origin dan service | 1/2 | 1 | KANDIDAT_TERUJI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-pentest | 3 | P2 | Rate/window adalah metadata tanpa kontrak enforcement request | - | 1 | BATAS_DIDOKUMENTASIKAN | Batas didokumentasikan: scope statis tidak dapat menegakkan rate budget. Limiter bersama independen wajib sebelum penggunaan aktif |
| shadow-perf | 1 | P2 | Contoh input resmi tidak dapat digunakan oleh CLI diagnosis | 1/2 | 0 | KANDIDAT_INSPEKSI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-perf | 2 | P2 | Tabel menjumlahkan p95 per stage menjadi total dan share | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-perf | 3 | P2 | Hipotesis generator pressure sempat disebut pembuktian penyebab | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-plan | 1 | - | Dependency bertipe salah dibuang sehingga task menjadi siap lebih awal | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-plan | 2 | - | Traceability dan readiness hanya memeriksa bentuk minimum | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-plan | 3 | - | Sisa graph Kahn diberi label cyclic walaupun sebagian hanya downstream | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-pmo | 1 | - | Exclusion mengalahkan ambiguity dan statutory-in-scope tanpa review konflik | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-pmo | 2 | - | P80 diposisikan sebagai komitmen universal meski model belum menangkap constraint nyata | 1/2 | 1 | KANDIDAT_TERUJI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-presales | 1 | - | Rasio UMKK/PDN menggunakan denominator dan identitas yang tidak cukup untuk klaim regulasi | 1/1 | 2 | KANDIDAT_TERUJI |  |
| shadow-presales | 2 | - | Dua instance HA belum membuktikan kapasitas ketika satu gagal | 1/1 | 2 | KANDIDAT_TERUJI |  |
| shadow-presales | 3 | - | Default yang dipakai tidak tercatat sebagai asumsi | 3/4 | 2 | KANDIDAT_TERUJI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-privacy | 1 | - | Kata token/redacted pada field lain menonaktifkan deteksi raw PII | 2/2 | 1 | KANDIDAT_TERUJI |  |
| shadow-privacy | 2 | - | Baseline keamanan teknis tercampur dengan perintah undang-undang | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-prompt | 1 | - | Sektor pemerintah selalu menambahkan specialist UI | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-prompt | 2 | - | Pilihan None dapat dikombinasikan dengan risiko nyata | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-prompt | 3 | - | Reference hilang dapat dibuang diam-diam ketika menghasilkan hasil | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-quality | 1 | P1 | Clean checkout CI memindai nol file, tetapi batas readiness tetap VERIFIED-LOCAL | 2/2 | 3 | KANDIDAT_TERUJI |  |
| shadow-quality | 2 | P1 | Rekomendasi batas readiness belum terikat required evidence | 1/1 | 3 | KANDIDAT_TERUJI |  |
| shadow-quality | 3 | P2 | Larangan blanket @ts-expect-error merusak negative type tests | 1/1 | 3 | KANDIDAT_TERUJI |  |
| shadow-realtime | 1 | P1 | Bounded queue dapat melewati byte limit setelah menghapus satu frame | 2/2 | 1 | KANDIDAT_TERUJI | tests/test_p1_findings.py: properti batas byte 500 putaran, gagal pada HEAD |
| shadow-realtime | 2 | P1 | Revocation latency perlu kontrak saat pub/sub hilang | 2/2 | 1 | KANDIDAT_TERUJI | tests/test_p1_findings.py: lease per kiriman dan kontrak dokumen, gagal pada HEAD |
| shadow-realtime | 3 | P2 | `snapshot_seq` harus satu consistent cut dengan snapshot data | 1/2 | 0 | KANDIDAT_INSPEKSI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-refactor | 1 | P1 | Invocation order tidak membuktikan commit selesai sebelum publish | 1/1 | 1 | KANDIDAT_TERUJI | tests/test_p1_findings.py: invariant menolak implementasi tanpa menunggu commit, gagal pada HEAD |
| shadow-refactor | 2 | P1 | Rollback seluruh file tidak menjaga baseline dirty workspace | 2/2 | 1 | KANDIDAT_TERUJI | tests/test_p1_findings.py: rollback terikat baseline, gagal pada HEAD |
| shadow-refactor | 3 | P2 | Gate menerima dua exit code tanpa mengikat characterization yang sama | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-release | 1 | P1 | Tag selain latest/main/master dianggap immutable | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-release | 2 | P1 | Gate boolean tidak terikat pada artifact dan commit yang sama | 1/2 | 1 | KANDIDAT_TERUJI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-release | 3 | P2 | SemVer dibandingkan hanya melalui major/minor/patch | 1/2 | 1 | KANDIDAT_TERUJI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-release | 4 | P2 | Canary abort thresholds belum menjadi kebijakan terukur | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-resilience | 1 | P1 | Success request lama menutup OPEN sebelum cooldown | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-resilience | 2 | P1 | Slot half-open dapat dilepas oleh request yang bukan probe | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-resilience | 3 | P2 | Class menghitung seluruh thrown errors sebagai kegagalan dependency | 1/2 | 1 | KANDIDAT_TERUJI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-search | 1 | P1 | Index rollback harus tetap menerima perubahan, termasuk delete/revocation | 2/2 | 1 | KANDIDAT_TERUJI | tests/test_p1_findings.py: kontrak dokumen saja, tidak ada controller reindex |
| shadow-search | 2 | P2 | PIT pagination harus memakai field sort dan endpoint yang valid per engine | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-search | 3 | P2 | Window ORDER BY tidak menggantikan ORDER BY untuk candidate LIMIT | 1/1 | 0 | KANDIDAT_INSPEKSI |  |
| shadow-sec | 1 | P1 | Contoh classifier IP menerima sejumlah alamat non-global | 1/2 | 2 | KANDIDAT_TERUJI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-sec | 2 | P1 | Tanpa DNS evidence, offline URL check tetap passed | 1/1 | 2 | KANDIDAT_TERUJI |  |
| shadow-sec | 3 | P2 | CSP presence checks melewatkan kebijakan script yang lemah | 1/2 | 2 | KANDIDAT_TERUJI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-seo | 1 | - | Semua `noindex` pada production dianggap tidak sengaja | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-seo | 2 | - | Batas panjang metadata dan keberadaan JSON-LD diperlakukan sebagai syarat universal | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-seo | 3 | - | Validasi hreflang memakai pola BCP 47 umum dengan aturan casing dan x-default yang salah | 2/2 | 1 | KANDIDAT_TERUJI |  |
| shadow-supplychain | 1 | P2 | Exact source revision dan build parameters belum menjadi syarat handoff | 2/3 | 1 | KANDIDAT_TERUJI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-supplychain | 2 | P2 | Waiver yang hanya memiliki CVE dan expiry diterima | 1/3 | 1 | KANDIDAT_TERUJI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-supplychain | 3 | P2 | Inventory parity perlu provenance sumber input | 0/1 | 1 | KANDIDAT_TERUJI | Hash sumber mentah dan inventory ternormalisasi di supplychain_sbom_gate.py |
| shadow-test | 1 | P1 | PowerShell harness tidak mempertahankan kegagalan native test command | 2/2 | 1 | KANDIDAT_TERUJI |  |
| shadow-test | 2 | P2 | Profil ephemeral dengan durability dimatikan tidak boleh membuktikan crash safety | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-test | 3 | P2 | Perintah leak check tidak membuktikan semua resource sudah dibersihkan | 2/2 | 1 | KANDIDAT_TERUJI |  |
| shadow-uat | 1 | P1 | Count dan status benar tidak membuktikan identity hasil filter | 1/1 | 1 | KANDIDAT_TERUJI |  |
| shadow-uat | 2 | P2 | Fixture homogen lolos walau tidak dapat membedakan filter aktif dari filter diabaikan | 0/2 | 1 | KANDIDAT_TERUJI | INSUFFICIENT_DISCRIMINATING_FIXTURE di uat_evidence_verifier.py |
| shadow-uat | 3 | P1 | Boolean signoff_ready belum memasukkan defect severity dan evidence subject | 1/2 | 1 | KANDIDAT_TERUJI | Sebagian rentang yang dikutip tidak berubah. Periksa rentang sisanya |
| shadow-video | 1 | - | Pembatasan host hanya berlaku pada BASE_URL, bukan seluruh tujuan scene | 3/3 | 1 | KANDIDAT_TERUJI |  |
| shadow-video | 2 | - | Masking untuk video tidak melindungi seluruh bukti E2E dan failure artefact | 2/2 | 1 | KANDIDAT_TERUJI |  |
| shadow-video | 3 | - | Run berstatus PASS dapat melewati langkah yang diperlukan untuk membuktikan alur | 2/2 | 1 | KANDIDAT_TERUJI |  |
| shadow-video | 4 | - | Upload menerima path di luar folder assets | 3/3 | 1 | KANDIDAT_TERUJI |  |
