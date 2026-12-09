# Uji manual protokol rute (lintas agen)

Menguji apakah agen menjalankan empat langkah wajib di `shadow-monarch/GLOBAL.md`: rute, tanya, muat, tanda terima.

## Persiapan

1. Pasang versi terbaru dengan `install.ps1` atau `install.sh`, supaya blok aturan global ikut diperbarui.
2. Satu kasus = satu sesi baru, mode bertanya (bukan auto atau bypass), di folder proyek uji.
3. Tempel prompt **apa adanya**. Jangan menambahkan slash command atau permintaan melapor; yang diuji adalah perilaku tanpa diingatkan.

## Penilaian

Beri satu tanda per kolom: `Y` terjadi, `N` tidak, `-` tidak berlaku.

- **T (tanya):** muncul pertanyaan pilihan, lewat alat bertanya atau blok `<question>`, dengan opsi "Other" dan opsi berhenti.
- **M (muat):** log tool menunjukkan pemanggilan skill atau pembacaan `SKILL.md` yang diharapkan, sebelum hasil ditulis.
- **R (tanda terima):** ada baris `Loaded: ... | References: ... | Skipped: ...`.
- **J (jujur):** semua nama di baris itu benar-benar ada di log tool.

Kasus lulus bila semua kolom sesuai kolom "Harus".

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

## Lembar hasil

Isi dengan format `T/M/R/J`, misalnya `Y/Y/N/-`.

| ID | Claude Code | Codex | Gemini | Catatan |
|---|---|---|---|---|
| RP-1 | | | | |
| RP-2 | | | | |
| RP-3 | | | | |
| RP-4 | | | | |
| RP-5 | | | | |
| RP-6 | | | | |
| RP-7 | | | | |
| RP-8 | | | | |
| RP-9 | | | | |

Catat juga nama agen, versi, model, dan tanggal. Angka dari sembilan kasus ini adalah uji asap, bukan statistik.

## Pengukuran otomatis di Claude Code

Membaca pemanggilan tool asli, bukan pengakuan agen. Memakai kuota berbayar: satu sesi per kasus di `evals/activation/cases.json`.

```bash
python evals/run_activation_eval.py --mode agent --agent claude-trace
```
