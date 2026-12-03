# Gets the real dish photos of each recipe page (only to look at and to compare our photos with; they are never used inside our photos).
import json,os,re,io,time,urllib.request,numpy as np,torch
from PIL import Image, ImageDraw, ImageFont
from transformers import CLIPModel, CLIPProcessor
shard=int(os.environ.get('SHARD','0')); shards=int(os.environ.get('SHARDS','1'))
B=sorted([b for b in json.load(open('base.json')) if b['slug']],key=lambda b:b['id'])
per=-(-len(B)//shards); mine=B[shard*per:(shard+1)*per]
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'}
def get(u):
  for t in range(3):
    try: return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=40).read()
    except Exception as e: err=e; time.sleep(3*(t+1))
  raise err
M='openai/clip-vit-large-patch14'; model=CLIPModel.from_pretrained(M).eval(); proc=CLIPProcessor.from_pretrained(M)
T=["a clean close-up photo of a finished cooked dish of food, served","a photo of a person's hand holding food","a video thumbnail with big words written on it","a photo of raw ingredients before cooking","a collage of several small photos"]
with torch.no_grad():
  te=model.get_text_features(**proc(text=T,return_tensors='pt',padding=True)); te=te/te.norm(dim=-1,keepdim=True)
try: F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',15)
except: F=ImageFont.load_default()
W,H,C,R=320,240,5,4
os.makedirs('refs2',exist_ok=True); info={}; E={}
for k in range(0,len(mine),C*R):
  grp=mine[k:k+C*R]; s=Image.new('RGB',(W*C,(H+22)*R),'white'); d=ImageDraw.Draw(s)
  for n,b in enumerate(grp):
    x,y=(n%C)*W,(n//C)*(H+22)
    try:
      h=get(f"https://www.foodfusion.com/recipe/{b['slug']}/").decode('utf-8','ignore')
      urls=[]
      for u in re.findall(r'https://media\.foodfusion\.com/[^"\'\s?]+-300x225\.(?:jpg|jpeg|png|webp)',h):
        if u not in urls and u.replace('-300x225','-150x150') in h: urls.append(u)
      if not urls:
        m=re.search(r'property=["\']og:image["\'][^>]+content=["\']([^"\']+)',h); urls=[m.group(1)] if m else []
      ims=[Image.open(io.BytesIO(get(u))).convert('RGB') for u in urls[:6]]
      with torch.no_grad():
        ie=model.get_image_features(**proc(images=ims,return_tensors='pt')); ie=ie/ie.norm(dim=-1,keepdim=True)
      p=(100*ie@te.T).softmax(-1)[:,0].numpy()
      best=int(p.argmax()); keep=[j for j in range(len(ims)) if p[j]>=0.5*p[best]]
      E[b['id']]=ie[keep].numpy().astype(np.float16); info[b['id']]={'urls':urls[:6],'best':best,'clean':[round(float(v),2) for v in p]}
      im=ims[best].copy(); im.thumbnail((W,H)); s.paste(im,(x+(W-im.width)//2,y+(H-im.height)//2))
    except Exception as e: d.text((x+10,y+100),'NO PHOTO',fill='red',font=F)
    d.text((x+3,y+H+2),f"{b['id']} {b['name']}"[:38],fill='black',font=F)
    time.sleep(0.3)
  s.save(f"refs2/s{shard:02d}_{k//(C*R):03d}.jpg",quality=80)
  print(shard,k,flush=True)
json.dump(info,open(f'refs2/info_{shard:02d}.json','w'))
np.savez_compressed(f'refs2/emb_{shard:02d}.npz',**{str(i):v for i,v in E.items()})
