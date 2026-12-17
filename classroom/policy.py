"""Room-level policies and review state. Caller holds a write transaction."""
import csv, io, json, secrets, time, re, zipfile, statistics
from fastapi import HTTPException

SCHEMA="""
CREATE TABLE IF NOT EXISTS policy(room TEXT PRIMARY KEY, options TEXT);
CREATE TABLE IF NOT EXISTS members(room TEXT,uid TEXT,alias TEXT,extension INTEGER DEFAULT 0, cohort TEXT DEFAULT '',
 PRIMARY KEY(room,uid), UNIQUE(room,alias));
CREATE TABLE IF NOT EXISTS receipts(room TEXT,uid TEXT,stage TEXT,paper TEXT UNIQUE,revision INTEGER,actor TEXT,
 PRIMARY KEY(room,uid,stage));
CREATE TABLE IF NOT EXISTS marks(room TEXT,uid TEXT,grader TEXT,payload TEXT,PRIMARY KEY(room,uid,grader));
CREATE TABLE IF NOT EXISTS released(room TEXT PRIMARY KEY);
"""
DEFAULT=dict(blind=False,replace=False,delay=False,due=0,graders=1,coach='Questions',level='Standard',
             strength='One strength',question='A question for the author',revision='One specific revision',
             department='',index=False,practice=False,template='',minimum=5,quotes=True,bibliography=True,abstract=False)
MODES=['Off','Questions','Brainstorm','Examples','Revision','Proofread']
LEVELS=['Foundational','Standard','Advanced']


def ensure(ok,message):
    if not ok:
        raise HTTPException(409,message)


def member(db,room,uid,cohort=''):
    db.execute("INSERT OR IGNORE INTO members(room,uid,alias) VALUES(?,?,?)",
               (room,uid,'Paper-'+secrets.token_hex(6)))
    if cohort:
        db.execute('UPDATE members SET cohort=? WHERE room=? AND uid=?',(cohort,room,uid))


def settings(db,room):
    row=db.execute('SELECT options FROM policy WHERE room=?',(room,)).fetchone()
    return {**DEFAULT,**(json.loads(row[0]) if row else {}),
            'released':bool(db.execute('SELECT 1 FROM released WHERE room=?',(room,)).fetchone())}


def configure(db,room,data):
    ensure(not db.execute('SELECT 1 FROM papers WHERE room=?',(room,)).fetchone(),'Settings are frozen after the first submission.')
    ensure(isinstance(data,dict),'Invalid settings')
    p={k:data.get(k,v) for k,v in DEFAULT.items()}
    ensure(all(type(p[k]) is type(v) for k,v in DEFAULT.items()) and p['graders'] in (1,2,3)
           and 0<=p['due']<32503680000 and (not p['delay'] or p['due'])
           and p['coach'] in MODES and p['level'] in LEVELS and len(p['department'])<100
           and all(0<len(p[k].strip())<=250 for k in ('strength','question','revision'))
           and (not p['practice'] or (p['index'] and not p['delay'])) and len(p['template'])<=5000 and p['minimum'] in (3,5,8,12,20),'Invalid policy or missing due date')
    db.execute('INSERT OR REPLACE INTO policy VALUES(?,?)',(room,json.dumps(p)))


def identify(db,room,key,p):
    column='alias' if p['blind'] and not p['released'] else 'uid'
    row=db.execute('SELECT uid FROM members WHERE room=? AND '+column+'=?',(room,key)).fetchone()
    ensure(row,'Unknown student or marking code')
    return row[0]


def submit(db,room,uid,stage,body,report,actor,now,p):
    member(db,room,uid)
    end=max(p['due'],db.execute('SELECT extension FROM members WHERE room=? AND uid=?',(room,uid)).fetchone()[0])
    ensure(not p['released'] and (not end or now<=end),'Submission window closed')
    key=(room,uid,stage)
    old=db.execute('SELECT 1 FROM papers WHERE room=? AND uid=? AND stage=?',key).fetchone()
    ensure(not old or (p['replace'] and stage!='final'),'This checkpoint is already submitted')
    if old:
        db.execute('''UPDATE withdrawals SET state='superseded' WHERE room=? AND uid=? AND stage=? AND state='pending' ''',(room,uid,stage))
    previous=db.execute('SELECT revision FROM receipts WHERE room=? AND uid=? AND stage=?',key).fetchone()
    db.execute('INSERT OR REPLACE INTO papers VALUES(?,?,?,?,?,?)',(*key,body,now,report))
    db.execute('INSERT OR REPLACE INTO receipts VALUES(?,?,?,?,?,?)',
               (*key,secrets.token_hex(16),previous[0]+1 if previous else (2 if old else 1),actor))


def held(p):
    return (p['blind'] or p['graders']>1) and not p['released']


def mark(db,room,target,grader,review,p):
    ensure(not p['released'],'Grades already released')
    prior=db.execute('SELECT grader FROM marks WHERE room=? AND uid=?',(room,target)).fetchall()
    ensure(p['graders']==1 or len(prior)<p['graders'] or grader in [r[0] for r in prior],'All grader slots filled')
    other=db.execute('SELECT payload FROM marks WHERE room=? AND uid=? AND grader<>?',(room,target,grader)).fetchone()
    if other and p['graders']>1:
        last=json.loads(other[0])
        ensure(last.get('weights',[25]*4)==review['weights'] and last.get('criteria')==review.get('criteria'),
               'Use the same criteria and weights as the other graders')
    if p['graders']==1:
        db.execute('DELETE FROM marks WHERE room=? AND uid=?',(room,target))
    db.execute('INSERT OR REPLACE INTO marks VALUES(?,?,?,?)',(room,target,grader,json.dumps(review)))
    if not held(p):
        db.execute('INSERT OR REPLACE INTO grades VALUES(?,?,?,0)',(room,target,json.dumps(review)))


def release(db,room,p):
    ensure(held(p),'Grades are already visible')
    ids=db.execute("SELECT uid FROM papers WHERE room=? AND stage='final'",(room,)).fetchall()
    ensure(ids,'No finals submitted')
    for (uid,) in ids:
        ballots=[json.loads(r[0]) for r in db.execute('SELECT payload FROM marks WHERE room=? AND uid=?',(room,uid))]
        ensure(len(ballots)==p['graders'],'Each final needs all independent reviews')
        result={**ballots[0],'grade':statistics.mean(b['grade'] for b in ballots),'reviews':ballots}
        db.execute('INSERT OR REPLACE INTO grades VALUES(?,?,?,0)',(room,uid,json.dumps(result)))
    db.execute('INSERT INTO released VALUES(?)',(room,))
    db.execute('UPDATE rooms SET locked=1 WHERE room=?',(room,))


def decorate(db,r,room,uid,teacher):
    p=settings(db,room)
    r['policy']=p
    blind=teacher and p['blind'] and not p['released']
    people={m['uid']:m for m in db.execute('SELECT * FROM members WHERE room=?',(room,))}
    if teacher:
        r['roster']=[m['alias'] if blind else m['uid'] for m in people.values()]
    else:
        r['deadline']=max(p['due'],people[uid]['extension'] if uid in people else 0)
    for paper in r['papers']:
        author=paper['uid']
        rec=db.execute('SELECT paper,revision,actor FROM receipts WHERE room=? AND uid=? AND stage=?',
                       (room,author,paper['stage'])).fetchone()
        if rec:
            paper.update(dict(rec))
        if teacher:
            paper['cohort']='' if blind or author not in people else people[author]['cohort']
            paper['marks'],paper['mine']=db.execute('SELECT COUNT(*),MAX(grader=?) FROM marks WHERE room=? AND uid=?',
                                                     (uid,room,author)).fetchone()
        elif p['delay'] and time.time()<r['deadline']:
            paper['report']='Report held until deadline'
    cross_check(db,room,p,r['papers'],teacher)
    if held(p):
        r['grades']=[]
    if blind:
        for item in r['papers']:
            item['uid']=people[item['uid']]['alias']
        r['papers'].sort(key=lambda x:(x['uid'],x['stamp']))
        r['roster'].sort()
    return r


def csv_bytes(rows):
    out=io.StringIO()
    writer=csv.writer(out)
    for row in rows:
        writer.writerow(["'"+v if isinstance(v,str) and v.lstrip().startswith(('=','@','+','-')) else v for v in row])
    return out.getvalue().encode('utf-8-sig')


def archive(room,as_zip):
    grades={g['uid']:json.loads(g['payload']) for g in room['grades']}
    rows=[['student','stage','paper_id','submitted_unix','revision','submitted_by','group','summary','class_match','grade']]
    for p in room['papers']:
        rows.append([p['uid'],p['stage'],p.get('paper',''),p['stamp'],p.get('revision',1),p.get('actor','student'),
                     p['cohort'],p['report'],p.get('classMatch',''),grades.get(p['uid'],{}).get('grade','') if p['stage']=='final' else ''])
    if not as_zip:
        return csv_bytes(rows)
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('activity.csv',csv_bytes(rows))
        for i,p in enumerate(room['papers']):
            stem=p.get('paper',str(i))+'-'+p['stage']
            z.writestr(stem+'.txt',p['body'])
            z.writestr(stem+'.json',json.dumps(p,ensure_ascii=False))
            if p['stage']=='final' and p['uid'] in grades:
                review=grades[p['uid']]
                z.writestr(stem+'-grade.json',json.dumps(review,ensure_ascii=False))
                z.writestr(stem+'-grade.pdf',grade_pdf(stem,review))
    return buf.getvalue()


def grade_pdf(stem,grade):
    from reportlab.pdfgen import canvas
    from textwrap import wrap
    out=io.BytesIO()
    doc=canvas.Canvas(out,pagesize=(595,842))
    y=792
    lines=[stem,'Score   '+str(grade['grade'])+' / 100','Unicode and media are preserved in the review JSON.']
    for i,g in enumerate(grade.get('reviews',[grade])):
        lines.extend(['','Review '+str(i+1),str(g['rubric']),'Weights '+str(g.get('weights',[25]*4)),str(g.get('feedback',''))])
        lines.extend('Paragraph '+str(n['index']+1)+'   '+n['message'] for n in g['notes'])
    for line in lines+['','Submitted text',grade['text']]:
        for row in wrap(line.encode('latin-1','replace').decode('latin-1'),80) or ['']:
            if y<45:
                doc.showPage()
                y=792
            doc.setFont('Courier',10)
            doc.drawString(40,y,row)
            y-=14
    doc.save()
    return out.getvalue()


def analytics(db):
    rows=[['department','assignment','papers','students','graded','mean_reported_similarity','flagged']]
    for (room,) in db.execute('SELECT room FROM rooms'):
        papers=db.execute('SELECT uid,report FROM papers WHERE room=?',(room,)).fetchall()
        grades=db.execute('SELECT count(*) FROM grades WHERE room=?',(room,)).fetchone()[0]
        scores=[float(m[1]) for _,report in papers if (m:=re.search(r'(\d{1,3}(?:\.\d+)?)% similarity',report)) and float(m[1])<=100]
        rows.append([settings(db,room)['department'],room,len(papers),len(set(r[0] for r in papers)),grades,
                     round(statistics.mean(scores),2) if scores else '',sum('Flags: ' in report for _,report in papers)])
    return csv_bytes(rows)


def fingerprints(text,p):
    from unicodedata import normalize
    def words(value):
        return re.findall(r'\w+',normalize('NFKC',value).casefold())
    if p['bibliography']:
        text=re.split(r'(?im)^[ \t]*(?:references|bibliography|works cited)\s*:?\s*$',text,1)[0]
    if p['abstract']:
        text=re.sub(r'(?ims)^[ \t]*abstract\b.*?(?=\n[ \t]*\n|^\s*introduction\b|\Z)','\0',text)
    if p['quotes']:
        text=re.sub(r'"[^"]*"|“[^”]*”|«[^»]*»','\0',text)
    if p['template'].strip():
        text=text.replace(p['template'].strip(),'\0')
    n=p['minimum']
    keys={}
    total=0
    for part in text.split('\0'):
        w=words(part)
        for i in range(len(w)-n+1):
            keys.setdefault(tuple(w[i:i+n]),[]).append(i+total)
        total+=len(w)
    return keys,total


def cross_check(db,room,p,papers,teacher):
    """Compare finals only, in this room. No persistent index or cross-room lookup."""
    if not p['index']:
        return
    sources={}
    for uid,text in db.execute("SELECT uid,body FROM papers WHERE room=? AND stage='final'",(room,)):
        keys,total=fingerprints(text,p)
        sources[uid]=(keys,total)
    from collections import Counter
    counts=Counter(key for keys,_ in sources.values() for key in keys)
    for paper in papers:
        if paper['stage']!='final' or paper['report']=='Report held until deadline' or not sources:
            continue
        keys,total=sources[paper['uid']]
        shared=set()
        for key,starts in keys.items():
            if counts[key]>1:
                for start in starts:
                    shared.update(range(start,start+p['minimum']))
        paper['classMatch']=round(100*len(shared)/total,1) if total>=p['minimum'] and len(sources)>1 else None
