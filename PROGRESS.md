# Progress

Resume point for an interrupted run. Update after each module.

## Milestones

- [x] 1. Scaffold: Astro + Starlight, integrations, components, sidebar
- [x] 2. Python pipeline: venv, requirements, verify_docs.py, audit_content.py, tests
- [x] 2b. Datasets (make_data.py) and pipeline proof on a sample page
- [x] 3. Start here pages and home page
- [x] 4. Module 01 (style reference)
- [ ] 5. Modules 02–44
- [ ] 6. Part checkpoints, master cheat sheet, glossary
- [ ] 7. Capstones
- [ ] 8. Quality gates

## Modules

| Module | Status | Examples | Warm-up | Core | Challenge | Self-check |
|---|---|---|---|---|---|---|

## Open follow-ups

- `start-here/get-the-data.mdx`: the "Used in modules" column was written before the modules. Check it against the finished modules.
| 01 | done, reviewed | 6 | 8 | 12 | 5 | 11 |
- Module 01 project uses `title="Expected report"` (unchecked). Change it to `Expected output` now that project pages accept it.
- Glossary: duplicate terms across modules are merged by the Glossary component (first file wins). Review duplicates at the end.
| 03 | done, reviewed | 7 | 9 | 12 | 5 | 11 |
| 04 | done, reviewed | 7 | 9 | 13 | 6 | 11 |
| 05 | done, reviewed | 7 | 8 | 12 | 5 | 12 |
| 07 | done, reviewed | 8 | 9 | 13 | 6 | 11 |
| 02 | done, reviewed | 7 | 8 | 13 | 5 | 11 |
| 06 | done, reviewed | 7 | 8 | 13 | 5 | 11 |
| 08 | done, reviewed | 7 | 8 | 14 | 5 | 12 |
| 10 | done, reviewed | 7 | 9 | 13 | 6 | 10 |
| 09 | done, reviewed | 8 | 9 | 14 | 5 | 12 |
| 11 | done, reviewed | 8 | 8 | 14 | 6 | 12 |
| 17 | done, reviewed | 8 | 8 | 15 | 6 | 12 |
| 13 | done, reviewed | 7 | 8 | 13 | 5 | 11 |
| 12 | done, reviewed | 7 | 8 | 13 | 5 | 11 |
| 16 | done, reviewed | 7 | 8 | 13 | 5 | 11 |
- Pages written before the data dictionary page existed say 'the data dictionary' without a link. Link them to /start-here/data-dictionary/.
| 14 | done, reviewed | 7 | 8 | 15 | 5 | 11 |
| 15 | done, reviewed | 7 | 9 | 12 | 5 | 11 |
| 19 | done, reviewed | 8 | 9 | 14 | 6 | 11 |
| 18 | done, reviewed | 7 | 8 | 12 | 5 | 12 |
| 20 | done, reviewed | 6 | 8 | 13 | 5 | 11 |
| 24 | done, reviewed | 8 | 9 | 13 | 5 | 11 |
| 23 | done, reviewed | 7 | 9 | 13 | 6 | 11 |
| 25 | done, reviewed | 8 | 9 | 15 | 5 | 12 |
| 21 | done, reviewed | 7 | 8 | 13 | 5 | 12 |
| 26 | done, reviewed | 9 | 9 | 13 | 5 | 11 |
| 27 | done, reviewed | 8 | 9 | 13 | 6 | 10 |
- KaTeX is not validated by check-mdx (rehype-katex renders errors in red without failing the build). Before the gates, run a KaTeX check over all pages (see .reviews/tmp-m32/katex-check.mjs) and add it to scripts/.
| 30 | done, reviewed | 7 | 9 | 12 | 5 | 11 |
| 31 | done, reviewed | 7 | 8 | 12 | 6 | 11 |
| 32 | done, reviewed | 7 | 8 | 14 | 5 | 12 |
| 28 | done, reviewed | 7 | 9 | 14 | 5 | 11 |
| 29 | done, reviewed | 7 | 9 | 14 | 6 | 14 |
- Mermaid syntax is not validated at build time (client-side render). In the final browser check, scan every page with a mermaid block for rendering errors.
- Final QA: scan every page for citations of hidden data-generation facts (AUTHOR-ONLY paragraphs in python/DATA_DICTIONARY.md) and for model selection on test sets.
| 33 | done, reviewed | 8 | 9 | 14 | 5 | 10 |
| 22 | done, reviewed | 7 | 8 | 13 | 6 | 11 |
| 34 | done, reviewed | 7 | 9 | 14 | 5 | 12 |
| 41 | done, reviewed | 8 | 8 | 13 | 5 | 11 |
| 37 | done, reviewed | 8 | 9 | 14 | 5 | 11 |
| 39 | done, reviewed | 7 | 8 | 15 | 5 | 11 |
| 35 | done, reviewed | 7 | 8 | 13 | 5 | 11 |
| 38 | done, reviewed | 7 | 9 | 13 | 5 | 10 |
| 43 | done, reviewed | 7 | 9 | 14 | 5 | 10 |
| 36 | done, reviewed | 7 | 9 | 13 | 6 | 11 |
| 42 | done, reviewed | 8 | 9 | 14 | 6 | 10 |
| 40 | done, reviewed | 7 | 9 | 13 | 5 | 11 |
| 44 | done, reviewed | 8 | 9 | 13 | 5 | 13 |
