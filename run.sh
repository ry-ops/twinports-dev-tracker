#!/bin/sh
# Full pipeline: city agendas -> items -> geocode -> privacy pass -> public/
set -e
cd "$(dirname "$0")"
mkdir -p data/raw data/raw-superior data/raw-hermantown public
Y=$(date +%Y)
python3 -I scripts/legistar_meetings.py "$Y" "$((Y - 1))" > data/meetings.json
python3 -I scripts/download_agendas.py data/meetings.json data/raw 365
python3 -I scripts/parse_agendas.py data/raw > data/duluth.json
python3 -I scripts/superior_agendas.py data/raw-superior "Plan Commission" "Common Council" "Redevelopment Authority" 2>/dev/null > data/superior.json
python3 -I scripts/hermantown_agendas.py data/raw-hermantown > data/hermantown.json
python3 -I scripts/combine.py data/duluth.json data/superior.json data/hermantown.json > data/all.json
python3 -I scripts/geocode.py data/all.json data/geocache.json > data/all.geo.json
python3 -I scripts/attach_sources.py data/meetings.json data/all.geo.json > data/all.src.json
python3 -I scripts/redact.py data/all.src.json > data/items.json
python3 -I scripts/build_site.py site/template.html data/items.json public/index.html data/water.json
cp site/genesis.html public/genesis.html
echo "built public/ ($(python3 -I -c 'import json;print(len(json.load(open("data/items.json"))))') items)"
