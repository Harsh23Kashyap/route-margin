"""Predeclared selector comparison; never exclude an empty candidate pool."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import numpy as np


def selectors(query):
    pool=[c for c in query['candidates'] if c['valid_success']]
    if not pool:
        return {k:None for k in ['fixed_order','shortest','hash','screened']}
    rep={x['candidate_id']:x for x in query['replays']}
    screen=lambda c:sum(x['success'] for x in rep[c['id']]['outcomes'] if x['group']=='screen')
    return {
        'fixed_order':min(pool,key=lambda c:c['id'])['id'],
        'shortest':min(pool,key=lambda c:(c['length'],c['id']))['id'],
        'hash':min(pool,key=lambda c:hashlib.sha256(f"fixed-selector-v1|{query['query']}|{c['id']}".encode()).digest())['id'],
        'screened':min(pool,key=lambda c:(-screen(c),c['length'],c['id']))['id'],
    }


def analyze(directory):
    terminal=json.loads((directory/'terminal.json').read_text())
    files=sorted(directory.glob('*-query.json.gz'))
    rows=[]
    for path in files:
        with gzip.open(path,'rt') as f:q=json.load(f)
        if q['state']!='complete':
            rows.append({'query':q['query'],'family':q['family'],'state':q['state']})
            continue
        chosen=selectors(q);rep={x['candidate_id']:x for x in q['replays']}
        successes={k:0 if v is None else sum(x['success'] for x in rep[v]['outcomes'] if x['group']=='heldout') for k,v in chosen.items()}
        rows.append({'query':q['query'],'family':q['family'],'state':'complete','candidate_pool_size':len(rep),
                     'selected':chosen,'heldout_success_counts':successes,'heldout_trials':16,
                     'difference':(successes['screened']-successes['shortest'])/16,
                     'candidate_world_steps':q['candidate_batch_steps']*8,
                     'replay_world_steps':sum(x['batch_steps']*25 for x in q['replays'])})
    valid=terminal['all_complete'] and len(rows)==56 and all(x['state']=='complete' for x in rows)
    result={'primary_state':'complete' if valid else 'incomplete_no_survivor_average','primary':None,'queries':rows}
    if not valid:
        return result
    diff=np.array([x['difference'] for x in rows]);families=sorted(set(x['family'] for x in rows))
    rng=np.random.default_rng(2026121601);boot=[]
    for _ in range(10000):
        sample=rng.choice(families,len(families),replace=True)
        indices=[i for family in sample for i,r in enumerate(rows) if r['family']==family]
        boot.append(float(diff[indices].mean()))
    covered=[x for x in rows if x['candidate_pool_size']]
    result['primary']={'query_count':56,'family_count':len(families),'mean_heldout_difference':float(diff.mean()),
                       'paired_family_bootstrap_95':np.quantile(boot,[.025,.975]).tolist(),
                       'higher':int((diff>0).sum()),'lower':int((diff<0).sum()),'tied':int((diff==0).sum()),
                       'pool_covered_queries':len(covered),'conditional_mean_difference':None if not covered else sum(x['difference'] for x in covered)/len(covered),
                       'macro_success_rates':{k:sum(x['heldout_success_counts'][k] for x in rows)/(56*16) for k in rows[0]['selected']},
                       'candidate_world_steps':sum(x['candidate_world_steps'] for x in rows),
                       'replay_world_steps':sum(x['replay_world_steps'] for x in rows)}
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);a=p.parse_args()
    result=analyze(a.directory);target=a.directory/'analysis.json'
    with target.open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({k:v for k,v in result.items() if k!='queries'}))
