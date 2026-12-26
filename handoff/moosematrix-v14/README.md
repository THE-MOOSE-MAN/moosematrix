# Moose Matrix V14 · review

Deploy only the contents of hosts/main to moosematrix.com and hosts/apps to apps.moosematrix.com. Serve index.html at directory roots, including /store/ and /learn/. Keep the V13 release available for rollback. Preserve the existing external contact, terms, privacy, security and m2 routes. Do not replace server configuration wholesale.

Merge the relevant rules from routes.conf into each existing Nginx server after checking for conflicting locations. Test configuration before reload. The request_uri guard avoids redirecting internal index lookups. Test the root and index.html with and without query strings, old Store and Demos bookmarks, links from the other domain, and the free Stack exercise. Keep the site static and use the existing HTTPS configuration. Verify the links on both production hostnames using staging overrides before release.

## Store launch

The two illustrations are design concepts. No prices, purchase buttons or order collection are enabled. Keep the old sample workbook outside public hosting. After physical samples are approved, replace mockups with actual photos and confirm dimensions, contents, packed weights, shipping regions, costs, stock, returns, support and fulfillment. Confirm tax treatment before selling.

Use separate Stripe hosted Payment Links for the two shippable items with address collection and shipping rates. Test in Stripe test mode first, including receipts, cancellation, refunds and fulfillment. Use ordinary links in the Store after live products, prices and links are approved. Keep test data and keys out of the site. Do not fulfill based on a success-page visit. For initial manual shipping, check the paid order in Stripe and record shipment once. Moose Core can later handle verified events and automated fulfillment.

Keep /store/ on the main domain. Future public services can use api.moosematrix.com/v1/ and mcp.moosematrix.com/mcp backed by Moose Core. No new services or DNS records are required for V14.
