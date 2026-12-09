# Uses a different saved version for dishes where a person chose it by eye.
import json,os,shutil,sys
f,src=sys.argv[1],sys.argv[2]
ch=json.load(open(f)); pk=json.load(open('review/picks.json')); P={o['id']:o for o in json.load(open('prompts6.json'))}
for i,k in ch.items():
  n=f"r{i}_{k}.webp"; s=f"{src}/{n}"
  if os.path.exists(s): shutil.copy(s,f"images_final/{P[int(i)]['file']}"); pk[i]=[n,pk.get(i,[n,0])[1]]; print('chose',n)
  else: print('missing',s)
json.dump(pk,open('review/picks.json','w'),indent=0)
