#!/usr/bin/env bash
# One-command build: Python data pipeline (build only), then Vite.
# Usage: bash scripts/netlify_build.sh [--skip-python] [--only <step>] [--fresh]
#   --skip-python   skip every Python/fetch step, run only npm ci + vite build
#   --only <step>   run one step in the foreground. Steps: fetch_nltk_data sample_reviews
#                   fetch_tatoeba build_nlp translate_phrasebook build_lemmas evaluate
#                   fetch_models fetch_pyodide contract_tests npm_ci vite_build
#   --fresh         delete generated assets (web/public/{data,models,pyodide,nltk_data,ort},
#                   build/, web/dist) first; keeps .cache/
# Network-bound steps (fetch_models, fetch_pyodide) run in the background in parallel
# with the CPU-bound Python steps; they are awaited (exit codes checked) before the gate.
# Netlify docs: https://docs.netlify.com/build/configure-builds/manage-dependencies/
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

SKIP_PYTHON=0
ONLY=""
FRESH=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --skip-python) SKIP_PYTHON=1 ;;
    --only) ONLY="${2:?--only needs a step name}"; shift ;;
    --fresh) FRESH=1 ;;
    -h|--help) sed -n 2,11p "$0"; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
  shift
done

# Shared defaults (docs/08-build-plan.md section 2 rule 6). Caches live under repo .cache/
# (restored/saved between Netlify builds by netlify/plugins/build-cache). Never print HF_TOKEN.
export HF_HOME="${HF_HOME:-$ROOT/.cache/huggingface}"
export NLTK_DATA="${NLTK_DATA:-$ROOT/.cache/nltk_data}"
export SEED="${SEED:-2026}"
export SAMPLE_PER_CITY="${SAMPLE_PER_CITY:-3000}"
export EVAL_MAX_PAIRS="${EVAL_MAX_PAIRS:-200}"
export PIP_CACHE_DIR="${PIP_CACHE_DIR:-$ROOT/.cache/pip}"
export TOKENIZERS_PARALLELISM=false
# Plain HTTPS downloads from the Hub (Xet hosts are blocked behind some proxies; harmless on Netlify).
# https://huggingface.co/docs/huggingface_hub/package_reference/environment_variables#hfhubdisablexet
export HF_HUB_DISABLE_XET=1
export PYTHONUNBUFFERED=1
mkdir -p "$ROOT/.cache"

echo "== build env: NETLIFY=${NETLIFY:-false}  CONTEXT=${CONTEXT:-local}  HF_TOKEN=$([[ -n "${HF_TOKEN:-}" ]] && echo set || echo unset)  SEED=$SEED  SAMPLE_PER_CITY=$SAMPLE_PER_CITY"

if [[ $FRESH -eq 1 ]]; then
  echo "== --fresh: removing generated assets (keeping .cache/)"
  rm -rf "$ROOT"/web/public/{data,models,pyodide,nltk_data,ort} "$ROOT/build" "$ROOT/web/dist"
fi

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
BG_NAMES=()
BG_PIDS=()
BG_DIR="$(mktemp -d)"

cleanup() {  # kill still-running background steps if we exit early
  local pid
  for pid in "${BG_PIDS[@]:-}"; do [[ -n "$pid" ]] && kill "$pid" 2>/dev/null || true; done
  rm -rf "$BG_DIR"
}
trap cleanup EXIT

print_timings() {
  echo; echo "== timing summary"; printf '%s\n' "${TIMINGS[@]:-}"; echo "total ${SECONDS}s (budget 900s hard, 600s target)"
  if (( SECONDS > 600 )); then echo "WARNING: build is over the 10 minute target (Netlify default timeout is 15 min)"; fi
}

selected() { [[ -z "$ONLY" || "$ONLY" == "$1" ]]; }

run_step() {   # run_step <name> <cmd...>   (foreground)
  local name="$1"; shift
  selected "$name" || return 0
  local t0=$SECONDS rc=0
  echo "== [$name] $*"
  "$@" || rc=$?
  TIMINGS+=("$(printf '%-22s %5ss  %s' "$name" "$((SECONDS - t0))" "$([[ $rc -eq 0 ]] && echo ok || echo "FAILED($rc)")")")
  if [[ $rc -ne 0 ]]; then print_timings; echo "Build failed at step '$name' (exit $rc)" >&2; exit "$rc"; fi
}

py_module() {  # py_module <module> [args...]; fails clearly if the module does not exist yet
  local mod="$1"; shift
  local file="$ROOT/${mod//./\/}.py"
  if [[ ! -f "$file" ]]; then echo "ERROR: missing pipeline module $mod ($file)" >&2; return 3; fi
  "$PY" -m "$mod" "$@"
}

bg_step() {  # bg_step <name> <cmd...>: background when running the full pipeline, foreground with --only
  local name="$1"; shift
  selected "$name" || return 0
  if [[ -n "$ONLY" ]]; then run_step "$name" "$@"; return 0; fi
  echo "== [$name] (background) $*"
  (
    set +e
    t0=$SECONDS
    "$@" 2>&1 | sed -u "s/^/[$name] /"
    rc=${PIPESTATUS[0]}
    echo "$rc $((SECONDS - t0))" > "$BG_DIR/$name.status"
    exit "$rc"
  ) &
  BG_NAMES+=("$name"); BG_PIDS+=("$!")
}

wait_bg() {  # wait for background steps; fail the build if any failed
  local i name rc=0 failed=""
  for i in "${!BG_PIDS[@]}"; do
    name="${BG_NAMES[$i]}"; rc=0
    wait "${BG_PIDS[$i]}" || rc=$?
    local st="$BG_DIR/$name.status" secs="?"
    [[ -f "$st" ]] && secs="$(cut -d' ' -f2 "$st")"
    TIMINGS+=("$(printf '%-22s %5ss  %s' "$name (bg)" "$secs" "$([[ $rc -eq 0 ]] && echo ok || echo "FAILED($rc)")")")
    if [[ $rc -ne 0 ]]; then failed="$failed $name"; fi
  done
  BG_PIDS=(); BG_NAMES=()
  if [[ -n "$failed" ]]; then print_timings; echo "Build failed in background step(s):$failed" >&2; exit 1; fi
}

if [[ $SKIP_PYTHON -eq 0 ]]; then
  if ! "$PY" -c "import nltk, spacy, pandas, pyarrow, transformers, torch, sklearn, jsonschema, huggingface_hub" 2>/dev/null; then
    echo "== imports failed, installing requirements.txt"
    "$PY" -m pip install -r "$ROOT/requirements.txt"
  fi
  # Network-bound, independent of the NLP steps: start first, await before the gate.
  bg_step fetch_models  py_module scripts.fetch_models
  bg_step fetch_pyodide py_module scripts.fetch_pyodide
  # CPU-bound chain (order matters: see docs/08-build-plan.md section 3).
  run_step fetch_nltk_data      py_module scripts.fetch_nltk_data
  run_step sample_reviews       py_module scripts.data.sample_reviews
  run_step fetch_tatoeba        py_module scripts.data.fetch_tatoeba
  run_step build_nlp            py_module scripts.build_nlp
  run_step translate_phrasebook py_module scripts.translate_phrasebook
  run_step build_lemmas         py_module scripts.build_lemmas
  run_step evaluate             py_module scripts.evaluate
  wait_bg
  run_step contract_tests       "$PY" -m pytest tests/test_contracts.py -q -m "not slow"
fi

npm_ci_cached() {  # skip `npm ci` when web/node_modules was installed from the same package-lock.json (+ Node major)
  local stamp="$ROOT/web/node_modules/.npm-ci.sha256" want
  want="$( { sha256sum "$ROOT/web/package-lock.json"; node --version | cut -d. -f1; } | sha256sum | cut -d' ' -f1)"
  if [[ -d "$ROOT/web/node_modules" && -f "$stamp" && "$(cat "$stamp")" == "$want" ]]; then
    echo "npm ci skipped: web/node_modules matches package-lock.json ($want)"
    return 0
  fi
  npm --prefix web ci && printf '%s' "$want" > "$stamp"
}

run_step npm_ci     npm_ci_cached
run_step vite_build npm --prefix web run build

print_timings
