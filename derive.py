"""Derive aggregate nodes and links for Figures 3–6 from the two historical exports.

Python 3.10+ and this v1.1.0 repository.
Run: python derive.py . /path/to/8jan.xlsx /path/to/14jan.txt --output reconstructed

Only derived aggregate CSVs are written. All four networks must match the deposited CSVs.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

MIN_RECORDS = 5
LEVELS = ("authors", "journals", "organizations", "countries")
REBUILD_SHA256 = "1f9a0a4808b3ddc24d366648e5253e5fd929bd25c28f33e83caf306e1cd11d13"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def load_repository(root):
    script = root / "rebuild.py"
    source_bytes = script.read_bytes().replace(b"\r\n", b"\n")
    require(hashlib.sha256(source_bytes).hexdigest() == REBUILD_SHA256,
            "Use the unmodified rebuild.py from the v1.1.0 archive.")
    spec = importlib.util.spec_from_file_location("rebuild", script)
    repo = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(repo)
    return repo


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.reader(handle))


def check_inputs(repo, book, references):
    # The published script checks the 311 accession numbers, export date,
    # journal and institution rankings, and the ten most-cited publications.
    with TemporaryDirectory() as temp:
        rebuilt = repo.rebuild(book, Path(temp), references)
        for f in rebuilt.glob("*.csv"):
            directory = "networks" if f.name.startswith("links_") else "derived_tables"
            require(read_csv(f) == read_csv(repo.ROOT / directory / f.name),
                    f"{f.name} differs from the deposited version.")
    rows = repo.read_excel(book)
    require(sum(int(row["cites"]) for row in rows) == 13455, "Unexpected citation total.")
    return rows


def citation_pairs(repo, rows, references):
    # As in v1.1.0, only the cited-reference field of matching records is used.
    doi_to_id = {repo.norm(row["doi"]): row["ut"] for row in rows if row["doi"]}
    require(len(doi_to_id) == 306, "Unexpected number of unique DOIs.")
    ids = {row["ut"] for row in rows}
    with references.open(encoding="utf-8-sig", newline="") as f:
        source = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    require(len(source) == len({r["UT"] for r in source}) == 312
            and {r["DA"] for r in source} == {"2025-01-14"},
            "Expected the 14 January 2025 export with 312 records.")
    refs = {r["UT"]: r["CR"] for r in source if r["UT"] in ids}
    require(set(refs) == ids, "Missing references for part of the corpus.")
    pairs = {(u, doi_to_id[doi]) for u, cr in refs.items()
             for doi in re.findall(r"10\.\d{4,9}/[^\s,\];]+", cr.lower()) if doi in doi_to_id}
    require(len(pairs) == 735 and all(a != b for a, b in pairs), "Unexpected citation pairs.")
    return pairs


def memberships(repo, rows):
    # Retain WoS surname + initials outside the v1.1.0 crosswalk. The ambiguous
    # Jacob J label represents two distinct full names in the January 8 file.
    author_labels = {repo.norm(f"{name}, {variant}"): f"{name} {variants[0]}"
                     for name, variants in repo.AUTHOR_GROUPS.items() for variant in variants}
    spellings = defaultdict(Counter)
    for r in rows:
        for addr in re.sub(r"\[.*?\]", "", r["addresses"]).split(";"):
            org = addr.split(",")[0].strip()
            if org:
                spellings[repo.norm(org)][org] += 1
    org_labels = {k: min(v, key=lambda s: (-v[s], s)) for k, v in spellings.items()}
    org_labels.update({repo.norm(s): s for s in repo.INSTITUTIONS})
    groups = {level: {} for level in LEVELS}
    for row in rows:
        key = row["ut"]
        authors = set()
        for au in row["authors"].split(";"):
            au = au.strip()
            if not au:
                continue
            label = author_labels.get(repo.norm(au), au.replace(", ", " "))
            if label == "Jacob J":
                names = set(re.findall(r"Jacob, (Joan|Jovitta)\b", row["addresses"]))
                require(len(names) == 1, "Ambiguous Jacob J entry in source data.")
                label = "Jacob " + names.pop()
            authors.add(label)
        orgs, countries = repo.affiliation_sets(row["addresses"])
        groups["authors"][key] = authors
        groups["journals"][key] = {repo.norm(row["journal"])}
        groups["organizations"][key] = {org_labels[o] for o in orgs}
        groups["countries"][key] = countries
    return groups


def aggregate(membership, pairs, citations):
    counts = Counter(name for names in membership.values() for name in names)
    keep = {name for name, count in counts.items() if count >= MIN_RECORDS}
    filtered = {k: v & keep for k, v in membership.items()}
    external = Counter()
    for key, names in filtered.items():
        for name in names:
            external[name] += citations[key]
    # One unit for each distinct ordered pair of different labels per citing
    # and cited publication. Pool A to B and B to A by sorting each edge.
    edges = Counter()
    for src, dst in pairs:
        for a in filtered[src]:
            for b in filtered[dst]:
                if a != b:
                    edges[tuple(sorted((a, b)))] += 1
    tls = Counter()
    for (a, b), weight in edges.items():
        tls[a] += weight
        tls[b] += weight
    require(tls.total() == 2 * edges.total(), "Inconsistent total link strength.")
    names = sorted(keep, key=lambda k: (-counts[k], -external[k], k.casefold()))
    nodes = [[name, counts[name], external[name], tls[name]] for name in names]
    links = [[a, b, w] for (a, b), w in sorted(edges.items())]
    return nodes, links


def verify(repo, level, nodes, links):
    for kind, values in [("nodes", nodes), ("links", links)]:
        archived = read_csv(repo.ROOT / "networks" / f"{kind}_{level}.csv")
        require(archived[1:] == [[str(v) for v in row] for row in values],
                f"Reconstruction differs from {kind}_{level}.csv.")
    number = LEVELS.index(level) + 2
    if number > 3:
        number += 1  # Table 4 reports WoS subject categories.
    path = next((repo.ROOT / "derived_tables").glob(f"Table{number}_*.csv"))
    for i, row in enumerate(read_csv(path)[1:]):
        key, n, c, tls = nodes[i]
        k = 3 if level == "organizations" else 2
        require(repo.norm(key) == repo.norm(row[1]) and (n, c) == tuple(map(int, row[k:k + 2])),
                f"Mismatch in Table {number} for {key}.")
        if level in ("journals", "countries"):
            require(tls == int(row[-1]), f"Mismatch in Table {number} for {key} TLS.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("references", type=Path)
    parser.add_argument("--output", type=Path, default=Path("data"))
    args = parser.parse_args()
    repo = load_repository(args.repository)
    require(args.output.resolve() != (repo.ROOT / "networks").resolve(), "Use a separate output directory.")
    rows = check_inputs(repo, args.workbook, args.references)
    pairs = citation_pairs(repo, rows, args.references)
    citations = {r["ut"]: int(r["cites"]) for r in rows}
    args.output.mkdir(exist_ok=True, parents=True)
    for level, group in memberships(repo, rows).items():
        nodes, edges = aggregate(group, pairs, citations)
        verify(repo, level, nodes, edges)
        repo.write_csv(args.output / f"nodes_{level}.csv", ["name", "records", "citations", "TLS"], nodes)
        repo.write_csv(args.output / f"links_{level}.csv", ["entity_1", "entity_2", "weight"], edges)
        print(f"{level}: {len(nodes)} nodes, {len(edges)} links, combined weight "
              f"{sum(w for _, _, w in edges)}, {sum(t == 0 for _, _, _, t in nodes)} isolates.")


if __name__ == "__main__":
    main()
