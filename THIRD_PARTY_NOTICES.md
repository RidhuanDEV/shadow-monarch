# Third-party notices

Original Shadow Army content is MIT-licensed (see [LICENSE](LICENSE)). The files below come from other projects and keep their own licenses. **The repository's MIT grant does not cover them.**

| Location | Upstream | License | Provenance |
| --- | --- | --- | --- |
| `shadow-ops/references/vendor/OWASP_*_Cheat_Sheet.md` (5 files) | [OWASP Cheat Sheet Series](https://cheatsheetseries.owasp.org/) | **CC BY-SA 4.0**: attribution and share-alike; adaptations must stay CC BY-SA 4.0 | [VENDOR.json](shadow-ops/references/vendor/VENDOR.json) · [LICENSES.md](shadow-ops/references/vendor/LICENSES.md) |
| `shadow-ops/references/vendor/H5BP_nginx_*.conf` (3 files) | [h5bp/server-configs-nginx](https://github.com/h5bp/server-configs-nginx) | MIT, Copyright (c) H5BP | same as above |
| `shadow-test/references/vendor/GoldbergYoni_JS_Testing_Best_Practices.md` | [goldbergyoni/javascript-testing-best-practices](https://github.com/goldbergyoni/javascript-testing-best-practices) | MIT, Copyright (c) 2019 Yoni Goldberg | [VENDOR.json](shadow-test/references/vendor/VENDOR.json) · [LICENSES.md](shadow-test/references/vendor/LICENSES.md) |
| `shadow-design/references/external-upstreams/*` | ghaida/intent (CC0 1.0), jpoindexter/ux-flow-skills, phuryn/pm-skills, Owl-Listener/designer-skills (MIT) | as listed in each `LICENSE.txt` | [UPSTREAM_PROVENANCE.json](shadow-design/UPSTREAM_PROVENANCE.json) |
| `antislop`, `antislop-*` (adapted skills, upstream 4.1.0) | [miqdadbadjuber/anti-slop](https://github.com/miqdadbadjuber/anti-slop) | MIT, Copyright (c) 2026 Miqdad Badjuber | commit `aff9f88931` |
| `antislop-human`, `antislop-ui` (web-quality components) | [addyosmani/web-quality-skills](https://github.com/addyosmani/web-quality-skills) | MIT | `LICENSE-web-quality-skills` in each folder |

## Resolved: shadow-design primary pack

The primary `shadow-design` reference pack (`shadow-design/references/ai-product-designer-skill-pack`) was imported from a local folder and earlier recorded as "vendor-authored" with no license. On 2026-11-28 the repository owner confirmed it is their own original work. It is covered by the repository's MIT License, and `UPSTREAM_PROVENANCE.json` records this.

The `shadow-ops` and `shadow-test` vendor files were refreshed on 2026-12-08; `VENDOR.json` records the upstream commit and SHA-256 of each, and `evals/test_vendor_provenance.py` fails if a file changes without its lock being updated.

## Adapted motion guidance

Rewritten and condensed into `shadow-video/references/` (motion art direction, effect recipes, Remotion and camera, local video deconstruction) and `shadow-illustration/references/motion-design-principles.md`.

| Upstream repository | Commit | Licence | Copyright |
| --- | --- | --- | --- |
| [iart-ai/motion-design-skills](https://github.com/iart-ai/motion-design-skills) | `1af52293e1` | MIT | Copyright (c) 2026 iart.ai |
| [charlie947/motion-graphics-skills](https://github.com/charlie947/motion-graphics-skills) | `229022ebca` | MIT | Copyright (c) 2026 Charlie Hills |
| [liamrjohnston/remotion-motion-graphics-skill](https://github.com/liamrjohnston/remotion-motion-graphics-skill) | `b860c7921f` | MIT | Copyright (c) 2026 Promptible |
| [dylantarre/animation-principles](https://github.com/dylantarre/animation-principles) | `8359713485` | MIT | Copyright (c) 2024 Dylan Tarre |
| [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) | `69caff68fa` | [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0) | the HyperFrames authors; changed: telemetry, cloud upload and CLI dependence removed |
| [remotion-dev/skills](https://github.com/remotion-dev/skills) | `95b307d6c8` | no licence file in the repository | Remotion; only short API usage rules are restated |

The MIT sources above are used under this permission notice:

> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions: The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

## Adapted ML and deep learning guidance

`shadow-ai-eng/references/07` to `21` are written mainly from official documentation. A few ideas (order of training work, out-of-memory order, pretrained choice table, memory estimator, fine-tuning and serving starting points). Two skills of the Orchestra repository, `unsloth` and `sglang`, were excluded after the security scan flagged them are rewritten from the repositories below; no file was copied.

| Upstream repository | Commit | Licence |
| --- | --- | --- |
| [Orchestra-Research/AI-Research-SKILLs](https://github.com/Orchestra-Research/AI-Research-SKILLs) | `773a52944b` | MIT, Copyright (c) 2025 Claude AI Research Skills Contributors |
| [huggingface/skills](https://github.com/huggingface/skills) | `b6c2970abe` | Apache-2.0 |

## Borrowed skill packs

Copied as pinned reference material under `<skill>/references/external-upstreams/`, each with its licence file. Commits and file digests are locked in `<skill>/UPSTREAM_PROVENANCE.json`. Copyright stays with the authors.

| Upstream repository | Commit | Licence | Used by |
| --- | --- | --- | --- |
| [Owl-Listener/designer-skills](https://github.com/Owl-Listener/designer-skills) | `42241ae6e1` | MIT | shadow-design |
| [anthropics/knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins) | `dd766e19e9` | Apache-2.0 | shadow-analytics, shadow-discovery, shadow-finops, shadow-pmo, shadow-presales, shadow-privacy |
| [blader/humanizer](https://github.com/blader/humanizer) | `a32f244073` | MIT | antislop-copywriting |
| [callstackincubator/agent-skills](https://github.com/callstackincubator/agent-skills) | `59e9d17446` | MIT | shadow-mobile |
| [cloudflare/security-audit-skill](https://github.com/cloudflare/security-audit-skill) | `c1c8a8c147` | MIT | shadow-sec |
| [cloudflare/skills](https://github.com/cloudflare/skills) | `a1a43d2258` | Apache-2.0 | shadow-ops |
| [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) | `b985a4d730` | MIT | shadow-marketing |
| [dancingteeth/figma-design-system-handoff](https://github.com/dancingteeth/figma-design-system-handoff) | `455d11b6d4` | MIT | shadow-design (T1 Markdown only; incl. `FIGCRAFT.md`, `STATES.md`) |
| [dbt-labs/dbt-agent-skills](https://github.com/dbt-labs/dbt-agent-skills) | `b8facde20b` | Apache-2.0 | shadow-data |
| [expo/skills](https://github.com/expo/skills) | `aa82c0ccbb` | MIT | shadow-mobile |
| [getsentry/skills](https://github.com/getsentry/skills) | `a582c51ee2` | Apache-2.0 | shadow-sec |
| [ghaida/intent](https://github.com/ghaida/intent) | `a789d78284` | CC0-1.0 | shadow-design |
| [google/skills](https://github.com/google/skills) | `7ed844c6ea` | Apache-2.0 | shadow-finops, shadow-ops |
| [grafana/skills](https://github.com/grafana/skills) | `8fb72a5279` | Apache-2.0 | shadow-observe |
| [jpoindexter/ux-flow-skills](https://github.com/jpoindexter/ux-flow-skills) | `fc7f4a4b91` | MIT | shadow-design |
| [microsoft/playwright-cli](https://github.com/microsoft/playwright-cli) | `57a222af80` | Apache-2.0 | shadow-browser |
| [miqdadbadjuber/anti-slop](https://github.com/miqdadbadjuber/anti-slop) | `aff9f88931` | MIT | antislop-ui |
| [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | `05005b894a` | MIT | shadow-design (T1 Markdown only: `SKILL.md` + `references/`) |
| [pbakaus/impeccable](https://github.com/pbakaus/impeccable) | `db524262c0` | Apache-2.0 | shadow-design (T1 Markdown `reference/*.md` only; no scripts/hooks/live/extension; includes `NOTICE.txt` per Apache-2.0 §4(d) attributing `ehmo/platform-design-skills` [MIT] for `ios.md` and `android.md`) |
| [phuryn/pm-skills](https://github.com/phuryn/pm-skills) | `9af7bfd0bc` | MIT | shadow-design |
| [resend/resend-skills](https://github.com/resend/resend-skills) | `7135798c12` | MIT | shadow-email |
| [stripe/ai](https://github.com/stripe/ai) | `2946882adf` | MIT | shadow-integrate |
| [supabase/agent-skills](https://github.com/supabase/agent-skills) | `c9be0e931b` | MIT | shadow-db |
| [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) | `5a37a6329f` | MIT (declared upstream; no licence file) | shadow-frontend |
