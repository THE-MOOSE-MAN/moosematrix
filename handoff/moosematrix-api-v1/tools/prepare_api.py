#!/usr/bin/env python3
"""Write fixed example files for private UI review. Never handle a live export."""
from __future__ import annotations

import argparse
import json
import shutil
import tempfile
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
    ("status", "status/v1", "openapi", "hourly", "Status", "Snapshot generation times by dataset."),
    ("changelog", "changelog/v1", "openapi", "on_change", "Changelog", "Economy release changes."),
    ("releases", "releases/v1", "openapi", "on_change", "Releases", "Published economy versions."),
)
# The following fields describe the illustrative contract, independent of the exporter.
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
    "Status": "schema generated datasets",
    "StatusEntry": "id schema generated cadence",
    "Changelog": "dataset version prev_version generated_at summary changes",
    "Summary": "added revised removed metadata",
    "Change": "source series_id period change_kind old_value new_value vintage_no",
    "Releases": "schema generated releases",
    "Release": "dataset release_tier version generated",
    "Source": "id creator source_url license license_url notices retrieved changes license_text",
}
CHILDREN = {
    "kev_recent": "KEV", "osv_counts": "Count", "series": "Series", "observations": "Observation",
    "derived": "Derived", "topics": "Topic", "discussions": "Discussion", "sources": "Source",
    "datasets": "StatusEntry", "changes": "Change", "releases": "Release",
}
VERSION = "example-monthly-1"
CREDITS = DOCS + "attribution/"

def demo_files():
    """These examples carry no real data. Dates illustrate the wire format."""
    return {
        "advisories": dict(schema="advisories/v1", generated=EXAMPLE_TIME, window_days=7,
                           kev_recent=[], osv_counts=[], attribution_url=CREDITS,
                           attribution=["OSV data from OSV.dev and its source databases, licensed per record as listed.",
                                        "CISA Known Exploited Vulnerabilities catalog (CC0). Not endorsed by CISA."]),
        "economy": dict(schema_version=1, dataset="economy", release_tier="monthly", version=VERSION,
                        generated=EXAMPLE_TIME, as_of=EXAMPLE_TIME, series=[], notices=NOTICES,
                        notice=NOTICES[0], attribution_url=CREDITS, changelog_url="/v1/changelog.json"),
        "hn_topics": dict(schema="hn-topics/v1", generated=EXAMPLE_TIME, week_start=EXAMPLE_TIME[:10],
                          topics=[], discussions=[], attribution_url=CREDITS,
                          attribution="Source: Hacker News. The Moose Matrix LLC is not affiliated with Hacker News or Y Combinator."),
        "attribution": dict(schema="attribution/v1", generated=EXAMPLE_TIME, sources=[]),
        "status": dict(schema="status/v1", generated=EXAMPLE_TIME,
                       datasets=[dict(id=key, schema=schema, generated=EXAMPLE_TIME, cadence=cadence)
                                 for key,schema,_,cadence,*_ in DATASETS if key in ("advisories","attribution")]),
        "changelog": dict(dataset="economy", version=VERSION, prev_version=None, generated_at=EXAMPLE_TIME,
                          summary=dict(added=0, revised=0, removed=0, metadata=0), changes=[]),
        "releases": dict(schema="releases/v1", generated=EXAMPLE_TIME,
                         releases=[dict(dataset="economy", release_tier="monthly", version=VERSION, generated=EXAMPLE_TIME)]),
    }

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
                         preview={"type":"boolean"},endpoints=array("Endpoint")), "schema generated docs endpoints attribution_url"),
        "Endpoint":obj(dict(path=string,schema=string,cadence=string),"path schema cadence"),
        "Error":obj({"error": string}, "error"),
        "OpenAPI":obj(dict(openapi=string, info={"type":"object"}, paths={"type":"object"}), "openapi info paths"),
    }
    for name, names in SHAPES.items():
        props = {}
        for key in names.split():
            if key in CHILDREN:
                field = array(CHILDREN[key])
            elif key == "summary":
                field = {"$ref":"#/components/schemas/Summary"}
            elif key in ("generated", "generated_at"):
                field = stamp
            elif key in ("added","revised","removed","metadata","window_days","count","stories","points_total","vintage_no","schema_version","score","comments") or (key=="id" and name=="Discussion"):
                field = {"type":"integer"}
            elif key in ("old_value","new_value","value"):
                field = {"type":["number","string","null"]}
            elif key=="notices" or (key=="attribution" and name=="Advisories"):
                field = {"type":"array","items":string}
            elif key in ("ransomware","seasonal_adj","revision_flag"):
                field = {"type":["string","boolean","null"]}
            else:
                field = {"type":["string","null"]} if key in ("prev_version","license_url","license_text","published_at","notice","as_of") else string
            props[key]=field
        models[name]=obj(props,names if name in {row[4] for row in DATASETS} else "")
    return models

def examples():
    files = demo_files()
    endpoints, paths, output = [], {}, {}
    paths["/v1/"] = response_spec({"description":"Available snapshots and their update schedules.", "docs":DOCS}, "Index")
    for key,schema,slug,cadence,kind,description in DATASETS:
        path = "/v1/"+key+".json"
        if set(files[key]) != set(SHAPES[kind].split()):
            raise ValueError("Example does not match fields for "+key)
        endpoints.append(dict(path=path,schema=schema,cadence=cadence))
        paths[path] = response_spec({"description":description, "docs":DOCS+slug+"/"},kind)
        output[key+".json"] = files[key]
    spec_path = "/v1/openapi.json"
    endpoints.append(dict(path=spec_path,schema="openapi/v1",cadence="on_change"))
    paths[spec_path] = response_spec({"docs":DOCS+"openapi/", "description":"OpenAPI description."}, "OpenAPI")
    output["index.json"] = dict(schema="index/v1", generated=EXAMPLE_TIME, preview=True,
                                docs=DOCS, attribution_url=CREDITS, endpoints=endpoints)
    output["openapi.json"] = dict(openapi="3.1.0", info={
        "title":"Moose Matrix Public Data API (example)", "version":"1.0.0",
        "description":"Illustrative files only. Read-only data. Keep source credits and notices with each record."},
        servers=[{"url":API}], externalDocs={"url":DOCS}, paths=paths,components={"schemas":schemas()})
    return output

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true", required=True)
    parser.add_argument("destination",type=Path,help="A new, unpublished example directory")
    out=parser.parse_args().destination
    if out.exists() or out.is_symlink():
        parser.error("Use a fresh directory for each preview")
    docs=examples()
    folder=Path(tempfile.mkdtemp(dir=out.parent, prefix=".building-"))
    try:
        (folder/"v1").mkdir()
        for name,data in docs.items():
            (folder/"v1"/name).write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
        folder.rename(out)
    finally:
        if folder.exists():
            shutil.rmtree(folder)
    print("Example", out, len(docs), "JSON files")

if __name__ == "__main__":
    main()
