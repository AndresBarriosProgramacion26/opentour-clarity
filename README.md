![OpenTour Clarity — multilingual writing studio](docs/cover.svg)

[![Tests](https://github.com/venkata-sai-01/opentour-clarity/actions/workflows/test.yml/badge.svg)](https://github.com/venkata-sai-01/opentour-clarity/actions/workflows/test.yml)
[![License MIT](https://img.shields.io/badge/License-MIT-6244d8)](LICENSE)
[![Good first issues](https://img.shields.io/github/issues/venkata-sai-01/opentour-clarity/good%20first%20issue?color=087b6a)](https://github.com/venkata-sai-01/opentour-clarity/issues?q=is%3Aopen+label%3A%22good+first+issue%22)

**[Hosted demo](https://opentour-clarity.vercel.app)** · [Classroom setup](docs/CLASSROOM.md) · [Coach extension](docs/COACH.md) · [Local tools](docs/LOCAL.md) · [Contribute](CONTRIBUTING.md) · [Roadmap](ROADMAP.md) · [తెలుగు](docs/README.te.md) · [हिन्दी](docs/README.hi.md)

**[New workflow guide](docs/WORKFLOWS.md)** · [Review a manuscript](docs/WORKFLOWS.md#review-a-manuscript) · [Blind grading and reports](docs/WORKFLOWS.md#run-a-classroom) · [Current limits](docs/WORKFLOWS.md#limits-and-validation)

**Try the free browser demo** in English, తెలుగు or हिन्दी. Choose a sample, run the comparison and select **Find passages** to explore related wording. No account or payment is needed.

[Search models and setup](docs/SEARCH.md) · [Download the source ZIP](https://github.com/venkata-sai-01/opentour-clarity/archive/refs/heads/main.zip) · [Help improve language support](https://github.com/venkata-sai-01/opentour-clarity/issues)

The hosted demo runs the static editor. Python tools, model inference and classroom records run separately on your own computer or server.

Compare a draft with texts you have permission to use. Start with **Run demo**, inspect the shared words and check whether the passage needs attribution. The editor also records manual snapshots and lets you replay revisions.

| Tool | What runs today | Scope |
| --- | --- | --- |
| Similarity | Highlighted phrases, vocabulary and adjacent word pairs | 184 selectable language codes, 13 native-language example tests |
| English comparison | Browser Translator when available, or optional local M2M100 | 68 configured local input languages. Confirm the suggested language or select manually |
| Source library | SQLite full-text lookup by language, title and words | Import authorized web extracts, books, journal passages and papers |
| Related passages | Browser word search plus optional MiniLM, MPNet, E5 or BGE-M3 embeddings and BGE reranking | Local model installation required for semantic retrieval |\n| AI writing lab | Train and run separate experimental classifiers for nine languages, plus a separate English paraphrase task | Local setup and labeled data required. No pretrained detectors bundled |
| Draft coach | English grammar cues, four citation styles and configurable local coaching | Browser and Chrome side panel |
| Feedback | Paragraph comments, four-part rubric, recorded feedback and review exports | Microphone requires a secure context |
| Integrity review | PDF/DOCX flags, visible metadata, OCR import and style changes | Compare two samples privately, no cheating verdict |
| Classroom pilot | Receipts, extensions, anonymous multi-grader release, class matching, CSV and ZIP exports | Python service, separate from the static demo |

### Pick a starting point

- **Student** — open index.html or [build the side panel](docs/COACH.md) for use beside Google Docs or Word Online.
- **Instructor** — [start a local classroom](docs/CLASSROOM.md) and try three synthetic papers in separate browser profiles.
- **Researcher** — [set up the private library](docs/LOCAL.md) and evaluate your own labeled classifiers.

### Read a report

1. Open **index.html** in a recent browser or use the hosted studio. Paste a draft, select its language and add TXT or Markdown sources. Separate pasted references with a line containing three hyphens.
2. Choose a phrase length from 3 to 20 words. Exclude the bibliography from its heading to the end or exclude paired double quotes, guillemets or Japanese corner quotes. In translation mode, supply English references.
3. Check similarity. Each eligible draft word covered by one or more matching phrases counts once. For example, five shared words out of eight give 62.5%. The per-source vocabulary and pair scores use Jaccard overlap. They do not add to the main percentage.
4. Follow numbered highlights to the corresponding source and inspect the excerpt. External links appear when supplied. Review context. Translation scores and highlights describe the English rendering. Exported JSON includes text and feedback. Save drafts before leaving the page.

### What the numbers mean

The test suite exercises every locale with a shared Latin fixture and separately checks short examples in 13 languages. Browser language data can fall back to default segmentation. Neither set establishes accuracy across all languages. See [test cases](tests/languages.js).

OpenTour is independent of Turnitin. It has no access to private paper archives, no automatic web crawl and no claim of equivalent coverage. Common phrases, quotations and translation choices can affect matches. Never use similarity or classifier outputs alone for academic decisions.

### Build and test

The static app requires no build for end users. Use Node 24 to regenerate the source metric component after editing TypeScript.

```sh
node tools/build.mjs
node test.js
node tests/languages.js
node tests/studio.js
node tests/features.js
python tools/extension.py
python -m pip install -r local/requirements.txt -r classroom/requirements.txt
python tests/local_test.py
python tests/http_test.py
python tests/workflows_test.py\npython tests/privacy_test.py\npython tests/retrieval_test.py
```

The optional browser test needs Playwright, Chromium and a free local port 8787.

```sh
python -m pip install playwright
python -m playwright install --only-shell chromium
python tests/browser_test.py
```

[Browse issues](https://github.com/venkata-sai-01/opentour-clarity/issues) · [Meet contributors](https://github.com/venkata-sai-01/opentour-clarity/graphs/contributors) · [Code of conduct](CODE_OF_CONDUCT.md)

MIT for this project's source. Third-party models and imported data retain their own terms.
