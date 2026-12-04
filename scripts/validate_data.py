"""Data validity checks for the exfoliation energy project.

Run from the repository root:
    python scripts/validate_data.py

Writes results/data_validity/ (checks table, summary json and per check csv files).
Only numpy, pandas and scipy are needed. No new DFT values are computed. The script
re checks the labeled data, the model ready tables and the grouped split that are
stored in this repository.
"""
import hashlib
import json
import os
from fractions import Fraction

import numpy as np
import pandas as pd
from scipy import stats

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
GV = os.path.join(ROOT, "results", "grouped_validation")
OUT = os.path.join(ROOT, "results", "data_validity")
os.makedirs(OUT, exist_ok=True)

checks = []  # (id, area, check, result, status)


def add(area, check, result, ok, warn=False):
    status = "PASS" if ok else ("NOTE" if warn else "FAIL")
    checks.append({"id": f"C{len(checks) + 1:02d}", "area": area, "check": check,
                   "result": str(result), "status": status})


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------- load
with open(os.path.join(DATA, "raw", "exfoliation_energy_dataset.json")) as f:
    records = json.load(f)
meta = pd.read_csv(os.path.join(DATA, "raw", "material_metadata.csv"))
comp = pd.read_csv(os.path.join(DATA, "model_ready", "composition_only.csv"))
stru = pd.read_csv(os.path.join(DATA, "model_ready", "structure_only.csv"))
comb = pd.read_csv(os.path.join(DATA, "model_ready", "combined_features.csv"))
split = pd.read_csv(os.path.join(GV, "grouped_split.csv"))
groups = pd.read_csv(os.path.join(GV, "composition_groups.csv"))
folds = pd.read_csv(os.path.join(GV, "grouped_training_cv_folds.csv"))
cfg = json.load(open(os.path.join(GV, "run_config.json")))

raw = pd.DataFrame({"jid": [r["jid"] for r in records],
                    "y": pd.to_numeric([r["exfoliation_energy"] for r in records], errors="coerce")})

# ---------------------------------------------------------------- 1 file integrity
listed = {}
with open(os.path.join(DATA, "CHECKSUMS.sha256")) as f:
    for line in f:
        h, p = line.split()
        listed[p.lstrip("./")] = h
bad = [p for p, h in listed.items() if sha(os.path.join(DATA, p)) != h]
add("Integrity", "SHA-256 of every data file matches CHECKSUMS.sha256",
    f"{len(listed) - len(bad)} of {len(listed)} match", not bad)
rc = cfg["input_sha256"]
bad2 = [k for k, h in rc.items() if sha(os.path.join(DATA, "model_ready", k)) != h]
add("Integrity", "Model-ready tables match hashes recorded in run_config.json",
    f"{len(rc) - len(bad2)} of {len(rc)} match", not bad2)
add("Integrity", "Raw JSON hash matches run_config.json",
    "match" if sha(os.path.join(DATA, "raw", "exfoliation_energy_dataset.json")) == cfg["raw_json_sha256"] else "mismatch",
    sha(os.path.join(DATA, "raw", "exfoliation_energy_dataset.json")) == cfg["raw_json_sha256"])

# ---------------------------------------------------------------- 2 identifiers and completeness
add("Completeness", "Labeled records in raw JSON", len(raw), len(raw) == 813)
add("Completeness", "Missing JID, structure or target",
    f"{sum(1 for r in records if not r.get('jid'))}, {sum(1 for r in records if not r.get('atoms'))}, {int(raw.y.isna().sum())}",
    all(r.get('jid') and r.get('atoms') for r in records) and raw.y.notna().all())
add("Completeness", "Duplicate JIDs", int(raw.jid.duplicated().sum()), raw.jid.duplicated().sum() == 0)
sets = {"raw": set(raw.jid), "metadata": set(meta.jid), "composition table": set(comp.jid),
        "structure table": set(stru.jid), "combined table": set(comb.jid),
        "split file": set(split.jid), "group file": set(groups.jid)}
same = all(s == sets["raw"] for s in sets.values())
add("Alignment", "Identical JID set in raw, metadata, 3 model tables, split and group files",
    "identical" if same else "differs", same)
order = (list(comp.jid) == list(stru.jid) == list(comb.jid))
add("Alignment", "Row order identical across the three model-ready tables", order, order, warn=True)

# ---------------------------------------------------------------- 3 target
y = raw.set_index("jid").y
for name, df in [("metadata", meta), ("composition", comp), ("structure", stru), ("combined", comb)]:
    d = df.set_index("jid")["exfoliation_energy"].reindex(y.index)
    mx = float(np.nanmax(np.abs(d.values - y.values)))
    add("Target", f"Target in {name} table equals raw label", f"max abs difference {mx:.2e}", mx < 1e-9)
add("Target", "Finite values", f"{int(np.isfinite(y).sum())} of {len(y)}", np.isfinite(y).all())
add("Target", "Range (meV/atom)", f"{y.min():.2f} to {y.max():.2f}", y.min() >= 0)
add("Target", "Negative values", int((y < 0).sum()), (y < 0).sum() == 0)
q1, q3 = y.quantile([.25, .75])
iqr = q3 - q1
hi = y[y > q3 + 1.5 * iqr]
add("Target", "Skewness (Fisher) and excess kurtosis", f"{stats.skew(y):.2f}, {stats.kurtosis(y):.2f}", True)
add("Target", "Upper outliers by 1.5 IQR rule (kept, not removed)",
    f"{len(hi)} records above {q3 + 1.5 * iqr:.1f} meV/atom", True)
tiny = int((y < 1).sum())
add("Target", "Records below 1 meV/atom (near-zero labels)", tiny, True)
hi.rename("exfoliation_energy").to_frame().join(meta.set_index("jid")[["formula", "dimensionality"]]) \
    .sort_values("exfoliation_energy", ascending=False).to_csv(os.path.join(OUT, "upper_outliers.csv"))

# ---------------------------------------------------------------- 4 structures (periodic aware)
rows = []
shifts = np.array([[i, j, k] for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)])
for r in records:
    a = r["atoms"]
    L = np.array(a["lattice_mat"], float)
    X = np.array(a["coords"], float)
    el = a["elements"]
    frac = X if not a.get("cartesian", False) else X @ np.linalg.inv(L)
    cart = frac @ L
    n = len(cart)
    vol = abs(np.linalg.det(L))
    # minimum distance with periodic images (27 cells, adequate for reduced cells)
    best = np.inf
    for s in shifts:
        d = np.linalg.norm(cart[:, None, :] - (cart[None, :, :] + s @ L), axis=2)
        if (s == 0).all():
            d = d + np.eye(n) * 1e9
        best = min(best, d.min())
    pairs = [(el[i], el[j]) for i in range(n) for j in range(n)]
    rows.append({"jid": r["jid"], "n_atoms": n, "volume": vol, "vol_per_atom": vol / n,
                 "min_distance": best, "elements_match_coords": len(el) == n,
                 "lattice_finite": bool(np.isfinite(L).all()), "det_positive": bool(np.linalg.det(L) > 0),
                 "frac_outside_cell": float(((frac < -1e-6) | (frac > 1 + 1e-6)).any())})
S = pd.DataFrame(rows)
S.to_csv(os.path.join(OUT, "structure_checks.csv"), index=False)
add("Structure", "Lattice finite and non singular", f"{int(S.lattice_finite.sum())} of {len(S)}",
    S.lattice_finite.all() and (S.volume > 1e-6).all())
add("Structure", "Element list length equals number of coordinates", f"{int(S.elements_match_coords.sum())} of {len(S)}",
    S.elements_match_coords.all())
add("Structure", "Atom count range", f"{S.n_atoms.min()} to {S.n_atoms.max()} (median {int(S.n_atoms.median())})", True)
add("Structure", "Volume per atom range (A^3/atom)", f"{S.vol_per_atom.min():.1f} to {S.vol_per_atom.max():.1f}",
    S.vol_per_atom.min() > 3 and S.vol_per_atom.max() < 100)
add("Structure", "Smallest periodic-image-aware interatomic distance (A)", f"{S.min_distance.min():.3f}",
    S.min_distance.min() > 0.7)
short = S[S.min_distance < 1.0].merge(meta[["jid", "formula"]], on="jid")
all_h = bool(len(short)) and all(("H" in f and "O" in f) for f in short.formula)
add("Structure", "Structures with a distance below 1.0 A (all are O-H bonds of hydroxides)",
    f"{len(short)} (shortest {S.min_distance.min():.3f} A, physical O-H)", all_h or len(short) == 0)
import re
noH = S.merge(meta[["jid", "formula"]], on="jid")
noH = noH[~noH.formula.apply(lambda f: re.search(r"H(?![a-z])", f) is not None)]
add("Structure", "Shortest distance in structures without hydrogen (A, C-N triple bond scale is about 1.15)",
    f"{noH.min_distance.min():.3f}", noH.min_distance.min() > 1.1)

# ---------------------------------------------------------------- 5 descriptor tables
for name, df in [("composition", comp), ("structure", stru), ("combined", comb)]:
    X = df.drop(columns=["jid", "exfoliation_energy"])
    num = X.select_dtypes(include=[np.number])
    add("Descriptors", f"{name} table, input columns, missing cells, infinite cells",
        f"{X.shape[1]}, {int(X.isna().sum().sum())}, {int(np.isinf(num.values).sum())}",
        np.isinf(num.values).sum() == 0, warn=True)
    const = [c for c in num.columns if num[c].nunique(dropna=True) <= 1]
    add("Descriptors", f"{name} table, constant columns (removed inside the pipeline)", len(const), True)
dupmask = stru.drop(columns=["jid", "exfoliation_energy"]).T.duplicated(keep="first")
dupcols = list(dupmask[dupmask].index)
add("Descriptors", "Exact duplicate structure columns in the stored table (dropped before modeling)",
    ", ".join(dupcols) or "none", dupcols == [cfg["removed_column"]])
n_model_struct = stru.shape[1] - 2 - len(dupcols)
add("Descriptors", "Inputs after dropping the duplicate, structure then combined",
    f"{n_model_struct} and {comb.shape[1] - 2 - len(dupcols)}",
    (n_model_struct, comb.shape[1] - 2 - len(dupcols)) == (21, 237))
add("Descriptors", "Combined table = composition inputs + structure inputs",
    f"{comb.shape[1] - 2} inputs vs {comp.shape[1] - 2} + {stru.shape[1] - 2}",
    comb.shape[1] - 2 == (comp.shape[1] - 2) + (stru.shape[1] - 2))
# composition fractions sum to one
fr = comp[[c for c in comp.columns if c.startswith("fraction_")]]
add("Descriptors", "Elemental fractions sum to 1 per material",
    f"max deviation {float((fr.sum(axis=1) - 1).abs().max()):.1e}", (fr.sum(axis=1) - 1).abs().max() < 1e-6)

# ---------------------------------------------------------------- 6 reduced composition groups
def group_key(fractions):
    nz = {k: v for k, v in fractions.items() if v > 1e-12}
    fr_ = {k: Fraction(v).limit_denominator(10000) for k, v in nz.items()}
    den = 1
    for v in fr_.values():
        den = den * v.denominator // np.gcd(den, v.denominator)
    ints = {k: int(v * den) for k, v in fr_.items()}
    g = 0
    for v in ints.values():
        g = int(np.gcd(g, v))
    return "|".join(f"{k}:{v // g}" for k, v in sorted(ints.items()))


fc = {c.replace("fraction_", ""): c for c in fr.columns}
recon = {}
for jid, row in zip(comp.jid, fr.values):
    recon[jid] = group_key({k.replace("fraction_", ""): v for k, v in zip(fr.columns, row)})
rg = groups.set_index("jid").composition_group
agree = float(np.mean([recon[j] == rg[j] for j in rg.index]))
add("Groups", "Independent rebuild of composition groups agrees with stored groups", f"{agree * 100:.1f} percent",
    agree > 0.99, warn=True)
add("Groups", "Number of reduced compositions", rg.nunique(), rg.nunique() == 724)
sizes = rg.value_counts()
add("Groups", "Groups holding more than one material", f"{int((sizes > 1).sum())} (largest {int(sizes.max())})", True)

# label consistency inside a group
tmp = pd.DataFrame({"g": rg, "y": y.reindex(rg.index)})
multi = tmp.groupby("g").y.agg(["count", "min", "max", "mean", "std"])
multi = multi[multi["count"] > 1].copy()
multi["range"] = multi["max"] - multi["min"]
multi.sort_values("range", ascending=False).to_csv(os.path.join(OUT, "within_group_label_spread.csv"))
add("Groups", "Median target range within a shared composition (meV/atom)",
    f"{multi.range.median():.1f} (max {multi.range.max():.1f})", True)
add("Groups", "Within-group variance share of total variance (multi member groups)",
    f"{(multi['std'].pow(2).mean() / y.var()) * 100:.0f} percent", True)

# ---------------------------------------------------------------- 7 split leakage
sp = split.set_index("jid").split
tr, te = sp[sp == "train"].index, sp[sp == "test"].index
gtr, gte = set(rg[tr]), set(rg[te])
add("Split", "Train / test sizes", f"{len(tr)} / {len(te)}", (len(tr), len(te)) == (651, 162))
add("Split", "Train / test group counts", f"{len(gtr)} / {len(gte)}", (len(gtr), len(gte)) == (579, 145))
add("Split", "Composition groups shared by train and test", len(gtr & gte), len(gtr & gte) == 0)
ft = folds.set_index("jid").validation_fold
add("Split", "Training materials with a CV fold / test materials with a CV fold",
    f"{int(ft.reindex(tr).notna().sum())} of {len(tr)} / {int(ft.reindex(te).notna().sum())} of {len(te)}",
    ft.reindex(tr).notna().all() and ft.reindex(te).isna().all())
fg = pd.DataFrame({"g": rg[ft.index], "f": ft})
leak = int((fg.groupby("g").f.nunique() > 1).sum())
add("Split", "Composition groups spanning more than one CV fold", leak, leak == 0)
add("Split", "CV fold sizes", ", ".join(str(int(v)) for v in ft.value_counts().sort_index().values), True)
ks = stats.ks_2samp(y[tr], y[te])
add("Split", "KS test, train vs test target distribution", f"D = {ks.statistic:.3f}, p = {ks.pvalue:.2f}",
    ks.pvalue > 0.05, warn=True)
add("Split", "Target mean train / test (meV/atom)", f"{y[tr].mean():.1f} / {y[te].mean():.1f}", True)
dm = meta.set_index("jid").dimensionality
ct = pd.crosstab(dm[sp.index], sp)
chi = stats.chi2_contingency(ct)
add("Split", "Dimensionality mix, train vs test (chi-square)", f"p = {chi.pvalue:.2f}", chi.pvalue > 0.05, warn=True)
ct.to_csv(os.path.join(OUT, "dimensionality_by_split.csv"))

# ---------------------------------------------------------------- 8 metadata
add("Metadata", "Type label values", ", ".join(sorted(meta.typ.unique())), True)
dtab = meta.groupby("dimensionality").exfoliation_energy.agg(["count", "median", "mean", "max"]).round(2)
dtab.to_csv(os.path.join(OUT, "target_by_dimensionality.csv"))
add("Metadata", "Median target by dimensionality (meV/atom)",
    ", ".join(f"{k} {v:.1f}" for k, v in dtab["median"].items()), True)

# ---------------------------------------------------------------- write
C = pd.DataFrame(checks)
C.to_csv(os.path.join(OUT, "data_validity_checks.csv"), index=False)
summary = {"n_checks": len(C), "pass": int((C.status == "PASS").sum()),
           "note": int((C.status == "NOTE").sum()), "fail": int((C.status == "FAIL").sum())}
json.dump(summary, open(os.path.join(OUT, "summary.json"), "w"), indent=2)
pd.set_option("display.width", 220, "display.max_colwidth", 90, "display.max_rows", 200)
print(C[["id", "area", "check", "result", "status"]].to_string(index=False))
print(summary)
