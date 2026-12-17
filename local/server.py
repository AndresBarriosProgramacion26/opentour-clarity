"""Loopback-only Clarity workspace. Never publish the private data directory."""
import extra
import json, re, sqlite3, sys
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from functools import lru_cache
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
DATA = Path.home()/'.opentour-clarity'
PUBLIC = {'index.html','app.js','writing.js','style.css','checker.js','languages.js','metric.js','review.js','workspace.js','discovery.js','coach.js'}
LANGS = 'en es ja ar de nl tr fr el'.split()


def connect(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    schema=(HERE/'schema.sql').read_text(encoding='utf8')
    old=db.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='sources'").fetchone()
    if old and "'book'" not in old[0]:
        # Preserve IDs already present in the independent FTS index.
        db.executescript("BEGIN IMMEDIATE; ALTER TABLE sources RENAME TO legacy_sources;"
                         +schema.split(';',1)[0]+"; INSERT INTO sources SELECT * FROM legacy_sources;"
                         "DROP TABLE legacy_sources; COMMIT;")
    db.executescript(schema)
    return db


def ingest(db, rows):
    with db:
        for r in rows:
            if not re.fullmatch('[a-z]{2}', r['lang']) or not 0 < len(r['body']) <= 250000:
                raise ValueError('Invalid language or source length')
            category=r['kind']
            if not isinstance(r.get('url',''),str) or (r.get('url') and not re.match(r'^https?://',r['url'])):
                raise ValueError('Expected a public HTTP or HTTPS URL')
            db.execute('''INSERT INTO sources(lang,kind,title,body) VALUES(:lang,:kind,:title,:body)
            ON CONFLICT(lang,kind,title) DO UPDATE SET body=excluded.body''', r)
            db.execute('''INSERT OR REPLACE INTO metadata SELECT id,:url,:category FROM sources
                       WHERE lang=:lang AND kind=:kind AND title=:title''',dict(r,url=r.get('url',''),category=category))


def search(db, lang, query):
    terms = ['"'+w.replace('"','""')+'"' for w in query.strip().split()[:8] if re.search(r'\w',w)]
    if not terms or len(query)>300:
        raise ValueError('Enter up to 300 characters.')
    result = db.execute('''SELECT s.*,m.url,m.category FROM lookup JOIN sources s ON s.id=lookup.rowid LEFT JOIN metadata m ON m.id=s.id
      WHERE lookup MATCH ? AND s.lang=? ORDER BY rank LIMIT 8''', (' OR '.join(terms),lang))
    return [dict(row) for row in result]


@lru_cache(maxsize=1)
def translator():
    from transformers import M2M100ForConditionalGeneration, M2M100Tokenizer
    model='facebook/m2m100_418M'
    return M2M100Tokenizer.from_pretrained(model), M2M100ForConditionalGeneration.from_pretrained(model).eval()


def translate(text,lang):
    if not re.fullmatch('[a-z]{2}',lang) or len(text)>10000:
        raise ValueError('Check the language or shorten the draft to 10,000 characters.')
    tok, model = translator()
    if lang not in tok.lang_code_to_id:
        raise ValueError('Unsupported translation language.')
    tok.src_lang=lang
    chunks = []
    def split(part):
        if len(tok.encode(part))<=240:
            chunks.append(part)
            return
        mid=len(part)//2
        cut=part.rfind(' ',mid//2,mid+1)
        cut=cut if cut>0 else mid
        split(part[:cut])
        split(part[cut:])
    split(text)
    output=[]
    for chunk in chunks:
        ids=model.generate(**tok(chunk,return_tensors='pt'),forced_bos_token_id=tok.get_lang_id('en'), max_new_tokens=512)
        if ids.shape[1]>=513:
            raise ValueError('Translation reached length limit. Use a shorter passage.')
        output.append(tok.decode(ids[0],skip_special_tokens=True))
    return ' '.join(output)


def model_name(lang,para):
    if lang not in LANGS or (para and lang!='en'):
        raise ValueError('Choose a supported model language.')
    return lang+('-paraphrase' if para else '')+'.json'


def classify(text,lang,para):
    path=DATA/model_name(lang,para)
    if not path.exists():
        raise ValueError('No trained local model. See the training instructions on GitHub.')
    if not 400<=len(text.strip())<=50000:
        raise ValueError('Use 400–50,000 characters.')
    import math
    from sklearn.feature_extraction.text import TfidfVectorizer
    m=json.loads(path.read_text(encoding='utf8'))
    v=TfidfVectorizer(analyzer='char',ngram_range=(3,5),vocabulary=m['vocab'])
    import numpy as np
    v.idf_=np.array(m['idf'])
    if len(text.strip())<400:
        raise ValueError('Too short.')
    x=v.transform([text])
    if x.nnz<30:
        raise ValueError('Too little vocabulary overlap with training data.')
    z=float((x @ np.array(m['coef']))[0])+m['bias']
    starts=windows(text)
    def scores():
        for i,row in zip(starts,v.transform([text[i:i+800] for i in starts])):
            if row.nnz>=30:
                raw=float((row @ np.array(m['coef']))[0])+m['bias']
                yield i,1/(1+math.exp(-max(-100,min(100,raw))))
    return combine(text,scores(),m['validation'],'AI paraphrase' if para else 'AI writing',
                   1/(1+math.exp(-max(-100,min(100,z)))))


def windows(text):
    remaining=max(0,len(text)-800)
    steps=(remaining+399)//400
    return [i*remaining//steps for i in range(steps+1)] if steps else [0]


@lru_cache(maxsize=1)
def detector():
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
    name='openai-community/roberta-base-openai-detector'
    tokenizer=AutoTokenizer.from_pretrained(name,trust_remote_code=False)
    model=AutoModelForSequenceClassification.from_pretrained(name,use_safetensors=True,trust_remote_code=False).eval()
    label=next((idx for idx,value in model.config.id2label.items() if value.lower()=='fake'),None)
    if label is None:
        raise ValueError('Unexpected detector labels')
    return tokenizer,model,label


@lru_cache(maxsize=1)
def fine_tuned(lang,para):
    """Use an explicitly labelled local classifier. Never load a bare base model."""
    name=model_name(lang,para).removesuffix('.json')
    folder=DATA/'classifiers'/name
    if not (folder/'model.safetensors').is_file():
        raise ValueError('Install a fine-tuned classifier under classifiers/'+name+' first.')
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
    kwargs=dict(local_files_only=True,trust_remote_code=False)
    tokenizer=AutoTokenizer.from_pretrained(folder,**kwargs)
    model,info=AutoModelForSequenceClassification.from_pretrained(folder,use_safetensors=True,output_loading_info=True,**kwargs)
    positive='AI_PARAPHRASE' if para else 'AI'
    labels=model.config.id2label
    if info['missing_keys'] or info['mismatched_keys'] or len(labels)!=2 or set(labels.values())!={'HUMAN',positive}:
        raise ValueError('Classifier weights or explicit HUMAN and '+positive+' labels missing.')
    return tokenizer,model.eval(),next(k for k,v in labels.items() if v==positive)


def baseline(text,lang,para,custom=False):
    if custom:
        model_name(lang,para)
        if not 400<=len(text.strip())<=12000:
            raise ValueError('Use 400–12,000 characters for the fine-tuned model.')
    elif lang!='en' or para or not 400<=len(text.strip())<=12000:
        raise ValueError('Choose English writing and use 400–12,000 characters for the GPT-2 baseline.')
    tokenizer,model,label=fine_tuned(lang,para) if custom else detector()
    import torch
    def scores():
        with torch.inference_mode():
            for i in windows(text):
                encoded=tokenizer(text[i:i+800],return_tensors='pt')
                if encoded['input_ids'].shape[1]<=512:
                    yield i,model(**encoded).logits.softmax(dim=-1)[0,label].item()
    title=('Local '+lang+(' AI paraphrase' if para else ' AI writing')) if custom else 'English GPT-2 research baseline'
    return combine(text,scores(),None,title,None)


def combine(text,scores,validation,label,score):
    import numpy as np
    weights=np.zeros(len(text))
    hits=np.zeros(len(text))
    for i,signal in scores:
        weights[i:i+800]+=signal
        hits[i:i+800]+=1
    valid=hits>0
    weights[valid]/=hits[valid]
    assessed=int(valid.sum())
    flagged=int((weights>=0.5).sum())
    sentences=[]
    for match in re.finditer(r'[^.!?。！？\n]+[.!?。！？]*',text):
        start,end=match.span()
        if not match.group().strip():
            continue
        vals=weights[start:end][valid[start:end]]
        sentences.append(dict(text=match.group().strip(),score=float(vals.mean()) if len(vals) else None))
    if not assessed:
        raise ValueError('No evaluable segments.')
    return dict(sentences=sentences,flagged=flagged/assessed,assessed=assessed,total=len(text),
                score=score,validation=validation,label=label)


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def send(self,data,kind='application/json',status=200):
        content=data if isinstance(data,bytes) else json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type',kind)
        self.send_header('Content-Length',str(len(content)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        import mimetypes
        name=urlsplit(self.path).path.lstrip('/') or 'index.html'
        if self.headers.get('Host')!='127.0.0.1:8765' or name not in PUBLIC:
            return self.send({},status=404)
        self.send((HERE.parent/name).read_bytes(),mimetypes.guess_type(name)[0]+'; charset=utf-8')

    def do_POST(self):
        if (self.headers.get('Host')!='127.0.0.1:8765' or self.headers.get('Origin')!='http://127.0.0.1:8765'
                or self.headers.get_content_type()!='application/json'):
            return self.send({},status=403)
        try:
            n=int(self.headers.get('Content-Length',0))
            if not 0<n<=(5500000 if self.path=='/api/extract' else 900000):
                raise ValueError('Invalid input size.')
            data=json.loads(self.rfile.read(n))
            if self.path=='/api/related':
                from retrieval import retrieve
                return self.send(retrieve(self.server.db,data))
            if self.path=='/api/discover':
                return self.send(extra.discovery(data['provider'],data['query']))
            if self.path=='/api/extract':
                return self.send(extra.extract(data['blob'],data['type']))
            if self.path=='/api/coach':
                return self.send(extra.coach(data['text'],data.get('mode','Questions'),data.get('level','Standard'),data.get('question',''),data.get('history')))
            lang=data['lang']
            if self.path=='/api/scan':
                return self.send(dict(rows=extra.candidates(self.server.db,lang,data['text'],data['n'])))
            if self.path=='/api/search':
                return self.send(dict(rows=search(self.server.db,lang,data['query'])))
            if self.path=='/api/classify':
                if data.get('custom'):
                    return self.send(baseline(data['text'],lang,data.get('paraphrase',False),custom=True))
                run=baseline if data.get('baseline') else classify
                return self.send(run(data['text'],lang,data.get('paraphrase',False)))
            if self.path=='/api/detect':
                from langdetect import detect, DetectorFactory
                DetectorFactory.seed=0
                return self.send(dict(lang=detect(data['text'][:4000]).split('-')[0]))
            if self.path=='/api/translate':
                return self.send(dict(text=translate(data['text'],lang)))
            self.send({},status=404)
        except ValueError as e:
            self.send(dict(error=str(e)[:180]),status=400)
        except Exception:
            self.send(dict(error='Local operation failed. Check input, dependencies and model files.'),status=503)


if __name__=='__main__':
    DATA.mkdir(mode=0o700,exist_ok=True)
    db=connect(DATA/'library.db')
    if len(sys.argv)==2:
        ingest(db,json.loads(Path(sys.argv[1]).read_text(encoding='utf8')))
        print('Library updated')
    else:
        server=HTTPServer(('127.0.0.1',8765),Handler)
        server.db=db
        print('Open http://127.0.0.1:8765',flush=True)
        server.serve_forever()
