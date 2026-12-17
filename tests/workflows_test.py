"""Policy, exports, document fixtures and optional local OCR."""
from classroom_test import s, call, client, io, base64, tempfile, json, Path, Document, extract
from classroom import policy,dashboard
from docx.shared import RGBColor
from zipfile import ZipFile
from reportlab.pdfgen import canvas
import time, shutil

def alias_safe(state,db):
    return all(p['uid'] in dashboard.render(db) for p in state['papers'])


def workflows():
    with s.connection() as db:
        first,second,a,b,c=[client(s.session(db,'pilot',who,i<2)) for i,who in enumerate(['Teacher','Other','Alice','Bob','Carol'])]
    due=int(time.time())+3600
    call(a,'configure',403,policy={})
    call(first,'configure',409,policy={'delay':True})
    call(first,'configure',policy={'blind':True,'graders':2,'replace':True,'due':due,'delay':True,'index':True})
    template=dict(stage='draft',body='private draft',report='=formula')
    original=call(a,'submit',**template)['papers'][0]
    template['body']='updated draft'
    updated=call(a,'submit',**template)['papers'][0]
    assert original['paper']!=updated['paper'] and updated['revision']==2
    call(first,'configure',409,policy={})
    report='Flags: White runs'
    final=dict(stage='final',body='There is a shared passage here.',report=report)
    call(a,'submit',**final)
    call(a,'submit',409,**final)
    call(b,'submit',**final)
    state=call(first)
    with s.connection() as db:
        assert 'Alice' not in dashboard.render(db) and alias_safe(state,db)
    assert 'Alice' not in json.dumps(state) and 'Bob' not in json.dumps(state)
    alias=next(p['uid'] for p in state['papers'] if p['stage']=='draft')
    assert all(p['classMatch']==100 for p in state['papers'] if p['stage']=='final')
    assert all('classMatch' not in p and p['report'].startswith('Report held') for p in call(a)['papers'])
    call(first,'extend',409,uid='Alice',end=due+900)
    call(first,'extend',uid=alias,end=due+900)
    assert call(a)['deadline']==due+900
    call(a,'archive',403)
    call(first,'on_behalf',uid=alias,stage='outline',body='Intro',report='Instructor')
    assert any(p['actor']=='instructor' for p in call(a)['papers'])
    archive=first.post('/room/action',json={'op':'archive'})
    with ZipFile(io.BytesIO(archive.content)) as z:
        assert b"'=formula" in z.read('activity.csv')
        assert not any(b'Alice' in z.read(n) for n in z.namelist())
    targets=[p['uid'] for p in state['papers'] if p['stage']=='final']
    def items(value):
        return [dict(uid=t,review=dict(text=final['body'],notes=[],rubric=[value]*4)) for t in targets]
    call(first,'batch',409,items=[items(4)[0],{'uid':'nonexistent'}])
    assert not any(p['marks'] for p in call(first)['papers'])
    call(first,'batch',items=items(4))
    call(first,'batch',items=items(4))
    call(first,'release',409)
    assert not call(a)['grades'] and not call(second)['grades']
    call(second,'batch',items=items(2))
    call(first,'release')
    assert json.loads(call(a)['grades'][0]['payload'])['grade']==75
    assert 'Alice' in json.dumps(call(first))
    with ZipFile(io.BytesIO(first.post('/room/action',json={'op':'archive'}).content)) as z:
        assert sum(z.read(n).startswith(b'%PDF') for n in z.namelist())==2
    with s.connection() as db:
        assert b'pilot' in policy.analytics(db)
        policy.configure(db,'late',{'due':1})
        late=client(s.session(db,'late','late',False))
    call(late,'submit',409,**final)
    assert policy.fingerprints('Abstract\none two\n\nbody three',dict(policy.DEFAULT,abstract=True))[1]==2

def documents():
    doc=Document()
    run=doc.add_paragraph().add_run('concealed')
    run.font.hidden=True
    run.font.color.rgb=RGBColor(255,255,255)
    doc.add_table(rows=1,cols=1).cell(0,0).text='inside table'
    out=io.BytesIO()
    doc.save(out)
    data=extract(base64.b64encode(out.getvalue()),'docx')
    assert len(data['flags'])>=2 and 'inside table' in data['text']
    buf=io.BytesIO()
    c=canvas.Canvas(buf)
    c.setFillColorRGB(1,1,1)
    c.drawString(10,30,'white text')
    t=c.beginText(50,100)
    t.setTextRenderMode(3)
    t.textLine('hidden')
    c.drawText(t)
    c.save()
    flags=extract(base64.b64encode(buf.getvalue()),'pdf')['flags']
    assert 'white text' in flags[0] and 'invisible mode' in flags[0]
    if shutil.which('tesseract'):
        from PIL import Image,ImageDraw,ImageFont
        image=Image.new('RGB',(620,130),'white')
        ImageDraw.Draw(image).text((30,30),'RESEARCH PAPER',font=ImageFont.load_default(size=48),fill='black')
        buf=io.BytesIO()
        image.save(buf,format='PNG')
        data=extract(base64.b64encode(buf.getvalue()),'png')
        assert 'RESEARCH' in data['text'].upper(),data
        print('Local OCR passed')

with tempfile.TemporaryDirectory() as tmp:
    s.DB=Path(tmp)/'db'
    workflows()
    documents()
print('Policies, blind marking, batch rollback, reports, ZIP, PDF and document flags passed')
