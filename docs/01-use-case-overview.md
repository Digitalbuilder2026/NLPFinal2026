# 01 — Use Case Overview: A Traveler's Translator That Uses NLTK + spaCy

## The product

A text-only translator for English-speaking travelers visiting Spain/Latin America, Italy and France.

| Direction | Pairs |
|---|---|
| Outbound (traveler speaks) | EN → ES, EN → IT, EN → FR |
| Inbound (traveler reads signs, menus, replies) | ES → EN, IT → EN, FR → EN |

- **Phase 1 (this project):** a web prototype deployed on **Netlify** (required).
- **Phase 2 (later, TBD):** the same app on **Android 17** — most likely by wrapping the web app (PWA → Trusted Web Activity, or Capacitor). See [05-netlify-architecture.md](05-netlify-architecture.md#path-to-android-17).
- **Out of scope:** speech input/output.

## Key point: NLTK and spaCy do not translate

Neither library ships a machine-translation model. Translation itself comes from a neural MT model (Helsinki-NLP **OPUS-MT** / MarianMT, one model per direction — see [06-translation-models.md](06-translation-models.md)).

NLTK and spaCy are the **language-understanding layer around the translator**. They make the app safer, smarter and more explainable for a traveler. This also gives the course project a clear reason to use both libraries.

## End-to-end pipeline

```
 User text ──► [1] PRE-PROCESS ─────────► [2] TRANSLATE ─────► [3] POST-PROCESS ─────► UI
               spaCy: NER, noun chunks,     OPUS-MT model       spaCy (target lang):
               lemmas, dependency parse     (per direction)     re-insert protected
               NLTK: sentence/word                              entities, lemmas for
               tokenize, VADER tone                             glossary links
                                                                NLTK: tokens/length check

 Review corpus ──► [0] OFFLINE ANALYTICS (build time)
                   NLTK: frequency, collocations, stopwords, VADER
                   spaCy: entities, noun chunks, lemmas
                   ──► "Traveler phrasebook" + insights JSON shipped as static files
```

### Stage 0 — Offline corpus analytics (build time)
Mine a corpus of real hotel/travel reviews (see [04-dataset.md](04-dataset.md)) to find what travelers actually talk about:
- **NLTK** frequency distributions and bigram/trigram **collocations** (`front desk`, `walking distance`, `train station`, `air conditioning`) → candidate phrasebook entries.
- **NLTK VADER** → which topics are linked to complaints vs. praise (useful "phrases you'll need when something goes wrong").
- **spaCy** NER + noun chunks → top places, landmarks and amenities per city (Barcelona, Milan, Paris…).
- Output: `phrasebook.json`, `insights.json` served as static assets.

### Stage 1 — Pre-processing user input (runtime)
| Step | Library | Why it helps a traveler |
|---|---|---|
| Sentence split + word tokenize | NLTK (`sent_tokenize`, `word_tokenize`) | Translate long input one sentence at a time; better MT quality, show sentence-aligned output |
| Tone check | NLTK VADER (English only) | Flag "this may sound rude/angry" before the traveler shows it to a local |
| Named-entity protection | spaCy NER | Keep `Hotel Santa Maria Novella`, `La Rambla`, `Gare du Nord` from being translated literally (mask → translate → unmask) |
| Key phrases | spaCy noun chunks | Highlight "the nearest pharmacy", "a table for two" and link to the phrasebook |
| Normalization | spaCy lemmas (+ NLTK stopwords) | "booked/booking/books" → `book` for phrasebook lookup and caching |
| Sentence type | spaCy dependency parse | Detect questions/imperatives ("Where is…", "Bring me…") to offer polite-form variants and split long clauses |

### Stage 2 — Translation
OPUS-MT model for the selected pair (EN↔ES, EN↔IT, EN↔FR).

### Stage 3 — Post-processing
- Re-insert protected entities.
- For the **reverse direction (ES/IT/FR → EN)** run the spaCy pipeline for the *source* language (`es_core_news_sm`, `it_core_news_sm`, `fr_core_news_sm`) for NER/lemmas; run VADER on the **English output** (VADER is English-only — pivot through the translation).
- Show a "word breakdown" panel: tokens, lemmas, POS and entities of the source sentence — an educational feature for travelers learning the language.

## Who uses which library (summary)

| Capability | NLTK | spaCy |
|---|:-:|:-:|
| Sentence/word tokenization | **primary** | also available |
| Stopwords | **primary** (has ES/IT/FR/EN lists) | has lists too |
| Sentiment (VADER) | **primary** | — |
| Frequency, n-grams, collocations | **primary** | — |
| Named entities | — | **primary** |
| Noun chunks | — | **primary** (EN, ES, FR, IT*) |
| Lemmatization | WordNet (EN only) | **primary** (all 4 languages) |
| Dependency parsing | — | **primary** |

\* Noun-chunk support depends on the language's syntax iterator; verify for Italian in the target spaCy version (see [03-spacy.md](03-spacy.md)).

## Success criteria for the prototype
1. All six directions translate a phrase in < ~3 s on a warm request.
2. Named entities survive translation untouched.
3. Rude/negative English input is flagged by VADER.
4. A phrasebook page shows collocations/entities mined from real reviews.
5. Deployed at a public `*.netlify.app` URL, mobile-responsive.
