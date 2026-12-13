---
name: shadow-marketing
description: "Use when writing sales or landing page copy, campaigns, social posts, conversion or launch plans. Not for UI microcopy (/antislop-copywriting) or crawl SEO (/shadow-seo)."
---

# Shadow Marketing (`/shadow-marketing`) — Copy, Campaigns, Conversion and Launch

Use this skill when words or a plan have to persuade a buyer: landing and sales pages, email campaigns, social content, pricing pages, launches.

- **Owner:** message, audience, offer, channel plan, conversion hypotheses.
- **Boundaries:** product-UI microcopy and errors (`antislop-copywriting`), crawl and indexing (`shadow-seo`), email deliverability and sending (`shadow-email`), tender pricing (`shadow-presales`), event tracking and experiment statistics (`shadow-analytics`).

## Before writing

Get these from the user or the product. Mark a missing one `[ASSUMPTION]` and say so; never invent it.

1. Who buys, and what they are trying to get done.
2. The offer, the price, and the proof that exists (numbers, customers, guarantees).
3. The channel, the language (default Bahasa Indonesia for Indonesian requests) and the one action wanted.

## Rules that outrank any borrowed pack

- **No fabricated proof.** No invented testimonials, user counts, discounts, deadlines or "terjual" figures. No fake urgency or pre-checked consent.
- **Claims need a source** the user can show. Health, finance and legal claims are flagged for review.
- **Consent and law:** marketing messages need a lawful basis and an easy way out (UU PDP, GDPR); bulk email carries one-click unsubscribe (`shadow-email`).
- **Publishing is the user's act.** Drafts only: do not post, send or spend on ads without explicit approval.
- **Sound human.** Finish with the humanizing pass in `antislop-copywriting`.

## Reference Guide

Load every module the task touches; there is no numeric limit. Skip modules unrelated to the task.

| Reference | Topic | Load When |
| :--- | :--- | :--- |
| [marketing-content-strategy](references/external-upstreams/marketing-content-strategy/SKILL.md) | content strategy (borrowed, MIT) | The task is content strategy |
| [marketing-copy-editing](references/external-upstreams/marketing-copy-editing/SKILL.md) | copy editing (borrowed, MIT) | The task is copy editing |
| [marketing-copywriting](references/external-upstreams/marketing-copywriting/SKILL.md) | copywriting (borrowed, MIT) | The task is copywriting |
| [marketing-cro](references/external-upstreams/marketing-cro/SKILL.md) | cro (borrowed, MIT) | The task is cro |
| [marketing-customer-research](references/external-upstreams/marketing-customer-research/SKILL.md) | customer research (borrowed, MIT) | The task is customer research |
| [marketing-emails](references/external-upstreams/marketing-emails/SKILL.md) | emails (borrowed, MIT) | The task is emails |
| [marketing-launch](references/external-upstreams/marketing-launch/SKILL.md) | launch (borrowed, MIT) | The task is launch |
| [marketing-marketing-plan](references/external-upstreams/marketing-marketing-plan/SKILL.md) | marketing plan (borrowed, MIT) | The task is marketing plan |
| [marketing-pricing](references/external-upstreams/marketing-pricing/SKILL.md) | pricing (borrowed, MIT) | The task is pricing |
| [marketing-product-marketing](references/external-upstreams/marketing-product-marketing/SKILL.md) | product marketing (borrowed, MIT) | The task is product marketing |
| [marketing-social](references/external-upstreams/marketing-social/SKILL.md) | social (borrowed, MIT) | The task is social |
| [evaluations.md](evaluations.md) | Graded scenarios (`MKT-EVAL-01..04`) | Auditing this skill's behavior |

## Local overrides for borrowed material

For vendor aliases, route `signup` to the [form playbook](references/external-upstreams/marketing-cro/references/form.md)
and shadow-design for onboarding. Route `popups` to shadow-design for interaction
and shadow-accessibility for focus. Use shadow-analytics for `ab-testing`.
For a pricing change, load the [customer sequence](references/external-upstreams/marketing-emails/references/price-change-sequence.md).
On upstream refresh, retain the local pricing link and both budget corrections.

With a Rp100 million all-in ceiling, a 70/20/10 split reserves Rp10 million
for tests. Include fixed costs before splitting the remainder. Label unmeasured
CAC as an assumption and recompute the plan at lower and higher CAC.

## Decision checks

- MUST resolve borrowed-skill names to available local modules or explicit handoffs.
- MUST keep internal relative links valid after vendoring or renaming.
- MUST honor an explicit total budget ceiling and stated team capacity.
- MUST distinguish allocation within a budget from a proposal to increase it.
- MUST label unmeasured CAC, retention, and conversion assumptions.
- SHOULD preserve corrected cohort and retained-base calculations.
