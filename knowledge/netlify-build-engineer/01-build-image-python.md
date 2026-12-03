# Netlify build image and Python

**Sources (official docs, retrieved Dec 2026):**
- https://docs.netlify.com/build/configure-builds/available-software-at-build-time/
- https://docs.netlify.com/build/configure-builds/manage-dependencies/#python

- Current build image: **Ubuntu 24.04 (Noble)**. Python 3 and pip are preinstalled; Node.js via nvm.
- Choose Python (from the manage-dependencies docs):
  - `PYTHON_VERSION` environment variable (we set `3.12` in `netlify.toml`), **or**
  - `runtime.txt` in the base directory with the version only, `x.y`, **no trailing newline**, **or**
  - a `Pipfile` (Pipenv).
- Supported versions depend on the build image. The default Python is set by the image.
- Python is available **only during the build**. Nothing Python runs after deploy.
