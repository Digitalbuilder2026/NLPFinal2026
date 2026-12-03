// Fetches build-time JSON from /data/ once and caches it. Same-origin only.
// Public dir semantics: vite.dev/guide/assets#the-public-directory (files are served at "/").

const cache = new Map();

export const dataUrl = (rel) => `/data/${rel}`;

async function fetchJson(name) {
  const url = dataUrl(`${name}.json`);
  let res;
  try {
    res = await fetch(url);
  } catch {
    throw new Error(`Could not load ${url} (network error).`);
  }
  if (!res.ok) throw new Error(`${url} not found (HTTP ${res.status}). Run the build, or "npm --prefix web run fixtures" for demo data.`);
  let json;
  try {
    json = await res.json();
  } catch {
    // The dev/preview server answers unknown paths with index.html, which is not JSON.
    throw new Error(`${url} is missing or not valid JSON. Run the build, or "npm --prefix web run fixtures" for demo data.`);
  }
  if (typeof json?.version !== "string" || !json.version.startsWith("1.")) {
    throw new Error(`${url} has unsupported contract version "${json?.version}" (expected 1.x).`);
  }
  return json;
}

/** loadData("insights") -> parsed JSON (cached). Failed loads are not cached so a retry can succeed. */
export function loadData(name) {
  if (!cache.has(name)) {
    const p = fetchJson(name);
    cache.set(name, p);
    p.catch(() => cache.delete(name));
  }
  return cache.get(name);
}

/** Like loadData but resolves to null instead of rejecting. */
export const tryLoadData = (name) => loadData(name).catch(() => null);
