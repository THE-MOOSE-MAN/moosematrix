# Moose Matrix · Public data API V1

Start with the **API overview**. The ZIP includes an offline review copy. Extract it and open `offline/api/index.html` in a browser. For the real host layout, privately serve docs/public/ at the site root and visit /api/. The offline copy is included only in the ZIP. From a source checkout, recreate it with `python3 tools/offline.py offline`. Links to other Moose Matrix sites and GitHub require network access.

This is a private review candidate. Both public hosts should retain their 403 and noindex settings. There is no deployment, data collection, billing, or change to the running exporter in this package.

## What belongs where

| Folder | Use |
| --- | --- |
| docs/public/ | Complete static docs preview for Moose Web, with the existing guides and the new API overview. The subdomain serves this directory as its root. |
| docs/src/ | Handwritten HTML fragments, CSS, artwork, routes and preview/release copy. |
| api/preview/v1/ | Six illustrative JSON files, including the discovery index and OpenAPI description. No real records or live timestamps. Never promote this directory to production. |
| tools/ | Optional offline packaging and validation on a trusted workstation or Moose Core. Keep outside all web roots. |
| ops/ | Example Nginx fragments for review and future integration into the existing hosts. None are loaded. |

The UI uses native HTML and CSS, including a keyboard-accessible topic finder and an ordinary index fallback. There is no browser JavaScript, server-side page rendering, account, external font or CDN. Pages do not request API data automatically. The sample JSON and OpenAPI files are ordinary links. The hostname in the cURL example is the future production address and remains closed.

## How the two hosts fit together

| URL | Planned behavior after approval |
| --- | --- |
| api.moosematrix.com/ | Temporary redirect directly to https://docs.moosematrix.com/api/ |
| api.moosematrix.com/docs and /docs/ | Permanent redirect to the same guide index. Known legacy guides go to the relevant new guide. |
| api.moosematrix.com/v1/ | JSON index, also available as /v1/index.json |
| /v1/advisories.json | Curated advisories, planned hourly |
| /v1/economy.json | Economic series, planned monthly |
| /v1/hn_topics.json | Optional discussion metadata, planned weekly |
| /v1/attribution.json | Source, license and retrieval details |
| /v1/openapi.json | OpenAPI 3.1 description with versioned JSON response schemas |

The draft aliases retain the extensionless exporter paths plus /v1/economics.json and /v1/hn/topics.json. Only canonical files are listed. Unsupported paths return JSON errors. No search backend, live console, status endpoint, changelog or billing route is exposed by this V1 proposal.

## Rebuild and test privately

From the extracted project folder, a static preview requires no build. To rebuild after editing HTML or CSS, use a clean source folder and run the following commands.

```sh
sh docs/build.sh preview
python3 -B tools/check.py
python3 -B tools/test_api.py -v
```

The docs assembler uses ordinary shell utilities and awk. Python is used only offline for optional tools and tests. There are no package installs. To refresh the demonstration fixtures, run `python3 tools/prepare_api.py --preview /tmp/moose-api-sample` with a new output name, compare the files, then update api/preview/v1/ and rebuild the docs. Recreate the offline review folder separately if needed.

## Connecting an approved snapshot later

Keep the existing Moose Core collection, approval, leak checks, transfer and validation intact. The optional packager projects an already approved, immutable public generation into a **new, unpublished directory**. It reads only advisories.json, economy.json, attribution.json and the optional hn_topics.json. Never point it at raw databases or unreviewed uploads. It does not verify signatures, sanitize arbitrary strings or replace the existing publication controls.

```sh
python3 -B tools/prepare_api.py --validated /path/to/validated-generation /path/to/new-candidate
sh docs/build.sh release /path/to/new-candidate
python3 -B tools/check.py
```

Review the result in isolation. An existing output directory is refused. The candidate is private by default. Only its v1/ subtree should be staged as read-only files beneath the API root with permissions appropriate for the server. Never expose the parent generation, internal manifests, search files, source checkout, or a writable directory. Stage the **complete** docs/public/ separately. Release builds must use a non-preview candidate. If the optional topics file is absent, the index and OpenAPI document omit it and the guide shows that the dataset is unavailable. Rebuild the docs when that availability changes.

The generated index preserves path, schema and cadence and adds descriptive fields, guide URLs and UTC timing. expected_next is a schedule estimate from the snapshot generation time, not a guarantee of updated source data. On-change resources have no periodic deadline. Use per-record source dates for data age. Preserve notices and retrieval dates from the approved source records. The packager regenerates discovery and OpenAPI, rewrites attribution links to the shared docs and excludes the unreleased changelog link. Newly generated artifacts must receive a fresh integrity check, final public-content review and any required deployment manifest before promotion. Never replace files inside the original validated generation. Keep the existing strict field allowlists for incoming snapshots. The richer outbound index and OpenAPI format use a separate output contract.

## Launch checklist for Grok

1. Keep production locked. Check the prepared package against a private representative snapshot. Confirm real field types, notices, approved cadence, license terms and the optional HN data path. Preview examples use empty arrays. Their timestamps are fixed examples.
2. Review ops/api-http.nginx.example and ops/api.nginx.example together. They replace draft API routes inside a dedicated test configuration. Keep existing TLS, rate and connection limits, HSTS, private access controls and other header policies. The maps go at http scope. Confirm header inheritance. Confirm the 429 retry hint against the final limits. The example allows simple GET and HEAD with no query parameters. Cross-origin scripts are outside this static docs workflow.
3. On a private staging server, run nginx -t against the merged configuration before any reload. Verify the root redirect and legacy guide links, JSON content types and the six canonical files, both legacy dataset aliases, ETags and conditional GET, 404 for unpublished files, 405 with Allow for other methods, and 429 with Retry-After using a test fixture. Confirm that an absent optional feed does not break the other endpoints. The examples have not been run on the production server.
4. Verify /api/ at phone and desktop widths with scripting disabled. Check the OpenAPI, errors and attribution links. Preserve the last known good release. Public traffic, DNS, indexing and redirects require a separate launch decision.

References include the [OpenAPI 3.1 specification](https://spec.openapis.org/oas/v3.1.0.html), [Nginx core directives](https://nginx.org/en/docs/http/ngx_http_core_module.html) and [Nginx redirects](https://nginx.org/en/docs/http/ngx_http_rewrite_module.html).
