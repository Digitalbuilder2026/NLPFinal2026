# Model loading UX with Transformers.js

**Sources (official docs, retrieved Dec 2026):**
- https://huggingface.co/docs/transformers.js/api/pipelines
- https://huggingface.co/docs/transformers.js/tutorials/react

- The official React tutorial runs the pipeline in a worker and forwards `progress_callback` events (`initiate`, `download`, `progress` with `progress` %, `done`, `ready`) to the UI to draw one progress bar per file.
- UI states for each direction: `idle → downloading (x%) → initializing → ready → translating → done | error`.
- Disable the Translate button only while translating; let users keep typing.
- Tell users the first load per language pair downloads a model once and is cached.
