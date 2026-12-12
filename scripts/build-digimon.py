"""Build English printing references from Digimon singles, non-singles, and Kolekto's Digimon cards.json.
Usage: python scripts/build-digimon.py singles.json nonsingles.json cards.json
Market values are always read from the live Cardmarket guide.
"""
import collections
import json
import re
import sys
import unicodedata
from pathlib import Path

def norm(text):
    return re.sub('[^a-z0-9]', '', unicodedata.normalize('NFKD', text.casefold()))

singles, sealed, catalogue = [json.loads(Path(p).read_text()) for p in sys.argv[1:]]
products = {str(r['idProduct']): r for r in singles['products']}
groups = {r['id']: r['name'] for r in catalogue['groups']}
by_market = collections.defaultdict(list)
by_asset = collections.defaultdict(list)
for r in catalogue['cards']:
    if r.get('cmid'):
        by_market[str(r['cmid'])].append(r)
        by_asset[str(r['id'])].append(r)

expansions = collections.defaultdict(set)
for p in sealed['products']:
    name = p['name']
    if p['categoryName'] == 'Digimon Booster' and name.endswith(' Booster'):
        expansions[p['idExpansion']].add(name[:-7].strip())
    elif p['categoryName'] == 'Digimon Starter Decks':
        expansions[p['idExpansion']].add(name)

prints = {}
for pid, rows in by_market.items():
    if pid not in products or len(rows) != 1:
        continue
    r = rows[0]
    if (r.get('lang', 'en') != 'en' or len(by_asset[str(r['id'])]) != 1 or
        not str(r['id']).isdigit() or not r['num'] or
        norm(products[pid]['name']) != norm(r['name'] + r['num'])):
        continue
    prints[pid] = [r['id'] if r.get('img') else '', r['group'], r['rarity'], ' · '.join(r['tags'])]
data = {'prints': prints, 'groups': groups, 'expansions': {k:next(iter(v)) for k,v in expansions.items() if len(v)==1}}
out = Path(__file__).resolve().parents[1] / 'src/games/digimon/references.json'
out.write_text(json.dumps(data, separators=(',', ':'), ensure_ascii=False) + '\n')
print(len(products), 'marketplace products;', len(prints), 'one-to-one references;', sum(bool(r[0]) for r in prints.values()), 'image references')
