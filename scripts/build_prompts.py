# Turns the descriptions into photo prompts, with the halal rules applied.
import json,re,glob,os
B=json.load(open('base.json'))
cap={}
for f in sorted(glob.glob('captions/*.json')): cap.update(json.load(open(f)))
HALAL=[(r'\s*instead of bacon',''),(r'saudi champagne|arabic champagne|champagne','sparkling apple fruit punch'),(r'\bmortadella\b','chicken cold cut'),
(r'\bbologna\b','chicken cold cut'),(r'\bpepperoni\b','beef pepperoni'),(r'\bsalami\b','chicken salami'),(r'\bsausages?\b','chicken sausage'),
(r'\bbacon\b','chicken'),(r'\bham\b','chicken'),(r'\bpork\b','beef'),(r'\bturkey breast\b','chicken breast'),(r'\bmargarita\b','fresh lemonade'),
(r'\bmojitos?\b','fresh lemonade'),(r'\bpina colada\b','pineapple coconut'),(r'\bmocktails?\b','fruit juice drink'),(r'fruit cocktail','mixed fruit'),
(r'\bcocktail\b','mixed fruit'),(r'\bwine glass(es)?\b','glass'),(r'\b(wine|beer|liquor|alcohol\w*|champagne)\b',''),(r'\ban alcohol.free\b','A'),
(r'\b(food fusion|watermark|logo|text)\b','')]
def halal(t):
  for p,r in HALAL: t=re.sub(p,r,t,flags=re.I)
  t=re.sub(r'(beef|chicken) (beef|chicken) ',r'\1 ',t,flags=re.I)
  return re.sub(r'\s+',' ',t).strip()
OV=json.load(open('overrides.json')) if os.path.exists('overrides.json') else {}
out=[];n=0
for b in B:
  c=cap.get(str(b['id']))
  if c:  # keep only sentences about the food (drop hands, people, logos, text)
    c=re.sub(r'\b(an?|the|someone\'s)?\s*(person|hand|hands)\s+(is\s+)?(holds?|holding|lifts?|lifting|picks?|picking)\s+(up\s+)?',' ',c,flags=re.I)
    parts=[x for x in re.split(r'(?<=[.!?])\s+',c) if not re.search(r'\b(hands?|fingers?|person|people|woman|man|logo|copyright|watermark|text|written|label|brand)\b',x,re.I)]
    c=' '.join(parts).strip()
  if c:
    n+=1
    p=f"{b['name']}. {c.rstrip('.')}. "+(f"Made with {b['main']}. " if b.get('main') else '')+"Pakistani home food, close-up food photography, natural light, appetizing, photorealistic"
  else: p=b['old']
  if b['name'] in OV: p=f"{b['name']}. {OV[b['name']]}. Pakistani home food, close-up food photography, natural light, appetizing, photorealistic"
  out.append({'id':b['id'],'cat':b['cat'],'name':b['name'],'prompt':halal(p),'alt':b['alt'],'file':b['file']})
json.dump(out,open('prompts2.json','w'),ensure_ascii=False,indent=0)
print('prompts with new description:',n,'of',len(out))
