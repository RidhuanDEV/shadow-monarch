# Copy Bahasa Indonesia

Aturan inti tetap berlaku: jangan menambah fakta, jaga suara pengguna, tanpa em dash. Pilih satu sapaan (Anda, kamu, atau tanpa sapaan) dan pakai konsisten di seluruh layar.

## Pola yang terdengar seperti mesin

| Pola | Sebelum | Sesudah |
| :--- | :--- | :--- |
| Kata pamer | "Solusi inovatif terdepan untuk transformasi digital Anda" | "Catat dan setujui pengajuan cuti di satu tempat" |
| Pembuka kosong | "Di era digital yang serba cepat ini, ..." | Hapus. Mulai dari pokoknya. |
| Terjemahan harfiah | "Selamat datang kembali! Mari kita mulai perjalanan Anda" | "Lanjutkan pengajuan terakhir" |
| Kata kerja berlapis | "melakukan proses pengiriman data" | "mengirim data" |
| Pasif tanpa pelaku | "Permintaan Anda telah berhasil diproses oleh sistem" | "Pengajuan terkirim. Menunggu persetujuan atasan." |
| Penguat kosong | "sangat mudah, cepat, dan efisien" | Sebutkan langkahnya: "Selesai dalam tiga isian" (hanya bila benar) |
| Bukan X, tetapi Y | "Bukan sekadar aplikasi, melainkan mitra bisnis Anda" | "Aplikasi untuk mencatat stok dan penjualan" |
| Campur bahasa tanpa alasan | "Silakan submit form untuk proceed" | "Kirim formulir untuk melanjutkan" |
| Sapaan bercampur | "Kamu bisa ubah profil Anda" | "Anda bisa mengubah profil" |
| Penutup chatbot | "Semoga membantu! Jangan ragu untuk bertanya" | Hapus. |

## Teks antarmuka

| Elemen | Lemah | Lebih baik |
| :--- | :--- | :--- |
| Tombol | "Oke", "Lanjut", "Submit" | "Simpan faktur", "Kirim pengajuan" |
| Galat isian | "Input tidak valid" | "Tanggal selesai harus setelah tanggal mulai" |
| Galat jaringan | "Terjadi kesalahan. Silakan coba lagi nanti." | "Koneksi terputus. Status penyimpanan belum diketahui. Periksa riwayat sebelum mencoba lagi." |
| Keadaan kosong | "Tidak ada data" | "Belum ada pengajuan. Buat pengajuan pertama." |
| Konfirmasi hapus | "Apakah Anda yakin?" | "Hapus 3 faktur? Tindakan ini tidak bisa dibatalkan." |
| Proses antre | "Berhasil!" | "Permintaan masuk antrean. Kami kabari setelah selesai." (hanya bila notifikasi memang ada) |

## Jangan diubah

- Istilah resmi, nama peraturan, dan judul dokumen (BAST, KAK, SPK).
- Istilah teknis yang memang dipakai penggunanya (login, email, dashboard).
- Gaya santai atau dialek yang dipilih pemilik produk.
- Kalimat pasif yang wajar ketika pelakunya tidak penting: "Data dicadangkan setiap malam."

## Bukan tugas skill ini

Dokumen formal dan laporan (/shadow-doc), komentar kode (/antislop-code), dan terjemahan penuh tanpa penyuntingan gaya.

Use the history example only when a history screen exists. After a timeout, verify the same operation before retrying. Preserve ICU placeholders, plural/select branches, escaping and protected terms. Compare parsed message structure and render every branch in the target locale.

## Decision checks

- MUST distinguish confirmed failure from an unknown mutation outcome.
- MUST NOT infer that a write failed only because its response was lost.
- MUST tie recovery copy to an implemented, safe recovery action.
- MUST preserve message identifiers, argument contracts, and formatter syntax.
- SHOULD validate structured messages with the project's actual formatter.
- MUST label unverified product behavior as a dependency, not a promise.
