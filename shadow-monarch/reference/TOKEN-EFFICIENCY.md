# TOKEN-EFFICIENCY — Shadow Monarch Doctrine: AI Token, Context & Execution Efficiency

Use when optimizing AI agent token consumption, minimizing context window bloat, orchestrating multi-turn tool calls,
delegating to subagents ("Shadow Army"), or designing token-efficient prompts and workflows.

## 1. The Shadow Monarch Mental Model (Mana = Context & Tokens)

Operate like the **Shadow Monarch** commanding a specialized **Shadow Army**:
- **The Monarch (Primary Context Window)**: holds only the mission objective, verified system contracts, active execution
  plan, and final verification state. Guard the primary context window fiercely — every unnecessary token loaded into
  the main conversation is re-billed and re-processed on **every subsequent turn**.
- **Shadow Generals (56 Relational `reference/*.md` Modules + 59 Modular Specialist Skills)**: domain, role, language, and sub-task knowledge tables plus skill-owned `references/01..NN-*.md` playbooks. Summon (**load**) only the exact Generals via `skill_router.py --route` (`companion_skills` -> `recommended_playbooks` / `## Reference Guide`); dismiss the rest.
- **Shadow Soldiers (Tools & Subagents)**: execute targeted reconnaissance (grep/search), parallel file edits, or noisy
  background research, returning only distilled, verified intelligence to the Monarch.

## 2. Foreign Key & 2-Step Playbook Loading Budget

Use these tiers to choose relevant material. There is no numeric cap on matched references or skills.
- **Tier 0 — Trivial / Factual Question** (*"what is HTTP 409?"*, *"bedanya HTTP 401 dan 403?"*, *"fix README typo"*): load **0 skills & 0 reference files**.
  Answer directly in 2–5 sentences.
- **Tier 1 — Single-layer edit**: load the owner and matching playbooks.
- **Tier 2 — Cross-layer feature or architecture**: include every relevant owner, risk review and matched reference.
- **Never pre-load unrelated language guides, UI `antislop*` bundles on pure backend/SQL/CLI tasks, or entire `references/` directories** "just in case".

## 3. Surgical Codebase Reconnaissance (Input Token Efficiency)

Reading entire files blindly is the #1 cause of context window exhaustion:
1. **Locate before reading**: use fast metadata/search tools (`grep_search`, `find_by_name`, symbol outline) to find the
   exact file path and line numbers where a route, DTO, component, or function is defined.
2. **Read narrow line slices**: view only the relevant line range (`StartLine` to `EndLine`, e.g., 50–120 lines around
   the target function) rather than dumping a 1,500-line file into context.
3. **Avoid redundant re-reads**: once a file slice is in recent context and has not been modified externally, do not call
   `view_file` on the exact same lines again.
4. **Filter noisy command outputs**:
   - Never run commands that dump thousands of lines (`cat huge.log`, `git log` without `-n`, verbose test suites without filters).
   - Scope commands tightly: `git log -n 5 --oneline`, `git diff --stat`, `npx tsc --noEmit`, or run only the single affected test file (`npx vitest run src/orders/order.service.spec.ts`).

## 4. Parallel Tool Execution (Turn & Prefix-Cache Efficiency)

Every extra agent turn resends the entire conversation history (input tokens = $\sum_{t=1}^{N} \text{context}_t$):
- **Batch independent tool calls in a single turn**:
  - If you need to inspect `controller.ts`, `service.ts`, and `schema.prisma`, call `view_file` on all three **in parallel in one turn** instead of 3 sequential turns.
  - When updating multiple independent files, issue the file-edit tool calls together where supported.
- **Surgical edits over full-file rewrites**:
  - Use targeted block replacement (`replace_file_content` on the exact changed lines) rather than rewriting a 600-line
    file from scratch (saves 80%+ output tokens and eliminates accidental deletion of unrelated code).

## 5. Subagent ("Arise") Delegation for Context Isolation

When a task requires reading 15+ files, exploring an unfamiliar legacy repo, or searching external docs/literature:
- **Spawn a bounded read-only subagent**: give it a strict prompt specifying the exact question to answer and the exact
  compact format to return (e.g., *"Find all callers of `calculateTax` and return a Markdown table of `File:Line | Caller | Contract` in under 250 words"*).
- All intermediate file dumps and dead-end searches stay isolated inside the subagent's disposable context; the Monarch
  receives only the 250-word verified summary.

## 6. High-Density Communication (Output Token Efficiency)

Output tokens are $3\times\text{--}5\times$ more expensive and slower to generate than input tokens:
- **Zero conversational filler**: skip preambles (*"Certainly! I'd be happy to help you with that..."*, *"Let's dive in!"*)
  and repetitive closing summaries. Start immediately with the answer, diagnosis, or action.
- **Do not echo large edited files in chat**: when you have already applied an edit to a file on disk using a tool,
  do not paste the entire 200-line file into the chat response. Summarize what changed, why, what dead code was cleaned,
  and link the file/lines (`[order.service.ts](file:///.../order.service.ts#L42-L68)`).
- **Scale response length to task complexity**:
  - Simple question → 1 short paragraph or 3–5 bullet points.
  - Bug fix / Refactor → Root cause + surgical file links + verification result.
  - Architecture / PRD / KAK → Structured tables and Mermaid diagrams (tables and diagrams convey 5x more structure per token than prose walls).

## 7. MCP Tool or Script (Tool Output Efficiency)

Everything a tool returns is copied into the transcript and stays there until compaction. Pick the path by what must
cross into context, not by habit (decision record: `docs/adr/ADR-0001-mcp-dan-code-execution.md`).

| Situation | Use | Why |
|---|---|---|
| Needs a connection, credential or per-tool permission (database DSN from `.env`, live API with a token) | MCP tool | The server keeps the secret and the read-only guard; the agent never handles the raw credential |
| Answer is small or already bounded (one status, a summary, a capped list) | MCP tool with its defaults | Defaults cap output: `maxBodyBytes`, `maxCellChars`, `maxItems`, schema summary above 50 tables |
| Large result that only needs filtering, counting or joining | Script or CLI in the shell, printing only the aggregate | The bulk stays on disk; only the answer enters context |
| Whole artifact is needed (full response body, full schema) | Tool option that writes a file (`outputPath`, `generate_dbml_and_erd`), then read the slice you need | A file can be grepped in parts; a transcript cannot |
| Raw secret or full output is the thing under test | Explicit opt-out (`redact: false`, `maxBodyBytes: 0`, `detail: 'full'`) named in the task | Opting out is a deliberate, visible choice, never a default |

Rules:
- Do not raise a cap "just in case". Narrow the request first (`tables`, `columns`, `tableFilter`, a `WHERE` or `LIMIT`).
- When a result reports `truncated`, `bodyTruncated`, `cellsTruncated` or `listTotals`, say so in the conclusion; a cut list is
  not evidence that the rest is absent.
- Never paste a saved full body or schema back into chat; cite the file and the lines that matter.

## 8. Router Sections (Reference Read Order)

`skill_router.py --route` adds `recommended_sections` next to `recommended_playbooks`: entries of
`{path, heading, start_line, end_line, score}` for the parts of a playbook that match the request.

- Read these sections **first**, with `Read` and `offset`/`limit`, and then the rest of the playbook. **Never read the
  sections only**: the A/B test below shows that loses required rules.
- `recommended_playbooks` stays authoritative. A playbook with no entry in `recommended_sections` has no section that
  scored high enough, so read it whole.
- A section is a hint, not a boundary: still read neighbouring headings or cross-references when the task touches them.
- Matching is by words in headings (weight 2) and body (weight 1) with a minimum score of 2, so a single heading word can
  select a section that only looks relevant. Check the heading against the task before relying on it.
- Measured on `evals/activation/cases.json` with `python evals/measure_section_output.py`: 6,091 playbook lines before,
  1,522 after. That is the size of the sections, not a safe reading budget.
- **A/B result (8 tasks, whole playbooks vs sections only):** whole playbooks applied 92 of 92 required rules; sections
  only applied 79 of 92 and matched on 2 of 8 tasks (a pass needed 7). The lost rules sat in headings that share no word
  with the request: mostly `Technical Principles & Constraints`, `Failure Modes`, and the short rule lists of vendor
  playbooks. Four of the eight tasks lost two or more rules, so the result does not rest on the single-rule cases. Limits:
  one answer per condition per task, Sonnet only, and the checklist was written from the same playbooks, so treat the
  counts as indicative.
