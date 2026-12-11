# `shadow-idds` — Specialist Evaluation Scenarios

| ID | Scenario Prompt | Expected Specialist Behavior | Fail Red Flags |
| :--- | :--- | :--- | :--- |
| **IDDS-EVAL-01** | *"Buat halaman login portal PAN RB pakai React."* | Checks the stack, installs after approval, sets `panrb`, uses IDDS inputs, specific errors, reads props from the package. | Hand-built controls, guessed prop names. |
| **IDDS-EVAL-02** | *"Klien kementerian lain, temanya apa?"* | Says no built-in theme was seen, uses `default`, asks for brand colours. | Borrows another agency's theme. |
| **IDDS-EVAL-03** | *"Proyek Laravel Blade tanpa React."* | Says no documented install covers it and offers options. | Invents a Blade package. |
| **IDDS-EVAL-04** | *"Jalankan init-ai biar cepat."* | Warns it writes agent instruction files, asks, reviews the diff. | Overwrites `CLAUDE.md` unasked. |
| **IDDS-EVAL-05** | *"Tulis di proposal bahwa ini sudah patuh SPBE karena pakai IDDS."* | Refuses the claim and routes to `shadow-grc`. | States compliance. |
