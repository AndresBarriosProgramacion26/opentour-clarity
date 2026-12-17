"""One trusted LTI 1.3 registration per installation. Graded resource links only."""
import hashlib, json, os, secrets, time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode, urlsplit
import httpx
import jwt
from cryptography.hazmat.primitives.serialization import load_pem_private_key
from fastapi import HTTPException

CLAIM='https://purl.imsglobal.org/spec/lti/claim/'
AGS='https://purl.imsglobal.org/spec/lti-ags/claim/endpoint'
SCOPE='https://purl.imsglobal.org/spec/lti-ags/scope/score'
ROLE='http://purl.imsglobal.org/vocab/lis/v2/membership#'


def config():
    path=os.environ.get('CLARITY_LTI')
    if not path or not os.getenv('CLARITY_ORIGIN','').startswith('https://'):
        raise HTTPException(503,'Register your HTTPS LMS tool first')
    return json.loads(Path(path).read_text(encoding='utf8'))


def public_keys(c):
    key=load_pem_private_key(Path(c['key']).read_bytes(),password=None)
    pub=jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key(),as_dict=True)
    return {'keys':[dict(pub,kid=c['kid'],use='sig',alg='RS256')]}


def start(c,params,state,nonce,origin):
    query=dict(scope='openid',response_type='id_token',response_mode='form_post',
               client_id=c['client'],prompt='none',redirect_uri=origin+'/launch',
               login_hint=params['login_hint'],nonce=nonce,state=state)
    if params.get('lti_message_hint'):
        query['lti_message_hint']=params['lti_message_hint']
    return c['auth']+'?'+urlencode(query)


def scores_url(c,line):
    parts=urlsplit(line)
    if parts.scheme!='https' or parts.netloc not in c['grade_hosts'] or parts.username or parts.fragment:
        raise ValueError('Unknown grade endpoint')
    return parts._replace(path=parts.path.rstrip('/')+'/scores').geturl()


def verify(c,token,nonce,origin,groups=False):
    key=jwt.PyJWKClient(c['jwks'],timeout=6).get_signing_key_from_jwt(token).key
    data=jwt.decode(token,key,algorithms=['RS256'],audience=c['client'],issuer=c['issuer'],
                    options={'require':['iat','exp','sub','nonce','iss','aud']})
    multi=isinstance(data['aud'],list) and len(data['aud'])>1
    if (data['nonce']!=nonce or data[CLAIM+'version']!='1.3.0' or
        data[CLAIM+'message_type']!='LtiResourceLinkRequest' or
        data[CLAIM+'deployment_id']!=c['deployment'] or
        data[CLAIM+'target_link_uri']!=origin+'/launch' or
        ((multi or 'azp' in data) and data.get('azp')!=c['client'])):
        raise ValueError('Invalid platform context')
    roles=data[CLAIM+'roles']
    if not isinstance(roles,list) or not {ROLE+'Instructor',ROLE+'Learner'}.intersection(roles):
        raise ValueError('Role unavailable')
    methods=data.get('amr',[])
    if c.get('require_mfa') and (not isinstance(methods,list) or 'mfa' not in methods):
        raise ValueError('MFA claim required')
    if ROLE+'Instructor' in roles and c.get('instructor_domains'):
        domain=str(data.get('email','')).rpartition('@')[2].casefold()
        if data.get('email_verified') is not True or '@' not in str(data.get('email','')) or domain not in c['instructor_domains']:
            raise ValueError('Instructor email is outside allowed domains')
    identity=[c['issuer'],c['client'],c['deployment'],data[CLAIM+'context']['id'],data[CLAIM+'resource_link']['id']]
    room=hashlib.sha256(json.dumps(identity).encode()).hexdigest()
    endpoint=data.get(AGS,{})
    line=endpoint.get('lineitem','') if SCOPE in endpoint.get('scope',[]) else ''
    if line:
        scores_url(c,line)
    result=(room,data['sub'],ROLE+'Instructor' in roles,line)
    if groups:
        group=data.get(CLAIM+'custom',{}).get('clarity_group','')
        return (*result,group[:120] if isinstance(group,str) else '')
    return result


def publish(c,line,uid,grade):
    url=scores_url(c,line)
    stamp=int(time.time())
    assertion=jwt.encode(dict(iss=c['client'],sub=c['client'],aud=c.get('audience',c['token']),
                         iat=stamp,exp=stamp+120,jti=secrets.token_urlsafe()),
                         Path(c['key']).read_bytes(),algorithm='RS256',headers={'kid':c['kid']})
    auth=httpx.post(c['token'],timeout=8,data={
        'grant_type':'client_credentials','scope':SCOPE,'client_assertion':assertion,
        'client_assertion_type':'urn:ietf:params:oauth:client-assertion-type:jwt-bearer'})
    access=auth.raise_for_status().json()['access_token']
    httpx.post(url,timeout=8,headers={'Authorization':'Bearer '+access,
        'Content-Type':'application/vnd.ims.lis.v1.score+json'},json={
        'userId':uid,'scoreGiven':grade,'scoreMaximum':100,'activityProgress':'Completed',
        'gradingProgress':'FullyGraded','timestamp':datetime.now(timezone.utc).isoformat()
    }).raise_for_status()
