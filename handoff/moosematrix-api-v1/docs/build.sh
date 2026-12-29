#!/bin/sh
# Assemble static HTML locally. The site never executes this script.
set -eu
export LC_ALL=C
mode=${1:-preview}
hn=yes
case "$mode" in
    preview) rules='Disallow: /' ;;
    release)
        api=${2:?Provide the prepared release directory containing v1/}
        grep -q '^  "preview": false,' "$api/v1/index.json" || {
            echo 'Release requires a non-preview index from the offline packager.' >&2
            exit 1
        }
        for name in advisories economy attribution openapi; do
            test -s "$api/v1/$name.json" || { echo "Missing $name.json" >&2; exit 1; }
        done
        if ! test -s "$api/v1/hn_topics.json"; then hn=no; fi
        rules='Allow: /'
        ;;
    *) echo 'Usage: sh docs/build.sh [preview|release RELEASE_DIR]' >&2; exit 2 ;;
esac
cd "$(dirname "$0")"
mkdir -p public/assets public/examples/v1
cp src/assets/* public/assets/
# Documentation examples are always synthetic, even in a release build.
cp ../api/preview/v1/*.json public/examples/v1/
printf '%s\n' 'User-agent: *' "$rules" 'Sitemap: https://docs.moosematrix.com/sitemap.xml' > public/robots.txt
awk -v mode="$mode" -v hn="$hn" -F '|' -f src/render.awk src/routes.txt
