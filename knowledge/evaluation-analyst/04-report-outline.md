# Exam report outline

**Sources (official docs, retrieved Dec 2026):**
- docs/README.md
- docs/07-all-netlify-exam-architecture.md

1. Abstract (150 words)
2. Problem and users (English-speaking travelers; 6 directions; text only)
3. Architecture (doc 07 diagram; why All-Netlify; build vs. runtime split)
4. NLTK in the app (tokenization, stopwords, VADER, FreqDist/collocations, BLEU), with screenshots
5. spaCy in the app (NER/gazetteer, EntityRuler, lemmas, noun chunks, dependency parses, displaCy)
6. Translation (OPUS-MT, Transformers.js, masking)
7. Data (515K reviews sample, Tatoeba; licenses)
8. Experiments E1–E4 with tables/figures from `eval.json`
9. Limitations (VADER English-only and pivot; gazetteer coverage; Tatoeba contamination; `sm` model accuracy; first-load time)
10. Conclusion and future work (Android/offline, live spaCy)
11. Credits and licenses; references
- Every number traces to `eval.json` and a commit hash.
