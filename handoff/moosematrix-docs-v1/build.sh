#!/bin/sh
# Optional offline assembly. No development tools are deployed.
set -eu
cd "$(dirname "$0")"
export LC_ALL=C
mkdir -p public/assets public/examples
cp src/assets/* public/assets/
printf '%s\n' 'User-agent: *' 'Allow: /' 'Sitemap: https://docs.moosematrix.com/sitemap.xml' > public/robots.txt
awk -F '|' -f src/render.awk src/routes.txt
