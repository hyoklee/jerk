#!/usr/bin/env python3
"""Verify the key findings of the MM-CleanJerk paper against the ingested data.

All data are read from the running clio-core runtime through cte_read (cr).
Run:  source ./clio_env.sh && /lus/flare/projects/IOWarp/hyoklee/jerk/venv/bin/python verify.py
Writes verify_results.json next to this file.
"""
import collections
import json
import os
import time

import numpy as np
import pandas as pd

import cte_read as cr

T0 = time.time()
RESULTS = {}
MARKERS = ['start', 'setup', 'first_pull', 'second_pull', 'clean',
           'intermediate_rest', 'jerk_split', 'jerk_recovery',
           'overhead_hold', 'descend', 'post_rest', 'end']


def log(*a):
    print('[%7.1fs]' % (time.time() - T0), *a, flush=True)


def finite_stats(x):
    return dict(min=float(np.nanmin(x)), max=float(np.nanmax(x)))


def main():
    # ---------------------------------------------------------------- inventory
    rows = cr.manifest()
    inv = collections.Counter()
    for r in rows:
        p = r['path']
        if p.endswith('.h5'):
            inv['h5'] += 1
        elif p.endswith('.csv'):
            inv['csv'] += 1
        elif '/code/' in p:
            inv['code'] += 1
        else:
            inv['other'] += 1
    RESULTS['manifest'] = dict(rows=len(rows), by_kind=dict(inv),
                               h5_bytes=sum(r['size'] for r in rows if r['path'].endswith('.h5')),
                               code_files=sorted(r['path'] for r in rows if '/code/' in r['path']))
    log('manifest', RESULTS['manifest'])

    ss = cr.read_csv('sets_summary.csv')
    ps = cr.read_csv('participant_summary.csv')
    dev = cr.read_csv('device_summary.csv')
    pm = cr.read_csv('phase_markers_summary.csv')

    # ------------------------------------------------------- summary table facts
    RESULTS['summary'] = dict(
        n_sets=int(len(ss)), n_participants=int(ss.participant_id.nunique()),
        n_participants_table=int(len(ps)),
        lifts_total=int(ss.lifts_total.sum()),
        lifts_per_set=ss.lifts_total.value_counts().sort_index().to_dict(),
        loads_kg=ss.load_kg.value_counts().sort_index().to_dict(),
        video_sets=int(ss.reference_video_available.sum()),
        imu_samples_total=int(ss.imu_samples.sum()),
        duration_total_s=float(ss.duration_s.sum()),
        duration_identity_max_abs_s=float(np.max(np.abs(ss.duration_s - ss.imu_samples / 100.0))),
        set_ids_unique=bool(ss.set_id.is_unique),
        participant_ids_unique=bool(ps.participant_id.is_unique),
        marker_rows=int(len(pm)),
        marker_set_lift_groups=int(pm.groupby(['set_id', 'lift_id']).ngroups),
        marker_names=list(pm.marker_name.unique()),
        n_annotators_values=pm.n_annotators.value_counts().to_dict(),
    )
    log('summary', RESULTS['summary'])

    # per-set annotated lifts vs sets_summary
    lifts_marked = pm.groupby('set_id').lift_id.nunique()
    cmp = ss.set_index('set_id').join(lifts_marked.rename('marked_lifts'))
    mism = cmp[cmp.lifts_total != cmp.marked_lifts]
    RESULTS['lifts_per_set_mismatch'] = {
        str(k): dict(lifts_total=int(r.lifts_total), marked_lifts=int(r.marked_lifts),
                     lift_ids=sorted(int(x) for x in pm[pm.set_id == k].lift_id.unique()))
        for k, r in mism.iterrows()}
    RESULTS['lifts_per_set_mismatch']['sum_lifts_total'] = int(ss.lifts_total.sum())
    RESULTS['lifts_per_set_mismatch']['sum_marked_lifts'] = int(lifts_marked.sum())
    log('lift mismatches', RESULTS['lifts_per_set_mismatch'])

    # ------------------------------------------------------------- participants
    RESULTS['participants'] = dict(
        sex=ps.sex.value_counts().to_dict(),
        age_min=int(ps.age_years.min()), age_max=int(ps.age_years.max()),
        age_mean=float(ps.age_years.mean()),
        height_min=float(ps.height_m.min()), height_max=float(ps.height_m.max()),
        mass_min=float(ps.body_mass_kg.min()), mass_max=float(ps.body_mass_kg.max()),
        experience_min=float(ps.experience_years.min()),
        experience_max=float(ps.experience_years.max()),
        n_achievement_nonempty=int(ps.achievement.notna().sum()),
        n_provincial=int(ps.achievement.fillna('').str.contains('Provincial').sum()),
        n_national=int(ps.achievement.fillna('').str.contains('National').sum()),
        n_international=int(ps.achievement.fillna('').str.contains('Internationally').sum()),
        n_best_weight_missing=int(ps.best_weight_kg.isna().sum()),
        bmi_recompute_max_abs=float(np.max(np.abs(
            ps.bmi_kg_m2 - ps.body_mass_kg / ps.height_m ** 2))),
    )
    log('participants', RESULTS['participants'])

    # ------------------------------------------------------------- device table
    expected = []
    for side, s in [('L', 'left'), ('R', 'right')]:
        for j, name in [('S', 'shoulder'), ('E', 'elbow'), ('W', 'wrist'),
                        ('H', 'hip'), ('K', 'knee'), ('A', 'ankle')]:
            for pos, p in [('P', 'proximal'), ('D', 'distal')]:
                expected.append((f'{side}{j}{pos}', s, name, p))
    expected += [('US', 'center', 'spine', 'upper'), ('LS', 'center', 'spine', 'lower')]
    exp_df = pd.DataFrame(expected, columns=['short_code', 'side', 'joint', 'position'])
    dev_cmp = dev.merge(exp_df, on='short_code', how='outer', suffixes=('_csv', '_expected'), indicator=True)
    RESULTS['device'] = dict(
        n_rows=int(len(dev)),
        codes_match_table3=bool((dev_cmp._merge == 'both').all()
                                and (dev_cmp.side_csv == dev_cmp.side_expected).all()
                                and (dev_cmp.joint_csv == dev_cmp.joint_expected).all()
                                and (dev_cmp.position_csv == dev_cmp.position_expected).all()),
        sample_rates=sorted(dev.sample_rate_hz.unique().tolist()),
        accel_units=sorted(dev.accel_unit.unique().tolist()),
        gyro_units=sorted(dev.gyro_unit.unique().tolist()),
        anatomical_names_unique=bool(dev.anatomical_name.is_unique),
    )
    log('device', RESULTS['device'])

    # -------------------------------------------------- per-set HDF5 verification
    sensor_order = None
    completeness = collections.Counter()
    completeness_by_modality = collections.Counter()
    set_rows = []
    metadata_mismatch = []
    participant_mismatch = []
    time_errors = []
    sample_idx_bad = []
    sensor_name_mismatch = []
    axis_name_mismatch = []
    consensus_mismatch = []
    consensus_frame_rule_bad = []
    raw_frame_rule_bad = []
    annotator_ids = collections.defaultdict(set)
    global_min_a, global_max_a = np.inf, -np.inf
    global_min_g, global_max_g = np.inf, -np.inf
    zero_channels = []
    constant_channels = []
    nan_mask_mismatch = []
    nan_sensors = []
    over_4g = []
    dtype_seen = collections.defaultdict(set)
    shape_bad = []
    nan_channel_examples = []

    pm_idx = pm.set_index(['set_id', 'lift_id', 'marker_name'])

    for sid in ss.set_id:
        exp = ss[ss.set_id == sid].iloc[0]
        meta = cr.attributes(cr.set_tag(sid, 'metadata'))
        pmeta = cr.attributes(cr.set_tag(sid, 'participant_metadata'))
        for k in ['set_id', 'participant_id', 'load_kg', 'lifts_total', 'imu_samples',
                  'duration_s', 'reference_video_available', 'imu_fs_hz']:
            if k not in meta:
                metadata_mismatch.append((sid, k, 'missing', None))
        for k in ['set_id', 'participant_id', 'load_kg', 'lifts_total', 'imu_samples',
                  'duration_s', 'reference_video_available']:
            if k in meta and meta[k] != exp[k] and not (
                    isinstance(exp[k], float) and abs(float(meta[k]) - exp[k]) < 1e-9):
                metadata_mismatch.append((sid, k, meta[k], exp[k]))
        if meta.get('imu_fs_hz') != 100:
            metadata_mismatch.append((sid, 'imu_fs_hz', meta.get('imu_fs_hz'), 100))
        prow = ps[ps.participant_id == exp.participant_id].iloc[0]
        if pmeta.get('participant_id') != exp.participant_id:
            participant_mismatch.append((sid, 'participant_id', pmeta.get('participant_id'), exp.participant_id))
        for k in ['age_years', 'sex', 'height_m', 'body_mass_kg', 'bmi_kg_m2',
                  'experience_years', 'best_weight_kg']:
            a, b = pmeta.get(k), prow[k]
            if pd.isna(b):
                if a not in ('', None) and not (isinstance(a, float) and np.isnan(a)):
                    participant_mismatch.append((sid, k, a, b))
            elif isinstance(b, str):
                if a != b:
                    participant_mismatch.append((sid, k, a, b))
            elif a is None or abs(float(a) - float(b)) > 1e-9:
                participant_mismatch.append((sid, k, a, b))
        for k in ['achievement', 'other_sports']:
            a, b = pmeta.get(k), prow[k]
            if pd.isna(b):
                if a not in ('', None):
                    participant_mismatch.append((sid, k, a, b))
            elif a != b:
                participant_mismatch.append((sid, k, a, b))

        names_arr = cr.read_array(cr.set_tag(sid, 'imu_data/sensor_names'))
        axes_arr = cr.read_array(cr.set_tag(sid, 'imu_data/axis_names'))
        dtype_seen['sensor_names'].add(str(names_arr.dtype))
        dtype_seen['axis_names'].add(str(axes_arr.dtype))
        names = [x.decode() if isinstance(x, bytes) else str(x) for x in names_arr]
        axes = [x.decode() if isinstance(x, bytes) else str(x) for x in axes_arr]
        if sensor_order is None:
            sensor_order = names
        if names != sensor_order:
            sensor_name_mismatch.append(sid)
        if set(names) != set(dev.short_code) or len(names) != 26:
            sensor_name_mismatch.append((sid, names))
        if axes != ['X', 'Y', 'Z']:
            axis_name_mismatch.append((sid, axes))

        t = cr.read_array(cr.set_tag(sid, 'imu_data/time_s'))
        idx = cr.read_array(cr.set_tag(sid, 'imu_data/sample_idx'))
        n = len(t)
        time_errors.append(float(np.max(np.abs(t - idx / 100.0))))
        if not (np.array_equal(idx, np.arange(n)) and len(np.unique(idx)) == n):
            sample_idx_bad.append(sid)
        if n != int(exp.imu_samples):
            metadata_mismatch.append((sid, 'actual_N', n, int(exp.imu_samples)))

        ac = cr.read_array(cr.set_tag(sid, 'imu_data/accel'))
        gy = cr.read_array(cr.set_tag(sid, 'imu_data/gyro'))
        for dname, arr in [('accel', ac), ('gyro', gy), ('time_s', t), ('sample_idx', idx)]:
            dtype_seen[dname].add(str(arr.dtype))
        if ac.shape != (n, 26, 3) or gy.shape != (n, 26, 3):
            shape_bad.append((sid, ac.shape, gy.shape, n))
        global_min_a = min(global_min_a, float(np.nanmin(ac)))
        global_max_a = max(global_max_a, float(np.nanmax(ac)))
        global_min_g = min(global_min_g, float(np.nanmin(gy)))
        global_max_g = max(global_max_g, float(np.nanmax(gy)))
        if not np.array_equal(np.isnan(ac), np.isnan(gy)):
            nan_mask_mismatch.append(sid)
        for s, name in enumerate(names):
            m = np.isnan(ac[:, s, :])
            if m.any():
                per_axis = [int(m[:, ax].sum()) for ax in range(3)]
                nan_sensors.append(dict(
                    set=sid, sensor=name,
                    kind='missing' if m.all() else 'partial',
                    n_nan_per_axis=per_axis))
        n_over = int(np.nansum(np.abs(ac) > 4 * 9.81))
        if n_over:
            over_4g.append(dict(
                set=sid, n_values=n_over,
                n_samples=int(np.sum(np.any(np.abs(ac) > 4 * 9.81, axis=(1, 2)))),
                max_abs=float(np.nanmax(np.abs(ac)))))
        sc = collections.Counter()
        for mod, arr in [('accel', ac), ('gyro', gy)]:
            nan = np.isnan(arr)
            for s in range(26):
                for ax in range(3):
                    n_nan = int(nan[:, s, ax].sum())
                    if n_nan == 0:
                        cat = 'complete'
                        vals = arr[:, s, ax]
                        if np.all(vals == 0):
                            zero_channels.append((sid, mod, names[s], axes[ax]))
                        if np.all(vals == vals[0]):
                            constant_channels.append((sid, mod, names[s], axes[ax],
                                                      float(vals[0])))
                    elif n_nan == n:
                        cat = 'missing'
                    else:
                        cat = 'partial'
                        if len(nan_channel_examples) < 12:
                            nan_channel_examples.append(
                                dict(set=sid, modality=mod, sensor=names[s], axis=axes[ax],
                                     n_nan=n_nan, n=n,
                                     first_nan=int(np.argmax(nan[:, s, ax]))))
                    completeness[cat] += 1
                    completeness_by_modality[(mod, cat)] += 1
                    sc[cat] += 1
        set_rows.append(dict(set_id=sid, n=n, **{k: sc[k] for k in
                                                 ['complete', 'partial', 'missing']}))

        # raw annotations
        d = {k: cr.read_array(cr.set_tag(sid, 'phase_markers/annotators/' + k))
             for k in ['lift_id', 'marker_name', 'frame', 'time_s', 'imu_idx', 'annotator_id']}
        raw = pd.DataFrame({'lift_id': d['lift_id'], 'marker_name': d['marker_name'],
                            'annotator': d['annotator_id'], 'frame': d['frame'],
                            'time_s': d['time_s'], 'imu_idx': d['imu_idx']})
        for aid in raw.annotator.unique():
            annotator_ids[sid].add(str(aid))
        if len(raw) % 3:
            consensus_mismatch.append((sid, 'raw rows not divisible by 3', len(raw)))
        # raw frame -> imu_idx and time_s relations (time_s is video time frame/30)
        calc_idx = np.floor(raw.frame.to_numpy() * 10.0 / 3.0 + 0.5)
        if not np.array_equal(calc_idx, raw.imu_idx.to_numpy()):
            bad = np.abs(calc_idx - raw.imu_idx.to_numpy())
            raw_frame_rule_bad.append((sid, 'imu_idx', int(bad.max()), int((bad > 0).sum())))
        if not np.array_equal(raw.time_s.to_numpy(), np.round(raw.frame.to_numpy() / 30.0, 6)):
            raw_frame_rule_bad.append((sid, 'time_s != round(frame/30,6)'))
        g = raw.groupby(['lift_id', 'marker_name'], sort=False)
        agg = g.agg(n=('annotator', 'size'), nunique=('annotator', 'nunique'),
                    mean_frame=('frame', 'mean'), sd_frames=('frame', lambda x: x.std(ddof=1)),
                    mean_time=('time_s', 'mean'), sd_time=('time_s', lambda x: x.std(ddof=1)))
        if not ((agg['n'] == 3).all() and (agg['nunique'] == 3).all()):
            consensus_mismatch.append((sid, 'annotator counts', agg[(agg['n'] != 3) | (agg['nunique'] != 3)].head()))
        agg['sd_ms'] = agg.sd_frames * 1000.0 / 30.0
        agg = agg.reset_index()
        agg['set_id'] = sid
        if sid == ss.set_id.iloc[0]:
            raw_all = [agg]
        else:
            raw_all.append(agg)

        cons = {k: cr.read_array(cr.set_tag(sid, 'phase_markers/consensus/' + k))
                for k in ['lift_id', 'marker_name', 'frame', 'time_s', 'imu_idx',
                          'mean_frame', 'sd_frames', 'sd_ms', 'n_annotators']}
        cdf = pd.DataFrame({'lift_id': cons['lift_id'], 'marker_name': cons['marker_name'],
                            'frame_h5': cons['frame'], 'time_s_h5': cons['time_s'],
                            'imu_idx_h5': cons['imu_idx'], 'mean_frame_h5': cons['mean_frame'],
                            'sd_frames_h5': cons['sd_frames'], 'sd_ms_h5': cons['sd_ms'],
                            'n_annotators_h5': cons['n_annotators']})
        ccmp = cdf.merge(pm[pm.set_id == sid], on=['lift_id', 'marker_name'], how='outer',
                         indicator=True, suffixes=('_h5', '_csv'))
        if not (ccmp._merge == 'both').all():
            consensus_mismatch.append((sid, 'consensus/summary keys differ',
                                       ccmp._merge.value_counts().to_dict()))
        for h, c in [('frame_h5', 'frame'), ('imu_idx_h5', 'imu_idx'),
                     ('time_s_h5', 'time_s'), ('mean_frame_h5', 'mean_frame'),
                     ('sd_frames_h5', 'sd_frames'), ('sd_ms_h5', 'sd_ms'),
                     ('n_annotators_h5', 'n_annotators')]:
            delta = np.abs(ccmp[h].astype(float) - ccmp[c].astype(float))
            if np.nanmax(delta) > 1e-3:
                consensus_mismatch.append((sid, h, float(np.nanmax(delta))))
        if not np.array_equal(np.floor(cons['mean_frame'] + 0.5), cons['frame']):
            consensus_frame_rule_bad.append((sid, 'frame != round(mean_frame)'))
        if not np.array_equal(np.floor(cons['frame'] * 10.0 / 3.0 + 0.5),
                              cons['imu_idx']):
            consensus_frame_rule_bad.append((sid, 'imu_idx != round(frame*10/3)'))
        if not np.array_equal(cons['time_s'], np.round(cons['frame'] / 30.0, 6)):
            consensus_frame_rule_bad.append((sid, 'time_s != round(frame/30,6)'))
        log(sid, 'N=%d' % n, 'complete/partial/missing=%d/%d/%d' %
            (sc['complete'], sc['partial'], sc['missing']))

    cs = collections.defaultdict(list)
    for rec in constant_channels:
        cs[(rec[0], rec[2])].append(rec)
    constant_sensor_instances = [
        dict(set=k[0], sensor=k[1], n_channels=len(v), values=[r[4] for r in v])
        for k, v in sorted(cs.items()) if len(v) == 6]
    RESULTS['channel_completeness'] = dict(
        counts=dict(completeness),
        by_modality={f'{m}_{c}': v for (m, c), v in completeness_by_modality.items()},
        total=int(sum(completeness.values())),
        percent={k: 100.0 * v / sum(completeness.values()) for k, v in completeness.items()},
        zero_channels=zero_channels,
        n_zero_channels=len(zero_channels),
        constant_sensor_instances=constant_sensor_instances,
        n_constant_sensor_instances=len(constant_sensor_instances),
        n_constant_channels=sum(x['n_channels'] for x in constant_sensor_instances),
        nan_sensors=nan_sensors,
        accel_gyro_nan_mask_mismatch=nan_mask_mismatch,
        examples_partial=nan_channel_examples,
        per_set=set_rows,
    )
    RESULTS['imu'] = dict(
        sensor_order=sensor_order,
        sensor_order_matches_device_csv=sensor_order == dev.short_code.tolist(),
        sensor_name_mismatch=sensor_name_mismatch,
        axis_name_mismatch=axis_name_mismatch,
        time_s_minus_sample_idx_over_100_max_abs=max(time_errors),
        sample_idx_bad=sample_idx_bad,
        dtypes={k: sorted(v) for k, v in dtype_seen.items()},
        shape_bad=shape_bad,
        accel_global_min=global_min_a, accel_global_max=global_max_a,
        gyro_global_min=global_min_g, gyro_global_max=global_max_g,
        accel_4g_limit=4 * 9.81, gyro_limit=1000.0,
    )
    RESULTS['accel_over_4g'] = dict(
        limit=4 * 9.81, n_sets=len(over_4g),
        n_values=int(sum(x['n_values'] for x in over_4g)),
        n_samples=int(sum(x['n_samples'] for x in over_4g)),
        per_set=over_4g,
    )
    RESULTS['metadata_mismatch'] = metadata_mismatch
    RESULTS['participant_metadata_mismatch'] = participant_mismatch
    RESULTS['consensus_mismatch'] = consensus_mismatch
    RESULTS['consensus_frame_rule_bad'] = consensus_frame_rule_bad
    RESULTS['raw_frame_rule_bad'] = raw_frame_rule_bad
    RESULTS['annotators'] = dict(
        n_distinct_ids=len(set().union(*annotator_ids.values())),
        ids=sorted(set().union(*annotator_ids.values())),
        per_set={k: sorted(v) for k, v in annotator_ids.items()},
        n_sets_with_3=sum(1 for v in annotator_ids.values() if len(v) == 3),
    )
    log('completeness', RESULTS['channel_completeness']['counts'],
        RESULTS['channel_completeness']['percent'])
    log('imu ranges', RESULTS['imu']['accel_global_min'], RESULTS['imu']['accel_global_max'],
        RESULTS['imu']['gyro_global_min'], RESULTS['imu']['gyro_global_max'])

    # --------------------------------------------------- agreement from raw data
    raw_all = pd.concat(raw_all, ignore_index=True)
    raw_all.to_pickle('/tmp/mmcj_raw_agg.pkl')
    agree = {}
    for mk in MARKERS:
        x = raw_all.loc[raw_all.marker_name == mk, 'sd_ms'].to_numpy()
        agree[mk] = dict(n=int(len(x)), median_ms=float(np.median(x)),
                         p95_ms=float(np.percentile(x, 95)), max_ms=float(x.max()),
                         median_frames=float(np.median(x) / (1000 / 30)),
                         p95_frames=float(np.percentile(x, 95) / (1000 / 30)),
                         max_frames=float(x.max() / (1000 / 30)))
    x = raw_all.sd_ms.to_numpy()
    agree['Overall'] = dict(n=int(len(x)), median_ms=float(np.median(x)),
                            p95_ms=float(np.percentile(x, 95)), max_ms=float(x.max()),
                            median_frames=float(np.median(x) / (1000 / 30)),
                            p95_frames=float(np.percentile(x, 95) / (1000 / 30)),
                            max_frames=float(x.max() / (1000 / 30)),
                            mean_ms=float(np.mean(x)),
                            n_zero=int((x == 0).sum()),
                            pct_within_200_9=float((x <= 200.9).mean() * 100))
    RESULTS['agreement_raw'] = agree
    log('agreement overall', agree['Overall'])

    # agreement from summary CSV (same values, independent table)
    agree_csv = {}
    for mk in MARKERS + ['Overall']:
        x = pm.sd_ms.to_numpy() if mk == 'Overall' else pm.loc[pm.marker_name == mk, 'sd_ms'].to_numpy()
        agree_csv[mk] = dict(n=int(len(x)), median_ms=float(np.median(x)),
                             p95_ms=float(np.percentile(x, 95)), max_ms=float(x.max()))
    RESULTS['agreement_summary_csv'] = agree_csv
    RESULTS['agreement_summary_vs_raw_max_abs'] = {
        mk: dict(median=abs(agree[mk]['median_ms'] - agree_csv[mk]['median_ms']),
                 p95=abs(agree[mk]['p95_ms'] - agree_csv[mk]['p95_ms']),
                 max=abs(agree[mk]['max_ms'] - agree_csv[mk]['max_ms']))
        for mk in MARKERS + ['Overall']}

    # marker ordering / ranges
    order_map = {m: i for i, m in enumerate(MARKERS)}
    pm_sorted = pm.copy()
    pm_sorted['ord'] = pm_sorted.marker_name.map(order_map)
    bad_order = []
    bad_range = []
    marker_ties = []
    n_zero_duration_phases = 0
    for (sid, lift), d in pm_sorted.groupby(['set_id', 'lift_id']):
        d = d.sort_values('ord').reset_index(drop=True)
        if list(d.ord) != list(range(12)):
            bad_order.append((sid, int(lift), list(d.marker_name)))
        dt = np.diff(d.time_s.to_numpy())
        if np.any(dt < 0):
            bad_order.append((sid, int(lift), 'decreasing time'))
        if np.any(dt == 0):
            pairs = []
            for i in np.where(dt == 0)[0]:
                pairs.append([str(d.marker_name.iloc[i]), str(d.marker_name.iloc[i + 1]),
                              float(d.time_s.iloc[i])])
            marker_ties.append(dict(set=sid, lift=int(lift), n_tied_intervals=len(pairs),
                                    pairs=pairs))
            n_zero_duration_phases += len(pairs)
        n = int(ss.loc[ss.set_id == sid, 'imu_samples'].iloc[0])
        if (d.imu_idx.min() < 0) or (d.imu_idx.max() >= n):
            bad_range.append((sid, int(lift), int(d.imu_idx.min()), int(d.imu_idx.max()), n))
    RESULTS['markers'] = dict(
        order_problems=bad_order,
        out_of_range=bad_range,
        ties=marker_ties,
        n_lifts_with_ties=len(marker_ties),
        n_zero_duration_phases=n_zero_duration_phases,
        n_start_frame_zero=int((pm.loc[pm.marker_name == 'start', 'frame'] == 0).sum()),
    )
    log('marker order problems', len(bad_order), 'ties', len(marker_ties),
        'zero-duration phases', n_zero_duration_phases,
        'out of range', len(bad_range))

    RESULTS['elapsed_s'] = time.time() - T0
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'verify_results.json')
    with open(out, 'w') as f:
        json.dump(RESULTS, f, indent=1, default=str)
    log('wrote', out)


if __name__ == '__main__':
    main()