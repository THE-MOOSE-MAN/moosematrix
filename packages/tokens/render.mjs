// @moosematrix/tokens 0.1.5 — render.mjs: the shared header and footer as HTML strings, built from nav.json.
// Pure functions, zero dependencies, no DOM, Node >= 20. Callable at build time from Next, Astro
// (<Fragment set:html={renderHeader({...})} />) and plain build scripts. Every value from nav data is checked
// against the same rules as nav.schema.json (own https origins only) and HTML-escaped before it is output.
// header.html and footer.html in this package are generated from these functions (scripts/build.mjs).
import defaultNav from "./nav.json" with { type: "json" };

export const ORIGINS = ["moosematrix.com", "mooseman.dev", "m2.moosematrix.com", "store.moosematrix.com", "merch.moosematrix.com"];
export const SITES = ["moosematrix", "mooseman", "m2", "merch"];
export const SCOPES = ["library", "mumbles", "reading-room", "ctf", "money"];

const HREF = new RegExp("^https://(" + ORIGINS.map((o) => o.replace(/\./g, "\\.")).join("|") + ")(/[A-Za-z0-9._~/-]*)?$");
const ID = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const LABEL = /^[^\u0000-\u001f\u007f]+$/;
const Q = /^[A-Za-z0-9 $-]+$/;

export function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

function bad(path, why) {
  throw new Error(`nav.json: ${path} ${why}`);
}
function keys(obj, path, allowed, required) {
  if (!obj || typeof obj !== "object" || Array.isArray(obj)) bad(path, "must be an object");
  for (const k of Object.keys(obj)) if (!allowed.includes(k)) bad(path, `has unknown key "${k}"`);
  for (const k of required) if (!(k in obj)) bad(path, `is missing "${k}"`);
}
function list(arr, path, min, max) {
  if (!Array.isArray(arr) || arr.length < min || arr.length > max) bad(path, `must be an array of ${min}-${max} items`);
  return arr;
}
function checkLink(l, path, extra = []) {
  keys(l, path, ["id", "label", "href", ...extra], ["id", "label", "href", ...extra]);
  if (typeof l.id !== "string" || l.id.length > 40 || !ID.test(l.id)) bad(`${path}.id`, "is not a valid id");
  if (typeof l.label !== "string" || l.label.length > 40 || !LABEL.test(l.label)) bad(`${path}.label`, "is not a valid label");
  if (typeof l.href !== "string" || l.href.length > 200 || !HREF.test(l.href)) bad(`${path}.href`, "is not an allowed https own-origin URL");
}

// Throws on anything nav.schema.json would reject. Returns the data unchanged.
export function validateNav(nav) {
  keys(nav, "root", ["$schema", "version", "main", "research", "siteRows", "heroTopics", "menuExtras"], ["version", "main", "research", "siteRows", "heroTopics", "menuExtras"]);
  if ("$schema" in nav && nav.$schema !== "./nav.schema.json") bad("$schema", "must be ./nav.schema.json");
  if (typeof nav.version !== "string" || !/^\d+\.\d+\.\d+$/.test(nav.version)) bad("version", "must be x.y.z");
  list(nav.main, "main", 1, 8).forEach((l, i) => {
    checkLink(l, `main[${i}]`, ["tick"]);
    if (![1, 2, 3].includes(l.tick)) bad(`main[${i}].tick`, "must be 1, 2 or 3");
  });
  keys(nav.research, "research", ["children"], ["children"]);
  list(nav.research.children, "research.children", 0, 8).forEach((l, i) => checkLink(l, `research.children[${i}]`));
  keys(nav.siteRows, "siteRows", ["mooseman", "m2", "merch"], []);
  for (const [k, row] of Object.entries(nav.siteRows)) {
    keys(row, `siteRows.${k}`, ["label", "items"], ["label", "items"]);
    if (typeof row.label !== "string" || row.label.length > 40 || !LABEL.test(row.label)) bad(`siteRows.${k}.label`, "is not a valid label");
    list(row.items, `siteRows.${k}.items`, 1, 8).forEach((l, i) => checkLink(l, `siteRows.${k}.items[${i}]`));
  }
  list(nav.heroTopics, "heroTopics", 0, 12).forEach((t, i) => {
    keys(t, `heroTopics[${i}]`, ["id", "label", "q", "scope"], ["id", "label", "q"]);
    if (typeof t.id !== "string" || t.id.length > 40 || !ID.test(t.id)) bad(`heroTopics[${i}].id`, "is not a valid id");
    if (typeof t.label !== "string" || t.label.length > 40 || !LABEL.test(t.label)) bad(`heroTopics[${i}].label`, "is not a valid label");
    if (typeof t.q !== "string" || t.q.length < 1 || t.q.length > 60 || !Q.test(t.q)) bad(`heroTopics[${i}].q`, "is not a valid query");
    if ("scope" in t && !SCOPES.includes(t.scope)) bad(`heroTopics[${i}].scope`, "is not a known scope");
  });
  list(nav.menuExtras, "menuExtras", 0, 4).forEach((l, i) => checkLink(l, `menuExtras[${i}]`));
  return nav;
}

const MARK_D = ["M240.5 463.7C268.3 449.9 296.2 428.2 314.2 406.8C318.2 402 318.2 402 300.6 402C283.1 402 283.1 402 281.6 404.8C273.9 419.7 238.6 446 226.4 446C219.6 446 170 412.7 167.7 406.6C166.7 403.9 168.6 404.8 177.8 410.7C192.9 420.4 219 432.2 219 429.2C219 428.6 215.3 425.1 210.8 421.4C206.2 417.6 199.7 411.7 196.2 408.3C189.9 402 189.9 402 162.2 402.2L134.5 402.5L147 415.4C169.9 438.9 192.8 455.3 218.9 466.7C227.6 470.4 226.9 470.5 240.5 463.7ZM346.8 361.2C363.5 332.7 376.5 301.6 387.1 265.1C394.1 240.8 394.1 240.6 389.8 241.3C385.1 242 372.8 245 371 245.9C369.3 246.8 369.1 247.4 362 270C351.3 304.1 337.9 333.8 322.3 358.3C316.4 367.5 316.8 368 331.6 368C342.9 368 342.9 368 346.8 361.2ZM119.4 334.8C119 334.1 117.6 332.1 116.4 330.5C106.2 316.7 83.4 255.6 79.4 231.5C79.1 229.8 77.8 221.9 76.4 213.8C70.2 176.8 69.5 166 73.4 166C81.5 166 83.6 162.5 79.2 156.4C77.6 154.3 75.3 150.6 74 148.2C71.2 143.2 71.5 143.2 57.6 146.9C46 150 44.8 150.8 45.5 155.5C45.8 157.2 46.9 165.9 48.1 175C55.5 234 67.9 281.5 87.6 325.5L92.3 336L106.2 336C117.1 336 120 335.7 119.4 334.8Z", "M179.6 391.5C179.9 390.7 179.3 388.5 178.1 386.7C176.9 384.8 176 382.7 176 382C176 380.7 176.7 381.1 188 388.8C199.6 396.6 207.4 394.4 201.4 385C194.4 374 189.5 363 191.6 363C191.9 363 194.1 364.4 196.5 366C201.5 369.4 214.8 376 216.7 376C218.8 376 218.2 374.2 214.1 368.2C202 350.2 199.8 340.7 208.3 342.9C220.2 345.8 221.2 344.2 213.2 335.5C190.1 310.2 190.8 295.2 215.3 289.9C226.5 287.6 232.9 283.9 241.2 275.1C246.7 269.3 247.3 268.9 248.8 270.4C252.1 273.7 251.2 308.1 247.3 323.8C246.2 328.4 250.4 326.1 255.4 319.4C258.6 315 260.6 313.2 261.2 313.8C262.4 315 262.5 331.5 261.5 338.5C260.5 344.5 263.1 344.7 268.1 338.9C273.4 332.7 274.4 334 273.6 346.4C273.2 351.9 272.7 357.3 272.4 358.3C271.4 361.5 274.8 361.4 278.6 358C283.9 353.4 284.7 354.9 283.1 365.8C281.2 377.8 281.2 379.6 283 379.1C287.4 378.1 287.5 378.3 287.5 385.5L287.5 392.5L306.2 392.8C327.3 393.1 325.7 393.6 332.1 384.1C336.2 377.8 335.9 377.6 322.5 377C308.8 376.4 309.7 377.2 308 364.6C306.4 351.6 300.9 335.9 292.3 319.2C274.1 283.8 272 278.7 271.2 267C270.7 257.9 271.1 257.4 280 256.8C292.4 256.1 314.6 242.2 310.3 237.9C307.1 234.7 279.4 231.6 264.4 232.6C253.8 233.4 252.7 232.5 257.8 227.8C264.7 221.3 268.3 220.9 283.5 225.5C316.8 235.4 359 236 386.5 227C400.2 222.5 414.3 219.2 427 217.5C433.3 216.6 443 215.3 448.5 214.5C469.9 211.6 482.3 205.6 496.6 191.5C514.6 173.6 519.6 159.8 502.9 173.9C485.8 188.2 463.3 195.4 456.5 188.5C451.2 183.3 453.7 173.6 465.3 154.6C472 143.7 473.3 139.5 470.5 138.4C468 137.4 464.4 140.5 455.5 151.8C443.6 166.6 438.8 169.7 435.5 164.7C433.9 162.1 434.7 157.8 441 136.6C444.8 123.6 445.4 114.4 442.7 112.6C439.6 110.7 436.7 115.5 428.5 136.7C416.7 166.7 407.7 179.7 394.2 185.9C381.4 191.8 378.9 185 384.8 161.1C392 132.2 394.1 109 391.6 84.8C389.9 68.1 384.7 69.2 383 86.5C379.6 121.7 370.1 153 356.5 174.1C344.1 193.3 316 211 309 204C302.9 197.9 308.6 184.8 334.2 146.6C351.6 120.7 352.9 118 347.6 118C338.6 118 316.7 141.7 293 176.9C284.3 189.9 282.7 190.5 279.7 182.5C271.9 161.8 282.4 133.5 305 113.9C319 101.9 318.8 102.2 316.5 100.4C305.5 91.8 271.2 124.4 260.9 153.2C257.6 162.4 256 163.9 254.2 159.2C247 140.7 252.6 113.9 267.5 96C273.1 89.3 273.2 86.4 268 86.8C258.4 87.5 240.3 107.1 235 122.5C230 137 231.4 150.6 241.2 179.5C253.7 216.7 245.7 226.9 212.4 215.8C202.8 212.6 202.1 212.5 187.9 212.8C173.3 213 173.3 213 165.4 206.9C142.8 189.3 128 189 101.2 205.6C79.9 218.9 84 230.1 112.6 236.4C123.6 238.9 131 241.6 131 243.3C131 244.3 127.7 243.7 114.2 239.8C102.1 236.4 100.5 236.8 102.2 242.8C106 256.7 114.3 263.9 129.6 266.6C155.5 271.1 185.1 299.8 185 320.3C184.9 335.7 170 346.6 149.9 345.9C119.3 345 99.5 345.5 99.2 347.3C98.6 350.4 123 389.3 127.4 392.2C129.7 393.8 179 393.1 179.6 391.5ZM193.8 226.9C192.8 226.4 192 225 192 224C192 221.5 197.5 221.2 200.8 223.6C205.2 226.6 198.6 229.7 193.8 226.9ZM109.5 221.3C102.9 220.3 102.8 217 109.4 214.5C117.7 211.3 125.1 214.6 121.4 219.8C119.9 222 117.1 222.4 109.5 221.3ZM207.7 204.8C206 198.1 205.8 196.8 206.4 194.5C207.5 190.3 212.4 188.8 220.7 190C238.9 192.7 237.6 193.7 232.6 181.1C227 167.1 224.8 156.9 224.8 145C224.7 132.6 224.3 131.7 218.3 132.6C207.9 134.1 208.7 125.4 221.2 97.1C230.9 75.3 233.8 65.2 231 63.5C225.9 60.3 208.8 89.6 192.5 129.3C183.6 150.9 182.1 154 179.8 155.4C174.4 158.7 172.6 144.8 175.5 122.1C177.2 108.4 176.9 106.1 173.5 107.4C169.6 108.9 162.8 130.7 160.7 148.5C159.3 161.2 158.1 162.3 150.9 157.6C136 147.7 132.8 124.5 140.4 81.6C144.5 58.5 144.6 55.7 141.3 55.2C134.5 54.2 117 109.4 117 131.6C117 145.2 101.3 127.4 97.5 109.5C96.7 105.7 96 97.4 96 91.2C96 70.3 85.9 77.9 82.3 101.7C76.3 141 89.2 158.2 139.5 178.1C168.8 189.7 174 192.5 182 200.5C188.4 207 188.4 207 198.3 207C208.1 207 208.2 207 207.7 204.8Z"];
const markPaths = (attrs) => MARK_D.map((d) => `<path ${attrs} d="${d}"/>`).join("");
const BRAND_ICON = `<svg class="mm-brand-icon" viewBox="0 0 64 64" aria-hidden="true" focusable="false"><rect class="mm-logo-tile" width="64" height="64" rx="14" fill="#0b1f35"/><g transform="translate(-0.54 2.75) scale(0.1153)" fill-rule="evenodd">${markPaths('class="mm-logo-mark" fill="#f7f6f3"')}</g></svg>`;
const mark = (cls) => `<svg class="${cls}" viewBox="0 0 72.99 64" aria-hidden="true" focusable="false"><g transform="translate(-6.89 -8.33) scale(0.1537)" fill-rule="evenodd">${markPaths('fill="currentColor"')}</g></svg>`;
const SEARCH_ICON = `<svg class="mm-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true" focusable="false"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/></svg>`;
const SUN_ICON = `<svg class="mm-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>`;
const BRAND = `<a class="mm-brand" href="https://moosematrix.com/" aria-label="The Moose Matrix home">
      ${BRAND_ICON}
      <span class="mm-brand-title" aria-hidden="true">The<br>Moose Matrix</span>
    </a>`;
// The one theme control: pressed = light. nav.js unhides it and keeps every copy in sync.
const TOGGLE = `<div class="mm-theme" data-mm-theme hidden><button type="button" data-mm-theme-toggle aria-pressed="false">${SUN_ICON}<span>Light</span><span class="mm-sr-only"> theme</span></button></div>`;

const a = (l, cls, current) => {
  const c = cls ? ` class="${cls}"` : "";
  const cur = current ? ` aria-current="${current}"` : "";
  return `<a${c} href="${escapeHtml(l.href)}"${cur}>${escapeHtml(l.label)}</a>`;
};

/**
 * @param {{ site?: "moosematrix"|"mooseman"|"m2"|"merch", current?: string, scope?: string, nav?: object }} opts
 *   current: id of a main, research child, site-row or menu-extra item to mark aria-current="page"
 *   (a research child also marks Research with aria-current="true"). scope: default search scope.
 */
export function renderHeader({ site = "moosematrix", current, scope, nav = defaultNav } = {}) {
  validateNav(nav);
  if (!SITES.includes(site)) throw new Error(`renderHeader: unknown site "${site}"`);
  if (scope !== undefined && !SCOPES.includes(scope)) throw new Error(`renderHeader: unknown scope "${scope}"`);
  if (current !== undefined && (typeof current !== "string" || !ID.test(current))) throw new Error("renderHeader: current must be an item id");
  const inResearch = nav.research.children.some((c) => c.id === current);
  const mark1 = (l) => (l.id === current ? "page" : l.id === "research" && inResearch ? "true" : "");
  const desktop = nav.main.map((l) => `      ${a(l, `mm-nav-link mm-tick-${l.tick}`, mark1(l))}`).join("\n");
  const mobile = [];
  for (const l of nav.main) {
    mobile.push(`          ${a(l, "", mark1(l))}`);
    if (l.id === "research") for (const c of nav.research.children) mobile.push(`          ${a(c, "mm-menu-sub", c.id === current ? "page" : "")}`);
  }
  for (const l of nav.menuExtras) mobile.push(`          ${a(l, "", l.id === current ? "page" : "")}`);
  mobile.push(`          <a href="https://moosematrix.com/search/" data-mm-search-open>Search</a>`);
  const sc = scope ? ` data-mm-scope="${escapeHtml(scope)}"` : "";
  const row = nav.siteRows[site];
  const siteRow = row
    ? `\n  <nav class="mm-site-row" aria-label="${escapeHtml(row.label)}"><div class="mm-shell">${row.items.map((l) => a(l, "", l.id === current ? "page" : "")).join("")}</div></nav>`
    : "";
  return `<a class="mm-skip" href="#main">Skip to content</a>
<header class="mm-header" id="top" data-mm-site="${escapeHtml(site)}">
  <div class="mm-shell mm-header-in">
    ${BRAND}
    <nav class="mm-nav" aria-label="Primary">
${desktop}
      <span class="mm-crest" aria-hidden="true">${mark("mm-crest-mark")}</span>
    </nav>
    <a class="mm-search-trigger" href="https://moosematrix.com/search/" data-mm-search-open${sc} aria-keyshortcuts="Control+K Meta+K">${SEARCH_ICON}<span class="mm-st-label">Search</span><kbd class="mm-kbd">Ctrl K</kbd></a>
    ${TOGGLE}
    <div class="mm-header-side mm-micro" aria-hidden="true">Build<br>Research<br>Explore<br>Share</div>
    <details class="mm-menu">
      <summary class="mm-menu-toggle">${mark("mm-menu-mark")}<span class="mm-sr-only">Menu</span></summary>
      <div class="mm-menu-panel">
        <nav class="mm-menu-nav" aria-label="Menu">
${mobile.join("\n")}
        </nav>
        ${TOGGLE}
      </div>
    </details>
  </div>${siteRow}
</header>
`;
}

export function renderFooter({ nav = defaultNav } = {}) {
  validateNav(nav);
  const byId = (id) => nav.main.find((l) => l.id === id);
  const col = (id, title, links) =>
    `      <nav class="mm-footer-col" aria-labelledby="mm-f-${id}">
        <h2 id="mm-f-${id}">${title}</h2>
${links.filter(Boolean).map((l) => `        ${a(l, "", "")}`).join("\n")}
      </nav>`;
  const SEARCH = { label: "Search", href: "https://moosematrix.com/search/" };
  const CONTACT = { label: "Contact", href: "https://moosematrix.com/about/#contact" };
  return `<footer class="mm-footer">
  <div class="mm-shell">
    <div class="mm-footer-grid">
      <div class="mm-footer-brand">
        ${BRAND.replace(/\n {4}/g, "\n        ")}
        <p>An independent technology and research studio. Building tools, exploring systems, and sharing what we learn.</p>
      </div>
${col("explore", "Explore", [byId("research"), ...nav.research.children, SEARCH])}
${col("studio", "Studio", [byId("about"), ...nav.menuExtras, CONTACT])}
${col("more", "More", nav.main.filter((l) => !["research", "about"].includes(l.id)))}
    </div>
    <div class="mm-footer-bottom">
      <p>© 2026 The Moose Matrix</p>
      <p class="mm-micro">A more open tomorrow.</p>
      <p class="mm-footer-legal"><a href="https://moosematrix.com/privacy">Privacy</a><a href="https://moosematrix.com/terms">Terms</a><a href="#top">Back to top</a></p>
    </div>
  </div>
</footer>
`;
}
