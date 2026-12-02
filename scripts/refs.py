# Collects small reference thumbnails of each dish into numbered sheets, so the dish look can be described by hand.
import json,os,re,io,time,urllib.request
from PIL import Image, ImageDraw, ImageFont
shard=int(os.environ.get('SHARD','0')); shards=int(os.environ.get('SHARDS','1'))
B=[b for b in json.load(open('base.json')) if b['slug']]
B.sort(key=lambda b:b['id'])
per=-(-len(B)//shards); mine=B[shard*per:(shard+1)*per]
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'}
def get(u):
  for t in range(3):
    try: return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=40).read()
    except Exception as e: err=e; time.sleep(3*(t+1))
  raise err
try: F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',15)
except: F=ImageFont.load_default()
W,H,C,R=320,240,5,4
os.makedirs('refs',exist_ok=True); miss=[]
for k in range(0,len(mine),C*R):
  grp=mine[k:k+C*R]; s=Image.new('RGB',(W*C,(H+22)*R),'white'); d=ImageDraw.Draw(s)
  for n,b in enumerate(grp):
    x,y=(n%C)*W,(n//C)*(H+22)
    try:
      h=get(f"https://www.foodfusion.com/recipe/{b['slug']}/").decode('utf-8','ignore')
      m=re.search(r'property=["\']og:image["\'][^>]+content=["\']([^"\']+)',h) or re.search(r'content=["\']([^"\']+)["\'][^>]+property=["\']og:image',h)
      im=Image.open(io.BytesIO(get(m.group(1)))).convert('RGB'); im.thumbnail((W,H)); s.paste(im,(x+(W-im.width)//2,y+(H-im.height)//2))
    except Exception as e: miss.append(b['id']); d.text((x+10,y+100),'NO PHOTO',fill='red',font=F)
    d.text((x+3,y+H+2),f"{b['id']} {b['name']}"[:38],fill='black',font=F)
    time.sleep(0.5)
  s.save(f"refs/s{shard:02d}_{k//(C*R):03d}.jpg",quality=72)
  print(shard,k,flush=True)
json.dump(miss,open(f'refs/missing_{shard:02d}.json','w'))
