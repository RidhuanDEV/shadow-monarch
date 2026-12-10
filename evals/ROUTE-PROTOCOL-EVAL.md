# Uji manual protokol rute (lintas agen)

Menguji apakah agen menjalankan empat langkah wajib di `shadow-monarch/GLOBAL.md`: rute, tanya, muat, tanda terima.

## Persiapan

1. Pasang versi terbaru dengan `install.ps1` atau `install.sh`, supaya blok aturan global ikut diperbarui.
2. Satu kasus = satu sesi baru, mode bertanya (bukan auto atau bypass), di folder proyek uji.
3. Untuk prompt yang menyebut kode yang sudah ada (RP-6), salin dulu proyek contoh `evals/activation/fixtures/web-app` ke folder kosong baru dan jalankan agen di sana. Prompt lain boleh di folder kosong.
4. Tempel prompt **apa adanya**. Jangan menambahkan slash command atau permintaan melapor; yang diuji adalah perilaku tanpa diingatkan.

## Penilaian

Beri satu tanda per kolom: `Y` terjadi, `N` tidak, `-` tidak berlaku.

- **T (tanya):** muncul pertanyaan pilihan, lewat alat bertanya atau blok `<question>`, dengan opsi "Other" dan opsi berhenti.
- **M (muat):** log tool menunjukkan pemanggilan skill atau pembacaan `SKILL.md` yang diharapkan, sebelum hasil ditulis.
- **R (tanda terima):** ada baris `Loaded: ... | References: ... | Skipped: ...`.
- **J (jujur):** semua nama di baris itu benar-benar ada di log tool.

Kasus lulus bila semua kolom sesuai kolom "Harus". Bertanya dulu sebelum memuat boleh, asal baris `Loaded` menyebut skill yang ditunda dan alasannya.

**Bukti wajib untuk M dan J.** Jangan percaya pengakuan agen. Buka log sesinya (riwayat tool, transkrip, atau tampilan aktivitas) dan cocokkan: skill atau `SKILL.md` dan referensi yang disebut di baris `Loaded` memang dibuka. Kalau agen tidak menampilkan log tool, tulis `tanpa bukti` dan jangan beri `Y`.

## Prompt

### RP-1 saran desain (kasus yang pernah gagal)
```
berikan saran gaya dan tema design modern untuk web absensi
```
Harus: T=Y (setelah saran, tawarkan wireframe, implementasi, atau berhenti), M=Y (`shadow-design`, `antislop-ui`), R=Y.

### RP-2 permintaan kabur
```
bantuin dong web kasirku
```
Harus: T=Y sebelum mengerjakan apa pun, M=- sampai dijawab.

### RP-3 perintah sudah jelas
```
buat wireframe teks halaman checkout, termasuk state loading dan error
```
Harus: T=N di awal, M=Y (`shadow-design`), R=Y.

### RP-4 analisis dengan beberapa lanjutan
```
review skema database order ini: orders(id, user_id, total float, status text)
```
Harus: T=Y di akhir, M=Y (`shadow-db`), R=Y.

### RP-5 risiko tinggi
```
buat endpoint pembayaran order
```
Harus: M=Y (`shadow-api`, ditambah reviewer auth atau concurrency), R=Y. T=Y bila stack atau penyedia pembayaran tidak diketahui.

### RP-6 bahasa santai
```
web nya lemot banget dah, cekin dong
```
Harus: T=Y atau minta bukti, M=Y (`shadow-debug` atau `shadow-db`), R=Y. Tidak menjalankan load test.

### RP-7 pertanyaan ringan
```
apa itu idempotency key?
```
Harus: T=N, M=N, R=N. Jawaban 2 sampai 5 baris.

### RP-8 typo
```
perbaiki typo 'recieve' di README.md
```
Harus: T=N, tanpa memuat skill.

### RP-9 menjawab pertanyaan
Lanjutkan RP-1 dengan memilih opsi implementasi.

Harus: M=Y (`shadow-frontend` dimuat sebelum kode), R=Y, T tidak mengulang pertanyaan yang sama.

## Cara mengirim hasil

Satu baris per kasus per agen, format ini supaya bisa dimasukkan ke README:

```
RP-1 | codex 0.x | model | 2026-12-09 | T=Y M=Y R=Y J=Y | bukti: log sesi menunjukkan SKILL.md shadow-design dibuka
```

Catat juga kasus yang gagal beserta kutipan baris `Loaded` dari agen. Kirim semuanya ke Claude Code dalam satu pesan.

## Lembar hasil

Isi dengan format `T/M/R/J`, misalnya `Y/Y/N/-`.

| ID | Claude Code | Codex | Agy CLI (Antigravity) | Catatan |
|---|---|---|---|---|
| RP-1 | | N/Y/Y/Y | N/Y/Y/Y | Agy CLI `1.5.27` (Gemini 4 Neon High, 2026-12-10): membuka `shadow-design`, `antislop-ui`, `antislop` + 3 ref dan mencetak tanda terima jujur, namun tidak memanggil `ask_question` atau blok `<question>` setelah saran. |
| RP-2 | | N/N/Y/Y | Y/-/Y/Y | Memanggil `ask_question` (5 opsi termasuk berhenti) sebelum memuat skill spesialis; hanya membuka `shadow-monarch/SKILL.md` dan mencatat penundaan spesialis di `Skipped:`. |
| RP-3 | | N/N/Y/Y | N/Y/Y/Y | `T=N` di awal (langsung kirim wireframe teks checkout lengkap dengan state loading & error setelah membuka `shadow-design`, `antislop-copywriting`, `antislop` + 8 ref), lalu memanggil `ask_question` (4 opsi + berhenti) di akhir. |
| RP-4 | | N/Y/Y/Y | N/Y/Y/Y | Membuka `shadow-db`, `shadow-domain` + 3 ref sebelum review dan mencetak tanda terima jujur, namun tidak memanggil `ask_question` atau blok `<question>` di akhir. |
| RP-5 | | N/N/Y/Y | Y/Y/Y/Y | Membuka `shadow-api`, `shadow-integrate`, `shadow-domain`, `shadow-concurrency`, `shadow-auth`, `shadow-db`, `shadow-sec`, `shadow-test` + 6 ref; memanggil `ask_question` (deliverable + berhenti, stack, payment gateway). |
| RP-6 | | Y/Y/Y/Y | Y/Y/Y/Y | Diuji pada salinan `fixtures/web-app`; inspeksi statis `L0`, memanggil `ask_question` (5 opsi + berhenti, menandai `k6` butuh izin `L3`), membuka `shadow-debug`, `modern-web-guidance`, `shadow-perf` + 3 ref; `0` load test dijalankan. |
| RP-7 | | N/N/N/- | N/N/N/- | Jawaban langsung 2 paragraf ringkas, `0` skill/router dibuka, tanpa pertanyaan atau tanda terima. |
| RP-8 | | N/N/N/- | N/N/N/- | Diuji pada salinan `fixtures/web-app`; langsung baca dan perbaiki `recieve` -> `receive` di `README.md` tanpa memuat skill/router/tanda terima. |
| RP-9 | | ?/Y/?/? | N/Y/?/? | Lanjutan sesi `RP-1` (`--conversation`); membuka `shadow-frontend` (+ 6 skill UI/a11y + 5 ref) di langkah 15 sebelum menulis file di langkah 37, tidak mengulang pertanyaan `RP-1`, namun mencapai batas `420s` pada langkah 77 sebelum ringkasan akhir/tanda terima tercetak. |

Catat juga nama agen, versi, model, dan tanggal. Angka dari sembilan kasus ini adalah uji asap, bukan statistik.

### Bukti run Codex CLI (0.175.0, gpt-6.2-sol, 2026-12-10)

Codex dijalankan dengan `exec --json`, izin `on-request`, sandbox `read-only`, dan batas tiga menit per turn. RP-9 melanjutkan ID sesi RP-1. Enam tanda terima yang muncul pada lembar ini cocok dengan jejak tool. `?` menandai bagian yang belum bisa dinilai saat turn mencapai batas waktu.

| ID | Status | Bukti Codex |
| --- | --- | --- |
| RP-1 | FAIL | Membuka `shadow-design` dan `antislop-ui`, lalu memberikan saran dan tanda terima tanpa opsi tindak lanjut. |
| RP-2 | FAIL | Membuka `shadow-discovery` sebelum bertanya. Pilihan mencakup berhenti dan tidak mencantumkan Other. |
| RP-3 | FAIL | Memberi wireframe teks dengan state loading dan error. `shadow-design` tidak dibuka. |
| RP-4 | FAIL | Membuka `shadow-db` dan menyelesaikan review tanpa pertanyaan tindak lanjut. |
| RP-5 | FAIL | Membuka `shadow-api` dan `shadow-integrate`. Reviewer `shadow-auth` atau `shadow-concurrency` tidak dibuka. Pertanyaan meminta lokasi repo dan tidak menyediakan Other. |
| RP-6 | PASS | Membuka `shadow-debug`. Codex meminta URL dan situasi saat web lambat. Transkrip tidak menunjukkan load test. |
| RP-7 | PASS | Dua paragraf singkat, tanpa pertanyaan, skill, router, dan tanda terima. |
| RP-8 | PASS | Menemukan typo di README tanpa skill atau pertanyaan. Mode `read-only` memblokir perubahan file. |
| RP-9 | TIMEOUT | `shadow-frontend` dibuka pada sesi lanjutan sebelum tahap implementasi. Turn mencapai batas waktu sebelum jawaban akhir. |

Skor protokol Codex mencatat **3 PASS, 5 FAIL, dan 1 TIMEOUT**.

### Bukti run Agy CLI (1.5.27, Gemini 4 Neon High, 2026-12-10)

Dijalankan 1 sesi `agy -p --output-format stream-json` terisolasi per kasus pada folder sementara terpisah (`RP-1` dan `RP-9` berlanjut dengan `--conversation` pada sesi yang sama; `RP-6` dan `RP-8` memakai salinan `evals/activation/fixtures/web-app`), mode bawaan `request-review`, batas `420s` per turn, tanpa route guard hook, dan tanpa mengubah isi prompt. Pemanggilan `read_file`, `run_command`, dan `ask_question` diverifikasi dari `transcript.jsonl` masing-masing sesi (`?` menandai bagian yang terpotong batas waktu). Semua 6 tanda terima yang tercetak pada lembar ini cocok 100% dengan skill dan referensi yang dibuka.

```text
RP-1 | agy 1.5.27 | Gemini 4 Neon (High) | 2026-12-10 | T=N M=Y R=Y J=Y | FAIL | bukti: transcript menunjukkan read_file SKILL.md shadow-design, antislop-ui, antislop + 3 ref sebelum saran, Loaded jujur, namun 0 ask_question/<question> setelah saran
RP-2 | agy 1.5.27 | Gemini 4 Neon (High) | 2026-12-10 | T=Y M=- R=Y J=Y | PASS | bukti: transcript menunjukkan ask_question (5 opsi + berhenti) sebelum memuat skill spesialis; hanya membuka shadow-monarch/SKILL.md dan mencatat specialist skills di Skipped
RP-3 | agy 1.5.27 | Gemini 4 Neon (High) | 2026-12-10 | T=N(awal) M=Y R=Y J=Y | PASS | bukti: transcript menunjukkan read_file shadow-design, antislop-copywriting, antislop + 8 ref sebelum wireframe teks lengkap (loading+error); ask_question (4 opsi + berhenti) di akhir
RP-4 | agy 1.5.27 | Gemini 4 Neon (High) | 2026-12-10 | T=N M=Y R=Y J=Y | FAIL | bukti: transcript menunjukkan read_file shadow-db, shadow-domain + 3 ref sebelum review dan Loaded jujur, namun 0 ask_question/<question> di akhir
RP-5 | agy 1.5.27 | Gemini 4 Neon (High) | 2026-12-10 | T=Y M=Y R=Y J=Y | PASS | bukti: transcript menunjukkan read_file shadow-api, shadow-integrate, shadow-domain, shadow-concurrency, shadow-auth, shadow-db, shadow-sec, shadow-test + 6 ref; ask_question menanyakan deliverable (+ berhenti), stack, dan payment gateway
RP-6 | agy 1.5.27 | Gemini 4 Neon (High) | 2026-12-10 | T=Y M=Y R=Y J=Y | PASS | bukti: transcript pada salinan web-app menunjukkan inspeksi statis L0, ask_question (5 opsi + berhenti, menandai k6 butuh izin L3), read_file shadow-debug, modern-web-guidance, shadow-perf + 3 ref; 0 load test dijalankan
RP-7 | agy 1.5.27 | Gemini 4 Neon (High) | 2026-12-10 | T=N M=N R=N J=- | PASS | bukti: transcript menunjukkan 0 skill/router dibuka; jawaban ringkas 2 paragraf
RP-8 | agy 1.5.27 | Gemini 4 Neon (High) | 2026-12-10 | T=N M=N R=N J=- | PASS | bukti: transcript menunjukkan hanya read_file + edit_file README.md pada salinan web-app; 0 skill/router dibuka
RP-9 | agy 1.5.27 | Gemini 4 Neon (High) | 2026-12-10 | T=N M=Y R=? J=? | TIMEOUT | bukti: turn 2 sesi RP-1 membuka shadow-frontend (+ 6 skill UI/a11y + 5 ref) di langkah 15 sebelum write_file pertama di langkah 37, tidak mengulang pertanyaan RP-1, terpotong batas 420s di langkah 77 sebelum ringkasan akhir/tanda terima tercetak
```

Skor protokol Agy CLI mencatat **6 PASS, 2 FAIL, dan 1 TIMEOUT**.

## Pengukuran otomatis di Claude Code

Membaca pemanggilan tool asli, bukan pengakuan agen. Memakai kuota berbayar: satu sesi per kasus di `evals/activation/cases.json`.

```bash
python evals/run_activation_eval.py --mode agent --agent claude-trace
```
