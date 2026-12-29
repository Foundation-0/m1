# g3_null.py: POST HOC nulls for P4b and P5b on run g3 (not preregistered; the pass marks were fixed in notes/saw_prereg.txt).
# Reads the saved g3 arrays; recomputes the P4b and P5b statistics exactly as g3.sh does; then tests them against
# circular alignments (P4b: shift the predicted series against the measured one; P5b: shift the graphics-load mask).
import numpy as np
o = np.load('data/heart/g3_saw.npy'); t, J = o[:, 0], o[:, 2]
G = np.load('data/heart/g3_gap.npy'); d = np.load('data/heart/g3_direct.npy')
S, P, T = [], [], []
for tt, s, n, _ in d:
    m = (G[:, 0] >= tt - 5) & (G[:, 0] < tt + 5)
    if m.any():
        S.append(s); P.append(-8.767 - G[m, 2].mean()); T.append(tt)
S, P, T = map(np.array, (S, P, T))
order = np.argsort(T); S, P = S[order], P[order]
N = len(S)
r_obs = np.corrcoef(S, P)[0, 1]
r_shift = [np.corrcoef(S, np.roll(P, k))[0, 1] for k in range(N)]  # k=0 is the observed alignment
p4 = np.mean([abs(x) >= abs(r_obs) - 1e-12 for x in r_shift])
print(f"N4 windows {N}, observed r {r_obs:+.4f}, best of {N} circular alignments: rank 1 = {np.sum(np.array(r_shift) >= r_obs - 1e-12)==1}, "
      f"fraction of alignments >= observed {p4:.3f} (smallest possible with {N} windows: {1/N:.3f})")
# Note: a circular shift does not change the mean, so the shifted-mean print below is uninformative. It is kept as run.
mean_err = (S - P).mean()
print(f"P4b post hoc: mean error {mean_err:+.3f} ppm; the same mean error if the predicted series were shifted by one window: "
      f"{[round(float((S-np.roll(P,k)).mean()),3) for k in (1,-1)]}")
# P5b: circular shifts of the graphics-load mask, using the same windows as g3.sh
load = ((t + 5 > 25) & (t - 5 < 75)) | ((t + 5 > 115) & (t - 5 < 165))
L = len(t)
dif = lambda m: np.median(J[m]) - np.median(J[~m])
d_obs = dif(load)
d_sh = [dif(np.roll(load, k)) for k in range(L)]
p5 = np.mean([x >= d_obs - 1e-12 for x in d_sh])
print(f"P5b post hoc: windows {L}, loaded {int(load.sum())}, observed difference {d_obs:+.3f} us; "
      f"fraction of {L} circular load placements at or above it {p5:.3f} (smallest possible: {1/L:.3f})")
