# Expand only trusted HTML from this project. Never pass user data into templates.
function readfile(path,    line, status, body) {
    while ((status = (getline line < path)) > 0) body = body line "\n"
    close(path)
    if (status < 0) fail("Cannot read " path)
    sub(/\n$/, "", body)
    return body
}
function fail(message) { print message > "/dev/stderr"; exit 1 }
function replace(s, needle, value,    n) {
    while ((n = index(s,needle))) s = substr(s,1,n-1) value substr(s,n+length(needle))
    return s
}
function render(s,    t,part,n) {
    while (match(s,/\{\{[a-z:-]+\}\}/)) {
        t=substr(s,RSTART,RLENGTH)
        n=substr(t,3,length(t)-4)
        if (n in variables) part=variables[n]
        else if (substr(n,1,2) == "i:") part="<svg class=\"icon\" aria-hidden=\"true\" focusable=\"false\" viewBox=\"0 0 24 24\"><use href=\"#i-" substr(n,3) "\"></use></svg>"
        else part=readfile("src/" n ".html")
        s=replace(s,t,part)
    }
    return s
}
BEGIN {
    root="https://docs.moosematrix.com"
    layout=readfile("src/layout.html")
    variables["choice"]=readfile(mode=="preview"?"src/chooser.html":"src/shared.html")
    while ((getline < "src/modes.txt") > 0) {
        if (NF != 3 || $1 !~ /^[a-z-]+$/) fail("Invalid entry in modes.txt")
        variables[$1] = (mode!="release" ? $2 : $3)
    }
    close("src/modes.txt")
    variables["hn-schedule"]=(hn=="yes" ? "Weekly" : "Unavailable")
    if (hn=="no") variables["topics-start"]="No topic data is published in this release. The example below shows the format."
    xml=out "/sitemap.xml"
    json=out "/catalog.json"
    md=out "/llms.txt"
    print "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\">" > xml
    print "{\"version\":1,\"pages\":[" > json
    print "# Moose Matrix Docs\n\n> App guides and public data API documentation. API examples are illustrative.\n\n## Pages\n" > md
}
{
    key=$1; url=$2; title=$3; desc=$4; section=$5
    if (NF != 5 || url !~ /^\/[a-z0-9\/-]*$/ && url!="/404.html" || url in seen || title desc ~ /["\\<>\&]/) fail("Invalid route " NR)
    seen[url]=1
    variables["return"]=(key=="404"?"/":url)
    dest=out url
    if(key!="404"){
        if(system("mkdir -p " dest)) fail("Cannot create " dest)
        dest=dest "index.html"
        variables["canonical"]="<link rel=\"canonical\" href=\"" root url "\">"
        print "  <url><loc>" root url "</loc></url>" > xml
        printf "%s  {\"title\":\"%s\",\"url\":\"%s\",\"description\":\"%s\"}", sep,title,root url,desc > json
        sep=",\n"
        print "- [" title "](" root url ") — " desc > md
    } else variables["canonical"]="<meta name=\"robots\" content=\"noindex\">"
    if(mode!="release" && key!="404") variables["canonical"]=variables["canonical"] "\n  <meta name=\"robots\" content=\"noindex\">"
    body=readfile("src/pages/" key ".html")
    if(section=="call") {variables["step"]=body; body=readfile("src/stack.html")}
    variables["title"]=title
    variables["description"]=desc
    variables["body"]=body
    page=render(layout)
    page=replace(page,"data-link=\"" section "\"","aria-current=\"" (section==key ? "page":"location") "\"")
    page=replace(page,"data-step=\"" key "\"","aria-current=\"step\"")
    gsub(/ data-(link|step)="[a-z]+"/,"",page)
    print page > dest
    close(dest)
    if(key=="advisories" || key=="hn" || key=="economy"){
        snippet=page
        if(!sub(/^.*aria-label="Illustrative JSON excerpt"[^>]*><code>/,"",snippet)) fail("Missing example " key)
        sub(/<\/code><\/pre>.*/,"",snippet)
        gsub(/<[^>]+>/,"",snippet)
        sample=out "/examples/" (key=="hn"?"hn-topics":key) ".json"
        print snippet > sample
        close(sample)
    }
}
END {
    print "</urlset>" > xml
    print "\n]}" > json
    print "\n## API discovery\n" > md
    prefix=mode!="release" ? root "/examples/v1/" : "https://api.moosematrix.com/v1/"
    if(mode!="release") print "Example responses only. The data service is closed.\n" > md
    print "- [Dataset index](" prefix variables["index-file"] ")" > md
    print "- [OpenAPI](" prefix "openapi.json)" > md
    print "- [Attribution](" prefix "attribution.json)" > md
    print "- [Snapshot status](" prefix "status.json)" > md
    print "- [Economy changelog](" prefix "changelog.json)" > md
    print "- [Release history](" prefix "releases.json)" > md
}
