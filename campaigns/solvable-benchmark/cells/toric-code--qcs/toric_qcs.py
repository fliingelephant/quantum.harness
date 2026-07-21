"""toric-code x qcs -- ground-state energy per qubit on the LxL torus via a
Clifford circuit simulated with TensorCircuit-NG's stim-backed StabilizerCircuit.

Observable: e0_per_qubit = <H>/n,  H = -sum_v A_v - sum_p B_p  (J=1),  n = 2L^2.
Analytic oracle: the toric-code ground state is the simultaneous +1 eigenstate of
every stabilizer, so E0 = -N_s = -2L^2 and e0_per_qubit = -1 EXACTLY (one line:
all A_v, B_p commuting projectors are minimized together, frustration-free).
gsd / gap_pair are not single Pauli expectation values, so QCS benchmarks the
energy (same observable the toric-code--mps cell used); see worker-report.

Route (method-qcs step 1 = choose representation): the GS is a stabilizer state,
so the Clifford/StabilizerCircuit representation simulates it EXACTLY in poly time
-- the scale-changing route the brief flags. Statevector caps ~L=3; MPS is capped
by the toric code's 2^L entanglement. Clifford reaches 10^4-10^6 qubits.

Preparation (provably correct, verified vs ED at small L):
  |0>^n already satisfies every Z-type plaquette B_p (Z|0>=+|0>).
  The X-type star group {A_v} generates the CUT space of the lattice graph
  (dim L^2-1). Pick a spanning tree T of the LxL torus grid graph; put every tree
  edge in |+> (H); then each co-tree edge f=(u,w) is set to the XOR of the tree
  bits along the tree path u->w (CNOTs: control=tree edge, target=f). The result
  is the uniform superposition over all cuts = a toric-code ground state (energy
  -N_s regardless of which of the 4 sectors it lands in). Both stabilizer families
  are satisfied: closed under any A_v (X-superposition) and every cut has even
  overlap with every plaquette cycle (so all B_p = +1).

Edge indexing + the ED cross-check Hamiltonian are imported from the oracle so the
convention is identical by construction.
"""
import argparse
import sys
import time
from collections import deque
from pathlib import Path

import numpy as np

# --- import the oracle for edge indexing + ED Hamiltonian (convention match) ---
CELL_DIR = Path(__file__).resolve().parent
# locate the harness root that holds .knowledge/solvable/toric-code/oracle.py
ROOT = CELL_DIR
while ROOT != ROOT.parent and not (ROOT / ".knowledge" / "solvable" / "toric-code" / "oracle.py").exists():
    ROOT = ROOT.parent
ORACLE_DIR = ROOT / ".knowledge" / "solvable" / "toric-code"
sys.path.insert(0, str(ORACLE_DIR))
sys.path.insert(0, str(ORACLE_DIR.parent))  # for _lib
import oracle as ORA  # noqa: E402  edge_index/star_edges/plaquette_edges/_ed_hamiltonian/compute


def spanning_tree(L):
    """BFS spanning tree of the LxL torus grid graph (vertices = lattice sites).

    Returns (tree_edge_ids, cotree_edges, parent) where parent[v] = (parent_vertex,
    edge_id_to_parent). tree_edge_ids is the set of edge indices in the tree.
    """
    root = (0, 0)
    parent = {root: (None, None)}
    tree_edge_ids = set()
    q = deque([root])
    # neighbor moves: (dx,dy, edge_id_of_connecting_edge)
    while q:
        x, y = q.popleft()
        # the four incident edges and the vertex on the other side
        nbrs = [
            ((x + 1) % L, y, ORA.edge_index(x, y, 0, L)),       # east  horizontal (x,y,0)
            ((x - 1) % L, y, ORA.edge_index(x - 1, y, 0, L)),   # west  horizontal (x-1,y,0)
            (x, (y + 1) % L, ORA.edge_index(x, y, 1, L)),       # north vertical   (x,y,1)
            (x, (y - 1) % L, ORA.edge_index(x, y - 1, 1, L)),   # south vertical   (x,y-1,1)
        ]
        for nx, ny, eid in nbrs:
            if (nx, ny) not in parent:
                parent[(nx, ny)] = ((x, y), eid)
                tree_edge_ids.add(eid)
                q.append((nx, ny))
    n = 2 * L * L
    cotree_edges = []  # (edge_id, u_vertex, w_vertex)
    for y in range(L):
        for x in range(L):
            h = ORA.edge_index(x, y, 0, L)
            if h not in tree_edge_ids:
                cotree_edges.append((h, (x, y), ((x + 1) % L, y)))
            v = ORA.edge_index(x, y, 1, L)
            if v not in tree_edge_ids:
                cotree_edges.append((v, (x, y), (x, (y + 1) % L)))
    assert len(tree_edge_ids) == L * L - 1, (len(tree_edge_ids), L * L - 1)
    assert len(cotree_edges) == L * L + 1, (len(cotree_edges), L * L + 1)
    return tree_edge_ids, cotree_edges, parent


def tree_path_edges(u, w, parent):
    """Edge ids on the tree path u->w (walk both up to the common ancestor)."""
    # depth via walking to root
    def chain(v):
        out = []
        while parent[v][0] is not None:
            pv, eid = parent[v]
            out.append((v, eid))
            v = pv
        out.append((v, None))
        return out
    cu = chain(u)
    cw = chain(w)
    setw = {v: i for i, (v, _) in enumerate(cw)}
    # find first vertex of cu that is on cw (lowest common ancestor)
    path_edges = []
    lca = None
    for v, eid in cu:
        if v in setw:
            lca = v
            break
        path_edges.append(eid)
    # add edges from w up to lca
    for v, eid in cw:
        if v == lca:
            break
        path_edges.append(eid)
    return path_edges


def build_prep(L, direct_sim=True, progress_every=0):
    """Build the toric-code GS preparation on a StabilizerCircuit.

    direct_sim=True applies gates straight to the stim TableauSimulator via batched
    calls (fast, low memory: no stored stim.Circuit). direct_sim=False uses TC-NG's
    public c.h()/c.cnot() (records the circuit; slower, for small-L cross-checks).
    """
    import tensorcircuit as tc
    n = 2 * L * L
    t0 = time.time()
    tree_edge_ids, cotree_edges, parent = spanning_tree(L)
    # precompute all CNOT (control=tree edge, target=cotree edge) pairs
    ctrl = []
    tgt = []
    for i, (fid, u, w) in enumerate(cotree_edges):
        for eid in tree_path_edges(u, w, parent):
            ctrl.append(eid)
            tgt.append(fid)
        if progress_every and (i + 1) % progress_every == 0:
            print(f"    [build] cotree {i+1}/{len(cotree_edges)}  cnots={len(ctrl)}  "
                  f"t={time.time()-t0:.1f}s", flush=True)
    t_plan = time.time() - t0
    c = tc.StabilizerCircuit(n)
    h_targets = sorted(tree_edge_ids)
    # interleave control/target for stim's pairwise CNOT semantics: "CNOT c0 t0 c1 t1 ..."
    cnot_flat = [q for pair in zip(ctrl, tgt) for q in pair]
    t1 = time.time()
    if direct_sim:
        sim = c.current_simulator()
        if h_targets:
            sim.h(*h_targets)
        if cnot_flat:
            sim.cx(*cnot_flat)
    else:
        if h_targets:
            c.h(*h_targets)
        if cnot_flat:
            c.cnot(*cnot_flat)
    t_apply = time.time() - t1
    return c, dict(n=n, n_h=len(h_targets), n_cnot=len(ctrl), t_plan=t_plan, t_apply=t_apply)


def measure_energy(c, L, progress_every=0, check_peek=0):
    """Energy = -sum_v <A_v> - sum_p <B_p>, exact, via the inverse tableau.

    <psi|P|psi> = <0|U^dag P U|0> for |psi>=U|0>. Conjugating each weight-4
    stabilizer P through the inverse tableau Tinv (= U^dag as a Clifford map) gives
    Q = Tinv(P) in O(n) per term (four column-XORs, bit-packed). <0|Q|0> = sign(Q)
    if Q is a pure-Z/I string, else 0. Total O(n*L^2)=O(L^4) -- a factor n faster
    than 2L^2 independent peek_observable_expectation calls (each O(n^2)), and
    numerically identical (validated: same E, same +1 per term). check_peek>0
    cross-checks that many terms against stim's peek_observable_expectation."""
    import stim
    n = 2 * L * L
    sim = c.current_simulator()
    Tinv = sim.current_inverse_tableau()
    t0 = time.time()
    esum = 0.0
    a_min = 2.0
    b_min = 2.0
    count = 0
    total = 2 * L * L

    def expval(idx, ptype):
        ps = stim.PauliString(n)
        for e in idx:
            ps[e] = ptype
        Q = Tinv(ps)
        if len(Q.pauli_indices("XY")) > 0:
            return 0.0, ps
        return float(Q.sign.real), ps

    npeek = 0
    for y in range(L):
        for x in range(L):
            av, ps = expval(ORA.star_edges(x, y, L), 1)
            if npeek < check_peek:
                assert abs(av - sim.peek_observable_expectation(ps)) < 1e-9
                npeek += 1
            esum -= av
            a_min = min(a_min, av)
            count += 1
    for y in range(L):
        for x in range(L):
            bp, ps = expval(ORA.plaquette_edges(x, y, L), 3)
            if npeek < check_peek:
                assert abs(bp - sim.peek_observable_expectation(ps)) < 1e-9
                npeek += 1
            esum -= bp
            b_min = min(b_min, bp)
            count += 1
            if progress_every and count % progress_every == 0:
                print(f"    [measure] {count}/{total}  E_running={esum:.1f}  "
                      f"min<A>={a_min:.3f} min<B>={b_min:.3f}  t={time.time()-t0:.1f}s", flush=True)
    t_meas = time.time() - t0
    return dict(energy=esum, e0_per_qubit=esum / n, min_Av=a_min, min_Bp=b_min,
                n_terms=total, t_meas=t_meas, n_peek_checked=npeek)


def verify_small(L):
    """Bug gate: statevector <H> + eigenstate check + ED ground energy at small L."""
    import tensorcircuit as tc
    n = 2 * L * L
    c, info = build_prep(L, direct_sim=False)   # public API path
    res = measure_energy(c, L, check_peek=2 * L * L)   # cross-check every term vs peek
    out = dict(L=L, **info, **res)
    if L <= 2:
        # full statevector cross-check against oracle ED Hamiltonian
        psi = c.state().reshape(-1)
        psi = psi / np.linalg.norm(psi)
        H = ORA._ed_hamiltonian(L)  # sparse -sum A - sum B
        Hpsi = H @ psi
        e_sv = np.real(np.vdot(psi, Hpsi))
        var = np.real(np.vdot(Hpsi, Hpsi)) - e_sv ** 2
        # oracle ED ground energy
        from _lib import ed as _ed
        e0_ed = _ed.ground_energy(H) if hasattr(_ed, "ground_energy") else None
        out.update(e_statevector=float(e_sv), variance=float(var), e0_ed=e0_ed)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--L", type=int, required=True)
    ap.add_argument("--mode", choices=["verify", "run"], default="run")
    ap.add_argument("--progress-every", type=int, default=0)
    ap.add_argument("--out", type=str, default="")
    args = ap.parse_args()

    import tensorcircuit as tc
    print(f"# toric-code x qcs  L={args.L}  n={2*args.L*args.L} qubits  "
          f"TC-NG {tc.__version__}  mode={args.mode}", flush=True)

    if args.mode == "verify":
        out = verify_small(args.L)
    else:
        t0 = time.time()
        c, info = build_prep(args.L, direct_sim=True, progress_every=args.progress_every)
        print(f"# built: n_h={info['n_h']} n_cnot={info['n_cnot']} "
              f"t_plan={info['t_plan']:.1f}s t_apply={info['t_apply']:.1f}s", flush=True)
        res = measure_energy(c, args.L, progress_every=args.progress_every)
        out = dict(L=args.L, mode="run", **info, **res, t_total=time.time() - t0)

    import resource
    import platform
    ru = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    peak_bytes = ru if platform.system() == "Darwin" else ru * 1024  # macOS bytes, Linux KiB
    out["peak_rss_gb"] = peak_bytes / 1e9

    oracle = -1.0
    e0 = out["e0_per_qubit"]
    out["oracle_e0_per_qubit"] = oracle
    out["rel_err"] = abs(e0 - oracle) / abs(oracle)
    import json
    print("RESULT " + json.dumps(out), flush=True)
    if args.out:
        Path(args.out).write_text(json.dumps(out, indent=2))
        print(f"# wrote {args.out}", flush=True)


if __name__ == "__main__":
    main()
