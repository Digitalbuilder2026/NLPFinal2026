---
name: hf-hub-build-downloads
description: "Download datasets and model files from the Hugging Face Hub during the Netlify build with huggingface_hub (hf_hub_download, snapshot_download, allow_patterns, local_dir, revision pinning). Use when fetching any asset in the build."
metadata:
  roster-code: B2
  owners: [data-engineer, mt-engineer]
  shared-with: [netlify-build-engineer]
---

# Hugging Face Hub downloads at build time (B2)

**Owner (accountable):** `data-engineer`, `mt-engineer`
**Shared with (working competence):** `netlify-build-engineer`

- `hf_hub_download(repo_id, filename, repo_type="dataset"|"model", revision=...)` for one file; `snapshot_download(repo_id, allow_patterns=[...], local_dir=...)` for a filtered repo.
- Pin `revision` to a commit hash for reproducibility.
- Copy only what the browser needs (ONNX + tokenizer/config JSON) into `web/public/models/<repo_id>/`; remove `.cache/huggingface/` from `local_dir` before publishing.
- Gated datasets (e.g. `Helsinki-NLP/tatoeba_mt`) need the user to accept terms and an `HF_TOKEN` env var in the build only. Never ship tokens to the browser.
- Downloads happen ONLY in the build; the live site never calls huggingface.co.
- Reference: `knowledge/data-engineer/03-hf-hub-downloads.md` · https://huggingface.co/docs/huggingface_hub/guides/download
