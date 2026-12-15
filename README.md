# Inotuzumab ozogamicin and acute lymphoblastic leukemia, 2010–2024

**Marcela Espinoza, Florencia Flen-Rossi and Jorge Rojas-Vallejos**

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25254556.svg)](https://doi.org/10.5281/zenodo.25254556)

**Cite the archived dataset**

Espinoza, M., Flen-Rossi, F., & Rojas-Vallejos, J. (2026). *Bibliometric data on inotuzumab ozogamicin and related research in acute lymphoblastic leukemia, 2010–2024* (v1.1.0) [Dataset]. Zenodo. [https://doi.org/10.5281/zenodo.25254556](https://doi.org/10.5281/zenodo.25254556)

[Download v1.1.0](https://zenodo.org/records/25254556) · [GitHub release](https://github.com/j-rojasvallejos/inotuzumab-all-bibliometrics/releases/tag/v1.1.0) · [Zenodo version history](https://doi.org/10.5281/zenodo.25252339)

This dataset accompanies *Bibliometric analysis of global research on inotuzumab ozogamicin in acute lymphoblastic leukemia, 2010-2024*. The search covered inotuzumab ozogamicin and related anti-CD22 and antibody–drug conjugate research. The 311 records describe the full search yield, including studies outside the specific drug–disease pair. The archive contains no patient data.

## Reproduce Figures 3–6

The four direct citation maps can be redrawn without a Web of Science subscription. This release adds the author and organization networks to the two networks published in [v1.0.0](https://doi.org/10.5281/zenodo.25252340). It preserves the same identifiers, tables, annual series, journal links and country links. It also includes node tables and coordinates for all four maps.

Run the following commands from the extracted repository root. The drawing environment was tested with Python 3.12.16. See [the network notes](networks/README.md) for the counting rules, full reconstruction and software versions.

```sh
python verify.py
python -m pip install -r requirements.txt
python draw.py
python verify.py --plots plots
```

The plots folder will contain PNG, PDF and SVG files for each figure and map/network pairs for VOSviewer. Run `python build_explorer.py` to create an offline interactive viewer, `Citation_networks.html`, using only the Python standard library. Figures 1, 2 and 7 are outside the scope of this plotting code.

## Data and coverage

| File | Contents |
| --- | --- |
| [Record identifiers](record_identifiers.csv) | 311 distinct Web of Science accession numbers, 306 DOIs and 299 PubMed identifiers. Missing identifiers are blank. The source title, publication year and document type follow the original export. |
| [Search strategy](search_strategy.txt) | Query, filters, dates, index coverage and record counts. |
| [Tables and annual series](derived_tables/) | Seven article tables and two series of annual publication counts, with citations by publication year. |
| [Citation networks](networks/) | Four sets of weighted links, node attributes and display coordinates for authors, journals, organizations and countries. Each unordered pair occurs once. |
| [Drawing code](draw.py) and [graph functions](analysis_graph.py) | Recreate Figures 3–6 from the aggregate CSVs. |
| [Verification](verify.py) and [interactive viewer generator](build_explorer.py) | Check integrity and explore individual links without installing plotting dependencies. |
| [Link reconstruction](derive.py) | Recompute all four networks from the licensed historical exports and compare them with the archived CSVs. |
| [Reconstruction script](rebuild.py) | Python code for rebuilding Tables 1–6 and the annual series, checking the ranking in Table 7 and computing the strengths in Tables 3 and 6. |
| [Checksums](SHA256SUMS) | SHA-256 values for this checkout. Use the manifest inside each release to verify the archived version. |

## Which records and dates were used?

The Web of Science Core Collection search on 8 January 2025 returned 311 records. All were retained. The export identifies English as the language of all 311, although the search imposed no language restriction. The records received 13,455 Web of Science Core Collection citations in total as of that date. The first-online series uses the early access year where available and the publication year otherwise. Annual citation totals are grouped by publication year.

The original spreadsheet did not contain the cited-reference strings needed to calculate direct links. A separate export on 14 January 2025 included those strings, the same 311 accession numbers and one additional record. Matching by accession number excluded the extra record before constructing links. The later export supplied only the cited-reference field. The 8 January export determines membership, publication counts and all citation totals in the tables.

## Counting rules

A record counts once per author, journal, category, organization or country. The denominator for shares is 311. Groups can overlap. Rankings use decreasing publication counts, then decreasing citations and then alphabetical order. Categories tied on volume are in alphabetical order.

- **Authors.** Table 2 lists 17 authors with at least ten publications. The name crosswalk in the script joins selected initial variants after comparison of full names, affiliations and available researcher identifiers. Each h-index is computed from that author's papers in this corpus only.
- **Journals and categories.** Tables 3 and 4 report the 14 most productive source titles and ten most frequent Web of Science categories. Each category is counted separately.
- **Organizations and countries.** Tables 5 and 6 report the 12 most productive organization labels and ten most frequent countries. The first field of each address identifies the organization. The final field identifies the country, normalizing US state and ZIP prefixes. The home country in Table 5 is a descriptive label for the institution. Country counts in Table 6 use the actual publication addresses. Two records lack addresses and contribute to neither table.
- **Direct citations.** Matching cited DOIs within the corpus yielded 735 distinct ordered pairs of records. Entities were eligible if they occurred in at least five records. Each citing–cited pair contributes one unit to every distinct cross-entity pair in the two records, excluding self-links. The archive combines both directions. Total link strength (TLS) is the sum of incident edge weights over the full eligible network, including entities outside the displayed tables. The four networks contain 61 author labels, 19 journals, 57 organization labels and 17 countries. These weights are separate from Web of Science citation totals.

## Reproducing the tables

Python 3.10 or later is sufficient. The script uses the standard library. From the root of the downloaded archive, run the following command with the original full-record workbook available locally.

```sh
python rebuild.py /path/to/export_2025-01-08.xlsx --output rebuilt
```

The first worksheet must use the original Web of Science field names and contain the same accession numbers and export date. The command reads the included aggregate network files. To reconstruct the links directly, supply the corresponding tab-delimited Web of Science export with cited references.

```sh
python rebuild.py /path/to/export_2025-01-08.xlsx --references /path/to/references_2025-01-14.txt --output full
```

The script checks the journal, year and citation count of the ten most cited records in Table 7. The drawing and link reconstruction scripts are separate from the table script.

## Access and citation

The original Web of Science exports are excluded from redistribution. Researchers with institutional access can use the accession numbers to retrieve the records. Current results may differ from the historical export because indexing and citation counts change. The public files alone cannot reconstruct the full historical source data.

Please cite the authors, dataset title and version-specific Zenodo DOI for the release used. The authors' identifiers and derived tables are distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), subject to the rights described in [LICENSE.md](LICENSE.md).
