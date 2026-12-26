# Actual verification

Blood 0.0.22, native Linux release, clang/LLVM 19.1.7; local offline original
fixture only. Final source check succeeded, 0 lint findings, VM **3/3**, native
release **4/4**, and external privacy negative probes **4/4** (history literal,
sealed processing anchor field read, unavailable-current literal, private
depth-chain call). These test counts are not counts of historical blocks.

The independent reference and actual Blood-native output agree on digest
`23d44f73bd6bd4da1359c7ff017852ef5c44e2bc24712096d9a08b17dec1b8de` over the
canonical per-row score/work/selected parent/sample/declaration/modeled
processing point/depths and direct/blue/red merge sets:

- 3,056 exact original headers; 3,055 non-genesis cached-forward vs backwards
  strict floor checks.
- 2,399 original non-genesis pruning references including 13 distinct advance
  points: 206, 402, 602, 802, 1003, 1202, 1403, 1601, 1802, 2002, 2200,
  2401, 2604.
- 2,923 non-genesis/non-ORIGIN merge roots, 2,852 such finality points.
- Zero original reds; separate synthetic red guards only.
- Nine actual valid context comparisons across early and later original tips,
  with genuine old candidate pruning-violation/ancestor and missing-parent
  refusals; exact wrong ID/source-pin and invalid history checks.
- For actual original tip657 (declared point206), original row320 has three
  known DAG-future direct parents, but both calculated depths are ORIGIN due
  to insufficient distance. Actual row212 has a future parent but its selected
  chain excludes point206; original row100 fails the pruning precheck.
- Original row657 still uses modeled predecessor processing point0 while
  declaring point206; row658 uses point206, merge root530 and finality456.
  Original row1053 uses point602, merge root923 and finality849; row3055 uses
  modeled point2401 while declaring2604 (merge root2925, finality2855).
- Conditional virtual finality tip657: 456, double finality257. Header-known
  history ending point206 violates this proxy; tip1452 has virtual1252 and
  double1051, an old history ending206 fails while history through1202 passes
  the proxy. These are **not** actual historical status decisions.

Runtime finality authority and current-ordinary admission remain false. No
live peer or state processing is implied. See `source-receipt.json` for exact
row vectors and `README.md` for the modeled-vs-observed distinction.
