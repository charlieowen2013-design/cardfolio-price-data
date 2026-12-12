"""Publish validated, versioned artwork metadata for the mobile adapters."""
import hashlib, json, re, subprocess, sys, tempfile, zipfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
out=Path(sys.argv[1]).resolve()
out.mkdir(exist_ok=True, parents=True)
catalog=Path('src/games/catalog')
art=catalog/'art'
art.mkdir(parents=True,exist_ok=True)
Path('src/games/digimon').mkdir(exist_ok=True,parents=True)
def download(url,path):
    subprocess.run(['curl','-fsSL','--retry','3','--max-time','180',url,'-o',str(path)],check=True)
def run(script,*args,**kwargs):
    subprocess.run([sys.executable,'scripts/'+script+'.py',*args],check=True,**kwargs)
with tempfile.TemporaryDirectory() as temp:
    folder=Path(temp)
    cm='https://downloads.s3.cardmarket.com/productCatalog/productList/products_'
    for i in [3,17,18,24]:
        download(cm+f'singles_{i}.json',folder/f'p{i}')
        download(cm+f'nonsingles_{i}.json',folder/f'sealed{i}')
    download('https://db.ygoprodeck.com/api/v7/cardsets.php',folder/'ysets')
    with (catalog/'sets.json').open('w') as f:run('build-catalog-sets',folder,stdout=f)
    download('https://github.com/yzRobo/gcg-api/releases/download/data-latest/cards.json',folder/'gddata')
    page='https://en.onepiece-cardgame.com/cardlist/'
    download(page,folder/'index')
    series=set(re.findall(r'\b569\d{3}\b',(folder/'index').read_text()))
    if not series:raise ValueError('No One Piece releases')
    def cards(i):download(page+'?series='+i,folder/('op'+i))
    with ThreadPoolExecutor(4) as pool:list(pool.map(cards,sorted(series)))
    run('build-bandai-art',folder)
    from reconcile_sources import reconcile
    for game, number in [('gundam',24),('onepiece',18)]:
        download(f'https://www.kolektocards.com/data/{game}/cards.json',folder/game)
        reconcile(game,json.loads((folder/game).read_text()),json.loads((folder/f'p{number}').read_text()))
    download('https://www.kolektocards.com/data/digimon/cards.json',folder/'digimon')
    run('build-digimon',folder/'p17',folder/'sealed17',folder/'digimon')
    download('https://github.com/iconmaster5326/YGOJSON/releases/download/v1/aggregate.zip',folder/'ygo.zip')
    with zipfile.ZipFile(folder/'ygo.zip') as z:
        for key in ['cards','sets']:
            path,=[n for n in z.namelist() if Path(n).name==key+'.json']
            (folder/('yg'+key)).write_bytes(z.read(path))
    run('build-yugioh-art',folder)
def read(p):return json.loads(p.read_text())
sets=read(catalog/'sets.json')
games={}
for game in ['onepiece','gundam']:
    games[game]={'rows':read(art/(game+'.json')),'matches':{**read(art/(game+'-references.json')),**read(art/(game+'-matches.json'))},'sets':sets[game]}
games['digimon']=read(Path('src/games/digimon/references.json'))
games['yugioh']={'rows':read(art/'yugioh.json'),'prints':read(art/'yugioh-prints.json'),'sets':sets['yugioh']}
manifest={}
for game,data in games.items():
    if not all(isinstance(v,dict) and v for v in data.values()):raise ValueError('Empty table: '+game)
    if (out/'manifest.json').exists():
        previous=read(out/(read(out/'manifest.json')[game]+'.json'))
        for k,table in data.items():
            if len(table)<0.95*len(previous[k]):raise ValueError(f'{game}.{k} unexpectedly shrank')
    payload=json.dumps(data,sort_keys=True,separators=(',',':')).encode()
    version=hashlib.sha256(payload).hexdigest()
    (out/(version+'.json')).write_bytes(payload)
    manifest[game]=version
(out/'manifest.json').write_text(json.dumps(manifest)+'\n')
