# Data

**Source** JARVIS-DFT `dft_3d` from NIST, field `exfoliation_energy` in meV/atom. Notebook 01 downloads it with `jarvis-tools`.

## Files

| Path | Contents |
|---|---|
| `raw/exfoliation_energy_dataset.json` | 813 labeled structures and targets |
| `raw/material_metadata.csv` | Formula, type, dimensionality and reference for each material |
| `model_ready/composition_only.csv` | 216 composition descriptors and the target |
| `model_ready/structure_only.csv` | 21 structure descriptors and the target (periodic-image distances corrected) |
| `model_ready/combined_features.csv` | Both blocks, 237 inputs, and the target |

The model-ready tables are the exact inputs of the selected run. Their SHA-256 hashes match the ones recorded in `results/grouped_validation/run_config.json`. `CHECKSUMS.sha256` lists hashes for every file here, check them with `sha256sum -c CHECKSUMS.sha256` from this folder.

Notebooks read and write `/content/drive/MyDrive/MASC520_Project` in Colab. Change the `project_folder` setting at the top of a notebook to use another location.
