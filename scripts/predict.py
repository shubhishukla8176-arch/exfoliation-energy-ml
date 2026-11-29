from pathlib import Path
import argparse, json
import numpy as np
import pandas as pd
import joblib
root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description='Predict with the fixed selected pipeline; does not retrain.')
parser.add_argument('--input', type=Path, help='CSV with the required input descriptor columns')
parser.add_argument('--output', type=Path, default=Path('predictions.csv'))
args = parser.parse_args()
selected = json.loads((root / 'models/selected_model.json').read_text())
names = {'Composition-only': 'composition_only.csv', 'Structure-only': 'structure_only.csv', 'Combined': 'combined_features.csv'}
source = args.input or root / 'data/model_ready' / names[selected['dataset']]
table = pd.read_csv(source)
ids = table['jid'] if 'jid' in table else pd.Series(table.index, name='row')
X = table.drop(columns=['jid', 'exfoliation_energy', 'weighted_coordination_mean'], errors='ignore').copy()
if 'spacegroup_number' in X:
    X['spacegroup_number'] = X['spacegroup_number'].map(lambda v: str(v) if pd.notna(v) else np.nan)
X = X.replace([np.inf, -np.inf], np.nan)
model = joblib.load(root / 'models/selected_pipeline.joblib')
required = list(model.feature_names_in_)
missing = sorted(set(required) - set(X.columns))
if missing:
    raise ValueError(f'Missing descriptors: {missing}')
prediction = model.predict(X[required])
args.output.parent.mkdir(parents=True, exist_ok=True)
pd.DataFrame({'jid_or_row': ids, 'predicted_exfoliation_energy_meV_per_atom': prediction}).to_csv(args.output, index=False)
print('Wrote:', args.output)
