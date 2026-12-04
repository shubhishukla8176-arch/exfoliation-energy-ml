# Data Validity

This section documents the checks that were run on the 813 JARVIS-DFT labeled bulk crystals, the three model-ready descriptor tables and the grouped train and test split. All checks are in `scripts/validate_data.py` and can be rerun from the repository root with `python scripts/validate_data.py`. Outputs are written to `results/data_validity/`. The script needs only numpy, pandas and scipy and takes well under a minute.

Result. 51 of 51 checks pass. No record was removed or altered.

## What is and is not being validated

These checks test whether the stored data are complete, internally consistent, physically plausible and correctly split. They do not recompute any DFT value. The labeled file has no monolayer energies, so each exfoliation energy is taken as published by JARVIS (Eexf = Elayer/Nlayer - Ebulk/Nbulk, positive means an energetic cost). The labels therefore inherit the JARVIS computational protocol.

## 1. File integrity and alignment

| Check | Result |
|---|---|
| SHA-256 of all five data files against `data/CHECKSUMS.sha256` | 5 of 5 match |
| Model-ready table hashes against `run_config.json` | 3 of 3 match |
| Raw JSON hash against `run_config.json` | match |
| Same 813 JIDs in raw JSON, metadata, three tables, split file and group file | identical |
| Row order identical across the three model-ready tables | yes |
| Missing JID, structure or target | 0, 0, 0 |
| Duplicate JIDs | 0 |

## 2. Target values

| Check | Result |
|---|---|
| Target in metadata and all three tables against the raw label | largest difference 1.1e-13 meV/atom |
| Finite values | 813 of 813 |
| Range | 0.03 to 948.93 meV/atom, no negative values |
| Skewness and excess kurtosis | 4.00 and 19.99 |
| Upper outliers by the 1.5 IQR rule | 95 records above 182.3 meV/atom, all kept |
| Labels below 1 meV/atom | 2 |

The distribution is strongly right-skewed, so squared-error metrics are sensitive to a small number of records. The outliers are listed in `results/data_validity/upper_outliers.csv`. They were kept because large energies are real labels, and removing them would change the task.

## 3. Crystal structures

Distances were computed with periodic images, so atoms across the cell boundary are counted.

| Check | Result |
|---|---|
| Lattice finite and non-singular | 813 of 813 |
| Element list length equals number of coordinates | 813 of 813 |
| Atoms per cell | 2 to 44 (median 7) |
| Volume per atom | 7.5 to 78.9 A^3 |
| Shortest interatomic distance overall | 0.970 A |
| Distances below 1.0 A | 17 structures, all O-H bonds in hydroxides, which is physical |
| Shortest distance in structures without hydrogen | 1.164 A, a C-N triple bond scale |

## 4. Descriptor tables

| Check | Result |
|---|---|
| Missing or infinite cells in composition, structure and combined tables | 0 |
| Elemental fractions sum to 1 | largest deviation 5.6e-16 |
| Exact duplicate column in the stored structure table | `weighted_coordination_mean` equals `coordination_mean` in every row |
| Inputs after dropping that duplicate | 21 structure and 237 combined |
| Constant composition columns, removed inside the pipeline | 5 (Magpie maximum NsValence and minimum NsUnfilled, NdUnfilled, NfUnfilled and GSmagmom) |

The stored structure table still contains the duplicate column because it is the direct descriptor output. The modeling pipeline drops it, which is recorded as `removed_column` in `run_config.json`.

## 5. Composition groups and split leakage

| Check | Result |
|---|---|
| Independent rebuild of reduced compositions against the stored groups | 100 percent agreement |
| Reduced-composition groups | 724 |
| Groups with more than one material | 62 (largest holds 6) |
| Train and test sizes | 651 materials in 579 groups and 162 materials in 145 groups |
| Composition groups present in both train and test | 0 |
| Groups spanning more than one CV fold | 0 |
| CV fold sizes | 131, 130, 130, 130, 130 |
| Test materials appearing in any CV fold | 0 |

![Target distribution by split](../figures/data_validity/split_target_distribution.png)

The train and test targets are similar but not identical. The mean is 109.5 meV/atom in training and 116.9 in test. A Kolmogorov-Smirnov test gives D = 0.108 and p = 0.09, which does not reject equality at the 5 percent level but is close enough that the test set should not be assumed to be a perfect sample of the training distribution. The dimensionality mix is balanced across the split (chi-square p = 0.82).

## 6. Label consistency within a composition

Sixty-two reduced compositions appear more than once with different structures. Their targets differ by a median of 12.4 meV/atom, but the spread can be large, with a maximum of 412.8 meV/atom for one BrLuS pair. On average the within-group variance equals about 19 percent of the total target variance. This is the clearest evidence in the data that composition alone cannot determine exfoliation energy, which supports the premise of the project. It also means a composition-grouped split is the correct choice, since a random split would place such near-neighbors on both sides.

![Within-group spread and dimensionality](../figures/data_validity/group_spread_and_dimensionality.png)

## 7. Population and metadata

Every record carries the type label `bulk`, but the dimensionality metadata lists 555 2D-bulk, 117 intercalated-ion, 68 3D-bulk, 40 0D-bulk and 33 1D-bulk entries. Median targets are 73.9 meV/atom for 2D-bulk and 188.5 for 3D-bulk. The data are therefore broader than strictly layered materials, and results should not be read as layered-only performance.

## Known limitations of the data

1. Labels were not recomputed, so any error in the JARVIS calculation is carried through.
2. The dataset is small (813 records for 237 inputs) and chemically uneven.
3. Grouping is by identical reduced stoichiometry only, so related chemical systems and structural families can still appear on both sides of the split.
4. The held-out set was inspected during development, so it is an internal benchmark and not an untouched external test.
5. The train and test target distributions differ slightly (see section 5).

## Output files

| File | Contents |
|---|---|
| `results/data_validity/data_validity_checks.csv` | All 51 checks with result and status |
| `results/data_validity/summary.json` | Pass, note and fail counts |
| `results/data_validity/structure_checks.csv` | Per-material atoms, volume and shortest distance |
| `results/data_validity/upper_outliers.csv` | The 95 upper-tail records |
| `results/data_validity/within_group_label_spread.csv` | Target range inside each repeated composition |
| `results/data_validity/dimensionality_by_split.csv` | Dimensionality counts in train and test |
| `results/data_validity/target_by_dimensionality.csv` | Target summary per dimensionality label |
