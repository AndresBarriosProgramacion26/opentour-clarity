"""Compare a draft with explicitly supplied or locally indexed sources.
No draft persistence. Only the selected public model name goes to the model hub.
"""
from functools import lru_cache
from itertools import islice
import re
import numpy as np

MODELS={
    'mini':'sentence-transformers/all-MiniLM-L6-v2',
    'mpnet':'sentence-transformers/all-mpnet-base-v2',
    'e5':'intfloat/multilingual-e5-large',
    'bge':'BAAI/bge-m3'
}
RERANKER='BAAI/bge-reranker-v2-m3'


def passages(text):
    """Bound long sentences and retain offsets in Python code points."""
    for match in re.finditer(r'[^.!?。！？।\n]+[.!?。！？।]*',text):
        pos,end=match.span()
        while pos<end:
            stop=min(pos+420,end)
            if stop<end:
                space=text.rfind(' ',pos+200,stop)
                if space>pos:
                    stop=space
            part=text[pos:stop]
            if len(part.strip())>=8:
                yield (pos+len(part)-len(part.lstrip()),part.strip())
            pos=stop


@lru_cache(maxsize=1)
def encoder(name):
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODELS[name],trust_remote_code=False,device='cpu',
                               model_kwargs={'weights_only':True} if name=='bge' else {'use_safetensors':True})


def embed(name,values,query):
    prefix=('query: ' if query else 'passage: ') if name=='e5' else ''
    return encoder(name).encode([prefix+x for x in values],batch_size=8,show_progress_bar=False,
                                convert_to_numpy=True,normalize_embeddings=True)


@lru_cache(maxsize=1)
def cross_encoder():
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
    tokenizer=AutoTokenizer.from_pretrained(RERANKER,trust_remote_code=False)
    model=AutoModelForSequenceClassification.from_pretrained(RERANKER,use_safetensors=True,trust_remote_code=False)
    return tokenizer,model.eval()


def cross(pairs):
    import torch
    tokenizer,model=cross_encoder()
    scores=[]
    with torch.inference_mode():
        for i in range(0,len(pairs),4):
            items=pairs[i:i+4]
            inputs=tokenizer([a for a,b in items],[b for a,b in items],padding=True,truncation=True,
                             max_length=512,return_tensors='pt')
            scores.extend(model(**inputs).logits.view(-1).float().sigmoid().tolist())
    return scores


def retrieve(db,data):
    model=data.get('model')
    text=data.get('text')
    refs=data.get('refs',[])
    if model not in MODELS or not isinstance(text,str) or not 8<=len(text.strip())<=30000:
        raise ValueError('Choose a model and enter 8–30,000 characters.')
    if not isinstance(refs,list) or len(refs)>100:
        raise ValueError('Use up to 100 reference texts.')
    queries=list(islice(passages(text),81))
    if not queries or len(queries)>80:
        raise ValueError('Use 1–80 draft passages of at least 8 characters. Check a section at a time.')
    def sources():
        for ref in refs:
            if not isinstance(ref,dict) or not isinstance(ref.get('text'),str):
                raise ValueError('Invalid source.')
            yield str(ref.get('name','Reference'))[:200],ref['text'],ref.get('url','')
        if data.get('library') is True:
            for row in db.execute('SELECT title,body,url FROM sources LEFT JOIN metadata USING(id) ORDER BY id'):
                yield row[0],row[1],row[2]
    candidates=[]
    for name,body,url in sources():
        for offset,part in passages(body):
            if len(candidates)>=1200:
                raise ValueError('Over 1,200 reference passages. Use a smaller collection.')
            candidates.append((name,part,offset,url if isinstance(url,str) and re.match(r'^https?://',url) else ''))
    if not candidates:
        raise ValueError('Add a reference with at least 8 characters or select a populated library.')
    try:
        a=embed(model,[p[1] for p in queries],True)
        b=embed(model,[p[1] for p in candidates],False)
        scores=a@b.T
        # Rank the best draft span for each reference passage before joint scoring.
        best=scores.argmax(axis=0)
        order=np.argsort(-scores.max(axis=0),kind='stable')[:20]
        rows=[]
        for i in order:
            name,source,offset,url=candidates[i]
            start,draft=queries[best[i]]
            rows.append(dict(name=name,url=url,draft=draft,source=source,offset=offset,start=start,
                             cosine=float(scores[best[i],i])))
        if data.get('rerank') is True:
            values=cross([(r['draft'],r['source']) for r in rows])
            for row,score in zip(rows,values,strict=True):
                row['relevance']=float(score)
            rows.sort(key=lambda r:-r['relevance'])
    except (ImportError,OSError,RuntimeError) as exc:
        raise ValueError('Install local/models.txt and allow the selected model to download, or use browser search.') from exc
    return dict(rows=rows[:10],model=MODELS[model],passages=len(candidates),queries=len(queries),
                reranker=RERANKER if data.get('rerank') is True else None)
