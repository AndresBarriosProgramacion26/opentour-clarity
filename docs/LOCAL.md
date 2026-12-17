# Private tools on your computer

Open a terminal at the repository root. Use Python 3.11 or 3.12 with SQLite FTS5. Commands use python, which can be replaced by py on Windows. A project virtual environment is recommended.

## Library

```sh
python local/server.py local/sample.json
python local/server.py
```

Visit http://127.0.0.1:8765 and select English. Search for “shade” in the local library and add the example to a comparison. Stop with Ctrl+C. The single-user server binds to loopback and checks the exact host and POST origin. Run it only on a trusted device. Records live unencrypted in ~/.opentour-clarity/library.db. Deleting that file with the server stopped resets the library.

Import a JSON array following [sample.json](../local/sample.json). Use one authorized passage per record, up to 250,000 characters. Fields are lang, kind (web, book, journal or paper), title, body and optional url. Reimporting the same language, kind and title replaces that record. Lookup uses the first eight search terms and returns up to eight results. FTS word boundaries differ from browser segmentation, especially for unspaced scripts.

Optional conversion commands in a shell with redirection support (on Windows use cmd.exe). Java 17+ JDK extracts text from saved HTML. Inspect the output for navigation and other noise. PHP 8.1+ converts UTF-8 CSV with the header lang,kind,title,body to JSON.

```sh
java tools/ExtractPage.java page.html page.txt
php tools/corpus.php < sources.csv > sources.json
python local/server.py sources.json
```

Keep documents, training data and outputs outside your repository. Never publish personal student data.

## Translation

Browser translation availability depends on the device and language pair. For local fallback, install dependencies with the server stopped and restart it.

```sh
python -m pip install -r local/translation.txt
python local/server.py
```

Use Suggest language with browser language detection or the optional local langdetect package. Short or mixed drafts may be misidentified. Choose a non-English draft language and Translate draft to English. The Python path downloads [M2M100](https://huggingface.co/facebook/m2m100_418M) at first use and needs several GB of memory and disk. It runs locally, accepts up to 10,000 characters and may split sentences. See [configured codes](../languages.js). Telugu supports direct comparison but is outside this local translation list. Translation errors and missing quote marks can change the result. No automated translation-quality benchmark has been run.

## Experimental AI writing lab

English, Spanish, Japanese, Arabic, German, Dutch, Turkish, French and Greek each use an independent model. No default weights or student papers are provided. Install dependencies and prepare one JSON array per language and task. Each record must have these fields.

```json
{"lang":"en","split":"train","group":"author-or-prompt-family","label":0,"text":"Replace with at least 400 characters of consented text."}
```

Use split train or test. Use 0 for documented human writing and 1 for documented generated writing. For the separate English paraphrase task, use human revisions vs confirmed machine paraphrases of comparable sources. Keep related authors, prompts and source families in the same group and split. Match topic, genre and proficiency. Minimum 20 examples per class per split is a software guard, far below evidence of generalization.

```sh
python -m pip install -r local/requirements.txt
python local/train.py en private/english.json
python local/train.py en private/paraphrases.json --paraphrase
python local/server.py
```

Change en to es, ja, ar, de, nl, tr, fr or el for other writing models. Use a draft of 400–50,000 characters and select the correct model language. The new weights replace the matching JSON in ~/.opentour-clarity on successful training. Artifacts include character fragments and must remain private.

The model uses character TF-IDF and logistic regression. Training prints a confusion matrix (true classes in rows) and balanced accuracy on the supplied test split. The 0–1 output is uncalibrated. Synthetic pipeline tests do not measure authorship accuracy. Evaluate on independent, representative samples before research use. Topic leakage, editing and language background can cause false positives. No bypass detection or disciplinary use.

## Matching, metadata and coaching

Install local/requirements.txt with pip before parsing documents. Back up existing library.db before the first run. Older source tables migrate to include books. The optional scan selects up to 24 candidates from the current language using up to 160 sampled word pairs. Then the browser performs exact matching. This can miss sources, especially for scripts without spaces. A blank result does not establish originality.

In **Find published sources**, send a short, non-sensitive query to Europe PMC, Google Books or English Wikipedia. Select individual results to add them. Only abstract, description or introduction excerpts of at most 18,000 characters are compared. Availability, rights, quotas and key requirements depend on the provider. A linked excerpt adds the passage you supply without retrieving arbitrary URLs.

For metadata, select previous and current trusted documents under Draft coach. The local server reads DOCX paragraphs and text-based PDFs, up to 4 MB and 80 PDF pages. Scanned pages, tables and complex layouts can lose content. A change of 35% in mean sentence length or mean word length is a descriptive prompt only. File timestamps and author fields can change during export. Do not use these checks to infer identity or contract cheating.

To request optional guided revision questions, run Ollama locally with qwen2.5:3b installed. Press Ask local coach to send up to 8,000 characters to the local model. Review its suggestions critically. No cloud model is configured.

The AI lab blends scores from overlapping windows of up to 800 characters with steps of at most 400. A character contributes once when at least one window is evaluable. The threshold is 0.5 on its mean score. Sentence scores average evaluated character scores within punctuation-delimited spans. For the custom classifier, windows need at least 30 recognized features. Scores are uncalibrated and unsuitable for academic decisions.

### Optional research models

For a separate, historical English GPT-2 experiment, install torch, transformers and safetensors in the private environment and select the optional baseline. This downloads [RoBERTa base OpenAI detector](https://huggingface.co/openai-community/roberta-base-openai-detector) on first use. Use 400–12,000 characters. Windows above 512 tokens are skipped. This path uses the checkpoint’s Fake label and has no local benchmark. It provides no reliable basis for identifying current models or paraphrasing. The English paraphrase option uses a separate trained JSON classifier.

For image and WAV transcription, classroom data handling and file limits, see [the workflow guide](WORKFLOWS.md). Model dependencies and downloads are optional. Keep private files out of Git.
