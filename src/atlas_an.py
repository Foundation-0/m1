# atlas_an.py : response matrix of every telemetry channel to every stimulus.
# seed 1 = discovery, seeds 2,3 = held-out replicates. No thresholds are tuned on 2,3.
import json, sys, collections
import numpy as np

COND = ['int1', 'int8', 'fp8', 'amx2', 'memr4', 'ecore', 'gpu', 'gpumem', 'ane', 'ssd']


def load(seed):
    d = collections.defaultdict(dict)
    T = {}
    for l in open(f'data/atlas_{seed}.tsv'):
        s, t, k, n, v = l.rstrip('\n').split('\t')
        s = int(s)
        d[k + ':' + n][s] = float(v)
        T.setdefault(s, int(t))
    ns = max(T) + 1
    X = {k: np.array([v.get(i, 0.0 if k[0] == 'R' else np.nan) for i in range(ns)]) for k, v in d.items()}
    t = np.array([T[i] for i in range(ns)], float)
    return X, t, json.load(open(f'data/atlas_{seed}.json'))


def response(seed):
    """on-block mean minus idle median, in units of idle MAD-sigma. SMC lags up to 1 s, so use samples
    whose window lies fully inside the block: t in [start+2.0, end+0.3]."""
    X, t, log = load(seed)
    on = np.zeros(len(t), bool)
    M = {}
    for k, a, b, _ in log:
        M[k] = (t >= a + 2.0 * 24e6) & (t <= b + 0.3 * 24e6)
        on |= (t >= a - 0.1 * 24e6) & (t <= b + 1.3 * 24e6)
    idle = ~on
    R = {}
    for n, x in X.items():
        b0 = np.nanmedian(x[idle])
        sg = 1.4826 * np.nanmedian(np.abs(x[idle] - b0))
        R[n] = (b0, sg, np.array([np.nanmean(x[M[c]]) - b0 for c in COND]))
    return R, idle.sum(), {c: int(M[c].sum()) for c in COND}


if __name__ == '__main__':
    A = {s: response(s) for s in (1, 2, 3)}
    print('idle samples', {s: a[1] for s, a in A.items()}, 'on samples', A[1][2])
    names = sorted(set.intersection(*(set(a[0]) for a in A.values())))
    rows = []
    for n in names:
        r = [A[s][0][n][2] for s in (1, 2, 3)]
        if np.isnan(r).any() or max(np.abs(q).max() for q in r) == 0:
            continue
        r1 = r[0].copy(); ro = (r[1] + r[2]) / 2
        i = [j for j, c in enumerate(COND) if c != 'ssd']   # seed-1 ssd block was cache-served: excluded
        c1 = np.corrcoef(r1[i], ro[i])[0, 1] if r1[i].std() and ro[i].std() else 0
        c2 = np.corrcoef(r[1], r[2])[0, 1] if r[1].std() and r[2].std() else 0
        rows.append((n, c1, c2, ro, A[1][0][n][0]))
    smc = [r for r in rows if r[0][0] == 'S']; rep = [r for r in rows if r[0][0] == 'R']
    print('responding channels: SMC', len(smc), 'IOReport', len(rep))
    good = [r for r in rows if r[1] > .9 and r[2] > .9]
    print('replicating (r>0.9 discovery-vs-held-out AND held-out-vs-held-out): SMC',
          sum(r[0][0] == 'S' for r in good), 'IOReport', sum(r[0][0] == 'R' for r in good))
    json.dump([[r[0], r[1], r[2], r[3].tolist(), r[4]] for r in rows], open('data/atlas_matrix.json', 'w'))
    print('\n%-10s %8s | ' % ('SMC key', 'idle') + ' '.join('%7s' % c for c in COND))
    for r in sorted((r for r in good if r[0][0] == 'S'), key=lambda r: r[0]):
        print('%-10s %8.3g | ' % (r[0][2:], r[4]) + ' '.join('%7.3g' % q for q in r[3]))
