"""End-to-end numpy prototype: Swendsen MCRG for 2D Ising at exact K_c.

Validates the full estimator chain before the JAX production port:
  checkerboard Metropolis + Wolff cluster kicks (unbiased ensemble at K_c)
  -> b=3 majority blocking over levels
  -> 13 even + 5 odd operator sums per level
  -> per adjacent level pair: A (fine-coarse) and B (coarse-coarse) connected
     covariances, solve A^T ... per card SKILL.md:178-182 (V=0 Swendsen limit):
     A_bg = sum_a J_ab B_ag  =>  A = J^T B  =>  J^T = A B^{-1}
  -> leading eigenvalue per sector, y = ln(lambda)/ln(3)
Expected: even lambda ~ 3.0 (y_t ~ 1), odd lambda ~ 7.85 (y_h ~ 1.875).
"""
import numpy as np

# --- operator tables (from the pre-reset vmcrg.py; paper 1707.08683 basis) ---
EVEN_SHAPES = (
    ((0, 0), (1, 0)), ((0, 0), (1, 1)), ((0, 0), (2, 0)), ((0, 0), (2, 1)),
    ((0, 0), (2, 2)), ((0, 0), (3, 0)), ((0, 0), (3, 1)),
    ((0, 0), (1, 0), (0, 1), (1, 1)), ((0, 0), (1, 1), (2, 0), (1, -1)),
    ((0, 0), (-1, 0), (1, 0), (0, 1)), ((0, 0), (-1, 0), (1, 0), (-1, 1)),
    ((0, 0), (0, 1), (1, 0), (-1, 1)), ((0, 0), (0, 1), (1, 0), (-1, -1)),
)
ODD_SHAPES = (
    ((0, 0),), ((0, 0), (0, -1), (-1, 0)), ((0, 0), (-1, 0), (1, 0)),
    ((0, 0), (1, -1), (-1, 0)), ((0, 0), (1, -1), (-1, -1)),
)

def canonical(shape):
    xmin = min(x for x, _ in shape); ymin = min(y for _, y in shape)
    return tuple(sorted((x - xmin, y - ymin) for x, y in shape))

def orbit(shape):
    variants = set()
    for reflect in (False, True):
        for rotation in range(4):
            t = []
            for x, y in shape:
                if reflect: x = -x
                for _ in range(rotation): x, y = -y, x
                t.append((x, y))
            variants.add(canonical(t))
    return tuple(sorted(variants))

EVEN_ORBITS = tuple(orbit(s) for s in EVEN_SHAPES)
ODD_ORBITS = tuple(orbit(s) for s in ODD_SHAPES)

def operator_sums(s, orbits):
    out = np.empty(len(orbits))
    for k, shapes in enumerate(orbits):
        tot = 0.0
        for shape in shapes:
            p = np.ones_like(s, dtype=np.int32)
            for dx, dy in shape:
                p = p * np.roll(s, shift=(-dx, -dy), axis=(0, 1))
            tot += p.sum()
        out[k] = tot
    return out

def block3(s):
    c = s.shape[0] // 3
    bs = s.reshape(c, 3, c, 3).sum(axis=(1, 3))
    return np.where(bs > 0, 1, -1).astype(np.int8)

# --- sampling -----------------------------------------------------------------
def half_sweep(s, mask, K, rng):
    nn = (np.roll(s, 1, 0) + np.roll(s, -1, 0) + np.roll(s, 1, 1) + np.roll(s, -1, 1))
    dact = -2.0 * K * s * nn
    acc = (dact >= 0) | (rng.random(s.shape) < np.exp(np.minimum(dact, 0.0)))
    return np.where(mask & acc, -s, s).astype(np.int8)

def wolff(s, K, rng):
    """One Wolff cluster flip; frontier BFS over flat indices. Returns flipped size."""
    L = s.shape[0]; N = L * L
    p_add = 1.0 - np.exp(-2.0 * K)
    flat = s.reshape(-1)
    seed = rng.integers(N)
    spin0 = flat[seed]
    in_cl = np.zeros(N, dtype=bool)
    in_cl[seed] = True
    frontier = np.array([seed], dtype=np.int64)
    while frontier.size:
        x, y = frontier // L, frontier % L
        nbrs = np.concatenate([
            ((x + 1) % L) * L + y, ((x - 1) % L) * L + y,
            x * L + (y + 1) % L, x * L + (y - 1) % L])
        nbrs = nbrs[(flat[nbrs] == spin0) & ~in_cl[nbrs]]
        if nbrs.size == 0: break
        nbrs = nbrs[rng.random(nbrs.size) < p_add]
        # dedupe (a site can be proposed from several frontier sites)
        nbrs = np.unique(nbrs)
        nbrs = nbrs[~in_cl[nbrs]]
        in_cl[nbrs] = True
        frontier = nbrs
    flat[in_cl] = -spin0
    return int(in_cl.sum())

def run(L, K, n_therm, n_meas, wolff_per_cycle, seed):
    rng = np.random.default_rng(seed)
    s = (rng.integers(0, 2, (L, L), dtype=np.int8) * 2 - 1).astype(np.int8)
    ii, jj = np.meshgrid(np.arange(L), np.arange(L), indexing="ij")
    mA = ((ii + jj) % 2 == 0)
    n_lv = 0
    Lk = L
    while Lk % 3 == 0 and Lk // 3 >= 3:
        n_lv += 1; Lk //= 3
    ne, no = len(EVEN_ORBITS), len(ODD_ORBITS)
    # accumulators per level pair (k,k+1): A=fine-coarse, B=coarse-coarse (+ means)
    sum_e = np.zeros((n_lv + 1, ne)); sum_o = np.zeros((n_lv + 1, no))
    sum_A_e = np.zeros((n_lv, ne, ne)); sum_B_e = np.zeros((n_lv, ne, ne))
    sum_A_o = np.zeros((n_lv, no, no)); sum_B_o = np.zeros((n_lv, no, no))
    sum_u = 0.0; sum_absm = 0.0
    cl_sizes = []
    for it in range(n_therm + n_meas):
        s = half_sweep(s, mA, K, rng); s = half_sweep(s, ~mA, K, rng)
        for _ in range(wolff_per_cycle):
            cl_sizes.append(wolff(s, K, rng))
        if it < n_therm: continue
        levels = [s]
        for _ in range(n_lv):
            levels.append(block3(levels[-1]))
        Se = [operator_sums(t, EVEN_ORBITS) for t in levels]
        So = [operator_sums(t, ODD_ORBITS) for t in levels]
        for k in range(n_lv + 1):
            sum_e[k] += Se[k]; sum_o[k] += So[k]
        for k in range(n_lv):
            sum_A_e[k] += np.outer(Se[k], Se[k + 1])
            sum_B_e[k] += np.outer(Se[k + 1], Se[k + 1])
            sum_A_o[k] += np.outer(So[k], So[k + 1])
            sum_B_o[k] += np.outer(So[k + 1], So[k + 1])
        sum_u += -Se[0][0] / (L * L)
        sum_absm += abs(So[0][0]) / (L * L)
    n = float(n_meas)
    res = {"u": sum_u / n, "absm": sum_absm / n,
           "cluster_mean": np.mean(cl_sizes) / (L * L), "pairs": []}
    for k in range(n_lv):
        me_f, me_c = sum_e[k] / n, sum_e[k + 1] / n
        mo_f, mo_c = sum_o[k] / n, sum_o[k + 1] / n
        A_e = sum_A_e[k] / n - np.outer(me_f, me_c)
        B_e = sum_B_e[k] / n - np.outer(me_c, me_c)
        A_o = sum_A_o[k] / n - np.outer(mo_f, mo_c)
        B_o = sum_B_o[k] / n - np.outer(mo_c, mo_c)
        # A = J^T B  =>  J^T = A B^{-1}; solve B^T x^T = A^T i.e. lstsq(B.T, A.T)
        JT_e = np.linalg.lstsq(B_e.T, A_e.T, rcond=1e-10)[0].T
        JT_o = np.linalg.lstsq(B_o.T, A_o.T, rcond=1e-10)[0].T
        lam_e = np.max(np.linalg.eigvals(JT_e).real)
        lam_o = np.max(np.linalg.eigvals(JT_o).real)
        res["pairs"].append((k, lam_e, np.log(lam_e) / np.log(3.0),
                             lam_o, np.log(lam_o) / np.log(3.0)))
    return res

if __name__ == "__main__":
    Kc = np.log(1.0 + np.sqrt(2.0)) / 2.0
    print(f"Kc = {Kc:.7f}")
    r = run(L=81, K=Kc, n_therm=300, n_meas=3000, wolff_per_cycle=2, seed=11)
    print(f"L=81 at Kc: u = {r['u']:.5f}  |m| = {r['absm']:.4f}  <cluster>/N = {r['cluster_mean']:.3f}")
    print("pair  lambda_e   y_t      lambda_o   y_h    (exact: 3.0, 1.0, 7.8452, 1.875)")
    for k, le, yt, lo, yh in r["pairs"]:
        print(f"({k},{k+1})  {le:8.4f}  {yt:7.4f}  {lo:8.4f}  {yh:7.4f}")
