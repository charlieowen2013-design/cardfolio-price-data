"""Match Cardmarket singles (p3) to English YGOJSON prints (ygsets, ygcards).
Only join a unique product and print in the same named expansion. The image's
edition is retained explicitly. Inputs are the public aggregate v1 exports.
"""
import json,sys,collections,re,unicodedata
from pathlib import Path
root=Path(sys.argv[1])
dest=Path(__file__).resolve().parents[1]/'src/games/catalog'
def read(f): return json.loads(f.read_text())
def norm(s): return re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',s.casefold()))
names={c['id']:norm(c.get('text',{}).get('en',{}).get('name','')) for c in read(root/'ygcards')}
catalog=collections.defaultdict(list)
alternates=collections.defaultdict(dict)
for s in read(root/'ygsets'):
    label=norm(s.get('name',{}).get('en',''))
    if not label:continue
    prints=collections.defaultdict(dict)
    for lang,loc in s.get('locales',{}).items():
        if loc.get('language')!='en':continue
        for content in s['contents']:
            if lang not in content.get('locales',[]):continue
            for c in content['cards']:
                name=names.get(c['card'])
                if not name:continue
                entry=prints[name].setdefault(c['id'],[])
                for edition,images in loc.get('cardImages',{}).items():
                    url=images.get(c['id'],'')
                    if url.startswith('https://ms.yugipedia.com/') and c.get('rarity') and c.get('suffix') and loc.get('prefix'):
                        entry.append((edition,url.split('.com/',1)[1].lstrip('/'),loc['prefix']+c['suffix'],c['rarity']))
    for name,versions in prints.items():
        for uuid,images in versions.items():
            if images:
                alternates[label,name][uuid]=min(images,key=lambda x:(x[0]!='unlimited',x))
        if len(versions)==1:
            choices=next(iter(versions.values()))
            if choices:
                # Show a labelled example of this artwork & rarity. Do not claim the owner has that edition.
                catalog[label,name].append(min(choices,key=lambda x: (x[0]!='unlimited',x)))
exp=read(dest/'sets.json')['yugioh']
groups=collections.defaultdict(list)
displayNames={}
for p in read(root/'p3')['products']:
    displayNames[p['idProduct']]=p['name']
    if str(p['idExpansion']) in exp: groups[p['idExpansion'],norm(p['name'])].append(p['idProduct'])
result={}
unlinked={}
for (eid,name),ids in groups.items():
    candidates=catalog[norm(exp[str(eid)][0]),name]
    options=alternates[norm(exp[str(eid)][0]),name]
    if len(ids)==len(candidates)==len(options)==1:
        result[ids[0]]=candidates[0]
    else:
        for uuid,scan in options.items():
            unlinked[uuid]=[*scan,displayNames[ids[0]],exp[str(eid)][0]]
(dest/'art/yugioh-prints.json').write_text(json.dumps(unlinked,separators=(',',':'))+'\n')
print(len(unlinked),'separate illustrated Yu-Gi-Oh! printings')
(dest/'art/yugioh.json').write_text(json.dumps(result,separators=(',',':'))+'\n')
print(len(result),'Yu-Gi-Oh! product joins')
