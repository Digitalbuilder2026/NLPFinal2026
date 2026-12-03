// Local Netlify build plugin: keep heavy build downloads between builds.
// No npm install needed: it uses only the `utils` object Netlify passes in.
// Docs (https://docs.netlify.com/build/build-plugins/create-plugins/):
//   utils.cache.restore(path) / save(path, { digests, ttl, move }) / has(path)
//   package: https://www.npmjs.com/package/@netlify/cache-utils
//
// Each path is cached as its own entry so one oversize/failed entry cannot
// poison the others. Set BUILD_CACHE_PATHS (comma list) to override, or
// BUILD_CACHE_DISABLE=1 to turn the plugin into a no-op.

const DEFAULT_PATHS = [
  '.cache/pip',
  '.cache/nltk_data',
  // Not the whole .cache/huggingface: its Xenova snapshots (~700 MB) duplicate web/public/models, which is
  // cached below and short-circuits fetch_models via the .revision stamp. Keep only what other steps re-read.
  '.cache/huggingface/hub/datasets--Dricz--515k-Hotel-Reviews-In-Europe',
  ...['en-es', 'es-en', 'en-it', 'it-en', 'en-fr', 'fr-en'].map((d) => `.cache/huggingface/hub/models--Helsinki-NLP--opus-mt-${d}`),
  '.cache/mt',
  '.cache/eval',
  '.cache/pyodide',
  'web/public/models',
  'web/public/pyodide',
]

// Files whose change must invalidate a cached entry (pins live here).
const DIGESTS = {
  '.cache/pip': ['requirements.txt'],
  '.cache/huggingface/hub/datasets--Dricz--515k-Hotel-Reviews-In-Europe': ['scripts/data/sample_reviews.py'],
  'web/public/models': ['scripts/fetch_models.py', 'scripts/mt/marian.py'],
  'web/public/pyodide': ['scripts/fetch_pyodide.py'],
}

const paths = () =>
  (process.env.BUILD_CACHE_PATHS || '')
    .split(',')
    .map((p) => p.trim())
    .filter(Boolean)
    .concat(process.env.BUILD_CACHE_PATHS ? [] : DEFAULT_PATHS)

const disabled = () => process.env.BUILD_CACHE_DISABLE === '1'

async function restoreAll(utils) {
  for (const p of paths()) {
    const t0 = Date.now()
    try {
      const hit = await utils.cache.restore(p)
      console.log(`[build-cache] restore ${p}: ${hit ? 'hit' : 'miss'} (${Date.now() - t0} ms)`)
    } catch (err) {
      console.log(`[build-cache] restore ${p} failed (ignored): ${err.message}`)
    }
  }
}

async function saveAll(utils) {
  for (const p of paths()) {
    const t0 = Date.now()
    try {
      const opts = DIGESTS[p] ? { digests: DIGESTS[p] } : {}
      const saved = await utils.cache.save(p, opts)
      console.log(`[build-cache] save ${p}: ${saved ? 'saved' : 'skipped (missing or unchanged)'} (${Date.now() - t0} ms)`)
    } catch (err) {
      console.log(`[build-cache] save ${p} failed (ignored): ${err.message}`)
    }
  }
}

module.exports = {
  async onPreBuild({ utils }) {
    if (disabled()) return console.log('[build-cache] disabled')
    await restoreAll(utils)
  },
  async onPostBuild({ utils }) {
    if (disabled()) return
    await saveAll(utils)
  },
  // Failed build: still keep what was downloaded so the retry is faster.
  async onError({ utils }) {
    if (disabled()) return
    await saveAll(utils)
  },
}
