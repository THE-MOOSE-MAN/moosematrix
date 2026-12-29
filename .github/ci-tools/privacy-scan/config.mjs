// Fixed scanner config for the static V14 tree.
//
// Every scanned file is either decodable text or a binary whose extension is listed here.
// Zip archives are unpacked and their contents scanned. For the tree profile the expected
// COUNT per binary extension is fixed: the scan fails on any difference.

export const BINARY_PROFILES = Object.freeze({
  // `git ls-files` of the whole repo
  tree: Object.freeze({ jpg: 8, webp: 7, woff: 8, mp4: 2 }),
  // build output or fixture directories with no binaries
  none: Object.freeze({}),
});

// Metadata extractors. An extractor error fails closed.
export const EXTRACTORS = Object.freeze({
  jpg: "jpeg",
  jpeg: "jpeg",
  webp: "webp",
  woff: "strings",
  mp4: "strings",
  png: "png",
  ico: "ico",
  woff2: "woff2",
});

// Compressed containers are unpacked and their content scanned (not counted as binaries).
export const CONTAINERS = Object.freeze({ gz: "gzip", br: "brotli", zip: "zip" });
