// Every link the project relies on. Plain anchors only; the Resources page never fetches these URLs.
const REPO = "https://github.com/Digitalbuilder2026/NLPFinal2026";
const DIRS = ["en-es", "es-en", "en-it", "it-en", "en-fr", "fr-en"];

export const resources = [
  {
    group: "Project and step-by-step guide",
    items: [
      { title: "GitHub repository", url: REPO, note: "Source code for the whole project." },
      { title: "Step-by-step guide (README)", url: `${REPO}#readme`, note: "Local build and Netlify deploy steps." },
      { title: "Project docs folder", url: `${REPO}/tree/main/docs`, note: "Research notes and the architecture documents." },
      { title: "Architecture (doc 07)", url: `${REPO}/blob/main/docs/07-all-netlify-exam-architecture.md`, note: "The binding all-Netlify architecture." },
      { title: "Build plan (doc 08)", url: `${REPO}/blob/main/docs/08-build-plan.md`, note: "Task board, interfaces and decisions." },
    ],
  },
  {
    group: "NLTK",
    items: [
      { title: "NLTK home", url: "https://www.nltk.org/", note: "Natural Language Toolkit." },
      { title: "nltk.tokenize", url: "https://www.nltk.org/api/nltk.tokenize.html", note: "Sentence and word tokenizers (punkt)." },
      { title: "VADER sentiment", url: "https://www.nltk.org/api/nltk.sentiment.vader.html", note: "Compound score behind the tone warning." },
      { title: "Collocations how-to", url: "https://www.nltk.org/howto/collocations.html", note: "Association measures for key phrases." },
      { title: "BLEU score", url: "https://www.nltk.org/api/nltk.translate.bleu_score.html", note: "Translation quality metric." },
      { title: "NLTK data", url: "https://www.nltk.org/data.html", note: "Corpora and models such as punkt and stopwords." },
    ],
  },
  {
    group: "spaCy",
    items: [
      { title: "spaCy usage", url: "https://spacy.io/usage", note: "Installation and getting started." },
      { title: "EntityRuler", url: "https://spacy.io/api/entityruler", note: "Rule-based hotel brands, landmarks and transport." },
      { title: "Linguistic features", url: "https://spacy.io/usage/linguistic-features", note: "Noun chunks, dependency parsing, lemmas." },
      { title: "displaCy visualizers", url: "https://spacy.io/usage/visualizers", note: "Source of the dependency parse SVGs." },
      { title: "en_core_web_sm model card", url: "https://spacy.io/models/en#en_core_web_sm", note: "English pipeline." },
      { title: "es_core_news_sm model card", url: "https://spacy.io/models/es#es_core_news_sm", note: "Spanish pipeline." },
      { title: "it_core_news_sm model card", url: "https://spacy.io/models/it#it_core_news_sm", note: "Italian pipeline." },
      { title: "fr_core_news_sm model card", url: "https://spacy.io/models/fr#fr_core_news_sm", note: "French pipeline." },
      { title: "spaCy model releases", url: "https://github.com/explosion/spacy-models/releases", note: "Pinned model wheels." },
    ],
  },
  {
    group: "Browser runtime",
    items: [
      { title: "Pyodide documentation", url: "https://pyodide.org/en/stable/", note: "Python (and NLTK) in the browser." },
      { title: "Pyodide: loading packages", url: "https://pyodide.org/en/stable/usage/loading-packages.html", note: "How nltk is loaded." },
      { title: "Pyodide: downloading and deploying", url: "https://pyodide.org/en/stable/usage/downloading-and-deploying.html", note: "Self-hosting the runtime." },
      { title: "Transformers.js", url: "https://huggingface.co/docs/transformers.js/index", note: "Translation pipeline in the browser." },
      { title: "Transformers.js env API", url: "https://huggingface.co/docs/transformers.js/api/env", note: "localModelPath, allowRemoteModels, wasmPaths." },
      { title: "ONNX Runtime Web", url: "https://onnxruntime.ai/docs/tutorials/web/", note: "WebAssembly backend that runs the models." },
      { title: "Vite guide", url: "https://vite.dev/guide/", note: "Build tool for this app." },
      { title: "Vite: Web Workers", url: "https://vite.dev/guide/features.html#web-workers", note: "How the two workers are bundled." },
    ],
  },
  {
    group: "Translation models",
    items: [
      { title: "MarianMT in Transformers", url: "https://huggingface.co/docs/transformers/model_doc/marian", note: "Model architecture used at build time." },
      { title: "OPUS-MT project", url: "https://github.com/Helsinki-NLP/Opus-MT", note: "Helsinki-NLP translation models." },
      ...DIRS.map((d) => ({ title: `Helsinki-NLP/opus-mt-${d}`, url: `https://huggingface.co/Helsinki-NLP/opus-mt-${d}`, note: "Original model card (build-time MT)." })),
      ...DIRS.map((d) => ({ title: `Xenova/opus-mt-${d}`, url: `https://huggingface.co/Xenova/opus-mt-${d}`, note: "ONNX port served from this site." })),
    ],
  },
  {
    group: "Build-time Python",
    items: [
      { title: "huggingface_hub: download files", url: "https://huggingface.co/docs/huggingface_hub/guides/download", note: "How the build fetches datasets and models." },
      { title: "pandas", url: "https://pandas.pydata.org/docs/", note: "Data handling." },
      { title: "pandas read_parquet", url: "https://pandas.pydata.org/docs/reference/api/pandas.read_parquet.html", note: "Loads the review corpus." },
      { title: "scikit-learn: model evaluation", url: "https://scikit-learn.org/stable/modules/model_evaluation.html", note: "Accuracy, F1, confusion matrix." },
      { title: "PyTorch: install (CPU)", url: "https://pytorch.org/get-started/locally/", note: "CPU-only torch for MarianMT at build time." },
    ],
  },
  {
    group: "Netlify",
    items: [
      { title: "File-based configuration (netlify.toml)", url: "https://docs.netlify.com/build/configure-builds/file-based-configuration/", note: "Build command, publish directory, headers." },
      { title: "Build image software", url: "https://docs.netlify.com/build/configure-builds/available-software-at-build-time/", note: "Which Python and Node are available." },
      { title: "Manage dependencies", url: "https://docs.netlify.com/build/configure-builds/manage-dependencies/", note: "Python and Node versions, dependency install." },
      { title: "Environment variables", url: "https://docs.netlify.com/build/environment-variables/overview/", note: "Where HF_TOKEN lives (build only)." },
      { title: "Custom headers", url: "https://docs.netlify.com/manage/routing/headers/", note: "Long-lived cache headers for models and runtimes." },
      { title: "Build plugins", url: "https://docs.netlify.com/build/build-plugins/", note: "Build cache between deploys." },
    ],
  },
  {
    group: "Testing",
    items: [
      { title: "Playwright", url: "https://playwright.dev/docs/intro", note: "End-to-end tests." },
      { title: "Playwright: network", url: "https://playwright.dev/docs/network", note: "Used for the no-outside-requests audit." },
      { title: "pytest", url: "https://docs.pytest.org/en/stable/", note: "Build-script and contract tests." },
      { title: "JSON Schema 2020-12", url: "https://json-schema.org/draft/2020-12", note: "Validates every data file." },
    ],
  },
  {
    group: "Datasets",
    items: [
      { title: "515K Hotel Reviews in Europe (Hugging Face)", url: "https://huggingface.co/datasets/Dricz/515k-Hotel-Reviews-In-Europe", note: "Review corpus used at build time." },
      { title: "515K Hotel Reviews in Europe (Kaggle original)", url: "https://www.kaggle.com/datasets/jiashenliu/515k-hotel-reviews-data-in-europe", note: "Original source." },
      { title: "Tatoeba downloads", url: "https://tatoeba.org/en/downloads", note: "Sentence pairs for BLEU." },
      { title: "Tatoeba MT (Hugging Face)", url: "https://huggingface.co/datasets/Helsinki-NLP/tatoeba_mt", note: "Translation test sets." },
    ],
  },
];
