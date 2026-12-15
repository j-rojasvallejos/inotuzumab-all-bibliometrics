# Direct citation networks for Figures 3–6

This folder contains the aggregate inputs to all four figures. Each links file stores the two entity keys and their combined weight. Each nodes file gives the number of publications, Web of Science citation count and total link strength (TLS) by key. The fig3.csv through fig6.csv files store display names, coordinates and label settings. The raw entity keys join these three files. Journal keys are lowercase.

| Figure | Unit | Nodes | Links | Combined weight | Modularity Q | Source of links |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 3 | Author labels | 61 | 1,011 | 16,936 | 0.097 | Added in v1.1.0 |
| 4 | Journals | 19 | 95 | 287 | 0.147 | Unchanged from v1.0.0 |
| 5 | Organization labels | 57 | 863 | 4,845 | 0.179 | Added in v1.1.0 |
| 6 | Countries | 17 | 133 | 2,875 | 0.018 | Unchanged from v1.0.0 |

The four images are new renderings in Python. The original VOSviewer coordinates, cluster assignments and source selections could not be verified. The colors and positions therefore belong to this reconstruction. The original keyword map in Figure 7 is outside its scope.

## Regenerate the figures

Run all commands from the repository root. With Python 3.12, install the versions in [requirements.txt](../requirements.txt). The drawing script uses NumPy 2.3.5 and Matplotlib 3.10.8. It uses the saved coordinates by default. To calculate the positions again without modifying the originals, run the second drawing command.

```sh
python -m pip install -r requirements.txt
python draw.py --out plots
python draw.py --recalculate --maps recalculated_maps --out recalculated_plots
python verify.py --plots recalculated_plots
```

Each figure is saved as a 3,600 × 2,400 PNG, a vector PDF and an SVG. Matching map and network files are created in the VOSviewer subdirectory of the output folder. To view these in VOSviewer, select the corresponding tab-separated pair together. The drawing conventions may differ between applications.

Run `python build_explorer.py` and open the generated HTML file locally. Select a name to see its neighbors and the weights of its links. Press Escape to return to the full network.

## Optional checks against the two historical exports

Computing each edge from the underlying papers requires the licensed historical Web of Science exports. Keep these local. Supply the original full-record workbook followed by the tab-delimited file containing cited references.

```sh
python derive.py . "/path/to/8jan.xlsx" "/path/to/14jan.txt" --output reconstructed
python draw.py --data reconstructed --recalculate --maps rebuilt_maps --out rebuilt_plots
```

The script checks the exact 311 accession numbers, 13,455 citations and 306 distinct publication DOIs. It verifies the recalculated tables and all four edge and node lists against the release. The output folder receives eight aggregate CSVs. Current exports may differ from this historical snapshot.

## Counting and labeling

1. The workbook of 8 January 2025 fixes corpus membership, author and address fields, and publication and citation counts. The second export of 14 January contributes cited references only. Matching accession numbers removed its extra record. DOI matching identified 735 distinct directed pairs of citing and cited publications within the corpus. References without a matching DOI did not create links.
2. Each publication contributes at most once to a given label. The author network applies the release's name crosswalk and separates J. Jacob into two full names confirmed in the original addresses. Only one reached the threshold. Remaining surname and initial combinations can split or conflate names. Organization labels use the first address field, without merging all variants. Countries use the last field with the release's normalization rules. Two records had no addresses.
3. Each network retains labels appearing in at least five records. For every citing–cited paper pair, each combination of different eligible labels contributes one unit. The two directions are pooled. An article citing another article can add several units across the graph and can add two units to one unordered pair if both labels appear on both papers. A link measures a direct citation relationship. It does not establish coauthorship, clinical quality or a causal relationship.
4. Total link strength (TLS) sums the weights of all edges incident to a node. Circle radius increases with the square root of relative TLS, with a minimum radius for visibility. Line width increases with relative weight. Each figure uses its own scale. Figures 3 and 5 label entities with at least ten papers and the three highest-TLS nodes in each group. The three highest-TLS nodes in the network have bold labels. The other eligible nodes remain visible. All journals and countries are labeled.
5. The grouping procedure starts with individual nodes and iteratively merges the pair of groups that yields the largest positive change in weighted modularity. Lexical order resolves ties. The groups provide visual guidance only. Their separation is weak, especially for countries. The layout uses a seeded, weighted spring model, followed by position adjustments for legibility. Distances have no numerical interpretation. The fig3.csv to fig6.csv files store final coordinates, text anchors, labels and colors for deterministic reuse.

