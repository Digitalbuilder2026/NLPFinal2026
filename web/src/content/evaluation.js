// Evaluation page copy (owner: evaluation-analyst). Plain text only; every NUMBER shown on the
// Evaluation page comes from /data/eval.json (written by scripts/evaluate.py), never from this file.
// Shapes (docs/08-build-plan.md section 2.1): method: string[], limitations: string[],
// credits: [{ name, role, license, url }].

export const method = [
  "What we test. Four small experiments, all run during the Netlify build by scripts/evaluate.py. They check the translator itself (E1), the NLTK sentiment tool behind the tone warning (E2), the value of protecting names during translation (E3) and how many real place and hotel names our spaCy-built gazetteer knows (E4). The results file records the exact model versions and the git commit.",
  "E1, translation quality. Each of the six directions translates a fixed test set and is compared with human reference translations. BLEU (bilingual evaluation understudy) counts how many words and word sequences of up to four words the machine output shares with the reference, on a 0 to 100 scale; higher is better. chrF does the same with character sequences, so it gives partial credit for near misses such as a different word ending. Both are computed with NLTK over the whole test set (corpus level), not averaged per sentence. The test set is the Tatoeba collection of everyday sentences when the build has access to it, plus our own hand-written traveler sentences (hotel, transport, food, directions, problems); without access, only the traveler sentences are used and a note says so.",
  "E2, sentiment (VADER). VADER is a rule-based English sentiment lexicon in NLTK. Its compound score runs from -1 (very negative) to +1 (very positive); we call a text positive at 0.05 or above and negative at -0.05 or below, the thresholds recommended by its authors. We check it against hotel reviews whose labels we already know. Segment level: a balanced sample of review fields the guest wrote in the 'liked' box (gold positive) or the 'disliked' box (gold negative). Review level: the whole review against a label derived from the guest's 0 to 10 score (negative, neutral or positive bands). We report accuracy, macro-F1 (the average F1 over classes, so a large class cannot hide a weak one) and a confusion matrix whose rows are the true labels and columns the predicted ones.",
  "E3, entity-masking ablation. An ablation switches off one component and measures the difference. Here the same entity-bearing traveler sentences are translated twice with the same model: (A) as they are, and (B) with names from the gazetteer replaced by placeholders such as XENT0X that are put back after translation, exactly as the Translate page does. If the model loses or duplicates a placeholder, the app falls back to the plain translation. We measure how often the expected name appears in the output, how often placeholders survive, how often the fallback is needed, and BLEU for both conditions.",
  "E4, gazetteer coverage. The gazetteer is the list of protected names that spaCy built from the review sample: statistical named-entity recognition (NER), hotel names from the dataset, and an EntityRuler with a hand-made list of hotel brands, landmarks and stations. We count how many of the hand-labelled English names in our traveler sentences are in the gazetteer, with all entries and with the statistical NER and dataset entries only, which shows how much the hand-made patterns add.",
];

export const limitations = [
  "VADER only understands English. For Spanish, Italian and French input the app scores the English translation (a pivot), so translation errors can change the tone result.",
  "The spaCy models are the small (sm) versions, chosen to keep the build fast; their named-entity recognition misses or mislabels some names, especially in Italian and French text.",
  "The gazetteer only protects names it has seen in the review sample or in our hand-made list. A landmark or hotel that is not there is translated like ordinary text and may be changed.",
  "Masking copies the original spelling of a name into the translation. That is right for most hotel and station names, but wrong when the target language has its own name (Eiffel Tower becomes Torre Eiffel in Spanish and Italian), so masking can lower the entity score for such names.",
  "OPUS-MT models were trained on the OPUS collection, which can include Tatoeba sentences, so Tatoeba BLEU may be optimistic. Our traveler sentences avoid this, but their reference translations were written by the project team and give only one acceptable wording each, so BLEU penalises other correct translations.",
  "BLEU and chrF are computed with NLTK and its tokenizer, so they are not directly comparable with the sacreBLEU numbers on the model cards. The test sets are small (a few dozen to a few hundred sentences per direction), so differences of a few BLEU points are not meaningful.",
  "The scores come from the PyTorch Helsinki-NLP models run at build time. The browser runs 8-bit quantized ONNX copies of the same models, whose translations can differ slightly.",
  "The hotel reviews are in English, so the Spanish, Italian and French word lists (lemmas) come only from the phrasebook and test sentences and are small; words outside them are shown as not in the lexicon.",
  "Review labels come from the reviewers' boxes and scores, which are noisy: people write praise in the 'disliked' box, mix praise and complaints, or give a middling score to a positive text.",
];

export const credits = [
  { name: "NLTK", role: "Tokenization, stopwords, VADER sentiment, frequency and collocations, BLEU and chrF", license: "Apache-2.0", url: "https://www.nltk.org/" },
  { name: "VADER sentiment lexicon (Hutto and Gilbert, 2014)", role: "Lexicon used by NLTK's SentimentIntensityAnalyzer", license: "MIT", url: "https://github.com/cjhutto/vaderSentiment" },
  { name: "spaCy", role: "Build-time NER, EntityRuler, lemmas, noun chunks, dependency parses, displaCy", license: "MIT", url: "https://spacy.io/" },
  { name: "en_core_web_sm 3.8.0", role: "English spaCy pipeline", license: "MIT", url: "https://spacy.io/models/en#en_core_web_sm" },
  { name: "es_core_news_sm 3.8.0", role: "Spanish spaCy pipeline", license: "GNU GPL 3.0", url: "https://spacy.io/models/es#es_core_news_sm" },
  { name: "it_core_news_sm 3.8.0", role: "Italian spaCy pipeline", license: "CC BY-NC-SA 3.0 (non-commercial)", url: "https://spacy.io/models/it#it_core_news_sm" },
  { name: "fr_core_news_sm 3.8.0", role: "French spaCy pipeline", license: "LGPL-LR", url: "https://spacy.io/models/fr#fr_core_news_sm" },
  { name: "OPUS-MT (Helsinki-NLP/opus-mt-*, MarianMT; Tiedemann and Thottingal, 2020)", role: "Translation models for the six directions (build-time evaluation and phrasebook)", license: "Apache-2.0", url: "https://huggingface.co/Helsinki-NLP/opus-mt-en-es" },
  { name: "Xenova/opus-mt-* ONNX ports", role: "Quantized ONNX copies of OPUS-MT served from /models/ for in-browser translation", license: "Apache-2.0 (inherited from the Helsinki-NLP base models; the ports carry no separate license tag)", url: "https://huggingface.co/Xenova/opus-mt-en-es" },
  { name: "Hugging Face Transformers (MarianMT)", role: "Runs OPUS-MT in Python during the build", license: "Apache-2.0", url: "https://huggingface.co/docs/transformers/model_doc/marian" },
  { name: "Transformers.js", role: "Runs the translation models in the browser", license: "Apache-2.0", url: "https://huggingface.co/docs/transformers.js" },
  { name: "ONNX Runtime Web", role: "WebAssembly inference engine used by Transformers.js, self-hosted in /ort/", license: "MIT", url: "https://onnxruntime.ai/" },
  { name: "Pyodide", role: "Python and NLTK in the browser (Web Worker), self-hosted in /pyodide/", license: "MPL-2.0", url: "https://pyodide.org/" },
  { name: "Vite", role: "Front-end build tool", license: "MIT", url: "https://vite.dev/" },
  { name: "515K Hotel Reviews Data in Europe (Hugging Face mirror Dricz/515k-Hotel-Reviews-In-Europe)", role: "Review sample for the gazetteer, phrasebook mining, Insights and the VADER evaluation", license: "Apache-2.0 as tagged on the Hugging Face card; original Kaggle dataset by Jiashen Liu listed as CC0 (Public Domain)", url: "https://huggingface.co/datasets/Dricz/515k-Hotel-Reviews-In-Europe" },
  { name: "Tatoeba (via Helsinki-NLP/tatoeba_mt)", role: "Sentence pairs for the BLEU test when available", license: "CC BY 2.0 FR", url: "https://tatoeba.org/en/downloads" },
  { name: "scikit-learn", role: "Accuracy, F1 and confusion matrix for the VADER evaluation (build time)", license: "BSD-3-Clause", url: "https://scikit-learn.org/" },
  { name: "pandas", role: "Loading and cleaning the review data (build time)", license: "BSD-3-Clause", url: "https://pandas.pydata.org/" },
  { name: "Traveler test sentences (scripts/eval/traveler_pairs.json)", role: "Hand-written EN/ES/IT/FR test sentences with gold entity names", license: "Written by the project team for this course", url: "https://github.com/Digitalbuilder2026/NLPFinal2026/blob/main/scripts/eval/traveler_pairs.json" },
];
