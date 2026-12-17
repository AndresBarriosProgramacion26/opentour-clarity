"""Single-node classroom pilot. Launch with uvicorn classroom.server:app."""
import os, sqlite3, json, time, secrets, hashlib, random, re
from pathlib import Path
from contextlib import contextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, FileResponse, RedirectResponse
from . import lti, policy, activity
from fastapi.responses import Response

ROOT=Path(__file__).resolve().parents[1]
HOME=Path.home()/'.opentour-clarity'
DB=HOME/'classroom.db'
ORIGIN=os.environ.get('CLARITY_ORIGIN','http://127.0.0.1:8787').rstrip('/')
COOKIE='clarity_class'
app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
STATIC={'app.js','languages.js','metric.js','writing.js','style.css','checker.js','coach.js','review.js','workspace.js','discovery.js'}
SCHEMA="""
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,room TEXT,uid TEXT,teacher INTEGER,expires INTEGER);
CREATE TABLE IF NOT EXISTS launches(state TEXT PRIMARY KEY, nonce TEXT, expires INTEGER);
CREATE TABLE IF NOT EXISTS rooms(room TEXT PRIMARY KEY, instructions TEXT DEFAULT '', locked INTEGER DEFAULT 0, line TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS papers(room TEXT,uid TEXT,stage TEXT,body TEXT,stamp INTEGER,report TEXT,PRIMARY KEY(room,uid,stage));
CREATE TABLE IF NOT EXISTS reviews(room TEXT,reviewer TEXT,author TEXT,response TEXT,PRIMARY KEY(room,reviewer));
CREATE TABLE IF NOT EXISTS grades(room TEXT,uid TEXT,payload TEXT,synced INTEGER,PRIMARY KEY(room,uid));
"""


@contextmanager
def connection():
    DB.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    db=sqlite3.connect(DB,timeout=10)
    db.row_factory=sqlite3.Row
    try:
        db.executescript(SCHEMA+policy.SCHEMA+activity.SCHEMA)
        for old in db.execute("SELECT DISTINCT room,uid FROM papers EXCEPT SELECT room,uid FROM members"):
            policy.member(db,*old)
        db.commit()
        with db:
            db.execute('BEGIN IMMEDIATE')
            yield db
    finally:
        db.close()


def require(ok,message='Forbidden',status=403):
    if not ok:
        raise HTTPException(status,message)


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def now():
    return int(time.time())


def session(db,room,uid,teacher,line='',cohort=''):
    token=secrets.token_urlsafe(32)
    db.execute('DELETE FROM sessions WHERE expires<=?',(now(),))
    db.execute('INSERT INTO sessions VALUES(?,?,?,?,?)',(digest(token),room,uid,int(teacher),now()+14400))
    db.execute('INSERT OR IGNORE INTO rooms(room) VALUES(?)',(room,))
    if not teacher:
        policy.member(db,room,uid,cohort)
    if line:
        previous=db.execute('SELECT line FROM rooms WHERE room=?',(room,)).fetchone()[0]
        require(not previous or previous==line,'Unexpected gradebook column')
        db.execute('UPDATE rooms SET line=? WHERE room=?',(line,room))
    return token


def logged_in(token):
    out=RedirectResponse('/',303)
    out.set_cookie(COOKIE,token,max_age=14400,httponly=True,secure=ORIGIN.startswith('https://'),samesite='lax')
    return out


@app.middleware('http')
async def limit(request: Request,next_handler):
    require_host=ORIGIN.split('://')[-1]
    if request.headers.get('host')!=require_host:
        return HTMLResponse('Invalid host',400)
    if request.method=='POST':
        length=request.headers.get('content-length','')
        if not length.isdigit() or int(length)>8000000:
            return HTMLResponse('Invalid length',413)
    res=await next_handler(request)
    res.headers['Cache-Control']='no-store'
    res.headers['Referrer-Policy']='no-referrer'
    res.headers['Content-Security-Policy']="default-src 'self'; media-src 'self' data:; frame-ancestors 'none'; object-src 'none'; base-uri 'none'"
    return res


@app.get('/')
def home():
    page=(ROOT/'index.html').read_text(encoding='utf8')
    return HTMLResponse(page.replace('<main class="wrap">','<main class="wrap"><section id="classroom"><h2>Classroom</h2></section>').replace('</body>','<script src="room.js"></script></body>'))


@app.api_route('/login',methods=['GET','POST'])
async def login(request: Request):
    config=lti.config()
    params=request.query_params if request.method=='GET' else await request.form()
    require(params.get('iss')==config['issuer'] and params.get('client_id',config['client'])==config['client'])
    require(params.get('target_link_uri')==ORIGIN+'/launch' and params.get('login_hint'))
    state,nonce=secrets.token_urlsafe(32),secrets.token_urlsafe(32)
    with connection() as db:
        db.execute('DELETE FROM launches WHERE expires<=?',(now(),))
        db.execute('INSERT INTO launches VALUES(?,?,?)',(digest(state),nonce,now()+300))
    out=RedirectResponse(lti.start(config,params,state,nonce,ORIGIN),303)
    out.set_cookie('clarity_nonce',digest(state),secure=True,httponly=True,samesite='none',max_age=300)
    return out


@app.post('/launch')
async def launch(request: Request):
    form=await request.form()
    state=digest(form.get('state',''))
    require(secrets.compare_digest(request.cookies.get('clarity_nonce',''),state))
    with connection() as db:
        row=db.execute('SELECT * FROM launches WHERE state=? AND expires>?',(state,now())).fetchone()
        require(row)
        db.execute('DELETE FROM launches WHERE state=?',(state,))
    try:
        identity=lti.verify(lti.config(),form['id_token'],row['nonce'],ORIGIN,groups=True)
    except Exception:
        raise HTTPException(403,'Invalid or expired LMS launch')
    with connection() as db:
        token=session(db,*identity)
        activity.record(db,dict(room=identity[0],uid=identity[1],teacher=identity[2]),'lti_launch')
        return logged_in(token)


@app.get('/jwks')
def keys():
    return lti.public_keys(lti.config())


@app.get('/{name}')
def static(name:str):
    if name=='room.js':
        return FileResponse(ROOT/'classroom'/name)
    require(name in STATIC,'Unknown file',404)
    return FileResponse(ROOT/name)


def field(d,k,limit=5000):
    v=d.get(k)
    require(isinstance(v,str) and 0<len(v.strip())<=limit,'Check '+k,400)
    return v


def snapshot(db,room,uid,teacher):
    r=dict(db.execute('SELECT instructions,locked,line FROM rooms WHERE room=?',(room,)).fetchone())
    r['gradebook']=bool(r.pop('line'))
    r['teacher']=bool(teacher)
    where='room=?' if teacher else 'room=? AND uid=?'
    args=(room,) if teacher else (room,uid)
    r['papers']=[dict(x) for x in db.execute('SELECT * FROM papers WHERE '+where+' ORDER BY uid,stamp',args)]
    r['grades']=[dict(x) for x in db.execute('SELECT * FROM grades WHERE '+where,args)]
    if not teacher:
        assigned=db.execute("""SELECT p.body FROM reviews v JOIN papers p ON p.uid=v.author AND p.room=v.room
          WHERE v.room=? AND v.reviewer=? AND p.stage='final' AND v.response IS NULL""",(room,uid)).fetchone()
        r['assigned']=assigned[0] if assigned else None
        r['received']=[json.loads(x[0]) for x in db.execute('SELECT response FROM reviews WHERE room=? AND author=? AND response IS NOT NULL',(room,uid))]
    return activity.attach(db,policy.decorate(db,r,room,uid,teacher),room,teacher)


def action(db,user,d):
    room,uid,teacher=user['room'],user['uid'],user['teacher']
    op=d.get('op')
    r=db.execute('SELECT * FROM rooms WHERE room=?',(room,)).fetchone()
    if op=='view':
        return
    p=policy.settings(db,room)
    if op in ('request_delete','reject_delete','approve_delete'):
        return activity.withdraw(db,user,d)
    if op in ('submit','on_behalf'):
        require(bool(teacher)==(op=='on_behalf') and not r['locked'])
        target=policy.identify(db,room,field(d,'uid'),p) if teacher else uid
        stage=d.get('stage')
        require(stage in ['outline','draft','final'],'Invalid checkpoint',400)
        policy.submit(db,room,target,stage,field(d,'body',100000),field(d,'report',3000),
                      'instructor' if teacher else 'student',now(),p)
        receipt=db.execute('SELECT paper FROM receipts WHERE room=? AND uid=? AND stage=?',(room,target,stage)).fetchone()
        activity.record(db,user,op,target,receipt[0])
    elif op=='respond':
        activity.record(db,user,op)
        require(not teacher)
        result={key:field(d,key,2000) for key in ['strength','question','revision']}
        changed=db.execute('UPDATE reviews SET response=? WHERE room=? AND reviewer=? AND response IS NULL',
                           (json.dumps(result),room,uid)).rowcount
        require(changed==1)
    else:
        require(teacher)
        if op not in ('grade','extend'):
            activity.record(db,user,op)
        if op=='batch':
            items=d.get('items')
            require(isinstance(items,list) and 1<=len(items)<=100 and all(isinstance(i,dict) for i in items),'Select 1–100 papers',400)
            for item in items:
                action(db,user,dict(op='grade',uid=item.get('uid'),review=item.get('review')))
        elif op=='configure':
            require(not r['locked'])
            policy.configure(db,room,d.get('policy'))
        elif op=='release':
            policy.release(db,room,p)
        elif op=='extend':
            target=policy.identify(db,room,field(d,'uid'),p)
            activity.record(db,user,op,target)
            end=d.get('end')
            require(not r['locked'] and p['due'] and type(end)==int and max(now(),p['due'])<end<32503680000,'Choose a later deadline for an open, dated assignment',400)
            db.execute("UPDATE members SET extension=MAX(extension,?) WHERE room=? AND uid=?",(end,room,target))
        elif op=='instructions':
            db.execute('UPDATE rooms SET instructions=? WHERE room=?',(field(d,'text'),room))
        elif op=='distribute':
            ids=[x[0] for x in db.execute("SELECT uid FROM papers WHERE room=? AND stage='final'",(room,))]
            require(not r['locked'] and len(ids)>=3,'Need three final submissions and an open assignment',409)
            random.SystemRandom().shuffle(ids)
            for a,b in zip(ids,ids[1:]+ids[:1]):
                db.execute('INSERT INTO reviews VALUES(?,?,?,NULL)',(room,a,b))
            db.execute('UPDATE rooms SET locked=1 WHERE room=?',(room,))
        elif op=='grade':
            target=policy.identify(db,room,field(d,'uid'),p)
            paper=db.execute("SELECT body FROM papers WHERE room=? AND uid=? AND stage='final'",(room,target)).fetchone()
            review=d.get('review',{})
            require(paper and isinstance(review,dict) and paper[0]==review.get('text'),'Select the matching final submission',400)
            scores=review.get('rubric')
            require(isinstance(scores,list) and len(scores)==4 and all(type(x)==int and 1<=x<=4 for x in scores),'Score all four criteria',400)
            require(isinstance(review.get('notes'),list) and all(isinstance(n,dict) and isinstance(n.get('message'),str) and type(n.get('index'))==int for n in review['notes']),'Invalid comments',400)
            require(isinstance(review.get('audio',''),str) and re.fullmatch(r'(?:data:(?:audio|video)/(?:webm|ogg|mp4);base64,[a-zA-Z0-9+/=]+)?',review.get('audio','')),'Invalid audio',400)
            weights=review.get('weights',[25]*4)
            require(isinstance(weights,list) and len(weights)==4 and all(type(x)==int and 0<x<=100 for x in weights)
                    and sum(weights)==100,'Criterion weights must total 100',400)
            review['grade']=sum(x*w for x,w in zip(scores,weights))/4
            review['weights']=weights
            activity.record(db,user,op,target)
            if 'criteria' in review:
                require(isinstance(review['criteria'],list) and len(review['criteria'])==4 and all(isinstance(x,str) and 0<len(x.strip())<=80 for x in review['criteria']),'Invalid rubric labels',400)
            review.pop('reviews',None)
            require(isinstance(review.get('feedback',''),str) and len(review.get('feedback',''))<=10000,'Invalid feedback',400)
            policy.mark(db,room,target,uid,review,p)
        elif op!='sync':
            raise HTTPException(400,'Unknown action')
        if op in ('grade','sync') and r['line'] and not policy.held(p):
            target=field(d,'uid')
            grade=db.execute('SELECT payload FROM grades WHERE room=? AND uid=?',(room,target)).fetchone()
            require(grade)
            return (r['line'],target,grade[0],room)


@app.post('/room/action')
async def perform(request:Request):
    require(request.headers.get('origin')==ORIGIN and request.headers.get('content-type')=='application/json')
    data=await request.json()
    with connection() as db:
        if data.get('op')=='join':
            require(ORIGIN=='http://127.0.0.1:8787' and not os.environ.get('CLARITY_LTI'))
            token=field(data,'key')
        else:
            token=request.cookies.get(COOKIE,'')
        user=db.execute('SELECT * FROM sessions WHERE token=? AND expires>?',(digest(token),now())).fetchone()
        require(user,'Launch from your LMS or enter your private classroom key',401)
        if data.get('op')=='join':
            activity.record(db,user,'join')
            return logged_in(token)
        if data.get('op')=='logout':
            activity.record(db,user,'logout')
            db.execute('DELETE FROM sessions WHERE token=?',(digest(token),))
            return {'signedOut':True}
        if data.get('op')=='practice_check':
            require(not user['teacher'])
            p=policy.settings(db,user['room'])
            require(p['practice'],'Private pre-checks are disabled')
            body=field(data,'body',50000)
            keys,total=policy.fingerprints(body,p)
            require(total>=p['minimum'],'Add more eligible words',400)
            peers=db.execute("SELECT count(*) FROM papers WHERE room=? AND uid<>? AND stage='final'",(user['room'],user['uid'])).fetchone()[0]
            require(peers>=3,'At least three other finals are needed for this check',409)
            shared=set()
            for row in db.execute("SELECT body FROM papers WHERE room=? AND uid<>? AND stage='final'",(user['room'],user['uid'])):
                source,_=policy.fingerprints(row[0],p)
                for key in source.keys() & keys.keys():
                    for i in keys[key]:
                        shared.update(range(i,i+p['minimum']))
            return dict(total=total,matched=len(shared))
        if data.get('op')=='extract':
            require(ORIGIN=='http://127.0.0.1:8787' and not os.environ.get('CLARITY_LTI'),'Use the private document server for this file.')
            from local.extra import extract
            try:
                return extract(field(data,'blob',5500000),field(data,'type',5))
            except Exception:
                raise HTTPException(400,'Check the file and install the local import dependencies.')
        if data.get('op')=='coach':
            require(os.environ.get('CLARITY_COACH')=='1','Enable the local classroom coach on the server first.')
            policy_options=policy.settings(db,user['room'])
            require(policy_options['coach']!='Off','Coaching disabled by instructor.')
            prompt=field(data,'text',8000)
        elif data.get('op')=='audit_csv':
            require(user['teacher'])
            query=data.get('query','')
            require(isinstance(query,str) and len(query)<=200,'Use a shorter filter',400)
            activity.record(db,user,'audit_csv')
            return Response(activity.export(db,user['room'],query),media_type='text/csv')
        elif data.get('op') in ('csv','archive'):
            require(user['teacher'])
            activity.record(db,user,data['op'])
            zipped=data['op']=='archive'
            state=snapshot(db,user['room'],user['uid'],True)
            return Response(policy.archive(state,zipped),media_type='application/zip' if zipped else 'text/csv')
        else:
            sync=action(db,user,data)
    if data.get('op')=='coach':
        from local.extra import coach
        from fastapi.concurrency import run_in_threadpool
        try:
            return await run_in_threadpool(coach,prompt,policy_options['coach'],policy_options['level'],data.get('question',''),data.get('history'))
        except ValueError as e:
            raise HTTPException(400,str(e))
    warning=''
    if sync:
        line,target,payload,room=sync
        try:
            with connection() as db:
                row=db.execute('SELECT payload FROM grades WHERE room=? AND uid=?',(room,target)).fetchone()
                require(row and row[0]==payload)
                lti.publish(lti.config(),line,target,json.loads(payload)['grade'])
                db.execute('UPDATE grades SET synced=1 WHERE room=? AND uid=?',(room,target))
        except Exception:
            warning='Saved locally. Grade sync pending. Retry from the grade list.'
    with connection() as db:
        return dict(snapshot(db,user['room'],user['uid'],user['teacher']),warning=warning)


if __name__=='__main__':
    import sys
    if sys.argv[1:]==['analytics']:
        with connection() as db:
            sys.stdout.buffer.write(policy.analytics(db))
        raise SystemExit()
    if ORIGIN!='http://127.0.0.1:8787' or os.environ.get('CLARITY_LTI'):
        raise SystemExit('Local pilots only')
    with connection() as db:
        room=secrets.token_hex(12)
        for role in ['Teacher','Teacher 2','Teacher 3','Student A','Student B','Student C']:
            print(role,session(db,room,role,role.startswith('Teacher')))
