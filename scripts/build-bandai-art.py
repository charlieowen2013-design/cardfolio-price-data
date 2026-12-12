"""Build printing metadata from a gcg-api Bandai export, Bandai English One Piece
series pages and Cardmarket singles lists. Input files: gddata, op569*, p18,
p24. Artwork remains on the publisher's servers. Never pair parallel versions
by position, foil prices or the numerical order of marketplace product IDs.
"""
from collections import defaultdict
import html
import json
import re
import sys
from pathlib import Path
from unicodedata import normalize

root = Path(sys.argv[1])
dest = Path(__file__).resolve().parents[1] / 'src/games/catalog/art'
sets = json.loads((dest.parent / 'sets.json').read_text())
def clean(s):
    return html.unescape(re.sub('<[^>]+>', ' ', s)).strip()
def norm(s):
    return re.sub('[^a-z0-9]', '', normalize('NFKD',s.lower()))
def write(name, value):
    (dest/(name+'.json')).write_text(json.dumps(value,ensure_ascii=False,separators=(',',':'))+'\n')

for game,number in [('gundam',24),('onepiece',18)]:
    # asset -> [printed code, name, publisher release, printed rarity, treatment]
    prints = {}
    if game == 'gundam':
        for c in json.loads((root/'gddata').read_text()):
            asset = c['product_id']
            if not c['image_url'].split('?')[0].endswith('/'+asset+'.webp'): continue
            prints[asset] = [c['card_number'],c['name'],c['where_to_get'] or c['set_name'],(c['rarity'] or '').replace(' ',''),c['sp'] or '']
    else:
        for file in sorted(root.glob('op569*')):
            for block in re.findall(r'<dl class="modalCol"[^>]*>(.*?)</dl>',file.read_text(),re.S):
                image = re.search(r'data-src="[^"]*/card/([\w-]+)\.png',block)
                info = re.search(r'class="infoCol">\s*<span>([^<]+)</span>\s*\|\s*<span>([^<]*)</span>',block)
                name = re.search(r'class="cardName">([^<]+)',block)
                where = re.search(r'Information Obtained</h3>(.*?)<div',block,re.S)
                if not all([image,info,name,where]): continue
                prints[image[1]] = [clean(info[1]),clean(name[1]),' '.join(clean(where[1]).split()),clean(info[2]),'']
    groups = defaultdict(list)
    for asset,(code,name,*_) in prints.items(): groups[code,norm(name)].append(asset)
    products = json.loads((root/f'p{number}').read_text())['products']
    families = defaultdict(list)
    for p in products:
        m = re.fullmatch(r'(.*?)\s*\(([A-Z0-9]+-\d+[A-Z]?)\)',p['name'])
        if m: families[p['idExpansion'],m[2],norm(m[1])].append(p['idProduct'])
    exact = {}
    for (exp,code,name),ids in families.items():
        candidates = groups[code,name]
        label = sets[game].get(str(exp),[''])[0]
        if not label or len(ids)!=1: continue
        def release(s):
            s=re.sub(r'\s*\[[^\]]+\]\s*$', '',s)
            s=re.sub(r'^(?:BOOSTER PACK|EXTRA BOOSTER|STARTER DECK|PREMIUM BOOSTER)\s*[-:]?\s*','',s,flags=re.I)
            return norm(s)
        options=[a for a in candidates if release(prints[a][2]) == release(label)]
        if len(options)==1 and len([a for a in candidates if prints[a][2]==prints[options[0]][2]])==1:
            exact[ids[0]]=options[0]
    if game=='gundam':
        # ST04-010: GD05 special; Launch Event paired with ST04-002; Mission 1
        # paired with GD03-118. Bandai detail IDs give the images and printed C/C+.
        for pid, expansion, asset in [(907584,6739,'ST04-010_p6'),(908651,6749,'ST04-010_p3'),(908719,6750,'ST04-010_p4')]:
            assert families[expansion,'ST04-010','kirayamato']==[pid] and asset in prints
            exact[pid]=asset
    write(game,dict(sorted(prints.items())))
    write(game+'-matches',exact)
    print(game,len(prints),'publisher printings;',len(exact),'marketplace matches')
