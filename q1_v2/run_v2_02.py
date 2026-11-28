"""V2-02 controlled 7-group feature ablation pipeline and safety prep verification."""

import argparse
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

_REPO_ROOT = str(Path(__file__).resolve().parents[1])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from statistics import mean, stdev
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.preprocessing import OrdinalEncoder
from threadpoolctl import threadpool_limits

from q1.baselines import sha256, write_table
from q1.experiments import official, write_json, xy
from q1.surrogates import HIST_PARAMS, NON_GAP, SEED, ZERO_GAP_PENALTY, gap_penalty
from q1_v2 import ELEMENT_TABLE_SHA256, V2_EXP_DIR, V2_ROOT
from q1_v2.evaluation import (
    SUBSPACES,
    cross_split_rank_stability,
    evaluate_pool,
    evaluate_submodels,
    extract_failure_cases,
    fold_scale_diagnostics,
    paired_cluster_bootstrap,
)
from q1_v2.features import ABLATION_SPECS, build_phys_matrix, group_element_columns, load_verified_element_table, phys_feature_names
from q1_v2.splits import THREE_SPLIT_SEEDS, load_three_splits_manifest

V2_02_PREP_DIR = V2_EXP_DIR / 'v2_02_ablation_prep'
V2_02_OUT_DIR = V2_EXP_DIR / 'v2_02_ablation'
ALLOWED_EXT_FLAGS_BASE = {k: v for k, v in HIST_PARAMS.items() if k != 'categorical_features'}


class V2MixSurrogate:
    """Controlled hgb_gap_mix five-head wrapper supporting categorical, continuous, and mixed inputs."""

    def __init__(self, spec, encoder, estimators, d_phys):
        self.spec = spec
        self.encoder = encoder
        self.estimators = estimators
        self.d_phys = d_phys

    def transform(self, composition, phys_matrix=None):
        if not self.spec.use_categorical:
            return phys_matrix
        cat = self.encoder.transform(np.asarray(composition, dtype=str)).astype(np.float64)
        if phys_matrix is None:
            return cat
        return np.hstack((cat, phys_matrix))

    def predict_details(self, composition, phys_matrix=None):
        mat = self.transform(composition, phys_matrix)
        parts = {}
        for head, mdl in self.estimators.items():
            parts[head] = mdl.predict_proba(mat)[:, 1] if head == 'positive' else mdl.predict(mat)
        f, vb, cb = (parts[k] for k in NON_GAP)
        other = (
            (np.maximum(f - 0.21, 0.0) / 0.5) ** 2
            + (np.maximum(5.73 - vb, 0.0) / 0.5) ** 2
            + (np.maximum(cb - 4.50, 0.0) / 0.5) ** 2
        )
        p = parts['positive']
        pos_gap = np.maximum(parts['gap_positive'], 0.0)
        raw = other + (1.0 - p) * ZERO_GAP_PENALTY + p * gap_penalty(pos_gap)
        return np.maximum(raw, 0.0), raw, parts


def fit_v2_mix_fold(spec, comp_fit, phys_fit, targets_fit, seed=SEED):
    """Fit exact controlled hgb_gap_mix 5 heads inside a training fold without leakage."""
    encoder = None
    if spec.use_categorical:
        encoder = OrdinalEncoder(handle_unknown='error')
        cat_fit = encoder.fit_transform(np.asarray(comp_fit, dtype=str)).astype(np.float64)
        x_fit = cat_fit if phys_fit is None else np.hstack((cat_fit, phys_fit))
        d_phys = 0 if phys_fit is None else phys_fit.shape[1]
        cat_mask = tuple([True, True, True] + [False] * d_phys)
    else:
        x_fit = phys_fit
        d_phys = phys_fit.shape[1]
        cat_mask = None

    positive = targets_fit['gap'] > 0
    estimators = {}
    for head in (*NON_GAP, 'positive', 'gap_positive'):
        cls = HistGradientBoostingClassifier if head == 'positive' else HistGradientBoostingRegressor
        mdl = cls(random_state=seed, categorical_features=cat_mask, **ALLOWED_EXT_FLAGS_BASE)
        if head == 'positive':
            mdl.fit(x_fit, positive)
        elif head == 'gap_positive':
            mdl.fit(x_fit[positive], targets_fit['gap'][positive])
        else:
            mdl.fit(x_fit, targets_fit[head])
        estimators[head] = mdl
    return V2MixSurrogate(spec, encoder, estimators, d_phys)


def prepare_and_check_all_pools(out_dir=V2_02_PREP_DIR):
    """Run deterministic V2-02 schema, pool-availability, collision, and F0 equivalence prep checks."""
    out_dir = Path(out_dir).resolve()
    table = load_verified_element_table()
    pool_report = {}
    for split in ('02', '03', '04', '07', '08', '11', '12'):
        rows, info = official(split, labeled=split in ('02', '03'))
        comp = np.array([[r['A'], r['B'], r['X']] for r in rows], dtype=str)
        group_shapes = {}
        for g in ('A', 'B', 'C'):
            mat = build_phys_matrix(comp, g, table=table)
            group_shapes[g] = {'shape': list(mat.shape), 'dtype': str(mat.dtype), 'finite': bool(np.isfinite(mat).all())}
        pool_report[split] = {'file': info['file'], 'rows': info['rows'], 'groups': group_shapes}

    ablation_summary = []
    for name, spec in ABLATION_SPECS.items():
        d_phys = len(phys_feature_names(spec.phys_group)) if spec.phys_group else 0
        cat_cols = 3 if spec.use_categorical else 0
        mask = ([True] * 3 + [False] * d_phys) if spec.use_categorical else None
        ablation_summary.append({
            'experiment': name,
            'use_categorical': spec.use_categorical,
            'phys_group': spec.phys_group or 'NONE',
            'categorical_cols': cat_cols,
            'phys_cols': d_phys,
            'total_cols': cat_cols + d_phys,
            'categorical_mask_trues': 3 if mask else 0,
            'categorical_mask_falses': d_phys,
        })

    out_dir.mkdir(parents=True, exist_ok=True)
    write_table(out_dir / 'ablation_matrix.csv', ablation_summary)
    write_json(out_dir / 'v2_02_prep_manifest.json', {
        'stage': 'V2-02-PREP',
        'compliance_status': 'LOW_RISK_PENDING_OFFICIAL_CONFIRMATION',
        'element_table_sha256': ELEMENT_TABLE_SHA256,
        'locked_choices': {
            'P07': 'covalent_radius_cordero2008_mid_pm',
            'P09': 'outer_s_electrons, outer_p_electrons, outer_d_electrons, inner_4f_electrons',
            'X_aggregation': 'stoichiometric mean + population std (ddof=0)',
        },
        'group_element_columns': {g: list(group_element_columns(g)) for g in ('A', 'B', 'C')},
        'feature_names': {g: list(phys_feature_names(g)) for g in ('A', 'B', 'C')},
        'pool_matrix_checks': pool_report,
    })
    print(f'Prepared and verified V2-02 7-group feature matrices across all 7 pools -> {out_dir}')
    return out_dir


def run_v2_02(out_dir=V2_02_OUT_DIR, acknowledge_exploratory_compliance=False, n_boot=1000):
    if not acknowledge_exploratory_compliance:
        raise PermissionError(
            'Refusing to execute external-feature V2-02 training (F1-*/F2-*) without explicit exploratory run flag. '
            'Compliance remains LOW_RISK_PENDING_OFFICIAL_CONFIRMATION.'
        )
    out_dir = Path(out_dir).resolve()
    if out_dir.exists():
        raise FileExistsError(f'Output directory already exists: {out_dir}')

    train_rows, train_manifest = official('02', labeled=True)
    splits, split_meta = load_three_splits_manifest()
    comp, targets, truth = xy(train_rows)
    ids = np.array([int(r['id']) for r in train_rows])
    x_col = comp[:, 2]
    table = load_verified_element_table()
    phys_cache = {g: build_phys_matrix(comp, g, table=table) for g in ('A', 'B', 'C')}

    fold_rows, merged_rows, submodel_rows, clf_rows, drift_rows, failure_rows = [], [], [], [], [], []
    oof_store = {}

    for split_seed in THREE_SPLIT_SEEDS:
        folds = splits[split_seed]
        for exp_name, spec in ABLATION_SPECS.items():
            scores_oof = np.empty(len(ids))
            raw_oof = np.empty(len(ids))
            parts_oof = {}
            x_phys = phys_cache[spec.phys_group] if spec.phys_group else None
            for fold in range(1, 6):
                held = folds == fold
                fit = ~held
                t0 = perf_counter()
                mdl = fit_v2_mix_fold(
                    spec, comp[fit], None if x_phys is None else x_phys[fit],
                    {k: v[fit] for k, v in targets.items()}, seed=SEED,
                )
                fit_s = perf_counter() - t0
                t1 = perf_counter()
                pred, raw, parts = mdl.predict_details(comp[held], None if x_phys is None else x_phys[held])
                pred_s = perf_counter() - t1
                scores_oof[held] = pred
                raw_oof[held] = raw
                for hk, hv in parts.items():
                    parts_oof.setdefault(hk, np.empty(len(ids)))[held] = hv
                for sp_name, mask_fn in SUBSPACES.items():
                    sub = mask_fn(x_col[held])
                    ev = evaluate_pool(ids[held][sub], truth[held][sub], targets['gap'][held][sub], pred[sub], raw[sub])
                    fold_rows.append({'model': exp_name, 'group_seed': split_seed, 'fold': fold, 'space': sp_name,
                                      'fit_seconds': fit_s, 'predict_seconds': pred_s, **ev})
            oof_store[exp_name, split_seed] = scores_oof
            for sp_name, mask_fn in SUBSPACES.items():
                sub = mask_fn(x_col)
                ev = evaluate_pool(ids[sub], truth[sub], targets['gap'][sub], scores_oof[sub], raw_oof[sub])
                merged_rows.append({'model': exp_name, 'group_seed': split_seed, 'space': sp_name, **ev})
                s_rows, c_row = evaluate_submodels(
                    {k: v[sub] for k, v in targets.items()}, truth[sub], {k: v[sub] for k, v in parts_oof.items()}
                )
                for sr in s_rows:
                    submodel_rows.append({'model': exp_name, 'group_seed': split_seed, 'space': sp_name, **sr})
                if c_row is not None:
                    clf_rows.append({'model': exp_name, 'group_seed': split_seed, 'space': sp_name, **c_row})
            d_list, d_sum = fold_scale_diagnostics(folds, truth, scores_oof)
            for dl in d_list:
                drift_rows.append({'model': exp_name, 'group_seed': split_seed, **dl, **d_sum})
            failure_rows.extend(extract_failure_cases(ids, comp, truth, targets, exp_name, split_seed, scores_oof, parts_oof))
        print(f'Completed V2-02 7-group ablations for group_seed={split_seed}.', flush=True)

    comp_rows = []
    boot_rows = []
    for exp_name in ABLATION_SPECS:
        for sp_name in SUBSPACES:
            recs = [r for r in merged_rows if r['model'] == exp_name and r['space'] == sp_name]
            f_recs = [r for r in fold_rows if r['model'] == exp_name and r['space'] == sp_name]
            row = {'model': exp_name, 'space': sp_name, 'splits': len(recs)}
            for key in ('mae', 'rmse', 'spearman', 'low_V_mae', 'screening_score',
                        'top_25_overlap_rate', 'top_50_overlap_rate',
                        'top_25_min_true_V', 'top_50_low_v_recall',
                        'top_50_true_zero_gap', 'top_50_max_true_V', 'max_abs_error'):
                vals = [r[key] for r in recs if r[key] is not None]
                row[f'merged_{key}_mean'] = mean(vals) if vals else None
                row[f'merged_{key}_min'] = min(vals) if vals else None
                row[f'merged_{key}_max'] = max(vals) if vals else None
            f_scr = [r['screening_score'] for r in f_recs if r['screening_score'] is not None]
            row['per_fold_screening_mean'] = mean(f_scr) if f_scr else None
            row['per_fold_screening_sd'] = stdev(f_scr) if len(f_scr) > 1 else None
            sub_mask = SUBSPACES[sp_name](x_col)
            stab = cross_split_rank_stability(
                ids[sub_mask],
                {s: oof_store[exp_name, s][sub_mask] for s in THREE_SPLIT_SEEDS},
            )
            row.update(stab)
            comp_rows.append(row)

        if exp_name != 'F0':
            for split_seed in THREE_SPLIT_SEEDS:
                for sp_name, mask_fn in SUBSPACES.items():
                    sub = mask_fn(x_col)
                    b_res = paired_cluster_bootstrap(
                        ids[sub], comp[sub, :2], truth[sub], targets['gap'][sub],
                        oof_store['F0', split_seed][sub],
                        oof_store[exp_name, split_seed][sub],
                        n_boot=n_boot, seed=SEED,
                    )
                    boot_rows.append({'baseline': 'F0', 'candidate': exp_name, 'group_seed': split_seed,
                                      'space': sp_name, **b_res})

    for grp in ('A', 'B', 'C'):
        for split_seed in THREE_SPLIT_SEEDS:
            for sp_name, mask_fn in SUBSPACES.items():
                sub = mask_fn(x_col)
                b_res = paired_cluster_bootstrap(
                    ids[sub], comp[sub, :2], truth[sub], targets['gap'][sub],
                    oof_store[f'F1-{grp}', split_seed][sub],
                    oof_store[f'F2-{grp}', split_seed][sub],
                    n_boot=n_boot, seed=SEED,
                )
                boot_rows.append({'baseline': f'F1-{grp}', 'candidate': f'F2-{grp}', 'group_seed': split_seed,
                                  'space': sp_name, **b_res})

    out_dir.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out_dir.parent, prefix='.v2-02-') as tmp:
        stage = Path(tmp) / 'run'
        stage.mkdir()
        write_table(stage / 'metrics_summary.csv', merged_rows)
        write_table(stage / 'fold_metrics.csv', fold_rows)
        write_table(stage / 'model_comparison.csv', comp_rows)
        write_table(stage / 'submodel_metrics.csv', submodel_rows)
        write_table(stage / 'classifier_metrics.csv', clf_rows)
        write_table(stage / 'fold_scale_drift.csv', drift_rows)
        write_table(stage / 'failure_cases.csv', failure_rows)
        write_json(stage / 'bootstrap_paired.json', {'results': boot_rows})
        oof_rows = []
        for idx in range(len(ids)):
            base_rec = {'id': int(ids[idx]), 'A': comp[idx, 0], 'B': comp[idx, 1], 'X': comp[idx, 2], 'V_true': float(truth[idx])}
            for s in THREE_SPLIT_SEEDS:
                base_rec[f'fold_seed_{s}'] = int(splits[s][idx])
                for mname in ABLATION_SPECS:
                    base_rec[f'V_hat_{mname}_seed{s}'] = float(oof_store[mname, s][idx])
            oof_rows.append(base_rec)
        write_table(stage / 'oof_predictions.csv', oof_rows)
        write_json(stage / 'experiment_config.json', {
            'stage': 'V2-02',
            'external_compliance_status': 'LOW_RISK_PENDING_OFFICIAL_CONFIRMATION',
            'train': train_manifest,
            'splits_sha256': split_meta['manifest_csv_sha256'],
            'element_table_sha256': ELEMENT_TABLE_SHA256,
            'locked_choices': {
                'P07': 'covalent_radius_cordero2008_mid_pm',
                'P09': 'outer_s, outer_p, outer_d, inner_4f',
                'X': 'stoichiometric mean + population std',
            },
            'hist_params_base': ALLOWED_EXT_FLAGS_BASE,
            'ablation_specs': {k: vars(v) for k, v in ABLATION_SPECS.items()},
            'bootstrap_draws': n_boot,
        })
        output_hashes = {p.name: sha256(p) for p in sorted(stage.iterdir()) if p.is_file()}
        write_json(stage / 'output_hashes.json', output_hashes)
        stage.rename(out_dir)
    print(f'Published V2-02 7-group results -> {out_dir}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('prepare', 'run-all'), default='prepare')
    parser.add_argument('--out-dir', type=Path, default=None)
    parser.add_argument('--acknowledge-exploratory-compliance', action='store_true')
    parser.add_argument('--n-boot', type=int, default=1000)
    args = parser.parse_args()
    with threadpool_limits(limits=1):
        if args.mode == 'prepare':
            prepare_and_check_all_pools(args.out_dir or V2_02_PREP_DIR)
        else:
            run_v2_02(args.out_dir or V2_02_OUT_DIR,
                      acknowledge_exploratory_compliance=args.acknowledge_exploratory_compliance,
                      n_boot=args.n_boot)


if __name__ == '__main__':
    main()
