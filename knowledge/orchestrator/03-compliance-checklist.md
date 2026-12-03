# Architecture compliance checklist (doc 07)

**Sources (official docs, retrieved Dec 2026):**
- docs/07-all-netlify-exam-architecture.md
- docs/05-netlify-architecture.md

Reject a PR or design if any answer is "yes":
- Does the live site request any host other than its own origin? (Check for `cdn.jsdelivr.net`, `huggingface.co`, `unpkg.com`, fonts CDNs.)
- Is there a Netlify Function, an Edge Function, or a Python server?
- Does Pyodide `indexURL` or Transformers.js `wasmPaths`/`localModelPath` point outside `/`?
- Is `allowRemoteModels` true anywhere?
- Does any code call `nltk.download()` or `micropip.install()` from PyPI at runtime?
- Is a secret (HF_TOKEN) referenced in frontend code?
- Does the build skip a contract schema or change one without approval?
