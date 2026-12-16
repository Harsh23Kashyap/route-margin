"""Independent grouped sufficient-statistic bootstrap and extra baseline audit."""
import gzip,json,hashlib,math
from pathlib import Path
from collections import defaultdict
import numpy as np
root=Path(__file__).resolve().parents[1];out=root/'first-results';analysis=json.loads((out/'analysis.json').read_text());groups=defaultdict(lambda:[0,0])
for row in analysis['queries']:
 groups[row['family']][0]+=row['heldout_success_counts']['screened']-row['heldout_success_counts']['shortest'];groups[row['family']][1]+=16
names=sorted(groups);rng=np.random.default_rng(2026121601);values=[]
for _ in range(10000):
 selected=rng.choice(len(names),size=len(names),replace=True)
 numerator=sum(groups[names[int(i)]][0] for i in selected);denominator=sum(groups[names[int(i)]][1] for i in selected);values.append(numerator/denominator)
ci=np.quantile(values,[.025,.975]).tolist();assert np.allclose(ci,analysis['primary']['paired_family_bootstrap_95'],rtol=0,atol=1e-14)
rows={r['query']:r for r in analysis['queries']};checked=0
for path in sorted(out.glob('*-query.json.gz')):
 with gzip.open(path,'rt') as f:q=json.load(f)
 pool=[c for c in q['candidates'] if c['valid_success']]
 expected_first=min((c['id'] for c in pool),default=None)
 expected_hash=min(pool,key=lambda c:hashlib.sha256(('fixed-selector-v1|'+q['query']+'|'+str(c['id'])).encode()).digest())['id'] if pool else None
 assert rows[q['query']]['selected']['fixed_order']==expected_first
 assert rows[q['query']]['selected']['hash']==expected_hash
 checked+=1
receipt={'passed':True,'query_count':checked,'family_bootstrap_recomputed_from_integer_totals':ci,'fixed_id_and_hash_baselines_checked':True,'no_physics_rerun':True}
(root/'qa/additional-independent-arithmetic.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
