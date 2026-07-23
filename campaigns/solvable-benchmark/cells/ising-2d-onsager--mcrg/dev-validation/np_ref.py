"""Pure-numpy reference: checkerboard single-spin Metropolis for 2D Ising.

Validates the MCRG sampling engine physics against the Onsager oracle before
porting to JAX. H = -J sum_<ij> s_i s_j, J=1, K=1/T; weight exp(+K sum s s).
Flip acceptance ratio for site (i,j): exp(-2 K s_ij * nn_ij), nn = 4-neighbor sum.
Internal energy per site u = -<sum_<ij> s_i s_j>/N, bonds counted once
(right+up neighbor per site). Also checks the b=3 majority block map.
"""
import numpy as np

def bond_sum(s):
    # each bond once: right (axis1) + down (axis0) neighbor
    return np.sum(s * np.roll(s, -1, axis=1)) + np.sum(s * np.roll(s, -1, axis=0))

def metropolis(L, T, n_therm, n_meas, seed, start="random"):
    rng = np.random.default_rng(seed)
    K = 1.0 / T
    if start == "up":
        s = np.ones((L, L), dtype=np.int8)
    else:
        s = rng.integers(0, 2, size=(L, L), dtype=np.int8) * 2 - 1
    ii, jj = np.meshgrid(np.arange(L), np.arange(L), indexing="ij")
    mask_A = ((ii + jj) % 2 == 0)
    N = L * L
    def half_sweep(s, mask):
        nn = (np.roll(s, 1, 0) + np.roll(s, -1, 0)
              + np.roll(s, 1, 1) + np.roll(s, -1, 1))
        dact = -2.0 * K * s * nn        # log weight ratio for a flip
        acc = (dact >= 0) | (rng.random((L, L)) < np.exp(np.minimum(dact, 0.0)))
        flip = mask & acc
        return np.where(flip, -s, s).astype(np.int8)
    for _ in range(n_therm):
        s = half_sweep(s, mask_A); s = half_sweep(s, ~mask_A)
    es = []
    ms = []
    for _ in range(n_meas):
        s = half_sweep(s, mask_A); s = half_sweep(s, ~mask_A)
        es.append(-bond_sum(s) / N)
        ms.append(abs(s.sum()) / N)
    es = np.array(es)
    return es.mean(), es.std() / np.sqrt(len(es)), np.array(ms).mean()

def block_b3_majority(s):
    L = s.shape[0]; c = L // 3
    bs = s.reshape(c, 3, c, 3).sum(axis=(1, 3))   # 9 spins -> odd sum, no ties
    return np.where(bs > 0, 1, -1).astype(np.int8)

if __name__ == "__main__":
    # anchor 1: block map = majority, exact, no ties (9 spins)
    rng = np.random.default_rng(0)
    s = rng.integers(0, 2, (9, 9), dtype=np.int8) * 2 - 1
    cb = block_b3_majority(s)
    ref = np.sign(s.reshape(3, 3, 3, 3).sum(axis=(1, 3)))
    assert np.array_equal(cb, ref), "block map mismatch"
    print("block b=3 majority: OK (no ties for 9 spins)")

    # anchor 2: energy at T=2.0 (ordered) -> oracle -1.7455645753125533
    u, se, m = metropolis(L=32, T=2.0, n_therm=2000, n_meas=4000, seed=1)
    print(f"T=2.0  L=32: u={u:.5f} +/- {se:.5f}  (oracle -1.74556)  |m|={m:.4f} (oracle 0.9113)")

    # anchor 3: energy at Tc -> oracle -sqrt(2) = -1.41421356 (finite-L, ~ -0.6/L bias)
    Tc = 2.0 / np.log(1.0 + np.sqrt(2.0))
    for L in (24, 48):
        u, se, m = metropolis(L=L, T=Tc, n_therm=6000, n_meas=8000, seed=2)
        print(f"Tc     L={L}: u={u:.5f} +/- {se:.5f}  (oracle -1.41421)  rel_err={abs(u+1.4142135623730951)/1.4142135623730951:.4f}")
