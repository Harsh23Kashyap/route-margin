"""Build an explicit runtime-only artifact, rejecting unexpected site files."""
from pathlib import Path
import hashlib,json,shutil
root=Path(__file__).resolve().parents[1];site=root/'site'
data=json.loads((site/'data/manifest.json').read_text())
allowed={'index.html','app.js','style.css','integrity.js','presentation.js','THIRD_PARTY_NOTICES.md','data/manifest.json'}
allowed|={'data/'+name for name in data}
allowed|={'fonts/'+name for name in ['fraunces-normal-100-900-latin.woff2','public-sans-normal-100-900-latin.woff2','fraunces-OFL.txt','public-sans-OFL.txt']}
actual={str(p.relative_to(site)) for p in site.rglob('*') if p.is_file()};assert actual==allowed,(actual-allowed,allowed-actual)
manifest={name:hashlib.sha256((site/name).read_bytes()).hexdigest() for name in sorted(allowed)}
out=root/'_site'
if out.exists():shutil.rmtree(out)
shutil.copytree(site,out)
(root/'SITE_MANIFEST.json').write_text(json.dumps({'files':manifest},indent=2)+'\n')
print(json.dumps({'runtime_files':len(allowed),'runtime_bytes':sum((site/name).stat().st_size for name in allowed)}))
