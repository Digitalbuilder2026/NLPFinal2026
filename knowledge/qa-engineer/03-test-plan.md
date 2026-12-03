# Test plan and definition of done

**Sources (official docs, retrieved Dec 2026):**
- docs/07-all-netlify-exam-architecture.md (Definition of done)

| DoD item | Test |
|---|---|
| 1. Public URL; 4 pages work in Chrome/Firefox/Edge | Playwright projects chromium, firefox (+ Edge channel if available) smoke test |
| 2. 6 directions, no non-Netlify requests | Network audit test, one per direction |
| 3. NLTK live + spaCy outputs visible | E2E checks analysis panel tokens/VADER and Insights/Phrasebook content |
| 4. Evaluation shows BLEU, VADER, ablation | E2E checks `eval.json` values rendered |
| 5. One-command build | CI job runs the build script from a clean checkout |
- Bug report format: title, steps, expected, actual, URL/commit, browser, screenshot/trace.
