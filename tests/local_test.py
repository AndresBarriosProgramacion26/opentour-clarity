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
        assert server.classify(rows[1]['text'],lang,para)['score']>0.5
    try:
        train.train(rows+rows[:1],lang)
        raise AssertionError('duplicate accepted')
    except ValueError:
        pass
print('Library and synthetic model plumbing passed. No accuracy claims.')
