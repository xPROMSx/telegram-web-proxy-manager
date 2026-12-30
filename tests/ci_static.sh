#!/usr/bin/env bash
set -Eeuo pipefail
cd -- "$(dirname -- "$0")/.."

for file in install.sh telemt-web-manager.sh tests/*.sh; do bash -n "$file"; done
shellcheck -x install.sh telemt-web-manager.sh tests/*.sh
python3 - <<'PY'
from pathlib import Path
for directory in ('tests', 'lib', 'tools'):
    for path in Path(directory).glob('*.py'):
        compile(path.read_bytes(), str(path), 'exec')
print('Python syntax: PASS')
PY

directory=$(mktemp -d)
trap 'rm -rf -- "$directory"' EXIT
curl --proto '=https' --tlsv1.2 -fsSL \
    https://github.com/rhysd/actionlint/releases/download/v1.7.7/actionlint_1.7.7_linux_amd64.tar.gz \
    -o "$directory/actionlint.tar.gz"
printf "%s  %s\n" 023070a287cd8cccd71515fedc843f1985bf96c436b7effaecce67290e7e0757 "$directory/actionlint.tar.gz" | sha256sum -c -
tar -xzf "$directory/actionlint.tar.gz" -C "$directory" actionlint
shopt -s nullglob
"$directory/actionlint" .github/workflows/*.{yml,yaml}

python3 -m unittest discover -s tests -p 'test_ci*.py' -v
