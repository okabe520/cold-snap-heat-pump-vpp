"""Read-only archive integrity, links, privacy and figure-count validation."""
from pathlib import Path
import hashlib,json,re,sys,gzip,xml.etree.ElementTree as ET
from urllib.parse import unquote
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 manifest=json.loads((ROOT/'FINAL_ARCHIVE_SHA256.json').read_text(encoding='utf-8'))
 for name,digest in manifest['files'].items():
  assert sha(ROOT/name)==digest,'Payload checksum changed: '+name
 for name,digest in manifest['protected_numerical_sources'].items():
  assert sha(ROOT/name)==digest,'Frozen numerical source changed: '+name
 broken=[];paths=[];secrets=[]
 for p in ROOT.rglob('*'):
  if not p.is_file() or any(x in p.parts for x in ('.git','.cache','.reproduction','__pycache__','.venv')):continue
  if p.suffix not in ('.md','.py','.json','.txt','.csv','.svg','.gz'):continue
  s=gzip.decompress(p.read_bytes()).decode('utf-8-sig') if p.suffix=='.gz' else p.read_text(encoding='utf-8-sig')
  if re.search(r'C:[/\\]Users[/\\]|/mnt/'+'data/',s):paths.append(p.relative_to(ROOT).as_posix())
  if re.search(r'(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)',s):secrets.append(p.relative_to(ROOT).as_posix())
  # Template links are evaluated after rendering into results/, not in templates/.
  if p.suffix=='.md' and p.parent!=ROOT/'templates':
   for link in re.findall(r'\]\(([^)]+)\)',s):
    link=unquote(link.strip('<>').split('#')[0])
    if not link or re.match(r'^[a-zA-Z]+://',link) or link.startswith('mailto:'):continue
    if not (p.parent/link).exists():broken.append([p.relative_to(ROOT).as_posix(),link])
 assert not paths,('Absolute user paths',paths)
 assert not secrets,('Credential candidates',secrets)
 assert not broken,('Broken local Markdown links',broken)
 figures=list((ROOT/'figures').rglob('*.png'));svgs=list((ROOT/'figures').rglob('*.svg'))
 assert len(figures)==len(svgs)==12
 assert len(list((ROOT/'figures/MAIN').glob('*.png')))==8
 assert len(list((ROOT/'figures/BACKUP').glob('*.png')))==4
 from PIL import Image
 for p in figures:
  with Image.open(p) as im:assert im.width>1000 and im.height>500;im.verify()
 for p in svgs:ET.parse(p)
 print(json.dumps({'payload_hashes':'PASS','protected_numerical_sources':'PASS','local_links':'PASS','privacy_scan':'PASS','figure_integrity':'PASS','png':12,'svg':12},indent=2))
if __name__=='__main__':main()
