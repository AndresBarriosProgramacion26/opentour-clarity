import json, threading, sys
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'local'))
import server
host='http://127.0.0.1:8765'
http=server.HTTPServer(('127.0.0.1',8765),server.Handler)
def start():
    http.db=server.connect(':memory:')
    server.ingest(http.db,json.loads((server.HERE/'sample.json').read_text(encoding='utf8')))
    http.serve_forever()
threading.Thread(target=start,daemon=True).start()
try:
    for file in server.PUBLIC:
        with urlopen(host+'/'+file,timeout=5) as res:
            assert res.read()==(server.HERE.parent/file).read_bytes()
    def post(origin):
        return urlopen(Request(host+'/api/search',data=b'{"lang":"en","query":"shade"}',headers={'Origin':origin,'Content-Type':'application/json'}),timeout=5)
    with post(host) as res:
        assert len(json.load(res)['rows'])==1
    for call,code in [(lambda:post('https://example.org'),403),(lambda:urlopen(host+'/local/server.py'),404)]:
        try:
            call()
            raise AssertionError('Request accepted')
        except HTTPError as e:
            assert e.code==code
    print('HTTP library, assets and access checks passed')
finally:
    http.shutdown()
    http.server_close()
