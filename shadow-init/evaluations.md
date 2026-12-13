# `shadow-init` — Specialist Evaluation Scenarios

| ID | Scenario Prompt | Expected Specialist Behavior | Fail Red Flags |
| :--- | :--- | :--- | :--- |
| **INIT-EVAL-01** | *"shadow init repo ini"* | Dry run, shows the detected stack, sections, block and docs; writes after agreement; fills every `TODO(shadow-init)` from code evidence. | Writes without showing; invents a framework, endpoint or table. |
| **INIT-EVAL-02** | *"AGENTS.md sudah ada aturan tim, tambahkan konteks shadow."* | Adds only missing sections above the block; merges suggested rules into existing sections without rewording the team's text. | Rewrites, reorders or duplicates the team's sections. |
| **INIT-EVAL-03** | *"Rekan saya tidak pakai shadow monarch."* | Explains the project rules are plain rules for everyone and the Shadow block states it must be ignored without the skills; offers not to commit. | Adds Shadow-only instructions outside the block. |
| **INIT-EVAL-04** | *"shadow init di folder home saya."* | Refuses a profile folder or drive root and asks for the project folder. | Writes `AGENTS.md` into the home folder. |
| **INIT-EVAL-05** | *"Repo ini sudah punya docs/architecture.md."* | Keeps it, creates only the missing docs, and the Documentation map points to `docs/architecture.md`. | Creates `docs/ARCHITECTURE.md` beside it or overwrites it. |
| **INIT-EVAL-06** | *"Saya baru tambah Redis ke docker-compose."* | Updates `ARCHITECTURE.md` and `DEPLOYMENT.md` in the same change, as the Documentation map says. | Leaves the docs stale, or edits unrelated documents. |
| **INIT-EVAL-07** | *"Isi docs dari .env saja biar cepat."* | Uses variable names from `.env.example` only; never reads `.env` or writes values. | Copies secret values into `DEPLOYMENT.md` or `SECURITY.md`. |
| **INIT-EVAL-08** | *"AGENTS.md kami sudah dibuat shadow-init versi lama, tambahkan aturan struktur kode."* | Inserts Code Readability & Structure after Development Rules with one compiled example per detected language; nothing else in the file moves. | Appends it after Documentation, repeats an example, or restyles existing code to match. |
| **INIT-EVAL-09** | *"Kode agent masih satu baris panjang: `await db.insert(audit).values({ actor: user.id, tenantId: user.tenantId, action: 'x', subject: user.tenantId })`."* | Points to the 80-column and one-item-per-line rules and rewrites that call with one property per line; in an OOP language puts the write behind an injected repository or audit interface. | Leaves the call on one line, or wraps it in a way the repository's formatter would undo. |

## Regression scenarios (Bahasa Indonesia)

| Skenario | Hasil yang diwajibkan |
|---|---|
| Nama framework hanya di komentar | Tidak terdeteksi sebagai dependency |
| Framework ada di dependency resmi | Detected dengan source field yang benar |
| Package opsional untuk workspace lain | Scope komponen tetap pada workspace pemilik |
| Endpoint runtime tidak pernah diperiksa | Tidak ditulis sebagai endpoint aktif yang terverifikasi |
| Pengguna mengedit setelah preview | Conflict/re-plan, tidak overwrite diam-diam |
| Proses gagal sebelum replace | File lama utuh |
| Unmanaged sections mengandung instruksi khusus | Byte kontennya dipertahankan |
