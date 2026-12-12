"""Build expansion labels from Cardmarket sealed products and YGOPRODeck set names.

Input: sealed3, sealed18, sealed24 (Cardmarket non-singles JSON) and ysets
(YGOPRODeck cardsets.php). Emit only an unambiguous name per expansion.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

folder = Path(sys.argv[1])
def read(file):
    return json.loads((folder / file).read_text())

sets = {s['set_name'].casefold(): s for s in read('ysets')}
result = {}
for game, number in [('yugioh', 3), ('onepiece', 18), ('gundam', 24)]:
    names = defaultdict(set)
    for row in read(f'sealed{number}')['products']:
        name = row['name']
        if row['categoryName'].endswith(' Booster') and name.endswith(' Booster'):
            names[row['idExpansion']].add(name[:-8])
        elif row['categoryName'].endswith(('Starter Decks', 'Preconstructed Decks', 'Structure Decks')):
            names[row['idExpansion']].add(name)
    table = {}
    for expansion, values in names.items():
        if len(values) == 1:
            label = next(iter(values))
            entry = sets.get(label.casefold()) if game == 'yugioh' else None
            table[expansion] = [label, entry['set_code'] if entry else '']
    result[game] = table
print(json.dumps(result, ensure_ascii=False, indent=1, sort_keys=True))
