"""Generate the offline printing index from DotGG's Riftbound indexed export and Cardmarket products_singles_22.json."""
import collections
import json
import re
import sys
import unicodedata
from pathlib import Path
from urllib.parse import urlparse

def normalized(name):
    name = unicodedata.normalize("NFKD", name).casefold()
    return "".join(c for c in name if c.isalnum())

source = json.loads(Path(sys.argv[1]).read_text())
products = {p["idProduct"]: p for p in json.loads(Path(sys.argv[2]).read_text())["products"]
            if p["categoryName"] == "Riftbound Single"}
cards = [dict(zip(source["names"], row)) for row in source["data"]]
counts = collections.Counter(card["cmid"] for card in cards)
index = {}
matched = 0
for card in cards:
    code = card["id"]
    if code in index:
        raise ValueError("Duplicate printing: " + code)
    product_id = int(card["cmid"] or 0)
    product = products.get(product_id)
    path = urlparse(card["cmurl"] or "")
    names = [card["name"], card["name_normal"], re.sub(r"\s*\([^)]*\)$", "", card["name"])]
    # A printing-specific market ID can list the front name of a double-sided token.
    front_back = names[-1].split(" // ")
    if len(front_back) == 2:
        names.extend([front_back[0], " // ".join(reversed(front_back))])
    if code.startswith("OGS-"):
        names.append(names[2].removesuffix(" - Starter"))
    if not (product and counts[card["cmid"]] == 1 and
            normalized(product["name"]) in {normalized(x) for x in names if x} and
            path.hostname == "www.cardmarket.com" and path.path.startswith("/en/Riftbound/Products/Singles/")):
        product_id = 0
    matched += bool(product_id)
    index[code] = [card["name"], card["set_name"], card["rarity"], card["image"],
                   card["hasNormal"] == "1", card["hasFoil"] == "1", product_id,
                   path.path if product_id else ""]
if not index or not matched:
    raise ValueError("No matched printings")
output = Path(__file__).resolve().parents[1] / "src/games/riftbound/printings.json"
output.write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")) + "\n")
print(f"{len(index)} printings, {matched} mapped to Cardmarket")
