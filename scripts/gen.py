# Makes food photos on a CPU with free open-source models (Hugging Face diffusers).
import json,os,sys,time,torch
from PIL import Image
model=os.environ.get('MODEL','A'); mode=os.environ.get('MODE','test')
shard=int(os.environ.get('SHARD','0')); shards=int(os.environ.get('SHARDS','1'))
PF=os.environ.get('PROMPTS','prompts.json'); OUTD=os.environ.get('OUTDIR','images')
P={o['id']:o for o in json.load(open(PF))}
ids=json.load(open(os.environ.get('TESTIDS','test_ids.json'))) if mode=='test' else [i for i in sorted(P) if not os.path.exists(OUTD+'/'+P[i]['file'])]
ids=ids[shard::shards]
out=f"out/{os.environ.get('TESTDIR','test2-'+model) if mode=='test' else OUTD}"; os.makedirs(out,exist_ok=True)
NEG=("wine, wine glass, champagne, champagne flute, liquor bottle, alcohol, beer, cocktail glass, cigarette, pork, bacon, ham, text, words, letters, watermark, logo, people, hands, fingers, cartoon, illustration, painting, drawing, 3d render, "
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
for n,i in enumerate(ids):
  f=f"{out}/{P[i]['file']}"
  if os.path.exists(f): continue
  t=time.time()
  img=pipe(prompt=P[i]['prompt'],negative_prompt=NEG,generator=torch.Generator().manual_seed(1000+i),**kw).images[0]
  img.save(f,'WEBP',quality=82,method=6)
  print(f"{n+1}/{len(ids)} {P[i]['name']} {time.time()-t:.0f}s",flush=True)
