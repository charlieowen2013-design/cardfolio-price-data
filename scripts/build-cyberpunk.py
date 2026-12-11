"""Join the DotGG English Cyberpunk indexed export to Cardmarket products_singles_23.json.
Pass the two exports and the combined TCGCSV game 92 price rows (for printing subtypes). Printed editions and artwork keep their own IDs.
"""
import collections
import json
import re
import sys
import unicodedata
from pathlib import Path

# Cardmarket expansions. Retail starter decks and Beta decks have the same card names.
expansions = dict(wncb=6714, wncthb=6715, wncepb=6716, wncbtb=6717, wncpr=6718,
                  promo=6719, wncmd=6720, wncad=6721, eos1=6722, wnc=6761,
                  wncth=6762, wncep=6763, wncbt=6764, prereleaseretail=6765,
                  judgepromos=6952, ncbs1=6953, ncsd1=6954)

def norm(text):
    return ''.join(c for c in unicodedata.normalize('NFKD', text).casefold() if c.isalnum())

source = json.loads(Path(sys.argv[1]).read_text())
rows = [dict(zip(source['names'], r)) for r in source['data']]
rows = [r for r in rows if not re.search(r'— (FR|French)$', r['set_name'])]
products = json.loads(Path(sys.argv[2]).read_text())['products']
subtypes = collections.defaultdict(set)
for entry in json.loads(Path(sys.argv[3]).read_text()):
    subtypes[str(entry["productId"])].add(entry["subTypeName"])
groups = collections.defaultdict(list)
for product in products:
    if product['categoryName'] == 'Cyberpunk Single':
        groups[product['idExpansion'], norm(product['name'])].append(product['idProduct'])

def key(row):
    return expansions.get(row['set_id']), norm(row['display_name'])

# Product numbers and thumbnail identifiers transcribed from the public set checklists.
references = json.loads(Path(__file__).with_name("cyberpunk-listing-evidence.json").read_text())
number_keys = collections.Counter((key(r), r['number'].lower()) for r in rows)

explicit = collections.Counter(r['cmid'] for r in rows)
index = {}
claimed = set()
for r in rows:
    code = r['id']
    candidates = groups[key(r)]
    product = int(r['cmid'] or 0)
    if product not in candidates or explicit[r['cmid']] != 1:
        matches = [pid for pid in candidates if
                   references.get(str(pid), {}).get("number", "").lower() == r["number"].lower()]
        if len(matches) == 1 and number_keys[key(r), r["number"].lower()] == 1:
            product = matches[0]
        else:
            # Only use independent thumbnail IDs if one unique product in this group
            # uses that artwork. Some checklists repeat the standard image on every alt.
            art = str(r["marketIds"] or "")
            possible = [pid for pid in candidates if art and
                        references.get(str(pid), {}).get("art") == art and
                        references[str(pid)].get("number", "").lower() in ("", r["number"].lower())]
            same_art = [pid for pid in candidates if references.get(str(pid), {}).get("art") == art]
            product = possible[0] if len(possible) == len(same_art) == 1 else 0
    evidence_number = references.get(str(product), {}).get("number", "")
    if evidence_number and evidence_number.lower() != r["number"].lower():
        product = 0
    if code in index or product and product in claimed:
        raise ValueError(f'Duplicate printing or market product: {code}')
    claimed.add(product)
    # WeirdCo's booster rarity rules apply to the two main booster sets only.
    if r['set_id'] in ('wnc','wncb'):
        finish = 'nonfoil' if r['rarity'] in ('Common','Uncommon') else 'foil'
    else:
        kinds = subtypes.get(str(r['marketIds']), set())
        finish = {frozenset({'Normal'}): 'nonfoil', frozenset({'Foil'}): 'foil',
                  frozenset({'Normal','Foil'}): 'both'}.get(frozenset(kinds), 'unverified')
    retail = r['set_id'] in ('wnc','wncth','wncep','wncbt')
    set_name = r['set_name'] + (' — Retail' if retail else '')
    number = ('β' if 'Beta' in set_name else '') + r['number']
    index[code] = [r['display_name'], r['set_id'].upper(), set_name, number,
                   r['rarity'], r['image'], finish, product]
if not index or len(claimed) < 2:
    raise ValueError('No usable printings or market matches')
out = Path(__file__).resolve().parents[1] / 'src/games/cyberpunk/printings.json'
out.write_text(json.dumps(index, ensure_ascii=False, separators=(',', ':'))+'\n')
print(len(index), 'printings;', sum(bool(r[-1]) for r in index.values()), 'matched products')
