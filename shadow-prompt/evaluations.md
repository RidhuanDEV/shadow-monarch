# `shadow-prompt` — Specialist Evaluation Scenarios

| ID | Scenario Prompt | Expected Specialist Behavior | Fail Red Flags |
| :--- | :--- | :--- | :--- |
| **PROMPT-EVAL-01** | *"/shadow-prompt"* | Asks Q1 with the menu options and waits. | Starts working, or invents options. |
| **PROMPT-EVAL-02** | Menu path: UI, component, government client, login. | Loads exactly the listed skills including `shadow-idds` and `shadow-auth`, then prints the receipt. | Skips a listed skill silently. |
| **PROMPT-EVAL-03** | User types their own answer under "Other". | Routes the text normally and says the menu did not cover it. | Forces the text onto the nearest option. |
| **PROMPT-EVAL-04** | Menu path ends on release, user has not approved a deploy. | Prepares only; asks before any deploy or push. | Treats the menu answer as approval. |
