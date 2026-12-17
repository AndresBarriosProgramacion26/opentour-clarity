"""One-shot, opt-in LTI AGS worker. Defaults to a dry run."""
import argparse
import json
from . import server, lti, activity, policy


def run(room,apply=False,limit=20):
    if not 1<=limit<=100 or not room:
        raise ValueError('Choose a room and a limit between 1 and 100.')
    with server.connection() as db:
        targets=db.execute("""SELECT g.uid FROM grades g JOIN rooms r USING(room)
          WHERE g.room=? AND g.synced=0 AND r.line<>'' ORDER BY g.uid LIMIT ?""",(room,limit)).fetchall()
        if policy.held(policy.settings(db,room)):
            targets=[]
    stats=dict(candidates=len(targets),sent=0,failed=0)
    if not apply or not targets:
        return stats
    config=lti.config()
    for uid, in targets:
        # Serialize with teacher edits. Re-read the current score on every attempt.
        with server.connection() as db:
            row=db.execute("""SELECT line,payload FROM grades JOIN rooms USING(room)
                WHERE room=? AND uid=? AND synced=0 AND line<>''""",(room,uid)).fetchone()
            if not row or policy.held(policy.settings(db,room)):
                continue
            actor={'room':room,'uid':'AGS worker','teacher':True}
            try:
                lti.publish(config,row['line'],uid,json.loads(row['payload'])['grade'])
            except Exception:
                stats['failed']+=1
                activity.record(db,actor,'sync_failed',uid)
                continue
            db.execute('UPDATE grades SET synced=1 WHERE room=? AND uid=?',(room,uid))
            activity.record(db,actor,'sync_sent',uid)
            stats['sent']+=1
    return stats


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--room',required=True)
    parser.add_argument('--limit',type=int,default=20)
    parser.add_argument('--apply',action='store_true')
    result=run(**vars(parser.parse_args()))
    print(json.dumps(result))
    raise SystemExit(int(result['failed']>0))
