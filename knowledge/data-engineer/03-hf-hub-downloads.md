# huggingface_hub downloads at build time

**Sources (official docs, retrieved Dec 2026):**
- https://huggingface.co/docs/huggingface_hub/guides/download
- https://huggingface.co/docs/huggingface_hub/package_reference/file_download

```python
from huggingface_hub import hf_hub_download, snapshot_download
p = hf_hub_download(repo_id="Dricz/515k-Hotel-Reviews-In-Europe", filename="<file>", repo_type="dataset", revision="<commit-sha>")
d = snapshot_download(repo_id="Xenova/opus-mt-en-es", allow_patterns=["*.json", "onnx/*_quantized.onnx"],
                      local_dir="web/public/models/Xenova/opus-mt-en-es", revision="<commit-sha>")
```
- `hf_hub_download` returns a path in the cache (`~/.cache/huggingface/hub`) unless `local_dir` is set.
- `snapshot_download` downloads a whole repo; filter with `allow_patterns` / `ignore_patterns`.
- `revision` accepts a branch, tag or commit hash. Pin commit hashes for reproducible builds.
- `local_dir` downloads leave a `.cache/huggingface/` metadata folder inside it. Delete it before publishing.
- Auth: `HF_TOKEN` environment variable (needed for gated datasets). Set it in Netlify **build** env vars only; never expose it to the browser.
- Env knobs: `HF_HOME` (cache location, useful with a Netlify cache plugin), `HF_HUB_ENABLE_HF_TRANSFER` (faster downloads if `hf_transfer` is installed).
