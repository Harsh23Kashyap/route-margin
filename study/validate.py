"""Independent saved-evidence arithmetic and mask checks; not a second physics engine."""
import argparse
import gzip
import hashlib
import json
from fractions import Fraction
from pathlib import Path
import numpy as np


def seed(*parts):
    return int.from_bytes(hashlib.sha256('|'.join(map(str,parts)).encode()).digest()[:4],'big')


def validate(directory):
    terminal=json.loads((directory/'terminal.json').read_text())
    files=sorted(directory.glob('*-query.json.gz'))
    assert len(files)==terminal['attempted']
    inventory=json.loads((Path(__file__).resolve().parents[1]/'QUERY_INPUT_INVENTORY.json').read_text())
    expected=[x['path'] for x in inventory['queries']]
    assert [x['query'] for x in terminal['states']]==expected[:len(files)]
    analysis=json.loads((directory/'analysis.json').read_text())
    by_query={r['query']:r for r in analysis['queries']}
    diffs=[];calls=0;masked=0;covered=0
    for index,path in enumerate(files):
        with gzip.open(path,'rt') as f:q=json.load(f)
        if q['state']!='complete':
            assert analysis['primary'] is None
            continue
        assert len(q['candidates'])==8
        candidates={c['id']:c for c in q['candidates'] if c['valid_success']}
        assert len({c['id'] for c in q['candidates']})==8
        for c in q['candidates']:
            assert c['length']==len(c['actions'])==len(c['positions'])
            assert 0<c['length']<=q['step_cap']
            for a in c['actions']:
                assert len(a)==4 and all(isinstance(v,int) and 0<=v<limit for v,limit in zip(a,[2,8,3,2]))
            if c['valid_success']:
                assert c['event']=='success'
                assert q['jump_cap'] is None or c['jumps']<=q['jump_cap']
        replays={r['candidate_id']:r for r in q['replays']}
        assert set(replays)==set(candidates)
        for cid,r in replays.items():
            assert len(r['outcomes'])==25
            assert len(r['positions'])==r['batch_steps']
            for lane,o in enumerate(r['outcomes']):
                assert o['lane']==lane
                assert o['group']==('nominal' if lane==0 else 'screen' if lane<=8 else 'heldout')
                expected=[]
                if lane:
                    group='screen' if lane<=8 else 'heldout'
                    trial=lane-1 if lane<=8 else lane-9
                    expected=np.flatnonzero(np.random.default_rng(seed('action-loss-v1',q['query'],group,trial)).random(q['step_cap'])<.02).tolist()
                assert o['loss_steps']==expected
                assert o['success']==(o['event']=='success')
                assert 0<o['event_step']<=q['step_cap']
                if o['success']:
                    assert q['jump_cap'] is None or o['jumps']<=q['jump_cap']
                calls+=1;masked+=len(expected)
            assert r['outcomes'][0]['success']
        shortest=min(candidates,key=lambda i:(candidates[i]['length'],i)) if candidates else None
        def screen(i):return sum(o['success'] for o in replays[i]['outcomes'][1:9])
        screened=min(candidates,key=lambda i:(-screen(i),candidates[i]['length'],i)) if candidates else None
        row=by_query[q['query']]
        assert row['selected']['shortest']==shortest and row['selected']['screened']==screened
        for method,cid in row['selected'].items():
            count=0 if cid is None else sum(o['success'] for o in replays[cid]['outcomes'][9:])
            assert row['heldout_success_counts'][method]==count
        delta=Fraction(0) if shortest is None else Fraction(sum(o['success'] for o in replays[screened]['outcomes'][9:])-sum(o['success'] for o in replays[shortest]['outcomes'][9:]),16)
        assert float(delta)==row['difference'];diffs.append(delta);covered+=bool(candidates)
    if terminal['all_complete']:
        assert len(files)==len(diffs)==56
        assert abs(float(sum(diffs,Fraction())/56)-analysis['primary']['mean_heldout_difference'])<1e-14
        assert analysis['primary']['pool_covered_queries']==covered
    else:
        assert analysis['primary'] is None
    return {'passed':True,'query_files':len(files),'replay_lanes':calls,'mask_entries_checked':masked,
            'arithmetic':'independent exact rational primary','scope':'Saved evidence, fixed masks, selector choices and counts; does not independently implement physics.'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);a=p.parse_args();result=validate(a.directory)
    with (a.directory/'independent-validation.json').open('x') as f:json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps(result))
