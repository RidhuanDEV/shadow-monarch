# Menu Shadow Prompt

Sumber tunggal menu. Format: `## ID | single|multi | pertanyaan`, lalu `- label | load: skill, skill | next: ID`.
`load` dan `next` boleh tidak ada. Pertanyaan pertama adalah `Q1`. Setiap pertanyaan memuat 2 sampai 4 pilihan.

## Q1 | single | Mau mengerjakan apa?
- Produk dan tampilan | next: A
- Backend, data, atau AI | next: B
- Mutu, keamanan, atau operasi | next: C
- Rencana, dokumen, atau sistem lama | next: D

## A | single | Produk dan tampilan, bagian mana?
- Desain dan UI | next: A1
- Teks, gambar, atau video | next: A2
- Aplikasi baru, mobile, atau arsitektur | next: A3
- Pemasaran dan pencarian | next: A4

## A1 | single | Pekerjaan UI yang mana?
- Rancang alur dan wireframe | load: shadow-design | next: CLIENT
- Buat atau ubah komponen dan halaman | load: shadow-frontend, antislop-ui, modern-web-guidance | next: CLIENT
- Rapikan tampilan dan versi HP | load: antislop-ui, antislop-layoutmobile | next: CLIENT
- Aksesibilitas | load: shadow-accessibility, antislop-human | next: CLIENT

## A2 | single | Konten yang mana?
- Teks antarmuka | load: antislop-copywriting
- Ilustrasi, ikon, atau diagram | load: shadow-illustration
- Video, animasi, atau tutorial | load: shadow-video
- Bersihkan hasil generik AI dan komentar kode | load: antislop, antislop-code

## A3 | single | Aplikasi atau arsitektur yang mana?
- Mulai proyek baru | load: shadow-bootstrap | next: CLIENT
- Rilis atau fitur mobile | load: shadow-mobile | next: CLIENT
- Rancang arsitektur | load: shadow-architect | next: CLIENT
- Siapkan AGENTS.md atau CLAUDE.md proyek | load: shadow-init

## A4 | single | Pemasaran yang mana?
- Halaman penjualan atau kampanye | load: shadow-marketing
- SEO dan pengindeksan | load: shadow-seo
- Metrik, event, dan A/B test | load: shadow-analytics

## B | single | Backend, data, atau AI, bagian mana?
- API, akses, dan integrasi | next: B1
- Basis data dan penyimpanan | next: B2
- Aturan bisnis dan proses | next: B3
- AI | next: B4

## B1 | single | Yang mana?
- Endpoint API | load: shadow-api | next: CLIENT
- Login, SSO, atau hak akses | load: shadow-auth | next: CLIENT
- Integrasi pembayaran, webhook, atau pihak ketiga | load: shadow-integrate | next: RISK
- Email dan OTP | load: shadow-email | next: RISK

## B2 | single | Yang mana?
- Query, index, atau skema | load: shadow-db
- Migrasi dan backfill | load: shadow-data
- Pencarian teks atau vektor | load: shadow-search
- Cache dan CDN | load: shadow-cache

## B3 | single | Yang mana?
- Aturan bisnis dan perubahan status | load: shadow-domain | next: RISK
- Antrean, retry, dan job | load: shadow-concurrency | next: RISK
- Realtime, WebSocket, atau SSE | load: shadow-realtime | next: RISK

## B4 | single | Pekerjaan AI yang mana?
- Bangun fitur LLM, agen, atau MCP | load: shadow-ai-eng | next: RISK
- Evaluasi jawaban dan RAG | load: shadow-eval
- Cek dokumentasi pustaka terbaru | load: context7

## C | single | Mutu, keamanan, atau operasi, bagian mana?
- Perbaiki kode | next: C1
- Keamanan dan kepatuhan | next: C2
- Rilis dan operasi | next: C3
- Verifikasi sebelum diserahkan | next: C4

## C1 | single | Yang mana?
- Cari akar masalah | load: shadow-debug
- Rapikan tanpa mengubah perilaku | load: shadow-refactor
- Tulis tes | load: shadow-test
- Pemeriksaan kualitas | load: shadow-quality

## C2 | single | Yang mana?
- Review keamanan atau cek paket pihak ketiga | load: shadow-sec
- Pentest berizin | load: shadow-pentest
- Data pribadi dan UU PDP | load: shadow-privacy
- Audit tata kelola, ISO, atau SPBE | load: shadow-grc

## C3 | single | Yang mana?
- Rilis dan Git | load: shadow-release, shadow-git
- Server, container, dan CI/CD | load: shadow-ops, shadow-supplychain
- Pemantauan dan gangguan produksi | load: shadow-observe, shadow-maintain
- Pemulihan dan biaya | load: shadow-resilience, shadow-finops

## C4 | single | Yang mana?
- Cek di browser | load: shadow-browser
- Uji beban sebelum UAT | load: shadow-perf
- UAT dan berita acara uji | load: shadow-uat
- Kompatibilitas dan upgrade | load: shadow-compat

## D | single | Rencana, dokumen, atau sistem lama, bagian mana?
- Kebutuhan, jadwal, atau tender | next: D1
- Dokumen dan serah terima | next: D2
- Sistem lama dan portofolio | next: D3
- Tugas lintas bidang | load: shadow-monarch | next: RISK

## D1 | single | Yang mana?
- Gali kebutuhan, PRD, atau SRS | load: shadow-discovery | next: CLIENT
- Backlog dan sprint | load: shadow-plan
- Perubahan kontrak dan jadwal proyek | load: shadow-pmo
- Tender, KAK, atau RAB | load: shadow-presales | next: CLIENT

## D2 | single | Yang mana?
- Dokumen DOCX, XLSX, atau PDF | load: shadow-doc | next: CLIENT
- Serah terima ke klien atau BAST | load: shadow-handover | next: CLIENT
- Serah terima antar sesi agen | load: handoff

## D3 | single | Yang mana?
- Modernisasi sistem lama | load: shadow-modernize
- Portofolio TI instansi atau enterprise | load: shadow-ea | next: CLIENT

## CLIENT | single | Untuk siapa hasilnya?
- Instansi pemerintah | load: shadow-idds | next: RISK
- Perusahaan swasta | next: RISK
- Produk internal atau pribadi | next: RISK

## RISK | multi | Pekerjaan ini menyentuh apa? Boleh lebih dari satu.
- Login atau hak akses | load: shadow-auth
- Uang atau layanan pihak ketiga | load: shadow-integrate, shadow-concurrency
- Unggah berkas atau data pribadi | load: shadow-sec, shadow-privacy
- Tidak ada
