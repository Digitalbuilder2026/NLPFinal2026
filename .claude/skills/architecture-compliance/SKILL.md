---
name: architecture-compliance
description: "Enforce doc 07: everything on Netlify, no outside servers at runtime, no Python in Functions, no CDN URLs, downloads only at build time. Use when reviewing any design, PR or dependency."
metadata:
  roster-code: G2
  owners: [orchestrator, qa-engineer]
  shared-with: [meta-agent, netlify-build-engineer]
---

# Architecture compliance (G2)

**Owner (accountable):** `orchestrator`, `qa-engineer`
**Shared with (working competence):** `meta-agent`, `netlify-build-engineer`

- Reject: runtime calls to huggingface.co, cdn.jsdelivr.net, unpkg, any API; Netlify Functions in Python; HF Spaces.
- Watch hidden CDNs: Pyodide `indexURL` and Transformers.js `wasmPaths` default to jsDelivr. They must point to our own `/pyodide/` and `/ort/`.
- QA's network audit is the final gate.
- Allowed outside access: Netlify build step only (pip, HF Hub, NLTK data).
- Reference: `docs/07-all-netlify-exam-architecture.md`
