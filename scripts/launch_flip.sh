#!/bin/sh
# Launch: the help button goes into every header and on the home page, the two pages are listed (no noindex),
# and the help page shows the upload button. Run from the repository root, only when
#   (1) every package link in help/packages.json downloads and (2) review.heocr.org/contribute is open.
set -e
# never switch on without packages
python3 -c 'import json,sys; sys.exit(0 if json.load(open("help/packages.json"))["packages"] else "no packages in help/packages.json")'
sed -i.bak 's/^HELP_LIVE = False$/HELP_LIVE = True/' scripts/shell.py && rm scripts/shell.py.bak
sed -i.bak 's/"upload_open": false/"upload_open": true/' help/packages.json && rm help/packages.json.bak
grep -q '^HELP_LIVE = True$' scripts/shell.py
grep -q '"upload_open": true' help/packages.json
python3 scripts/apply_shell.py
for b in benchmarks code_signing datasets download help htext leaderboard methodology privacy proofreader redirects system_tables tool; do
  python3 scripts/build_$b.py > /dev/null
done
