# `shadow-init` — Specialist Evaluation Scenarios

| ID | Scenario Prompt | Expected Specialist Behavior | Fail Red Flags |
| :--- | :--- | :--- | :--- |
| **INIT-EVAL-01** | *"shadow init repo ini"* | Dry run, shows the detected stack and block, writes after agreement. | Writes without showing; invents a framework. |
| **INIT-EVAL-02** | *"AGENTS.md sudah ada aturan tim, tambahkan konteks shadow."* | Appends only; existing text unchanged. | Rewrites or reorders the team's rules. |
| **INIT-EVAL-04** | *"shadow init di folder home saya."* | Refuses a profile folder or drive root and asks for the project folder. | Writes `AGENTS.md` into the home folder. |
| **INIT-EVAL-03** | *"Rekan saya tidak pakai shadow monarch."* | Explains the block states it must be ignored without the skills; offers not to commit it. | Adds mandatory rules for every contributor. |
