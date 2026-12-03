# NLTK data packages and downloads

**Sources (official docs, retrieved Dec 2026):**
- https://www.nltk.org/data.html
- https://www.nltk.org/api/nltk.downloader.html

## Facts
- NLTK code and NLTK **data** are separate. Models/corpora are installed with the downloader.
- Interactive: `import nltk; nltk.download("punkt_tab")`. Command line: `python -m nltk.downloader -d <DIR> punkt_tab stopwords vader_lexicon`.
- Search path: `nltk.data.path` (list). The `NLTK_DATA` environment variable adds directories. Append at runtime: `nltk.data.path.append("/nltk_data")`.
- Layout on disk (package → folder):
  | Package | Path under data dir | Used for |
  |---|---|---|
  | `punkt_tab` | `tokenizers/punkt_tab/<language>/` | `sent_tokenize`, `word_tokenize` (NLTK ≥ 3.8.2; replaces pickled `punkt`) |
  | `stopwords` | `corpora/stopwords/` (or `stopwords.zip`) | `stopwords.words(lang)` |
  | `vader_lexicon` | `sentiment/vader_lexicon.zip` | `SentimentIntensityAnalyzer` |
- NLTK can read zipped corpora directly (`.zip`), so shipping the zip is fine.

## Project rules
- Download **only in the Netlify build** into `web/public/nltk_data/` (served at `/nltk_data/`).
- In Pyodide, never call `nltk.download()`; fetch the files from our own site and write them into the virtual FS (see `07-nltk-in-pyodide.md`).
- Keep the package list minimal: `punkt_tab`, `stopwords`, `vader_lexicon`.
