# Composition vs Crystal Structure for Exfoliation Energy

MASC 520 final project, University of Southern California. Shubhi Shukla.

How much does 3D crystal structure tell us about exfoliation energy beyond chemical composition? This project compares composition-only, structure-only and combined descriptors on 813 JARVIS-DFT bulk crystals. A composition-grouped split keeps every stoichiometry on one side of the train and test boundary.

![Parity and residuals for the selected model](figures/notebooks/09_grouped_test_diagnostics.png)

## Main results

| Quantity | Value |
|---|---|
| Selected model (grouped 5-fold CV) | Combined XGBoost |
| Test R² | 0.4089 |
| Test MAE | 42.37 meV/atom |
| Test RMSE | 84.07 meV/atom |
| XGBoost MAE drop from adding structure | 16.7% (50.84 to 42.37) |
| Share of test squared error from the worst crystal (ZrN2) | 41.9% |

Structure-only random forest scored slightly higher on the test set (R² 0.4348), so combining descriptors is not always better. These come from one grouped split and the test set was inspected during development, so treat them as an internal benchmark. See `results/` and the report for the full tables.

## Repository layout

```
notebooks/   Colab notebooks 01 to 10, run in order
data/        Raw JARVIS data and the model-ready tables, with checksums
models/      Selected pipeline (combined XGBoost)
results/     Grouped validation, interpretation and EDA tables
figures/     Plots saved by the notebooks
scripts/     Predict with the saved model and validate the data
docs/        Data validity documentation
report/      Final report and supplementary data validity PDF
```

## Quick start

```
pip install -r requirements.txt
python scripts/predict.py --output predictions.csv
```

`predict.py` applies the saved pipeline to the model-ready table. Those rows include training materials, so the output is not a new test evaluation. The held-out split is in `results/grouped_validation/grouped_split.csv`.

## Reproducing the analysis

The notebooks run in Google Colab and read and write `MyDrive/MASC520_Project`.

1. Create that folder in Google Drive. Put `notebooks/` in it, and put the data and result folders at the top level (`model_ready_data/`, `composition_features/`, `structure_features/`, `eda_results/`, `ml_results/` and the raw JSON and metadata files). The tables are in `data/` here.
2. Open `notebooks/00_run_all_in_colab.ipynb` and choose Run all. By default it runs notebooks 09 and 10, the final results. Set `ONLY_STEPS = None` for 06 to 10, or also `FULL_REBUILD = True` for 01 to 10.
3. The last cell compares the Combined XGBoost test scores with the report. It printed R² 0.4089, MAE 42.37 and RMSE 84.07 on a fresh Colab run.
4. To run the notebooks one by one, see `notebooks/README.md`. Package versions are in `requirements.txt`.

Plot colours can differ between Colab versions. The numbers do not change.

## Data

JARVIS-DFT `dft_3d` from NIST, field `exfoliation_energy` in meV/atom. Details and file hashes are in `data/README.md`.

## Data validity

51 automated checks cover file integrity, completeness, target consistency, periodic-image-aware structure plausibility, descriptor tables, composition grouping and train and test leakage. All 51 pass and no record was removed. The checks do not recompute DFT labels.

```
python scripts/validate_data.py
```

Main findings. No composition group appears on both sides of the split. The train and test target distributions are close but not identical (KS p = 0.09). Sixty-two compositions repeat with different structures and their targets can differ by up to 412.8 meV/atom, which supports using a grouped split. Full write-up in [`docs/DATA_VALIDITY.md`](docs/DATA_VALIDITY.md) and the supplementary PDF [`report/Supplementary_Data_Validity.pdf`](report/Supplementary_Data_Validity.pdf). Outputs are in `results/data_validity/`.

## Acknowledgement

I used Claude (Anthropic) to help organise this repository. The data processing, modeling, analysis and report are my own work.

## References

1. K. Choudhary, B. DeCost and F. Tavazza, Phys. Rev. Mater. 2, 083801 (2018).
2. Z. Wan and Q.-D. Wang, J. Phys. Chem. Lett. 12, 11470 (2021).
3. M. T. Vahdat, K. V. Agrawal and G. Pizzi, Mach. Learn. Sci. Technol. 3 (2022).
4. K. Choudhary et al., npj Comput. Mater. 6, 173 (2020).
