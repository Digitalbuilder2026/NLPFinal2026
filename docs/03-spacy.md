# 03 — What spaCy Does Best for This App

spaCy (MIT license, by Explosion) is a production NLP library with trained statistical pipelines per language. One call `doc = nlp(text)` gives tokens, lemmas, POS, morphology, dependency parse, sentence boundaries and named entities.

## Pipelines for our four languages (v3.8 family)

| Language | Small model | Size | NER labels | Model license |
|---|---|---|---|---|
| English | `en_core_web_sm` | ~12 MB | 18 OntoNotes labels (`GPE`, `LOC`, `FAC`, `ORG`, `PERSON`, `DATE`, `TIME`, `MONEY`, …) | MIT |
| Spanish | `es_core_news_sm` | ~13 MB | `LOC`, `MISC`, `ORG`, `PER` | GPL-3.0 (per model card/LICENSE) |
| Italian | `it_core_news_sm` | ~12 MB | `LOC`, `MISC`, `ORG`, `PER` | **CC BY-NC-SA 3.0** (non-commercial) |
| French | `fr_core_news_sm` | ~15 MB | `LOC`, `MISC`, `ORG`, `PER` | LGPL-LR |

- Install: `python -m spacy download en_core_web_sm` (or pip-install the wheel URL from `github.com/explosion/spacy-models/releases`). The models are also mirrored on Hugging Face under `spacy/…`.
- Use the **`sm`** models for the prototype. `md` is about 40 MB, `lg` is about 550 MB, and `trf` needs a transformer and a GPU.
- ⚠️ **Licensing:** the ES/IT/FR model licenses come from their training corpora, not from spaCy itself. A student project is fine. If the Android app ever becomes commercial, re-check the Italian model (non-commercial) and the GPL/LGPL ones.

```python
import spacy
nlp_en = spacy.load("en_core_web_sm")
doc = nlp_en("Can you book a table for two at Trattoria Mario near the Duomo tomorrow at 8pm?")
```

---

## 1. Named entities (NER)

**Best at:** detecting places, organizations, people, dates, times and money with no extra work.

```python
[(e.text, e.label_) for e in doc.ents]
# [('two', 'CARDINAL'), ('Trattoria Mario', 'ORG'), ('Duomo', 'FAC'/'LOC'), ('tomorrow', 'DATE'), ('8pm', 'TIME')]
```

**Use in app (the main spaCy feature):**
- **Entity protection during MT.** Replace `PERSON/ORG/GPE/LOC/FAC` spans with placeholders, translate, then restore them. This prevents errors like "Hotel Santa Maria Novella" → "Hotel Saint Mary New Novel".
  ```python
  protected = {}
  masked = text
  for i, ent in enumerate(reversed(doc.ents)):
      if ent.label_ in {"PERSON","ORG","GPE","LOC","FAC"}:
          key = f"XENT{i}X"
          protected[key] = ent.text
          masked = masked[:ent.start_char] + key + masked[ent.end_char:]
  # translate(masked) → restore keys
  ```
  OPUS-MT usually copies unknown tokens such as `XENT0X` through unchanged. **Test this**, because some models alter placeholder casing. An alternative is to translate as-is and only *highlight* entities.
- **DATE/TIME/MONEY** → show a structured "booking card" (e.g., "tomorrow 8 pm, 2 people").
- **Reverse direction:** `PER/LOC/ORG` from ES/IT/FR text (street signs, menus, replies) → tap an entity for a map/search link.
- **Corpus analytics:** most-mentioned landmarks/places per city in the review dataset.

## 2. Noun chunks

**Best at:** base noun phrases from the dependency parse: `doc.noun_chunks`.

```python
[c.text for c in doc.noun_chunks]
# ['you', 'a table', 'two', 'Trattoria Mario', 'the Duomo']
```

**Use in app:**
- Highlight the "things" in a sentence and link each one to a phrasebook or glossary entry with its own translation (learning aid).
- Mine noun-phrase vocabulary from reviews ("the front desk staff", "a small balcony", "the metro station"). This complements NLTK collocations (statistical) with syntactic phrases.
- Noun chunks are implemented for English, Spanish and French. **Italian support should be verified** in the installed version. If `doc.noun_chunks` raises `NotImplementedError` for Italian, fall back to a `Matcher` pattern (`DET? ADJ* NOUN+`).

## 3. Lemmas

**Best at:** accurate, POS-aware lemmatization for **all four languages**. NLTK's WordNet lemmatizer is English-only. This matters for Romance languages with heavy inflection: `andiamo/andate/vanno → andare`, `fuimos/fueron → ir/ser`, `allons/allez/vont → aller`.

**Use in app:**
- Normalize input for **phrasebook lookup and caching** ("booked a room" and "booking rooms" both hit `book room`).
- **"Word breakdown" panel** for inbound text: show each word with its lemma, POS and morphology (`token.morph` → `Tense=Pres|Person=1|Number=Plur`). This is useful for travelers learning conjugations.
- Corpus analytics: lemma frequency is cleaner than raw-token frequency.

## 4. Dependency parsing

**Best at:** labeled syntactic trees (`token.dep_`, `token.head`, `token.children`) and sentence segmentation driven by the parse.

**Use in app:**
- **Sentence-type detection:** question (`?` or a root verb with an interrogative `advmod`/`attr`, e.g. "Where **is**…"), imperative (root verb with no `nsubj`, e.g. "**Bring** me the bill") or statement. With this:
  - offer **polite / formal variants** (EN "Bring me the bill" → suggest "Could you bring me the bill, please?" before translating; ES `usted`, IT `Lei`, FR `vous`);
  - choose UI icons (❓ question, ❗ request).
- **Clause splitting:** break very long input at `conj`/`advcl` boundaries for better MT on long run-on sentences.
- **Aspect-sentiment for analytics:** pair adjectives with nouns via `amod`/`acomp` ("**dirty** bathroom", "staff **was rude**"), then score with VADER. This gives "what exactly travelers complain about".

## 5. Other spaCy features worth using
| Feature | Use |
|---|---|
| `Matcher` / `PhraseMatcher` | Fast phrasebook matching on lemmas; detect "how much", "where is", allergy phrases |
| `EntityRuler` | Add a custom gazetteer (famous landmarks, train stations, dishes) so NER catches "Sagrada Família", "Gare de Lyon", "cacio e pepe" |
| `displacy` | Render dependency/entity visualizations as SVG/HTML. Pre-render at build time for the report or the "how it works" page |
| `nlp.pipe(texts, batch_size=…, n_process=…)` | Process the review corpus efficiently at build time |
| `spacy.blank("es")` | Tokenizer-only pipeline (tiny) if a full model is too heavy |
| `spacy-langdetect` / `spacy_fastlang` (3rd-party) | Auto-detect input language. Optional |

## Where spaCy should run
| Location | Feasible? | Notes |
|---|---|---|
| Netlify **build** (Python) | ✅ | `pip install spacy` + `sm` models in `requirements.txt`; precompute analytics/displacy SVGs |
| Python backend (Hugging Face Space, Docker/Gradio/FastAPI) | ✅ **recommended for runtime** | Load all 4 `sm` pipelines once (~200–400 MB RAM total). The free CPU Space has enough memory |
| Browser via **Pyodide** | ⚠️ Not official | spaCy is **not** in Pyodide's package list (checked: Pyodide 314.0.8). Third-party wasm wheels exist (`liu-nlp/spacy-pyodide`: spaCy 3.7.5 for the 2024 Pyodide ABI / Py3.12) but are stale. They would need an older Pyodide and a large download. Not recommended. |
| Netlify Functions | ❌ | No Python runtime |

## Limitations to state in the report
- `sm` models are trained on news/web text. Accuracy drops on short, informal traveler phrases and lowercased text, and NER depends heavily on capitalization.
- ES/IT/FR models use a coarse 4-label NER scheme (no `DATE`/`TIME`/`MONEY`).
- Model licenses differ per language (see the table above).
