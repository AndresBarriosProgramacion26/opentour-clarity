"""Run as the database owner. Writes a private, standalone dashboard to stdout."""
import csv,io,json,re,sys
from . import policy


def render(db):
    summary=list(csv.reader(io.StringIO(policy.analytics(db).decode('utf-8-sig'))))
    activity=[['Department','Assignment','Student / code','Paper','Checkpoint','Submitted UTC','Words','Vocabulary %','Words / sentence','Flags','Grade']]
    for room, in db.execute('SELECT room FROM rooms'):
        p=policy.settings(db,room)
        blind=p['blind'] and not p['released']
        for row in db.execute("""SELECT p.uid,m.alias,r.paper,p.stage,datetime(p.stamp,'unixepoch'),p.body,
            p.report,g.payload FROM papers p JOIN members m USING(room,uid)
            LEFT JOIN receipts r USING(room,uid,stage) LEFT JOIN grades g USING(room,uid)
            WHERE p.room=? ORDER BY p.stamp""",(room,)):
            uid,alias,paper,stage,stamp,body,report,grade=row
            words=re.findall(r'\w+',body.casefold())
            count=len(words)
            sentences=len([s for s in re.split('[.!?。！？]+',body) if s.strip()])
            activity.append([p['department'],room,alias if blind else uid,paper or '',stage,stamp,count,
                             round(100*len(set(words))/max(1,count),1),round(count/max(1,sentences),1),
                             'Review' if 'Flags: ' in report else '',json.loads(grade)['grade'] if grade and stage=='final' else ''])
    data=json.dumps([summary,activity]).replace('<',r'\u003c')
    return '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>OpenTour · Private activity</title>
<style>body{font:16px system-ui;margin:4%;color:#242041;background:#f6f6fb}table{border-collapse:collapse;width:100%}
th,td{padding:12px;border-bottom:1px solid #dedaf0;text-align:left;max-width:22ch;overflow-wrap:anywhere}
th{background:#453699;color:white}section{overflow:auto;background:white}input{padding:12px;border-radius:8px}
</style><h1>OpenTour Clarity · Private activity</h1>
<p>Keep this file private. Similarity values and flags are reported by clients. Vocabulary is unique words as a share of words. Compare similar lengths and topics only. Local demo IDs can repeat across rooms.</p>
<label>Search department, assignment, paper, student or flag <input type="search" id="query"></label>
<h2>Assignments</h2><section><table aria-label="Assignments"></table></section>
<h2>Writing profile and activity</h2><section><table aria-label="Activity"></table></section>
<script>const data='''+data+''';
const query=document.getElementById('query');
function draw(){
  document.querySelectorAll('table').forEach((table,i)=>{
    table.replaceChildren();
    data[i].forEach((fields,n)=>{
      if(n&&!fields.join(' ').toLowerCase().includes(query.value.toLowerCase()))return;
      const row=table.insertRow();
      for(const v of fields){
        const cell=document.createElement(n?'td':'th');
        cell.textContent=v;row.append(cell);
      }
    });
  });
}
query.oninput=draw;draw();</script></html>'''


if __name__=='__main__':
    from .server import connection
    with connection() as db:
        sys.stdout.buffer.write(render(db).encode('utf8'))
