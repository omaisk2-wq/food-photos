# Makes food photos on a CPU with free open-source models (Hugging Face diffusers).
import json,os,sys,time,torch
from PIL import Image
model=os.environ.get('MODEL','A'); mode=os.environ.get('MODE','test')
shard=int(os.environ.get('SHARD','0')); shards=int(os.environ.get('SHARDS','1'))
PF=os.environ.get('PROMPTS','prompts.json'); OUTD=os.environ.get('OUTDIR','images')
P={o['id']:o for o in json.load(open(PF))}
if mode=='test': ids=json.load(open(os.environ.get('TESTIDS','test_ids.json')))
elif mode=='redo': ids=json.load(open(os.environ.get('REDOIDS','redo_ids.json')))   # remake these even if a photo exists
else: ids=[i for i in sorted(P) if not os.path.exists(OUTD+'/'+P[i]['file'])]
T0=time.time(); BUDGET=float(os.environ.get('BUDGET','290'))*60   # stop making photos in time so scoring always runs
SEEDS=int(os.environ.get('SEEDS','1'))
nm=lambda i,k: P[i]['file'] if SEEDS==1 else P[i]['file'].replace('.webp',f'_{k}.webp')
jobs=[(i,k) for i in ids for k in range(SEEDS)][shard::shards]
out=f"out/{os.environ.get('TESTDIR','test2-'+model) if mode=='test' else ('redo' if mode=='redo' else OUTD)}"; os.makedirs(out,exist_ok=True)
NEG=("many small bowls of spices, scattered spices, cluttered table, extra side dishes, wine, wine glass, champagne, champagne flute, liquor bottle, alcohol, beer, cocktail glass, cigarette, pork, bacon, ham, text, words, letters, watermark, logo, people, hands, fingers, cartoon, illustration, painting, drawing, 3d render, "
     "blurry, deformed, ugly, low quality, plastic, oversaturated, cutlery in food, duplicate plates")
torch.set_num_threads(os.cpu_count())
if model=='A':
  from diffusers import StableDiffusionXLPipeline, DPMSolverMultistepScheduler
  pipe=StableDiffusionXLPipeline.from_pretrained('SG161222/RealVisXL_V5.0_Lightning',torch_dtype=torch.float32,low_cpu_mem_usage=True)
  pipe.scheduler=DPMSolverMultistepScheduler.from_config(pipe.scheduler.config,use_karras_sigmas=True,algorithm_type='sde-dpmsolver++')
  kw=dict(num_inference_steps=6,guidance_scale=1.5,width=896,height=672)
else:
  from diffusers import StableDiffusionPipeline, AutoencoderKL, DPMSolverMultistepScheduler
  vae=AutoencoderKL.from_pretrained('stabilityai/sd-vae-ft-mse',torch_dtype=torch.float32)
  pipe=StableDiffusionPipeline.from_pretrained('SG161222/Realistic_Vision_V6.0_B1_noVAE',vae=vae,torch_dtype=torch.float32,safety_checker=None,requires_safety_checker=False)
  pipe.scheduler=DPMSolverMultistepScheduler.from_config(pipe.scheduler.config,use_karras_sigmas=True)
  kw=dict(num_inference_steps=22,guidance_scale=5,width=768,height=576)
pipe.set_progress_bar_config(disable=True)
I2I=None
if model=='A' and any(P[i].get('init') for i in ids):   # start from a good existing photo and change only what is needed
  from diffusers import StableDiffusionXLImg2ImgPipeline
  I2I=StableDiffusionXLImg2ImgPipeline(**pipe.components); I2I.set_progress_bar_config(disable=True)
import traceback
def logerr(tag):
  os.makedirs(out,exist_ok=True); open(f"{out}/err_{shard:03d}.txt",'a').write(tag+'\n'+traceback.format_exc()+'\n')
for n,(i,k) in enumerate(jobs):
  f=f"{out}/{nm(i,k)}"
  if time.time()-T0>BUDGET: print('time budget reached, stopping at',n,flush=True); break
  if os.path.exists(f) or (mode=='full' and os.path.exists(f"{OUTD}/{P[i]['file']}")): continue
  t=time.time()
  try:
    a=dict(prompt=P[i]['prompt'],negative_prompt=NEG+(', '+P[i]['neg'] if P[i].get('neg') else ''),generator=torch.Generator().manual_seed(1000+i+7919*k+int(os.environ.get('SEEDOFF','0'))))
    if P[i].get('init') and I2I is not None:
      st=P[i]['strength'][k%len(P[i]['strength'])]
      src=Image.open(OUTD+'/'+P[i]['init']).convert('RGB').resize((kw['width'],kw['height']))
      img=I2I(image=src,strength=st,num_inference_steps=12,guidance_scale=kw['guidance_scale'],**a).images[0]
    else: img=pipe(**a,**kw).images[0]
    img.save(f,'WEBP',quality=82,method=6)
  except Exception: logerr(f'gen {i} {k}'); continue
  print(f"{n+1}/{len(jobs)} {P[i]['name']} {time.time()-t:.0f}s",flush=True)

# Score every photo: how close it looks to the real dish photos (used only to compare).
def score_all():
  import gc,glob,numpy as np
  global pipe
  del pipe; gc.collect()
  from transformers import CLIPModel, CLIPProcessor
  M='openai/clip-vit-large-patch14'; cm=CLIPModel.from_pretrained(M).eval(); pr=CLIPProcessor.from_pretrained(M)
  R={}
  for z in glob.glob('refs2/emb_*.npz'):
    for key,v in np.load(z).items(): R[int(key)]=torch.tensor(v.astype(np.float32))
  sc={}
  for i,k in jobs:
    f=f"{out}/{nm(i,k)}"
    if not os.path.exists(f): continue
    with torch.no_grad():
      e=cm.get_image_features(**pr(images=[Image.open(f).convert('RGB')],return_tensors='pt')); e=e/e.norm(dim=-1,keepdim=True)
      if i in R: v=float((e@R[i].T).max())
      else:
        t=cm.get_text_features(**pr(text=[P[i]['prompt']],return_tensors='pt',padding=True,truncation=True)); t=t/t.norm(dim=-1,keepdim=True); v=float(e@t.T)+0.5
    sc[nm(i,k)]=round(v,4)
  json.dump(sc,open(f"{out}/scores_{shard:03d}.json",'w'))
if os.environ.get('SCORE')=='1':
  try: score_all()
  except Exception: logerr('score')
