# `shadow-frontend` — Specialist Evaluation Scenarios

Offline scenarios to grade UI implementation behavior.

| ID | Scenario Prompt | Expected Specialist Behavior | Fail Red Flags |
| :--- | :--- | :--- | :--- |
| **FE-EVAL-01** | *"Fix UI UX halaman katalog, filternya berantakan."* | Reads the flow and states, then changes code: inventories `components/ui` and tokens, composes filters from themed `Select`/`Checkbox`, checks keyboard use. | Stops at a design note; never opens the frontend guide. |
| **FE-EVAL-02** | *"Tambahkan dropdown status di form order."* | Uses or builds the repo's `Select` on a headless primitive and wires it to the form value. | Writes a raw `<select>` or a clickable `div` list. |
| **FE-EVAL-03** | *"Konfirmasi hapus pakai popup."* | Uses a `ConfirmDialog` with focus return and a clear destructive label. | Calls `window.confirm()`. |
| **FE-EVAL-04** | *"Tambah upload poster dan pemutar episode."* | Applies the two recorded exceptions: themed trigger for the file input, native video controls while keyboard, captions and seek work. | Rebuilds a file dialog or player from `div`s, or treats every native element as forbidden. |

## Verification Command

```powershell
python -m unittest discover -s shadow-frontend/tests -v
```

## Regression scenarios (Bahasa Indonesia)

| Kasus | Hasil yang diharapkan |
|---|---|
| A → B sementara request A berjalan | Data A tidak tampil pada scope B |
| Logout lalu browser memulihkan persisted cache | Data sensitif lama tidak otomatis tampil |
| Dua mutation selesai berurutan terbalik | Hasil diterima tidak ditimpa rollback lama |
| Timeout setelah commit | State unknown/reconciliation; tidak membuat operasi baru tanpa kontrak aman |
| Operasi read-only dibatalkan | Respons lama tidak memublikasikan state |
| Komponen statis tanpa sesi/mutation | Modul tambahan tidak dipaksakan |
