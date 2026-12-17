from pathlib import Path
import sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'local'))
import server,retrieval as r
import numpy as np
db=server.connect(':memory:')
server.ingest(db,[dict(lang='te',title='పుస్తకం',kind='journal',body='పచ్చని చెట్లు నీడను ఇస్తాయి.',url='https://example.org/tree')])
query={'text':'Street trees provide cooling shade. Travel by train.', 'refs':[{'text':'Take the railway.','url':'javascript:bad'}],
       'model':'e5','library':True,'rerank':True}
def predict(model,values,query):
    return np.array([[1.,0.] if 'trees' in v or 'చెట్లు' in v else [0.,1.] for v in values])
with patch.object(r,'embed',side_effect=predict),patch.object(r,'cross',return_value=[.1,.9]) as rank:
    rows=r.retrieve(db,query)['rows']
    assert rows[0]['url']=='https://example.org/tree' and rows[1]['url']==''
    assert rows[0]['draft'].startswith('Street') and rows[1]['draft']=='Travel by train.'
    assert rows[0]['relevance']==.9 and rows[0]['cosine']==1
    assert len(rank.call_args.args[0])==2
    many=dict(query,refs=[{'text':'Long example. '*25}])
    assert len(r.retrieve(db,dict(many,rerank=False))['rows'])==10
with patch.object(r,'encoder') as enc:
    r.embed('e5',['hello'],True)
    assert enc.return_value.encode.call_args.args[0]==['query: hello']
    r.embed('e5',['తరగతి'],False)
    assert enc.return_value.encode.call_args.args[0]==['passage: తరగతి']
for options in [dict(model='bad'),dict(text='x'),dict(library=False,refs=[]),dict(text='opening sentence. '*100)]:
    try:
        r.retrieve(db,dict(query,**options))
        raise AssertionError('Invalid input accepted')
    except ValueError:
        pass
assert db.execute('SELECT count(*) FROM sources').fetchone()[0]==1
assert all(len(v)<=420 for _,v in r.passages('x'*900))
print('Retrieval, multilingual fixtures, E5 prefixes and reranking passed with synthetic vectors')
import json,io
import extra
turn={'question':'Where can I improve?','reply':'Consider the evidence.'}
with patch('urllib.request.urlopen',return_value=io.BytesIO(b'{"response":"feedback"}')) as request:
    assert extra.coach('Example essay','Revision','Advanced','Why?', [turn])['questions']=='feedback'
    request_data=json.loads(request.call_args.args[0].data)
    assert 'Advanced' in request_data['system'] and json.loads(request_data['prompt'])['previous']==[turn]
try:
    extra.coach('Example','Off')
    raise AssertionError('Disabled coach accepted')
except ValueError:
    pass
print('Bounded coach history and disabled mode passed with simulated Ollama')
