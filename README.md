![OpenTour Clarity — multilingual writing studio](docs/cover.svg)

[![Tests](https://github.com/venkata-sai-01/opentour-clarity/actions/workflows/test.yml/badge.svg)](https://github.com/venkata-sai-01/opentour-clarity/actions/workflows/test.yml)
[![License MIT](https://img.shields.io/badge/License-MIT-6244d8)](LICENSE)
[![Good first issues](https://img.shields.io/github/issues/venkata-sai-01/opentour-clarity/good%20first%20issue?color=087b6a)](https://github.com/venkata-sai-01/opentour-clarity/issues?q=is%3Aopen+label%3A%22good+first+issue%22)

**[Open the studio](https://opentour-clarity.vercel.app)** · [Local tools](docs/LOCAL.md) · [Contribute](CONTRIBUTING.md) · [Roadmap](ROADMAP.md) · [తెలుగు](docs/README.te.md) · [हिन्दी](docs/README.hi.md)

Compare a draft with texts you have permission to use. Start with **Try an example**, inspect the shared words and check whether the passage needs attribution. The editor also records manual snapshots and lets you replay revisions.

| Tool | What runs today | Scope |
| --- | --- | --- |
| Similarity | Highlighted phrases, vocabulary and adjacent word pairs | 184 selectable language codes, 13 native-language example tests |
| English comparison | Browser Translator when available, or optional local M2M100 | 68 configured local input languages. Confirm the suggested language or select manually |
| Source library | SQLite full-text lookup by language, title and words | Import authorized web extracts, journal passages and papers |
| AI writing lab | Train and run separate experimental classifiers for nine languages, plus a separate English paraphrase task | Local setup and labeled data required. No pretrained detectors bundled |

### Read a report

1. Open **index.html** in a recent browser or use the hosted studio. Paste a draft, select its language and add TXT or Markdown sources. Separate pasted references with a line containing three hyphens.
2. Choose a phrase length and optionally exclude paired double quotes, guillemets or Japanese corner quotes. In translation mode, supply English references.
3. Check similarity. Each eligible draft word covered by one or more matching phrases counts once. For example, five shared words out of eight give 62.5%. The per-source vocabulary and pair scores use Jaccard overlap. They do not add to the main percentage.
4. Review context. Translation scores and highlights describe the English rendering. Exported JSON includes text and feedback. Save drafts before leaving the page.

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
python -m pip install -r local/requirements.txt
python tests/local_test.py
```

[Browse issues](https://github.com/venkata-sai-01/opentour-clarity/issues) · [Meet contributors](https://github.com/venkata-sai-01/opentour-clarity/graphs/contributors) · [Code of conduct](CODE_OF_CONDUCT.md)

MIT for this project's source. Third-party models and imported data retain their own terms.
