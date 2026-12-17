import sys,tempfile,time,json,base64,io
from pathlib import Path
from unittest.mock import patch,MagicMock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from classroom import server as s,lti
from fastapi.testclient import TestClient
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
import jwt
from docx import Document
from local.extra import extract


def client(token):
    c=TestClient(s.app,base_url=s.ORIGIN,headers={'origin':s.ORIGIN})
    c.cookies.set(s.COOKIE,token)
    return c


def call(c,op='view',status=200,**data):
    result=c.post('/room/action',json=dict(op=op,**data))
    assert result.status_code==status,(op,result.text[:200])
    return result.json()


def classroom():
    with s.connection() as db:
        teacher,a,b,c=[client(s.session(db,'r',user,user=='instructor')) for user in ['instructor','Alice','Bob','Carol']]
        other=client(s.session(db,'other','Alice',False))
    assert teacher.get('/').status_code==200
    assert teacher.get('/room.js').status_code==200
    call(client('bad'),status=401)
    call(a,'instructions',403,text='forbidden')
    call(teacher,'instructions',text='Essay')
    assert call(a)['instructions']=='Essay'
    call(a,'submit',stage='outline',body='Private',report='none')
    for i,learner in enumerate([a,b,c]):
        call(learner,'submit',stage='final',body=f'Essay {i}',report='none')
    assert not call(other)['papers']
    assert len(call(teacher)['papers'])==4
    assert len(call(b)['papers'])==1
    call(a,'distribute',403)
    call(teacher,'distribute')
    call(teacher,'distribute',409)
    call(a,'submit',403,stage='draft',body='Late',report='none')
    for i,learner in enumerate([a,b,c]):
        draft=call(learner)['assigned']
        assert draft and draft!=f'Essay {i}'
        call(learner,'respond',strength='Good',question='Source?',revision='Cite')
        call(learner,'respond',403,strength='Good',question='Source?',revision='Cite')
    assert call(c)['received']==[dict(strength='Good',question='Source?',revision='Cite')]
    review=dict(text='Essay 0',grade=99,rubric=[4,3,2,3],notes=[],audio='')
    call(b,'grade',403,uid='Alice',review=review)
    call(teacher,'grade',400,uid='Bob',review=review)
    call(teacher,'grade',uid='Alice',review=review)
    assert json.loads(call(a)['grades'][0]['payload'])['grade']==75
    assert not call(b)['grades']
    call(a,'logout')
    call(a,status=401)


def platform(folder):
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    path=folder/'key.pem'
    path.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
    config=dict(key=str(path),kid='test',client='id',issuer='https://school.example',deployment='D',
                jwks='https://school.example/keys',token='https://school.example/token',grade_hosts=['school.example'])
    cl=lti.CLAIM
    claims={'sub':'learner','iat':int(time.time()),'exp':int(time.time())+120,'iss':config['issuer'],'aud':'id','nonce':'n',
            cl+'context':{'id':'course'},cl+'resource_link':{'id':'assignment'},cl+'roles':[lti.ROLE+'Learner'],
            cl+'message_type':'LtiResourceLinkRequest',cl+'target_link_uri':s.ORIGIN+'/launch',cl+'version':'1.3.0',
            cl+'deployment_id':'D',lti.AGS:{'scope':[lti.SCOPE],'lineitem':'https://school.example/column?i=3'}}
    token=jwt.encode(claims,key,algorithm='RS256',headers={'kid':'test'})
    with patch.object(jwt.PyJWKClient,'get_signing_key_from_jwt',return_value=jwt.PyJWK(lti.public_keys(config)['keys'][0])):
        room,uid,teacher,line=lti.verify(config,token,'n',s.ORIGIN)
        assert not teacher and uid=='learner'
        try:
            lti.verify(dict(config,require_mfa=True),token,'n',s.ORIGIN)
            raise AssertionError('Missing MFA claim accepted')
        except ValueError:
            pass
        claims['amr']=['mfa']
        claims[cl+'custom']={'clarity_group':'Group A'}
        claims[cl+'roles']=[lti.ROLE+'Instructor']
        claims.update(email='staff@school.example',email_verified=True)
        signed=jwt.encode(claims,key,algorithm='RS256',headers={'kid':'test'})
        identity=lti.verify(dict(config,require_mfa=True,instructor_domains=['school.example']),signed,'n',s.ORIGIN,groups=True)
        assert identity[2] and identity[-1]=='Group A'
        try:
            lti.verify(dict(config,instructor_domains=['other.example']),signed,'n',s.ORIGIN)
            raise AssertionError('Disallowed domain accepted')
        except ValueError:
            pass
        try:
            lti.verify(config,token,'wrong',s.ORIGIN)
            raise AssertionError('Wrong nonce accepted')
        except ValueError:
            pass
    with patch.object(lti.httpx,'post') as post:
        post.return_value.raise_for_status.return_value.json.return_value={'access_token':'test'}
        lti.publish(config,line,uid,75)
        assert post.call_args.args[0]=='https://school.example/column/scores?i=3'
        assert post.call_args.kwargs['json']['scoreGiven']==75
        try:
            lti.publish(config,'https://other.example/column',uid,75)
            raise AssertionError('Unregistered host')
        except ValueError:
            pass


with tempfile.TemporaryDirectory() as tmp:
    s.DB=Path(tmp)/'db'
    classroom()
    platform(Path(tmp))
    doc=Document()
    doc.add_paragraph('Synthetic text')
    doc.core_properties.author='A'
    data=io.BytesIO()
    doc.save(data)
    parsed=extract(base64.b64encode(data.getvalue()),'docx')
    assert parsed['text']=='Synthetic text' and parsed['meta']['author']=='A'
print('Classroom, peer isolation, rubric, simulated LTI/AGS and DOCX checks passed')
