"""Build versioned mobile catalogues. An incomplete download fails the publication."""
import hashlib, json, subprocess, sys, tempfile
from pathlib import Path

def fetch(url):
    return json.loads(subprocess.check_output(['curl','--fail','--silent','--show-error','--location','--retry','3','--max-time','90',url]))

output = Path(sys.argv[1])
output.mkdir(exist_ok=True, parents=True)
manifest = {}
with tempfile.TemporaryDirectory() as tmp:
    for game, market in [('cyberpunk',23),('riftbound',22)]:
        args = []
        payloads = [fetch(f'https://api.dotgg.gg/cgfw/getcards?game={game}&mode=indexed'),
                    fetch(f'https://downloads.s3.cardmarket.com/productCatalog/productList/products_singles_{market}.json')]
        if game == 'cyberpunk':
            prices = []
            for group in fetch('https://tcgcsv.com/tcgplayer/92/groups')['results']:
                prices.extend(fetch(f"https://tcgcsv.com/tcgplayer/92/{group['groupId']}/prices")['results'])
            payloads.append(prices)
        for i, payload in enumerate(payloads):
            p = Path(tmp)/str(i)
            p.write_text(json.dumps(payload))
            args.append(str(p))
        directory = Path('src/games')/game
        directory.mkdir(exist_ok=True, parents=True)
        subprocess.run([sys.executable,f'scripts/build-{game}.py',*args],check=True)
        data = (directory/'printings.json').read_bytes()
        rows = json.loads(data)
        previous = output/'manifest.json'
        if previous.exists():
            old = json.loads(previous.read_text())[game]
            known = json.loads((output/(old+'.json')).read_text())
            if not known.keys() <= rows.keys():
                raise ValueError(f'{game}: missing previously published printing')
        version = hashlib.sha256(data).hexdigest()
        (output/(version+'.json')).write_bytes(data)
        manifest[game] = version
(output/'manifest.json').write_text(json.dumps(manifest)+'\n')
