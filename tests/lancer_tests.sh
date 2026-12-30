#!/bin/sh
cd "$(dirname "$0")/.." || exit 1
python3 -m pytest tests/test_tp.py -v -rs -p no:cacheprovider
