#!/usr/bin/env bash
# The whole pipeline on the two fictional countries, offline, with the fake model. No keys needed.
set -e
cd "$(dirname "$0")/.."
export PTREE_FAKE_MODEL=1
python3 -m ptree --list northland
python3 -m ptree --all          # C, E, F, M for every runnable document, then stack
python3 -m ptree --messages     # K: key messages for each country's latest plan
python3 -m ptree --peers        # S: peer lessons for each country
python3 -m ptree --page         # data/page/index.html
