import json, tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'local'))
import server
import train
from server import ingest,search,connect
db=connect(':memory:')
sample=json.loads((server.HERE/'sample.json').read_text(encoding='utf8'))
ingest(db,sample)
assert len(search(db,'en','trees'))==1
assert not search(db,'te','shade')
assert search(db,'te','మొక్కలు')
ingest(db,[dict(sample[0],body='New sentence')])
assert not search(db,'en','trees')
assert search(db,'en','sentence')
with tempfile.TemporaryDirectory() as d:
    train.DATA=server.DATA=Path(d)
    for lang in server.LANGS+['en']:
        para=lang=='en' and (Path(d)/'en.json').exists()
        rows=[dict(lang=lang,split=split,group=split+str(i),text=(word*15)+str(i)+split,label=k)
              for split in ('train','test') for i in range(20)
              for k,word in enumerate(('mountain valley river forest field ','comet planet rocket orbit telescope '))]
        train.train(rows,lang,para)
        assert server.classify(rows[0]['text'],lang,para)['score']<0.5
        assert server.classify(rows[0]['text'],lang,para)['flagged']==0
        assert server.classify(rows[1]['text'],lang,para)['flagged']==1
        assert server.classify(rows[1]['text'],lang,para)['score']>0.5
    try:
        train.train(rows+rows[:1],lang)
        raise AssertionError('duplicate accepted')
    except ValueError:
        pass
print('Library and synthetic model plumbing passed. No accuracy claims.')

from extra import candidates,discovery
from unittest.mock import patch
import io
ingest(db,[dict(title='Example',lang='en',kind='book',url='https://example.org',body='Here is an extended text from the archive today')])
match=candidates(db,'en','Here is an extended text from the archive today',5)
assert match[0]['category']=='book' and match[0]['url']=='https://example.org'
for provider,payload in [
    ('book',{'items':[{'id':'id','volumeInfo':{'title':'Title','description':'<i>Test</i>'}}]}),
    ('web',{'query':{'pages':{'1':{'pageid':1,'title':'Title','extract':'Test'}}}}),
    ('journal',{'resultList':{'result':[{'source':'MED','id':'1','title':'Title','abstractText':'Test'}]}})]:
    with patch('urllib.request.urlopen',return_value=io.BytesIO(json.dumps(payload).encode())):
        assert discovery(provider,'query')['rows'][0]['body'].strip()=='Test'
print('Local candidate search and mocked public source response checks passed')

import sqlite3
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'old.db'
    legacy=sqlite3.connect(path)
    legacy.executescript((server.HERE/'schema.sql').read_text().replace(",'book'",""))
    ingest(legacy,sample)
    legacy.close()
    upgraded=connect(path)
    assert search(upgraded,'en','trees')
    ingest(upgraded,[dict(sample[0],kind='book')])
    assert len(search(upgraded,'en','trees'))==2
    upgraded.close()
print('Legacy catalog migration passed')
blend=server.combine('A'*799+'.'+'B'*399+'.',[(0,0.1),(400,0.9)],None,'test',None)
assert blend['assessed']==1200 and round(blend['flagged'],3)==0.667
assert [round(x['score'],1) for x in blend['sentences']]==[0.3,0.9]
assert server.windows('x'*1201)==[0,200,401]
print('Overlapping model coverage and per-sentence blending passed')
