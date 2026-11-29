# Notebooks

Run in numeric order in Google Colab. Each one mounts Google Drive and reads or writes in `MyDrive/MASC520_Project`. Outputs are saved inside each file, so results can be read on GitHub without re-running.

| # | Notebook | What it does | Main outputs |
|---|---|---|---|
| 01 | data_collection_and_inspection | Downloads JARVIS-DFT and selects the 813 labeled crystals | `data/raw/` |
| 02 | data_cleaning_and_validation | Checks identifiers, structures and targets | validation tables |
| 03 | composition_descriptors | 216 composition descriptors with matminer | composition table |
| 04 | structure_descriptors | Lattice, symmetry and coordination descriptors | structure table |
| 05 | dataset_preparation | Builds the three model-ready tables | `data/model_ready/` |
| 06 | exploratory_data_analysis | Target distribution and correlations | `results/eda/`, `figures/eda/` |
| 07 | machine_learning_comparison | First model comparison | initial comparison |
| 08 | model_tuning_and_comparison | Hyperparameter search on a first split | tuning tables |
| 09 | corrected_periodic_grouped_validation | Grouped split, CV selection and test results. Neighbor distances use the periodic image. | `results/grouped_validation/`, `models/` |
| 10 | corrected_model_interpretation | Error analysis and permutation importance | `results/interpretation/` |
| 11 | repeated_grouped_splits | Repeats the grouped split many times and reports score spread and paired comparisons. Written with Claude's help. | `ml_results/11_repeated_grouped_splits_.../` |

Notebooks 09 and 10 are the final versions used in the report. The periodic-image correction changed four materials and moved the combined XGBoost test R² from 0.4865 to 0.4089 (see `results/grouped_validation/original_vs_corrected_comparison.csv`).

`00_run_all_in_colab.ipynb` runs the numbered notebooks in order from Drive and checks the result against the report (Combined XGBoost, test R2 0.4089, MAE 42.37).
