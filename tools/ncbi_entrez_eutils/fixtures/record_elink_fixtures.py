#!/usr/bin/env python
"""Record the NCBI ELink responses used by the ncbi_eutils_elink tests.

Maintainer helper, not part of a job: run it when an elink test needs a fresh
recording (a link name went away, or an expected UID disappeared)::

    python3 fixtures/record_elink_fixtures.py

It writes the fixture files next to itself, then re-run the tool tests. Each
recorded response is replayed verbatim by ``elink.py --test-fixture``, so the
tool's own conversion steps stay under test while the tests stay offline.

NCBI WebEnv values name a transient history server session, so they are replaced
with a fixed placeholder before writing; that is what makes the history tests
byte-stable.
"""
import json
import os
import re
import time
import urllib.parse
import urllib.request

BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/elink.fcgi"
# NCBI asks every tool to identify itself and leave contact details.
COMMON_PARAMS = {"tool": "GalaxyEutils_1_0", "email": "usegalaxy@usegalaxy.org"}
WEBENV_PATTERN = re.compile(r"MCID_[0-9a-fA-F]{16,32}")
WEBENV_PLACEHOLDER = "MCID_" + "0" * 24
FIXTURE_DIR = os.path.dirname(os.path.abspath(__file__))
MAX_ATTEMPTS = 10

# fixture file name -> the request it answers, as elink.py builds it.
REQUESTS = {
    # Test 0: neighbor, all links, XML passthrough.
    "neighbor_protein_gene_all_xml.json": {
        "dbfrom": "protein", "db": "gene", "cmd": "neighbor",
        "retmode": "xml", "id": "120407068"},
    # Tests 1 and 3: neighbor restricted to one link name. A tabular
    # "uilist" request is served with retmode=xml, so one recording answers
    # both the text and the XML output tests.
    "neighbor_gene_nuccore_refseqrna_xml.json": {
        "dbfrom": "gene", "db": "nuccore", "cmd": "neighbor", "retmode": "xml",
        "linkname": "gene_nuccore_refseqrna", "id": "118502329"},
    # Test 2: neighbor over all links of a pair, JSON.
    "neighbor_gene_nuccore_all_json.json": {
        "dbfrom": "gene", "db": "nuccore", "cmd": "neighbor", "retmode": "json",
        "id": "118502329"},
    # Test 4: neighbor_history, JSON, one UID.
    "neighbor_history_nuccore_protein_json.json": {
        "dbfrom": "nuccore", "db": "protein", "cmd": "neighbor_history",
        "retmode": "json", "linkname": "nuccore_protein", "id": "1899688395"},
    # Test 5: neighbor_history, XML, two UIDs in one request.
    "neighbor_history_nuccore_protein_xml.json": {
        "dbfrom": "nuccore", "db": "protein", "cmd": "neighbor_history",
        "retmode": "xml", "linkname": "nuccore_protein",
        "id": "1899688395,1896832511"},
    # Test 6: neighbor_score, scored links converted to a tabular ID list.
    "neighbor_score_nuccore_protein_xml.json": {
        "dbfrom": "nuccore", "db": "protein", "cmd": "neighbor_score",
        "retmode": "xml", "linkname": "nuccore_protein", "id": "1899688395"},
}


def fetch(params):
    """Return the raw response body for one ELink request.

    NCBI answers a healthy request with HTTP 200 and an ``<ERROR>`` element when
    one of its back ends is unhappy, so retry until the body is clean.
    """
    url = BASE_URL + "?" + urllib.parse.urlencode(dict(COMMON_PARAMS, **params))
    for attempt in range(MAX_ATTEMPTS):
        with urllib.request.urlopen(url, timeout=60) as response:
            body = response.read().decode("utf-8")
        if "<ERROR>" not in body:
            return body
        print("  attempt %s returned an NCBI side error, retrying" % attempt)
        time.sleep(6)
    raise SystemExit("NCBI kept failing %s" % params)


def main():
    # Fetch every recording first: a flaky NCBI answer then leaves the fixtures
    # that did record untouched instead of half updating them.
    bodies = {}
    for name, params in REQUESTS.items():
        print(name)
        bodies[name] = fetch(params)
        time.sleep(1)

    for name, params in REQUESTS.items():
        document = {
            "_comment": (
                "Recorded response body from the NCBI ELink API, replayed by "
                "elink.py --test-fixture so the tool tests need no network "
                "access. The NCBI WebEnv session id is replaced by a fixed "
                "placeholder."),
            "request": params,
            "responses": [WEBENV_PATTERN.sub(WEBENV_PLACEHOLDER, bodies[name])],
        }
        with open(os.path.join(FIXTURE_DIR, name), "w") as handle:
            json.dump(document, handle, indent=4)
            handle.write("\n")
        print("  wrote %s" % name)


if __name__ == "__main__":
    main()
