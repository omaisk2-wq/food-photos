import json,os,sys
P={o['file']:o for o in json.load(open('prompts.json'))}
for d in sorted(x for x in os.listdir('.') if os.path.isdir(x) and (x.startswith('test') or x=='images')):
  fs=sorted(f for f in os.listdir(d) if f.endswith('.webp'))
  rows=[f'<figure><img src="{f}" alt="{P[f]["alt"]}" loading="lazy" width="448"><figcaption>{P[f]["name"]}</figcaption></figure>' for f in fs if f in P]
  open(f'{d}/README.md','w').write(f'# {d} ({len(fs)} images)\n\n'+'\n'.join(rows)+'\n')
