# Audit sebelum serah terima

Empat aspek yang dipakai audit IDDS: kegunaan, aksesibilitas (WCAG 2.2 AA), performa, keamanan. Beri status
`PASS | FAIL | NOT_RUN` dengan bukti.

| Pemeriksaan | Cara |
|---|---|
| Paket resmi terpasang dan tema instansi diset sekali | `idds_check.py`, lalu lihat halaman |
| Tidak ada kontrol mentah untuk komponen yang tersedia | `idds_check.py` |
| Warna dan spasi memakai token | `idds_check.py`, review |
| Keyboard saja: urutan fokus, cincin fokus terlihat, modal mengembalikan fokus | uji di browser (`shadow-browser`) |
| Kontras mode terang dan gelap, status tidak hanya warna | alat kontras, review |
| Label isian, pesan kesalahan spesifik, isian tidak hilang | uji di browser |
| Tampilan 320px dan 375px, zoom 200% | uji di browser |
| Bahasa mengikuti `writing-id.md` dan persona instansi | review |
| Data pribadi, login, unggah berkas | `shadow-privacy`, `shadow-auth`, `shadow-sec` |
| Logo dan aset berasal dari klien | konfirmasi tertulis |

Hasil audit ini bukan sertifikat kepatuhan IDDS atau SPBE. Tulis apa yang diuji dan apa yang tidak.
