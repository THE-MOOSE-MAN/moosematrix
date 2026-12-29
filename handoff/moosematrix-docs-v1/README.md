# Moose Matrix Docs · V1

The public directory is the complete static site for docs.moosematrix.com. Serve it at the root of a dedicated HTTPS host on Moose Web. Only public/ goes into the document root. No Node, Python, package manager, client JavaScript, third-party assets, cookies, user uploads, forms, analytics or database are needed. API requests appear only as text. The site does not fetch or proxy them.

## Review

Keep docs and api locked (403 and noindex) until launch is approved. Review in a private static preview with directory indexes and the document root set to public/. Double-clicking files on disk does not resolve the site-root URLs. The archive and its SHA256SUMS.txt are also on the review branch. Verify the checksum from the handoff folder before extracting.

- From the homepage follow Call → Inspect → Return and go back. Check the current step and browser Back. Each step has its own URL.
- Test the menu at phone width and Find a topic with Tab, Enter and Escape. Browsers without popovers get the full index. Use browser Find on /topics/ for text search. No search query goes to a backend. The code blocks support selection for native copying.
- Open /api/advisories/, its sample JSON, the request errors guide, /catalog.json, /llms.txt and /sitemap.xml. The samples are excerpts with synthetic values, never live data. The topic catalog lists all 15 canonical pages. The separate error page is excluded.

## Edit and release

Edit src/pages/*.html, src/assets/docs.css and the shared HTML in src/. Add routes in src/routes.txt. Run sh build.sh in a clean checkout with standard shell utilities and awk to reassemble public/. The shipped output is ready as-is. Reviewers can also inspect every HTML page directly. Only process trusted, reviewed templates. Never pass user input or raw feed text to this assembler. Remove obsolete output when retiring a route. The header uses the original icon in packages/tokens/header.html from moosematrix, with its SVG namespace added for standalone use.

Use a clean release folder, read-only to Nginx, without source files, archives, dotfiles, SSH material or writable storage. Maintain HTTPS, patched Nginx and host software, least-privilege publishing, host-only cookies for unrelated authenticated services and an intact previous release for rollback. No application server, CORS wildcard, proxy, script, inline CSS, worker or secret is required. Outbound links load only on explicit navigation.

The example in ops/ is for review at launch. Merge with the real vhost and check existing policies and header inheritance first. Avoid adding location-level headers that hide inherited headers, including HSTS. The HTML CSP also blocks scripts. Framing protection needs the HTTP header. Keep any authenticated preview separate from the public hostname. Test configuration with nginx -t and inspect headers on 200, 404 and redirect responses in private staging. Test /, /index.html, nested directory URLs, missing paths and methods. Ensure no redirects loop, missing pages keep status 404, HTML and CSS have correct MIME types and POST returns 405. Compare all published files to the approved package, then switch the release atomically. Roll back by restoring the prior release. No Nginx changes have been applied.

## API launch review

The examples follow the current moose-ai exporter in services/intel/curate.py, the field lists in lib/fields.py and the disabled static file mapping. The Dec 28 handoff calls two endpoints /v1/economics.json and /v1/hn/topics.json. The exporter writes /v1/economy.json and /v1/hn_topics.json. Confirm final public URLs, including aliases, before launch. Verify the optional HN file is available. Reconcile generated attribution links, the OpenAPI description and any legacy API docs redirects with docs.moosematrix.com/api/attribution/. Never present a missing dataset as zero. No rate limits or live publication claims were assumed.

Keep agency notices with the relevant economic records and surface the actual per-series BLS retrieval date when publishing data. Confirm licensing and attribution against the final snapshot. Preserve restrictions on HN metadata. Test outbound app and calculator links after any migrations. Before public launch verify real responses and remove preview wording only when the API is available. The docs site and the API host have independent launch decisions.

## References

- [OWASP CSP guidance](https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html)
- [OWASP HTTP response headers](https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html)
- [Nginx header inheritance](https://nginx.org/en/docs/http/ngx_http_headers_module.html)
- [Native popovers](https://developer.mozilla.org/en-US/docs/Web/API/Popover_API/Using)
