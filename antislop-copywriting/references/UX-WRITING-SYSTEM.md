# UX Writing System

One way to write every text a person reads: screens, emails, notifications, error messages, chat answers and documents. The rules are general. The rows marked "example" come from one Indonesian ERP and only show the shape; never copy its terms into another product.

**Precedence:** the project's own style guide and glossary win. Without one, use these rules and stay consistent with the text that is already there. Changing a term across an existing product is a separate task that needs agreement.

## 1. Principles

1. Use the words people say at work, not the words of the database.
2. One concept has one term, in every screen, email, document and API label.
3. State only what the system really does. Text never promises a feature, a backup or a notification that does not exist.
4. Text does not change behavior: status codes, table names, APIs and permissions stay as they are when a label changes.
5. Say what happened or what will happen, then what to do next.

## 2. Term list first

Keep one glossary per product (`TERMINOLOGY-GLOSSARY.md` or the file the project already has). Add a term there before it appears on a screen.

| Column | Content | Example |
| :--- | :--- | :--- |
| Concept | What it means, in one sentence | Money an employee paid for the company |
| Label | The one word users see, per language | Reimbursement |
| Avoid | Words that mean the same or mislead | Claim, expense return |
| Technical name | Code, table or status value | `expense_claims`, `PENDING` |

A new status value gets its label in the same change. Two concepts that share a word need two labels: in Indonesian, "izin" for absence and "hak akses" for permission.

## 3. Kinds of text

| Kind | Form | Good | Avoid |
| :--- | :--- | :--- | :--- |
| Entity | Noun | Invoice | Make an invoice |
| Action | Verb and object | Save invoice | OK, Submit, Process |
| Status | State now | Waiting for approval | Approve |
| Navigation | Name of the destination | Roles & Access | Click here |
| System message | What happened, next step | Connection lost. Check your network and try again. | Something went wrong |

## 4. Pattern per element

| Element | Pattern |
| :--- | :--- |
| Button | Verb and object, one to three words; names the result |
| Field label | Noun, no colon; mark optional fields, not required ones, when most are required |
| Placeholder | Example input, never the only label |
| Help text | One sentence about a limit or a consequence |
| Validation | The rule and the present state: "Must be 16 digits. You entered 8." |
| Success message | Object and result |
| Empty state | What is missing and how to start; a filter without results is a different text |
| Loading | Verb and object; a queued job is not "done" |
| No access | Which access, and who can give it |
| Confirmation | Title: action and object. Body: consequence. Button: the same verb |
| Permanent action | Number of items, and that it cannot be undone |
| Notification | Who, what, next action; no sensitive content |

Letter case: pick one rule per kind and keep it. A safe default is sentence case everywhere, with title case only for names of modules and pages if the product already does that.

## 5. Failure messages

1. **Known failure:** the server refused or the data cannot be read. Say so.
2. **Unknown result:** the connection dropped while sending. Say "not confirmed yet" and how to check. Never say it failed, and never invite a blind retry of a payment or a submission.
3. Write "your data is saved" only when the system saved it.
4. Never show a technical code alone. Never blame the user.
5. API and log messages follow the same honesty, with a stable machine code beside the text. Logs hold IDs, not personal data.

## 6. Formats

Use the locale library of the platform; the table only fixes what a reviewer checks.

| Thing | Indonesian | English (US) |
| :--- | :--- | :--- |
| Date | 26 Des 2026 | Dec 26, 2026 |
| Time | 08.30 WIB | 8:30 AM |
| Range | 21-24 Des 2026 | Dec 21-24, 2026 |
| Money | Rp1.250.000 | $1,250.00 |
| Decimal | 12,5% | 12.5% |

Name the time zone when readers can be in different zones. Write a duration in words ("1 hour 24 minutes").

## 7. Mixing languages

- Keep an English word when the office really uses it and the translation sounds foreign (dashboard, payroll). Use the local word when it is just as clear.
- Verbs stay in the language of the interface: "Aktifkan filter", not "Enable filter".
- Write an abbreviation with its meaning the first time. Legal terms follow the official text.
- One form of address in the whole product (Anda or kamu, never both).
- Every string has a message key and room for text that is 40% longer.

## 8. Text in code

Names and comments follow the same idea: plain words, one term per concept, no codes the reader has to look up.

| Text | Rule |
| :--- | :--- |
| Identifier | Says what the thing is for, in the domain's own term; no internal module or ticket code (`checkQuota`, not `p00Check`) |
| Boolean | Reads as a question: `isActive`, `hasAccess` |
| Comment | Why, limit or risk; never what the next line already says |
| Test name | The behavior: "expired invitation is refused" |
| Commit and PR title | The result for a user or maintainer |
| Error for developers | What was expected, what was found, how to fix; no secret values |

Balance: short is good until the reader has to guess. Keep the word that removes a doubt, drop the word that adds nothing. The repository's language and naming convention win.

## 9. Answers and documents by an agent

- Start with the result, then what the reader has to know or decide.
- Use everyday words; explain a technical term once, in half a sentence, when it cannot be avoided.
- Say what was checked and what was not. "Done" needs evidence.
- One idea per sentence. A table for comparisons, a list for parallel items, prose for reasons.
- Match the reader's language and level, and keep one term for one thing in the whole conversation.

## 10. Sensitive data

Email, push and lock-screen text never shows salary, amounts, health, identity numbers or reports of misconduct. Use a general sentence: "Open the app to see the details."

## 11. Check before delivery

- [ ] Every term is in the glossary or matches the text already in the product
- [ ] Buttons name the result, and dialogs repeat the same verb
- [ ] Every failure says what happened and the next step, and unknown results are not called failures
- [ ] No promise the system does not keep
- [ ] One form of address, one letter-case rule, one set of formats
- [ ] Text survives 40% growth and has its translation key
- [ ] Names and comments in code follow section 8
