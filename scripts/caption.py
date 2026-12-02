# Looks at each dish's reference photo and writes a short description of how the food looks.
import json,os,re,time,io,urllib.request,torch
from PIL import Image
mode=os.environ.get('MODE','test'); shard=int(os.environ.get('SHARD','0')); shards=int(os.environ.get('SHARDS','1'))
B={b['id']:b for b in json.load(open('base.json'))}
ids=json.load(open('cap_test_ids.json')) if mode=='test' else sorted(B)
ids=[i for i in ids if B[i]['slug']][shard::shards]
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'}
def get(url,tries=3):
  for t in range(tries):
    try: return urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=40).read()
    except Exception as e: err=e; time.sleep(3*(t+1))
  raise err
def photo(slug):
  h=get(f'https://www.foodfusion.com/recipe/{slug}/').decode('utf-8','ignore')
  m=re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)',h) or re.search(r'content=["\']([^"\']+)["\'][^>]+property=["\']og:image',h)
  if not m: raise Exception('no og:image')
  return Image.open(io.BytesIO(get(m.group(1)))).convert('RGB')
from transformers import Qwen2VLForConditionalGeneration, AutoProcessor
torch.set_num_threads(os.cpu_count())
MID='Qwen/Qwen2-VL-2B-Instruct'
model=Qwen2VLForConditionalGeneration.from_pretrained(MID,torch_dtype=torch.float32,low_cpu_mem_usage=True).eval()
proc=AutoProcessor.from_pretrained(MID,min_pixels=256*28*28,max_pixels=400*28*28)
ASK=("Describe only how this food looks, for a food photographer, in one sentence of at most 45 words: "
     "the shape and colour of the food, the gravy or texture, the garnish, and the plate or bowl it is served in. "
     "Do not mention any text, logo, watermark, people, hands, brand names or the background.")
out={}
os.makedirs('capout',exist_ok=True)
for n,i in enumerate(ids):
  t=time.time()
  try:
    img=photo(B[i]['slug']); img.thumbnail((640,640))
    hint=f"This dish is {B[i]['name']}"+(f", made with {B[i]['main']}" if B[i]['main'] else '')+". Use the right food words for what you see (for example boiled eggs, koftas, kababs, roti). "
    msgs=[{'role':'user','content':[{'type':'image'},{'type':'text','text':hint+ASK}]}]
    text=proc.apply_chat_template(msgs,tokenize=False,add_generation_prompt=True)
    inp=proc(text=[text],images=[img],return_tensors='pt')
    with torch.no_grad(): o=model.generate(**inp,max_new_tokens=80,do_sample=False)
    cap=proc.batch_decode(o[:,inp['input_ids'].shape[1]:],skip_special_tokens=True)[0].strip()
    out[str(i)]=cap
    print(f"{n+1}/{len(ids)} {B[i]['name']} {time.time()-t:.0f}s | {cap}",flush=True)
  except Exception as e:
    print(f"{n+1}/{len(ids)} {B[i]['name']} FAILED {e}",flush=True)
  time.sleep(1)
json.dump(out,open(f'capout/cap_{mode}_{shard}.json','w'),ensure_ascii=False)
