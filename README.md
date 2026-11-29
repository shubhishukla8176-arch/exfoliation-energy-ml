# Composition vs Crystal Structure for Exfoliation Energy

MASC 520 final project, University of Southern California. Shubhi Shukla.

How much does 3D crystal structure tell us about exfoliation energy beyond chemical composition? This project compares composition-only, structure-only and combined descriptors on 813 JARVIS-DFT bulk crystals. A composition-grouped split keeps every stoichiometry on one side of the train and test boundary.

![Parity and residuals for the selected model](figures/poster/parity_and_residuals.png)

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
figures/     Poster figures, notebook plots and EDA plots
scripts/     Redraw the figures and predict with the saved model
poster/      Symposium poster (PowerPoint)
report/      Final report (PDF)
```

## Quick start

```
pip install -r requirements.txt
python scripts/make_figures.py      # redraws figures/poster/ from the saved results
python scripts/predict.py --output predictions.csv
```

`predict.py` applies the saved pipeline to the model-ready table. Those rows include training materials, so the output is not a new test evaluation. The held-out split is in `results/grouped_validation/grouped_split.csv`.

## Reproducing the analysis

1. Put the data in Google Drive as `MyDrive/MASC520_Project`, or change `project_folder` in each notebook.
2. Open the notebooks in Google Colab and run them in numeric order. See `notebooks/README.md`.
3. Package versions used are in `requirements.txt`.

## Data

JARVIS-DFT `dft_3d` from NIST, field `exfoliation_energy` in meV/atom. Details and file hashes are in `data/README.md`.

## License

The code, notebooks and write-up are released under the MIT License, see `LICENSE`. The underlying data comes from JARVIS-DFT (NIST), so please follow their terms and cite their papers if you reuse it.

## References

1. K. Choudhary, B. DeCost and F. Tavazza, Phys. Rev. Mater. 2, 083801 (2018).
2. Z. Wan and Q.-D. Wang, J. Phys. Chem. Lett. 12, 11470 (2021).
3. M. T. Vahdat, K. V. Agrawal and G. Pizzi, Mach. Learn. Sci. Technol. 3 (2022).
4. K. Choudhary et al., npj Comput. Mater. 6, 173 (2020).
