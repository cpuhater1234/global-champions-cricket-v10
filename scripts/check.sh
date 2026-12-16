set -eu
mkdir -p .cache
python scripts/build103.py
python scripts/build104.py
if test -f scripts/build105.py; then python scripts/build105.py; fi
python scripts/release105.py
sha256sum -c SHA256SUMS
node_modules/.bin/tsc --strict --noEmit tests/verify.ts
python tests/test.py
python tests/routes.py
if test -f tests/xi.py; then
  python tests/xi.py
  node_modules/.bin/tsc --strict --noEmit .cache/m105.ts
fi

GCC105=1 python tests/test.py
GCC105=1 python tests/routes.py
python tests/finals.py
