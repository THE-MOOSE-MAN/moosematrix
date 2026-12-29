#!/usr/bin/env python3
"""Offline packager for Moose Core. No HTTP requests and no runtime on Moose Web.

--preview creates examples. --validated requires a COMPLETE immutable export
that already passed the existing publication checks. This is not a replacement
for curation, leak scanning, approval, or the existing private transfer process.
"""
from __future__ import annotations

import argparse
import calendar
import json
import shutil
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

DOCS = "https://docs.moosematrix.com/api/"
API = "https://api.moosematrix.com"
EXAMPLE_TIME = "2026-12-01T12:00:00Z"
NOTICES = [
    "BLS.gov cannot vouch for the data or analyses derived from these data after the data have been retrieved from BLS.gov.",
    "This product uses the Bureau of Economic Analysis (BEA) Data API but is not endorsed or certified by BEA.",
    "This product uses the Census Bureau Data API but is not endorsed or certified by the Census Bureau.",
]
# File, schema ID, documentation slug, planned cadence, OpenAPI response type, description.
DATASETS = (
    ("advisories", "advisories/v1", "advisories", "hourly", "Advisories", "Curated OSV counts and recent CISA KEV entries."),
    ("economy", "economy/v1", "economy", "monthly", "Economy", "Economic series and revised observations."),
    ("hn_topics", "hn-topics/v1", "hn-topics", "weekly", "Topics", "Hacker News topic counts and discussion metadata."),
    ("attribution", "attribution/v1", "attribution", "on_change", "Attribution", "Source credits, license terms and retrieval dates."),
)
# Retain only published fields. Unknown additions require review before distribution.
SHAPES = {
    "Advisories": "schema generated window_days kev_recent osv_counts attribution_url attribution",
    "KEV": "cve vendor product date_added ransomware license attribution_id",
    "Count": "ecosystem severity count source license attribution_id",
    "Economy": "schema_version dataset release_tier version generated as_of notice notices attribution_url changelog_url series",
    "Series": "source dataset_id series_id title period_type units seasonal_adj license_id attribution as_of notice observations derived",
    "Observation": "period value as_of published_at vintage_no revision_flag",
    "Derived": "period value kind derived_by",
    "Topics": "schema generated week_start topics discussions attribution_url attribution",
    "Topic": "topic stories points_total",
    "Discussion": "id date score comments discussion_url",
    "Attribution": "schema generated sources",
    "Source": "id creator source_url license license_url notices retrieved changes license_text",
}
CHILDREN = {
    "kev_recent": "KEV", "osv_counts": "Count", "series": "Series", "observations": "Observation",
    "derived": "Derived", "topics": "Topic", "discussions": "Discussion", "sources": "Source",
}
REQUIRED = {
    "Advisories": "schema generated window_days kev_recent osv_counts",
    "Economy": "schema_version dataset release_tier generated series",
    "Topics": "schema generated week_start topics discussions",
    "Attribution": "schema generated sources",
}
def demo_files():
    """Fixed dates illustrate formatting and never stand in for real observations."""
    return {
        "advisories": dict(schema="advisories/v1", generated=EXAMPLE_TIME, window_days=7,
                           kev_recent=[], osv_counts=[], attribution=["Example only. No source records."]),
        "economy": dict(schema_version=1, dataset="economy", release_tier="monthly", generated=EXAMPLE_TIME,
                        series=[], notices=NOTICES, notice=NOTICES[0]),
        "hn_topics": dict(schema="hn-topics/v1", generated=EXAMPLE_TIME, week_start="2026-11-30",
                          topics=[], discussions=[], attribution="Example only. No Hacker News records."),
        "attribution": dict(schema="attribution/v1", generated=EXAMPLE_TIME, sources=[]),
    }

def instant(stamp):
    if not isinstance(stamp, str) or not stamp.endswith("Z"):
        raise ValueError("Expected UTC timestamp ending in Z")
    return datetime.fromisoformat(stamp[:-1] + "+00:00")

def utc(t):
    return t.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")

def expected(stamp, cadence):
    t = instant(stamp)
    if cadence == "on_change":
        return None
    if cadence == "monthly":
        y, m = t.year + t.month // 12, t.month % 12 + 1
        return utc(t.replace(year=y, month=m, day=min(t.day, calendar.monthrange(y, m)[1])))
    return utc(t + {"hourly": timedelta(hours=1), "weekly": timedelta(days=7)}[cadence])

def check_shape(obj, name):
    if not isinstance(obj, dict) or set(obj).difference(SHAPES[name].split()):
        raise ValueError("Unknown fields or invalid object in " + name)
    if set(REQUIRED.get(name, "").split()).difference(obj):
        raise ValueError("Required fields missing from " + name)
    for k,v in obj.items():
        if k in CHILDREN:
            if not isinstance(v,list):
                raise ValueError("Expected list in " + name)
            for item in v:
                check_shape(item, CHILDREN[k])
        elif k == "notices" or (k == "attribution" and name == "Advisories"):
            if not isinstance(v,list) or not all(isinstance(s,str) for s in v):
                raise ValueError("Expected text notices in " + name)
        elif isinstance(v,(list,dict)):
            raise ValueError("Unexpected nested value in " + name)

def no_duplicates(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("Duplicate JSON key")
    return result

def source_files(root):
    # Read only explicitly named public artifacts, never copy the source tree.
    result = {}
    for key, *_ in DATASETS:
        p = root / (key + ".json")
        if p.is_symlink():
            raise ValueError("Symlink in input")
        if key == "hn_topics" and not p.exists():
            continue
        if not p.is_file():
            raise ValueError("Missing required file " + p.name)
        result[key] = json.loads(p.read_text(encoding="utf-8"), object_pairs_hook=no_duplicates)
    return result

def response_spec(endpoint, kind):
    responses = {
        "200": {"description": endpoint["description"], "content": {
            "application/json": {"schema": {"$ref": "#/components/schemas/" + kind}}}},
        "304": {"description": "Cached response is still current."},
    }
    for status, why in [("404","No such snapshot"), ("405","Use GET or HEAD"), ("429","Retry later")]:
        responses[status] = {"description": why, "content": {
            "application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}}
    return {"get": {"summary": endpoint["description"], "externalDocs": {"url": endpoint["docs"]},
                    "responses": responses}}

def schemas():
    string = {"type": "string"}
    stamp = {"type":"string", "format":"date-time"}
    def array(ref):
        return {"type":"array", "items":{"$ref":"#/components/schemas/"+ref}}
    def obj(props, required):
        return {"type":"object", "properties":props, "required":required.split()}
    models = {
        "Index":obj(dict(schema=string,generated=stamp,docs=string,attribution_url=string,
                         preview={"type":"boolean"},endpoints=array("Endpoint")), "schema generated docs endpoints preview"),
        "Endpoint":obj(dict(path=string,schema=string,cadence=string,description=string,
                            generated=stamp,docs=string,expected_next={"type":["string","null"],"format":"date-time"}),
                       "path schema cadence description docs"),
        "Error":obj({"error": string}, "error"),
        "OpenAPI":obj(dict(openapi=string, info={"type":"object"}, paths={"type":"object"}), "openapi info paths"),
    }
    for name, names in SHAPES.items():
        props = {}
        for key in names.split():
            if key in CHILDREN:
                field = array(CHILDREN[key])
            elif key == "generated":
                field = stamp
            elif key in ("window_days","count","stories","points_total","vintage_no","schema_version","score","comments") or (key=="id" and name=="Discussion"):
                field = {"type":"integer"}
            elif key=="value":
                field = {"type":["number","string","null"]}
            elif key=="notices" or (key=="attribution" and name=="Advisories"):
                field = {"type":"array","items":string}
            elif key in ("ransomware","seasonal_adj","revision_flag"):
                field = {"type":["string","boolean","null"]}
            else:
                field = {"type":["string","null"]} if key in ("license_url","license_text","published_at","notice","as_of") else string
            props[key]=field
        models[name]=obj(props,REQUIRED.get(name,""))
    return models

def project(files, demo):
    endpoints, paths, output = [], {}, {}
    base = {"description":"Available snapshots and their update schedules.", "docs":DOCS}
    paths["/v1/"] = response_spec(base,"Index")
    for key,schema,slug,cadence,kind,description in DATASETS:
        if key == "hn_topics" and key not in files:
            continue
        obj = dict(files[key])
        check_shape(obj, kind)
        if key == "economy":
            if obj["dataset"]!="economy" or obj["schema_version"]!=1 or any(n not in obj.get("notices",[]) for n in NOTICES):
                raise ValueError("Economy version or notices missing")
            for s in obj["series"]:
                if s["source"]=="bls" and (not s.get("as_of") or s.get("notice")!=NOTICES[0]):
                    raise ValueError("BLS observation needs a date and notice")
            # The release log is outside this first public surface.
            obj.pop("changelog_url",None)
        elif obj["schema"] != schema:
            raise ValueError("Unexpected schema for " + key)
        if key != "attribution":
            obj["attribution_url"]=DOCS+"attribution/"
        if demo:
            obj["preview"]=True
        endpoint=dict(path="/v1/"+key+".json",schema=schema,description=description,docs=DOCS+slug+"/",
                      cadence=cadence,generated=obj["generated"],expected_next=expected(obj["generated"], cadence))
        endpoints.append(endpoint)
        paths[endpoint["path"]] = response_spec(endpoint,kind)
        output[key+".json"]=obj

    spec=dict(path="/v1/openapi.json",schema="openapi/v1",cadence="on_change",
              docs=DOCS+"openapi/",description="OpenAPI 3.1 description of this release.")
    endpoints.append(spec)
    paths[spec["path"]] = response_spec(spec,"OpenAPI")
    generated = utc(max(instant(o["generated"]) for o in output.values()))
    output["index.json"] = dict(schema="index/v1", generated=generated, preview=demo, docs=DOCS,
        attribution_url="/v1/attribution.json", endpoints=endpoints,
        freshness="Expected times are estimates based on file generation. Check source dates separately.")
    output["openapi.json"] = dict(openapi="3.1.0", info={
        "title":"Moose Matrix Public Data API" + (" (example)" if demo else ""), "version":"1.0.0",
        "description":("Illustrative files only. " if demo else "")+"Read-only data. Keep source credits and notices with each record."},
        servers=[{"url":API}], externalDocs={"url":DOCS}, paths=paths,components={"schemas":schemas()})
    return output

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--preview", action="store_true")
    mode.add_argument("--validated",type=Path,metavar="GENERATION")
    parser.add_argument("destination",type=Path,help="A new, unpublished output directory")
    args=parser.parse_args()
    out=args.destination
    if out.exists() or out.is_symlink():
        parser.error("Use a fresh directory for each release")
    files=demo_files() if args.preview else source_files(args.validated.resolve(strict=True))
    docs=project(files,args.preview)
    folder=Path(tempfile.mkdtemp(dir=out.parent, prefix=".building-"))
    try:
        (folder/"v1").mkdir()
        for name,data in docs.items():
            (folder/"v1"/name).write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
        folder.rename(out)
    finally:
        if folder.exists():
            shutil.rmtree(folder)
    print("Example" if args.preview else "Review candidate", out, len(docs), "JSON files")

if __name__ == "__main__":
    main()
