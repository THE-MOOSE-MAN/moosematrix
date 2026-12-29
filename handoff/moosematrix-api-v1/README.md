# Moose Matrix API and Docs V1.1

Open `offline/api/index.html` after extracting the ZIP. This is the public data API overview in the shared Docs design. The ZIP includes the offline copy. From a source checkout, run `python3 tools/offline.py offline` to create it in a new directory.

**Private review only.** Leave the current 403 and noindex configuration in place on both public hosts. Nothing here publishes data, starts a service, changes DNS or modifies the Moose Core exporter. The example timestamps and empty record lists illustrate the format. Running the displayed cURL commands against a locked service will not retrieve the examples.

## What to inspect

1. Open the overview, choose a dataset and compare its response fields with its sample JSON. On a narrow screen, open the menu and topic finder. The finder lists topics without a search service.
2. Use the half-circle button in the header. System follows the device. In the offline copy and static preview, Light and Dark apply to the current page in browsers with CSS :has() support. The hosted modes reuse the shared Matrix preference.
3. Follow OpenAPI for the example specification, index, snapshot status, economy changelog and release history. The attribution guide lists notices. The BLS retrieval date is a template, since the examples contain no observations.
4. Check the existing app guides. The approved Moose Money target is https://apps.moosematrix.com/m2/. Confirm this route on the separate apps host before launch.

## Files and builds

| Location | Use |
| --- | --- |
| docs/src/ | Handwritten HTML fragments, CSS, logo, illustrations, palette files and route list |
| docs/public/ | Prebuilt static preview. Serve this folder at the root of a private test host and visit /api/ |
| docs/staging/ | Optional build with shared /theme links, preview data and noindex |
| docs/release/ | Optional build with approved API links and shared /theme links |
| api/preview/v1/ | Nine illustrative JSON files. Never use them as a production generation |
| tools/ | Offline example creation, review export and checks. Keep outside web roots |
| ops/ | Proposed Nginx configuration for private integration tests and eventual launch |

All served pages use HTML and CSS with local assets, native controls and system fonts. There is no JavaScript, framework, browser package, API call on page load, analytics embed or third-party font. All public page links use trailing slashes. Only the file-based review copy needs literal index filenames.

Run the following from the package root on a workstation. The HTML assembler uses shell utilities and awk. The optional tests and example tools use Python's standard library offline.

```sh
sh docs/build.sh preview
python3 -B tools/check.py
python3 -B tools/test_api.py -v
```

To regenerate example files for comparison, run `python3 -B tools/prepare_api.py --preview /path/to/new-folder`. The tool accepts no live inputs. The official exporter and publication checks remain in moose-ai.

### Hosted theme test

Build in a fresh checkout with `sh docs/build.sh staging` and run `python3 -B tools/check.py staging`. The resulting docs/staging/ contains example links and sends no requests to the data service on page load. Both private builds use noindex meta tags and Disallow in robots.txt. Configure the X-Robots-Tag response header on the private host too. These indexing controls do not restrict access. Retain the existing access restrictions.

Use the Matrix V14 mm-theme-maps.conf once in the Nginx http context, followed by ops/docs-http.nginx.example. The server needs its existing TLS policy, certificate, access rules, limits and real root. Adapt ops/docs.nginx.example as a **separate** server in isolation. Its certificate include is a placeholder. Do not add these locations to a shared lock block. Substitute the private review origin in every redirect, and use an isolated test cookie domain in staging.

Test /theme?set=dark&to=/api/, then Light and System. Expect a 303 back to the same clean page. System clears the shared theme cookie. Light and Dark set the existing Matrix cookie. Check that /theme.css varies by Cookie, uses private no-store and bypasses any CDN cache. Reuse one theme handler per site. Confirm unrelated origins receive no Matrix settings.

### Future API routing

| URL on api.moosematrix.com | Planned behavior after approval |
| --- | --- |
| / | 302 to https://docs.moosematrix.com/api/ |
| /docs and /docs/ | 301 to the API overview |
| /v1/ | JSON dataset index, backed by a private index filename |
| /v1/advisories.json | Curated OSV counts and recent CISA KEV entries, hourly |
| /v1/economy.json | Economic time series and revisions, monthly |
| /v1/hn_topics.json | Optional weekly export with up to 50 recent discussions |
| /v1/attribution.json | Source credits and notices |
| /v1/openapi.json | Machine-readable API description |
| /v1/status.json | Snapshot generation times |
| /v1/changelog.json | Economy changes |
| /v1/releases.json | Economy releases |

Only the nine data paths in the table are public candidates. Keep database files, source, manifests and unpublished artifacts outside the served tree. The example API server block contents require ops/api-http.nginx.example in the http context. Preserve the existing edge policies, TLS, rate and connection limits, error handling and access restrictions. No alternate JSON routes, public search, credentials, pricing or payment flow are included.

### Release rehearsal and launch checks

After the official export passes the existing publication and integrity checks, give the builder an isolated approved generation with the public files under v1/. Never supply the sample folder. In a fresh checkout, run the following.

```sh
sh docs/build.sh release /path/to/approved-generation
python3 -B tools/check.py release
```

The assembler checks filenames, preview markers and route strings only. It never writes to the generation or replaces upstream validation. If the optional HN file is absent, the approved index and OpenAPI must both omit that path. The guide will show the feed as unavailable. Each staging or release build requires a fresh output folder. Review the generated docs/release/ privately before promotion.

Verify the following on the intended server stack.

- Run nginx -t on the assembled configuration. Test GET, HEAD, 301 and 302 targets, conditional 304s, missing files, 405 with Allow, rate limits and the noindex header. Test clean directory URLs without redirect loops. Confirm only the listed API files are reachable and unsupported paths fail closed.
- Compare actual fields, source credits, licenses, retrieval dates, refresh cadence and links against the approved generation. Confirm the optional dataset behavior and ensure that API discovery points to Docs. The preview OpenAPI schemas are illustrative.
- Preserve the previous release for rollback. Keep public access, launch redirects and indexing disabled pending approval. The Nginx templates have not been run on the target host.

Reference material includes the [OpenAPI specification](https://spec.openapis.org/oas/v3.1.0.html), [Nginx core directives](https://nginx.org/en/docs/http/ngx_http_core_module.html) and [Nginx redirects](https://nginx.org/en/docs/http/ngx_http_rewrite_module.html).
