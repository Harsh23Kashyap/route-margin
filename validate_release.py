"""Compare every public replay projection with the sealed first evidence."""
from pathlib import Path
import json,gzip,hashlib
root=Path(__file__).resolve().parent;data=root/'site/data'
manifest=json.loads((data/'manifest.json').read_text());expected=set(manifest)|{'manifest.json'}
assert {p.name for p in data.iterdir() if p.is_file()}==expected
for name,row in manifest.items():
 b=(data/name).read_bytes();assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256'],name
analysis=json.loads((root/'first-results/analysis.json').read_text());overview=json.loads((data/'overview.json').read_text());assert overview['primary']==analysis['primary'];assert len(overview['queries'])==56
trials=0;points=0
for index,path in enumerate(sorted((root/'first-results').glob('*-query.json.gz'))):
 with gzip.open(path,'rt') as f:raw=json.load(f)
 projected=json.loads((data/f'query-{index:02}.json').read_text());assert projected['summary']==overview['queries'][index];assert projected['summary']['query']==raw['query']
 source=(root/'source-inputs'/raw['query']).read_bytes();assert projected['source_query_sha256']==hashlib.sha256(source).hexdigest();assert projected['source_level']==json.loads(source)['level_json']
 replay={r['candidate_id']:r for r in raw['replays']}
 for candidate in projected['candidates']:
  original=next(c for c in raw['candidates'] if c['id']==candidate['id'])
  assert {k:v for k,v in candidate.items() if k!='trials'}=={k:v for k,v in original.items() if k not in ['actions','positions']}
  assert len(candidate['trials'])==(25 if original['valid_success'] else 0)
  for meta in candidate['trials']:
   t=json.loads((data/meta['resource']).read_text());lane=meta['lane'];record=replay[candidate['id']];assert t['outcome']==record['outcomes'][lane]
   assert t['positions']==[step[lane] for step in record['positions'][:t['outcome']['event_step']]]
   assert t['actions']==original['actions'];assert t['query_index']==index and t['candidate_id']==candidate['id'];trials+=1;points+=len(t['positions'])
assert trials==650
seal=json.loads((root/'SCIENTIFIC_SEAL.json').read_text());assert all(hashlib.sha256((root/p).read_bytes()).hexdigest()==h for p,h in seal['files'].items())
receipt={'passed':True,'query_projections':56,'trial_projections':trials,'recorded_position_rows':points,'data_files':len(manifest),'first_evidence_seals':len(seal['files']),'scope':'Every projected geometry, candidate, outcome, action sequence and visible trace row checked against original sealed evidence.'}
(root/'qa/release-projection-validation.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
