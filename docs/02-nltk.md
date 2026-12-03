# 02 — What NLTK Does Best for This App

NLTK (Natural Language Toolkit, Apache-2.0) is a teaching-oriented, rule- and statistics-based toolkit. It is light and pure Python, and it ships many corpora and lexicons. It is also **officially packaged in Pyodide** (`nltk 3.9.4` in Pyodide 314.0.8), so it can run in the browser. spaCy cannot do that officially.

Install: `pip install nltk`. Data packages are separate downloads:

```python
import nltk
for pkg in ["punkt_tab", "stopwords", "vader_lexicon", "wordnet", "omw-1.4"]:
    nltk.download(pkg, download_dir="nltk_data")   # ship this dir with the build
```
> Note: recent NLTK versions (3.8.2+) use `punkt_tab` instead of the old pickled `punkt`.

---

## 1. Tokenizing

**Best at:** fast, deterministic, multilingual sentence splitting (Punkt) and Treebank-style word tokenization.

```python
from nltk.tokenize import sent_tokenize, word_tokenize
sent_tokenize("Where is the station? I need a ticket to Rome.")
# ['Where is the station?', 'I need a ticket to Rome.']
sent_tokenize("¿Dónde está la estación? Necesito un billete.", language="spanish")
word_tokenize("I'd like a table for two, please.")
# ['I', "'d", 'like', 'a', 'table', 'for', 'two', ',', 'please', '.']
```
Punkt has pretrained models for **english, spanish, italian, french** (and more).

**Use in app:**
- Split the user's input into sentences before MT. OPUS-MT works best per sentence and has a 512-token limit.
- Count tokens to enforce an input limit and avoid function timeouts.
- `TweetTokenizer` for messy input (emoji, "sooo", hashtags) that travelers type on phones.

## 2. Stopwords

**Best at:** curated stopword lists for many languages: `stopwords.words("english" | "spanish" | "italian" | "french")`.

**Use in app:**
- Remove function words before computing **keyword frequency / collocations** in the review corpus, so you get `front desk` and not `of the`.
- Build a phrasebook search index (match "pharmacy near" ↔ "nearest pharmacy").
- **Do NOT** strip stopwords before translation. MT needs the full sentence.

## 3. VADER sentiment

**Best at:** fast, lexicon + rules sentiment for **short, informal English** text (handles caps, "!!!", negation, "but", emoji). No training needed.

```python
from nltk.sentiment import SentimentIntensityAnalyzer
sia = SentimentIntensityAnalyzer()
sia.polarity_scores("This room is disgusting and the staff are useless!")
# {'neg': 0.5.., 'neu': .., 'pos': 0.0, 'compound': -0.8..}
```
Conventional thresholds: `compound >= 0.05` positive, `<= -0.05` negative, otherwise neutral.

**Use in app:**
- **Tone guard:** if the English input has `compound <= -0.5`, show a hint such as "This may sound harsh; try: *Excuse me, there seems to be a problem with my room*". Pair this with a polite phrasebook entry.
- **Reverse direction:** VADER is **English-only**. For ES/IT/FR input, run VADER on the **English translation** (pivot) to show "the reply sounds positive/negative".
- **Corpus analytics:** label reviews and compare VADER against star ratings. This is a good evaluation section for the report (accuracy / confusion matrix vs. 1–5 stars mapped to neg/neu/pos).

## 4. Frequency and collocations

**Best at:** `FreqDist`, `ConditionalFreqDist`, n-grams, and `BigramCollocationFinder` / `TrigramCollocationFinder` with association measures (PMI, likelihood ratio, chi-square).

```python
from nltk import FreqDist
from nltk.collocations import BigramCollocationFinder, BigramAssocMeasures
tokens = [t.lower() for t in word_tokenize(corpus_text) if t.isalpha()]
sw = set(stopwords.words("english"))
fd = FreqDist(t for t in tokens if t not in sw)
finder = BigramCollocationFinder.from_words(tokens)
finder.apply_freq_filter(20)
finder.apply_word_filter(lambda w: w in sw)
finder.nbest(BigramAssocMeasures.likelihood_ratio, 50)
# [('front','desk'), ('walking','distance'), ('train','station'), ('air','conditioning'), ...]
```

**Use in app:**
- Build the **Traveler Phrasebook** from data: the top collocations from hotel reviews become pre-translated entries (cached translations, so they also work offline later on Android).
- Per-city frequency (`ConditionalFreqDist` keyed by city) → "What travelers talk about in Barcelona vs. Paris vs. Milan".
- Split by VADER label → "most common complaint phrases" (`no hot water`, `air conditioning broken`). These are high-value phrases to translate.

## 5. Other NLTK pieces worth knowing (optional)
| Feature | Possible use |
|---|---|
| `WordNetLemmatizer` + `wordnet` | English synonyms ("lavatory" ≈ "restroom" ≈ "toilet") to widen phrasebook search |
| `nltk.translate.bleu_score` (`sentence_bleu`, `corpus_bleu`), `meteor_score` | **Evaluate translation quality** of OPUS-MT on a small test set. Good for the report. |
| `SnowballStemmer("spanish"/"italian"/"french")` | Cheap normalization for ES/IT/FR search where spaCy is too heavy (e.g., in-browser) |
| `pos_tag` | English POS tagging (spaCy is better; use it only in a browser-only fallback) |

## Where NLTK should run
| Location | Feasible? | Notes |
|---|---|---|
| Netlify **build** (Python) | ✅ | Corpus analytics → static JSON |
| Python backend (HF Space) | ✅ | Runtime tokenize/VADER per request |
| Browser via **Pyodide** | ✅ official package | `await pyodide.loadPackage("nltk")`. Data files (punkt_tab, vader_lexicon) must be fetched/written into Pyodide's virtual FS yourself; serve them from Netlify as static files |
| Netlify Functions | ❌ | Functions are JS/TS/Go only (see [05](05-netlify-architecture.md)) |

## Limitations to state in the report
- VADER is English-only and tuned for social-media style text.
- Punkt can mis-split abbreviations ("Sr.", "Mme.", "S.p.A.").
- NLTK has no built-in NER for ES/IT/FR and no dependency parser. That is spaCy's job.
