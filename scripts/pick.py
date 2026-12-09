# Keeps the closest of the 4 versions of each dish and makes check sheets.
import json,os,glob,shutil,PIL.ImageOps as O
from PIL import Image,ImageDraw,ImageFont
mode=os.environ.get('MODE','test'); src=os.environ.get('SRC','art'); dst=os.environ.get('DST','images2'); rev=os.environ.get('REV','review')
P={o['id']:o for o in json.load(open(os.environ.get('PROMPTS','prompts4.json')))}
sc={}
for f in glob.glob(f'{src}/**/scores_*.json',recursive=True): sc.update(json.load(open(f)))
files={os.path.basename(f):f for f in glob.glob(f'{src}/**/*.webp',recursive=True)}
for n in files:   # photos with no score still get used (score 0)
  if '_' in n: sc.setdefault(n,0.0)
best={}
for n,v in sc.items():
  i=int(n.split('_')[0][1:])
  if n in files and (i not in best or v>best[i][1]): best[i]=(n,v)
os.makedirs(dst,exist_ok=True); os.makedirs(rev,exist_ok=True)
old={}
if os.path.exists(f'{rev}/picks.json'): old=json.load(open(f'{rev}/picks.json'))
if os.environ.get('KEEPOLD')=='1':   # redo: keep the old photo when it was closer than all new versions
  for i in list(best):
    o=old.get(str(i))
    if o and o[1]>best[i][1]: print('kept old',i,o[1],'>',best[i][1]); best.pop(i)
for i,(n,v) in best.items(): shutil.copy(files[n],f"{dst}/{P[i]['file']}")
if os.environ.get('ALLDIR'):   # keep every version so a person can choose a different one
  os.makedirs(os.environ['ALLDIR'],exist_ok=True)
  for n,f in files.items():
    if '_' in n: shutil.copy(f,f"{os.environ['ALLDIR']}/{n}")
old.update({str(i):[n,v] for i,(n,v) in best.items()}); json.dump(old,open(f'{rev}/picks.json','w'),indent=0)
B=sorted([b for b in json.load(open('base.json')) if b['slug']],key=lambda b:b['id']); per=-(-len(B)//10); pos={}
for s in range(10):
  for k,b in enumerate(B[s*per:(s+1)*per]): pos[b['id']]=(f"refs2/s{s:02d}_{k//20:03d}.jpg",k%20)
def ref(i):
  if i not in pos or not os.path.exists(pos[i][0]): return None
  f,n=pos[i]; im=Image.open(f).convert('RGB'); x,y=(n%5)*320,(n//5)*262; c=im.crop((x,y,x+320,y+240)); bb=O.invert(c).getbbox()
  return c.crop(bb) if bb else c
try: F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',14)
except: F=ImageFont.load_default()
def cell(im,w=256,h=192):
  c=Image.new('RGB',(w,h),'#ddd')
  if im: im=im.copy(); im.thumbnail((w,h)); c.paste(im,((w-im.width)//2,(h-im.height)//2))
  return c
ids=sorted(best); w,h=256,192
# sheet A: real dish (left) next to our chosen photo (right), 20 dishes per sheet
for q in range(0,len(ids),20):
  g=ids[q:q+20]; s=Image.new('RGB',(w*2*4,(h+20)*5),'white'); d=ImageDraw.Draw(s)
  for m,i in enumerate(g):
    x,y=(m%4)*w*2,(m//4)*(h+20); s.paste(cell(ref(i)),(x,y)); s.paste(cell(Image.open(files[best[i][0]]).convert('RGB')),(x+w,y))
    d.text((x+3,y+h+2),f"{i} {P[i]['name']}"[:60],fill='black',font=F)
  s.save(f"{rev}/pair_{ids[q]:04d}.jpg",quality=78)
# sheet B: all 4 versions for the dishes that scored lowest (all in test)
low=sorted(ids,key=lambda i:best[i][1])[: (len(ids) if mode=='test' else 400)]
for q in range(0,len(low),6):
  g=low[q:q+6]; SN=int(os.environ.get('SEEDS','4')); s=Image.new('RGB',(w*(SN+1),(h+20)*len(g)),'white'); d=ImageDraw.Draw(s)
  for m,i in enumerate(g):
    y=m*(h+20); s.paste(cell(ref(i)),(0,y)); d.text((3,y+h+2),f"{i} {P[i]['name']}"[:34],fill='black',font=F)
    for k in range(SN):
      n=f"r{i}_{k}.webp"
      if n in files:
        s.paste(cell(Image.open(files[n]).convert('RGB')),(w*(k+1),y)); d.text((w*(k+1)+3,y+h+2),f"v{k} {sc.get(n,0):.3f}"+(' PICK' if n==best[i][0] else ''),fill='red' if n==best[i][0] else 'black',font=F)
  s.save(f"{rev}/low_{q//6:03d}.jpg",quality=78)
for f in glob.glob(f'{src}/**/err_*.txt',recursive=True): shutil.copy(f,f"{rev}/{os.path.basename(f)}")
print('picked',len(best))
