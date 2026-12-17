from classroom_test import s, client, call, tempfile, Path, json

with tempfile.TemporaryDirectory() as folder:
    s.DB=Path(folder)/'class.db'
    with s.connection() as db:
        teacher,a,b,c,d=[client(s.session(db,'room',name,i==0)) for i,name in enumerate(['Grader','LearnerA','LearnerB','LearnerC','LearnerD'])]
        other=client(s.session(db,'another','OtherTeacher',True))
    call(teacher,'configure',409,policy=dict(practice=True,index=True,delay=True,due=9999999999))
    call(teacher,'configure',policy=dict(practice=True,index=True,blind=True))
    draft='This private document should disappear'
    receipt=call(a,'submit',body=draft,stage='draft',report='none')['papers'][0]['paper']
    call(b,'request_delete',409,paper=receipt)
    call(a,'request_delete',paper=receipt)
    call(a,'approve_delete',409,paper=receipt)
    call(other,'approve_delete',409,paper=receipt)
    call(teacher,'approve_delete',paper=receipt)
    assert not call(a)['papers'] and not call(teacher)['papers']
    receipt2=call(a,'submit',body='Keep this outline',stage='outline',report='none')['papers'][0]['paper']
    call(a,'request_delete',paper=receipt2)
    call(teacher,'reject_delete',paper=receipt2)
    assert call(a)['papers'][0]['request']=='rejected'
    call(a,'audit_csv',403)
    result=teacher.post('/room/action',json=dict(op='audit_csv',query='delete')).text
    assert 'LearnerA' not in result and 'approve_delete' in result and 'reject_delete' in result and 'submit' not in result
    assert 'LearnerA' not in json.dumps(call(teacher))
    assert 'audit' not in call(a)
    call(a,'practice_check',409,body=draft)
    passage='The tree shades a small house'
    for learner in [b,c,d]:
        call(learner,'submit',stage='final',body=passage,report='none')
    check=call(a,'practice_check',body=passage+' private_test_text')
    assert check=={'matched':6,'total':7}
    with s.connection() as db:
        dump='\n'.join(db.iterdump())
        assert draft not in dump and 'private_test_text' not in dump
    alias=next(x['uid'] for x in call(teacher)['papers'] if x['stage']=='final')
    review=dict(text=passage,notes=[],rubric=[4,1,1,1],weights=[70,10,10,0])
    call(teacher,'grade',400,uid=alias,review=review)
    review['weights']=[70,10,10,10]
    call(teacher,'grade',uid=alias,review=review)
    with s.connection() as db:
        assert json.loads(db.execute('SELECT payload FROM marks').fetchone()[0])['grade']==77.5
    print('Withdrawal permissions, anonymized audit exports, temporary checks and weighted marks passed')

from classroom import sync
from unittest.mock import patch
with tempfile.TemporaryDirectory() as folder:
    s.DB=Path(folder)/'sync.db'
    with s.connection() as db:
        s.session(db,'gradebook','Teacher',True,'https://example.org/line')
        db.execute('INSERT INTO grades VALUES(?,?,?,0)',('gradebook','learner','{"grade":77.5}'))
    with patch.object(sync.lti,'config',return_value={}),patch.object(sync.lti,'publish') as publish:
        assert sync.run('gradebook')['candidates']==1
        assert sync.run('different',True)['sent']==0
        publish.assert_not_called()
        publish.side_effect=OSError('offline')
        assert sync.run('gradebook',True)['failed']==1
        publish.side_effect=None
        assert sync.run('gradebook',True)['sent']==1
        assert publish.call_args.args[-1]==77.5
        assert sync.run('gradebook',True)['candidates']==0
        assert publish.call_count==2
print('Dry run, failed sync, retry and duplicate prevention passed with a simulated gradebook')
