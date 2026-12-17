# Search for related passages

Try the [public checker](https://opentour-clarity.vercel.app/) with English, Telugu or Hindi. Click **Run demo** and inspect the exact match. Use **Find passages** to compare whole sentences. Reorder a few words to see the difference between these methods.

| Method | What you see | Where it runs |
| --- | --- | --- |
| Check similarity | Share of eligible draft words matched in exact phrases | Browser, with optional local source lookup or translation |
| Browser related passages | Cosine similarity between sets of words, weighted by how uncommon they are in the supplied passages | Browser, no downloads |
| Local multilingual retrieval | Ranked pairs using dense sentence vectors, including across languages | Python on your computer |
| Optional reranker | A second model reads each pair together and changes the order of results | Python on your computer |
| AI writing lab | Separate writing classifier signals | Python, with appropriate weights and labels |

A rank is a lead for manual review. A result may be unrelated even if ranked first. No related-passage score changes the exact-match percentage. The related search covers whole passages before exclusions. In the browser a pair needs at least two distinct shared words. The model search returns the nearest candidates even when similarity is weak.

## Install optional models

Use a new Python 3.12 virtual environment. From the repository root, run the following commands with that environment active.

```sh
python -m pip install -r local/models.txt
python local/server.py local/sample.json
python local/server.py
```

Open http://127.0.0.1:8765 and add your reference passages. The first model search requests weights from Hugging Face. Allow several GB of disk and memory for larger models. Start with MiniLM on a modest laptop. Phone users can run the browser checker without Python.

| Menu selection | Model | Suggested experiment |
| --- | --- | --- |
| MiniLM | [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) | Reword a short English paragraph |
| MPNet | [all-mpnet-base-v2](https://huggingface.co/sentence-transformers/all-mpnet-base-v2) | Compare two English paraphrases |
| Multilingual E5 | [multilingual-e5-large](https://huggingface.co/intfloat/multilingual-e5-large) | Search a Telugu reference with an English draft. The app adds the query and passage prefixes. |
| BGE-M3 | [bge-m3](https://huggingface.co/BAAI/bge-m3) | Compare passages across languages using dense embeddings |
| Rerank | [bge-reranker-v2-m3](https://huggingface.co/BAAI/bge-reranker-v2-m3) | Compare the order before and after joint scoring |

To try a cross-language search, select E5 or BGE, paste “Growing plants helps keep the air around us clean.” into the draft and enable the private library. Look for the Telugu example in the sample collection. Check the meaning with a fluent reader. Corpus quality, topic, document length and language affect retrieval. No language accuracy guarantee is implied.

The server splits passages at sentence boundaries and at 420 characters. It accepts up to 80 draft passages and 1,200 reference passages. Very short fragments are skipped. Model tokenizers may truncate text further. Every selected reference is encoded in memory, including library records across languages when enabled. The best draft match per reference passage enters a shortlist of up to 20 pairs. The optional reranker uses a sigmoid-transformed relevance logit. Up to 10 results are shown. No draft vectors are written to SQLite. This approach targets small, authorized collections.

## Bring a fine-tuned writing classifier

An administrator can put a trusted, complete Hugging Face sequence-classification checkpoint in `~/.opentour-clarity/classifiers/en/` or `en-paraphrase/`. Other writing tasks use the language code in place of en. Include tokenizer files, config.json and a single model.safetensors. A fine-tuned DeBERTa classifier can use this interface. Bare pretrained weights and unspecified LABEL_0 labels are insufficient.

Configure exactly two labels in id2label, HUMAN and AI for writing, or HUMAN and AI_PARAPHRASE for the English paraphrase task. Never relabel an unknown model to bypass validation. Training data, label meanings, language support, held-out performance and rights must be verified independently. The app disables remote code and loads custom checkpoints from local files. Choose **Use a locally fine-tuned transformer** in the AI writing lab.

The included tests use synthetic vectors and simulated ranking. They check selection and ordering without downloading models. There is no measured accuracy claim for deployed models, current AI systems, humanizers or student authorship.
