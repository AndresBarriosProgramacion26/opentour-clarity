"""A per-assignment activity trail and a two-step withdrawal process."""
import time
from . import policy

SCHEMA="""
CREATE TABLE IF NOT EXISTS audit(
 seq INTEGER PRIMARY KEY AUTOINCREMENT,room TEXT,stamp INTEGER,event TEXT,
 actor TEXT,teacher INTEGER,target TEXT,paper TEXT,blind INTEGER);
CREATE INDEX IF NOT EXISTS audit_room ON audit(room,seq);
CREATE TABLE IF NOT EXISTS withdrawals(
 room TEXT,paper TEXT PRIMARY KEY,uid TEXT,stage TEXT,state TEXT,stamp INTEGER);
"""


def record(db,user,event,target='',paper=''):
    p=policy.settings(db,user['room'])
    db.execute('INSERT INTO audit(room,stamp,event,actor,teacher,target,paper,blind) VALUES(?,?,?,?,?,?,?,?)',
               (user['room'],int(time.time()),event,user['uid'],user['teacher'],target,paper,int(p['blind'] and not p['released'])))


def history(db,room,query='',limit=200):
    p=policy.settings(db,room)
    blind=p['blind'] and not p['released']
    def label(uid,alias):
        return (alias or '') if blind else uid
    rows=[]
    for item in db.execute('''SELECT a.*,m.alias actorcode,n.alias targetcode FROM audit a
      LEFT JOIN members m ON a.room=m.room AND a.actor=m.uid
      LEFT JOIN members n ON a.room=n.room AND a.target=n.uid
      WHERE a.room=? ORDER BY a.seq DESC''',(room,)):
        row=dict(time=item['stamp'],action=item['event'],actor=item['actor'] if item['teacher'] else label(item['actor'],item['actorcode']),
                 target=label(item['target'],item['targetcode']),paper=item['paper'],blind=bool(item['blind']))
        if query.casefold() in ' '.join(str(x) for x in row.values()).casefold():
            rows.append(row)
        if limit and len(rows)>=limit:
            break
    return rows


def export(db,room,query):
    records=history(db,room,query,None)
    return policy.csv_bytes([['unix_time','event','actor','target','paper','blind']]+[list(item.values()) for item in records])


def withdraw(db,user,data):
    room=user['room']
    paper=data.get('paper')
    policy.ensure(isinstance(paper,str) and len(paper)==32,'Select a receipt')
    row=db.execute('SELECT uid,stage FROM receipts WHERE room=? AND paper=?',(room,paper)).fetchone()
    policy.ensure(row and (user['teacher'] or row['uid']==user['uid']),'Receipt unavailable')
    uid,stage=row
    op=data['op']
    if op=='request_delete':
        policy.ensure(not user['teacher'],'Learner request required')
        inserted=db.execute("INSERT OR IGNORE INTO withdrawals VALUES(?,?,?,?,'pending',?)",
                            (room,paper,uid,stage,int(time.time()))).rowcount
        policy.ensure(inserted,'Request already recorded')
    else:
        policy.ensure(user['teacher'] and op in ('reject_delete','approve_delete'),'Instructor required')
        decided=db.execute("""UPDATE withdrawals SET state=? WHERE room=? AND paper=? AND state='pending'""",
                           ('approved' if op=='approve_delete' else 'rejected',room,paper)).rowcount
        policy.ensure(decided,'No pending request')
        if op=='approve_delete':
            locked=db.execute('SELECT locked FROM rooms WHERE room=?',(room,)).fetchone()[0]
            graded=db.execute('SELECT 1 FROM marks WHERE room=? AND uid=? UNION SELECT 1 FROM grades WHERE room=? AND uid=?',
                              (room,uid,room,uid)).fetchone()
            policy.ensure(not locked and not (stage=='final' and graded),'Locked or graded papers require administrator review')
            db.execute('DELETE FROM papers WHERE room=? AND uid=? AND stage=?',(room,uid,stage))
            db.execute('DELETE FROM receipts WHERE room=? AND paper=?',(room,paper))
    record(db,user,op,uid,paper)


def attach(db,r,room,teacher):
    for item in r['papers']:
        state=db.execute('SELECT state FROM withdrawals WHERE room=? AND paper=?',(room,item.get('paper'))).fetchone()
        if state:
            item['request']=state[0]
    if teacher:
        r['audit']=history(db,room)
    return r
