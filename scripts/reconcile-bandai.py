"""Join explicit English artwork/product references to Bandai and Cardmarket.
Run with python scripts/reconcile-bandai.py. Prices always come from Cardmarket.
"""
from collections import defaultdict
from pathlib import Path
import json
import re
import unicodedata
from urllib.request import urlopen

art = Path(__file__).resolve().parents[1] / 'src/games/catalog/art'

def read(url):
    with urlopen(url, timeout=60) as response:
        return json.load(response)

def norm(value):
    return re.sub('[^a-z0-9]', '', unicodedata.normalize('NFKD', value).lower())

def reconcile(game, catalogue, products):
    prints = json.loads((art / (game + '.json')).read_text())
    known = json.loads((art / (game + '-matches.json')).read_text())
    ids = defaultdict(set)
    assets = defaultdict(set)
    for row in catalogue['cards']:
        asset, pid = row.get('dg'), str(row.get('cmid', ''))
        if not asset or not pid or row.get('lang', 'en') != 'en':
            continue
        ids[asset].add(pid)
        assets[pid].add(asset)
    for pid, asset in known.items():
        ids[asset].add(pid)
        assets[pid].add(asset)
    verified = {}
    for row in products['products']:
        pid = str(row['idProduct'])
        if pid in known or len(assets[pid]) != 1:
            continue
        asset = next(iter(assets[pid]))
        if len(ids[asset]) != 1 or asset not in prints:
            continue
        code, name = prints[asset][:2]
        if norm(row['name']) == norm(name + code):
            verified[pid] = asset
    # Each of these promo resource designs carries its own printed collector number.
    if game == 'gundam':
        by_title = defaultdict(list)
        by_print = defaultdict(list)
        for p in products['products']:
            by_title[norm(p['name'])].append(str(p['idProduct']))
        for asset, (code, name, *_) in prints.items():
            by_print[norm(name + code)].append(asset)
        used = set(known.values()) | set(verified.values())
        for title, artworks in by_print.items():
            candidates = by_title[title]
            if len(artworks) != 1 or len(candidates) != 1:
                continue
            asset, pid = artworks[0], candidates[0]
            if re.fullmatch(r'(?:RP|EXBP|EXRP)-\d+', asset) and asset not in used and pid not in known and pid not in verified:
                verified[pid] = asset
    (art / (game + '-references.json')).write_text(json.dumps(verified, separators=(',', ':')) + '\n')
    print(game, len(verified), 'additional matches')

if __name__ == '__main__':
    for game, number in [('gundam', 24), ('onepiece', 18)]:
        reconcile(game, read('https://www.kolektocards.com/data/' + game + '/cards.json'),
                  read(f'https://downloads.s3.cardmarket.com/productCatalog/productList/products_singles_{number}.json'))
