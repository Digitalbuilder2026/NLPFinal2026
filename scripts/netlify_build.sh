#!/usr/bin/env bash
# One-command build: Python data pipeline (build only), then Vite.
# Usage: bash scripts/netlify_build.sh [--skip-python] [--only <step>]
# Netlify docs: https://docs.netlify.com/build/configure-builds/manage-dependencies/
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

SKIP_PYTHON=0
ONLY=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --skip-python) SKIP_PYTHON=1 ;;
    --only) ONLY="${2:?--only needs a step name}"; shift ;;
    -h|--help) sed -n 2,4p "$0"; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
  shift
done

# Shared defaults (docs/08-build-plan.md section 2 rule 6). Never print HF_TOKEN.
export HF_HOME="${HF_HOME:-$ROOT/.cache/huggingface}"
export NLTK_DATA="${NLTK_DATA:-$ROOT/.cache/nltk_data}"
export SEED="${SEED:-2026}"
export SAMPLE_PER_CITY="${SAMPLE_PER_CITY:-3000}"
export EVAL_MAX_PAIRS="${EVAL_MAX_PAIRS:-200}"
export PIP_CACHE_DIR="${PIP_CACHE_DIR:-$ROOT/.cache/pip}"
export TOKENIZERS_PARALLELISM=false
mkdir -p "$ROOT/.cache"

echo "== build env: NETLIFY=${NETLIFY:-false}  HF_TOKEN=$([[ -n "${HF_TOKEN:-}" ]] && echo set || echo unset)  SEED=$SEED  SAMPLE_PER_CITY=$SAMPLE_PER_CITY"

# ---- Python interpreter ----
if [[ "${NETLIFY:-}" == "true" ]]; then
  PY="python"   # Netlify installs requirements.txt for PYTHON_VERSION automatically
else
  if [[ ! -x "$ROOT/.venv/bin/python" ]]; then
    echo "== creating .venv"; python3.12 -m venv "$ROOT/.venv"
    "$ROOT/.venv/bin/pip" install -r "$ROOT/requirements.txt"
  fi
  PY="$ROOT/.venv/bin/python"
fi

TIMINGS=()
run_step() {   # run_step <name> <cmd...>
  local name="$1"; shift
  if [[ -n "$ONLY" && "$ONLY" != "$name" ]]; then return 0; fi
  local t0=$SECONDS rc=0
  echo "== [$name] $*"
  "$@" || rc=$?
  TIMINGS+=("$(printf '%-22s %5ss  %s' "$name" "$((SECONDS - t0))" "$([[ $rc -eq 0 ]] && echo ok || echo "FAILED($rc)")")")
  if [[ $rc -ne 0 ]]; then print_timings; echo "Build failed at step '$name' (exit $rc)" >&2; exit "$rc"; fi
}

print_timings() {
  echo; echo "== timing summary"; printf '%s\n' "${TIMINGS[@]:-}"; echo "total ${SECONDS}s"
}

py_module() {  # py_module <module> [args...]; fails clearly if the module does not exist yet
  local mod="$1"; shift
  local file="$ROOT/${mod//./\/}.py"
  if [[ ! -f "$file" ]]; then echo "ERROR: missing pipeline module $mod ($file)" >&2; return 3; fi
  "$PY" -m "$mod" "$@"
}


if [[ $SKIP_PYTHON -eq 0 ]]; then
  if ! "$PY" -c "import nltk, spacy, pandas, pyarrow, transformers, torch, sklearn, jsonschema, huggingface_hub" 2>/dev/null; then
    echo "== imports failed, installing requirements.txt"
    "$PY" -m pip install -r "$ROOT/requirements.txt"
  fi
  run_step fetch_nltk_data    py_module scripts.fetch_nltk_data
  run_step sample_reviews     py_module scripts.data.sample_reviews
  run_step fetch_tatoeba      py_module scripts.data.fetch_tatoeba
  run_step build_nlp          py_module scripts.build_nlp
  run_step translate_phrasebook py_module scripts.translate_phrasebook
  run_step build_lemmas       py_module scripts.build_lemmas
  run_step evaluate           py_module scripts.evaluate
  run_step fetch_models       py_module scripts.fetch_models
  run_step fetch_pyodide      py_module scripts.fetch_pyodide
  run_step contract_tests     "$PY" -m pytest tests/test_contracts.py -q
fi

run_step npm_ci     npm --prefix web ci
run_step vite_build npm --prefix web run build

print_timings
