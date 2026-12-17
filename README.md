# OpenTour Clarity

An independent academic integrity and writing workspace.

[Live demo](https://opentour-clarity.vercel.app) | [Contribute](CONTRIBUTING.md) | [Roadmap](ROADMAP.md)

The current prototype compares supplied reference texts using exact phrases, vocabulary and bigrams, with writing revision playback. It is not affiliated with Turnitin and does not search its proprietary corpus.

## Development
Serve the application source using a static web server. Run `node test.js` with Node 22 or newer. No package installation is needed.

## Community
We welcome accessibility, multilingual testing, documentation and algorithm improvements. See the contributor guidelines and code of conduct.

License: MIT. Preserve third-party license notices.

## Try a comparison

Open index.html, paste a draft and add reference text or TXT and Markdown files. Separate pasted sources with a line containing three hyphens. Select 3, 5 or 8 words and choose **Check similarity**. The score counts each eligible matching word once across sources. Vocabulary and word-pair percentages measure Jaccard overlap independently.

The browser keeps drafts in memory. Exported JSON includes the draft and feedback. Avoid sharing reports publicly. Automatic translation, web search and AI detection are outside this build. Word boundaries can be unreliable for languages without spaces.

[Telugu](docs/README.te.md) · [Hindi](docs/README.hi.md) · [Code of conduct](CODE_OF_CONDUCT.md)
