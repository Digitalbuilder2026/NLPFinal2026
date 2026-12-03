# Dependencies: pip, npm and caching

**Sources (official docs, retrieved Dec 2026):**
- https://docs.netlify.com/build/configure-builds/manage-dependencies/
- https://pip.pypa.io/en/stable/reference/requirements-file-format/

## Python
- A `requirements.txt` in the base directory → Netlify runs `pip install` automatically. With a `Pipfile`, it runs `pipenv install` (and respects `Pipfile.lock`).
- Create it with `pip freeze > requirements.txt`, then trim to direct deps with exact pins.
- Extra index for CPU torch: put `--extra-index-url https://download.pytorch.org/whl/cpu` at the top of the file and pin `torch==<ver>+cpu`.
## Node
- `NODE_VERSION` env var (any released version or nvm string; a major like `22` is allowed), `.node-version` or `.nvmrc` file, or the UI setting. Env var/file override the UI.
- npm is preinstalled. Without a yarn/pnpm/bun lockfile, Netlify runs `npm install` in the base directory. Our app lives in `web/`, so the build command runs `npm --prefix web ci`.
## Dependency cache
- Netlify caches installed dependencies (pip, node_modules, nvm Node versions) between builds. "Clear cache and deploy site" in the UI resets it.
