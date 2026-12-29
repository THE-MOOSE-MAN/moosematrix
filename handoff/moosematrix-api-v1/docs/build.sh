#!/bin/sh
# Assemble the static site on a workstation. Moose Web only serves files.
set -eu
export LC_ALL=C
mode=${1:-preview}
hn=yes
case "$mode" in
    preview|staging) rules='Disallow: /' ;;
    release)
        api=${2:?Provide the approved generation directory containing v1/}
        # Only inspect public file names and preview markers here. The upstream
        # validation, approval and integrity checks remain mandatory.
        for name in index advisories economy attribution openapi status changelog releases hn_topics; do
            file="$api/v1/$name.json"
            if test "$name" = hn_topics && ! test -e "$file"; then hn=no; continue; fi
            if ! test -f "$file" || test -L "$file" || ! test -s "$file"; then
                echo "Missing or invalid $name.json" >&2; exit 1
            fi
            if tr -d '[:space:]' <"$file" | grep -Fq '"preview":true'; then
                echo 'Cannot use example data for a release.' >&2; exit 1
            fi
        done
        for name in advisories economy attribution status changelog releases hn_topics; do
            for doc in index openapi; do
                if test "$name" = hn_topics && test "$hn" = no; then
                    if grep -Fq '/v1/hn_topics.json' "$api/v1/$doc.json"; then
                        echo "$doc.json advertises a missing feed" >&2; exit 1
                    fi
                    continue
                fi
                grep -Fq "\"/v1/$name.json\"" "$api/v1/$doc.json" || {
                    echo "$doc.json lacks the canonical path for $name" >&2; exit 1
                }
            done
        done
        rules='Allow: /'
        ;;
    *) echo 'Usage: sh docs/build.sh [preview|staging|release APPROVED_DIR]' >&2; exit 2 ;;
esac
cd "$(dirname "$0")"
out=$mode
if test "$mode" = preview; then out=public; fi
if test "$mode" != preview && test -e "$out"; then
    echo "Use a clean checkout or move the previous docs/$out build first." >&2; exit 1
fi
mkdir -p "$out/assets" "$out/examples"
cp src/assets/* "$out/assets/"
# Local previews use page-scoped controls. Staging and release share the V14
# theme route. All modes use the device preference when there is no override.
for scheme in system light dark; do
    {
        if test "$scheme" = system; then
            sed 's/only light/light dark/' src/palettes/light.css
            echo '@media (prefers-color-scheme: dark) {'
            cat src/palettes/dark.css
            echo '}'
            if test "$mode" = preview; then
                for selection in light dark; do
                    sed "s/^:root {/:root:has(#theme-$selection:checked) {/" "src/palettes/$selection.css"
                done
            fi
        else
            cat "src/palettes/$scheme.css"
        fi
        printf '.theme-choice a[href*="set=%s"] { background: var(--soft); color: var(--link); font-weight: 600 }\n' "$scheme"
        printf '.theme-choice a[href*="set=%s"]::after { content: "✓"; margin-left: auto }\n' "$scheme"
        echo '@media print {'
        sed 's/^:root {/:root, :root:root:root {/' src/palettes/light.css
        echo '}'
    } > "$out/theme-$scheme.css"
done
cp "$out/theme-system.css" "$out/theme.css"
if test "$mode" != release; then
    mkdir -p "$out/examples/v1"
    cp ../api/preview/v1/*.json "$out/examples/v1/"
fi
printf '%s\n' 'User-agent: *' "$rules" 'Sitemap: https://docs.moosematrix.com/sitemap.xml' > "$out/robots.txt"
awk -v out="$out" -v mode="$mode" -v hn="$hn" -F '|' -f src/render.awk src/routes.txt
