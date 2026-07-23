# lmg_run.jl -- SSE-QMC ground-state energy of the Lipkin-Meshkov-Glick model
# on hpc2, driven by env vars. See LMGSSE.jl for the model + sign-freeness proof.
#
# Config (env):
#   LMG_NS      comma list of system sizes N            (e.g. "100,1000,10000")
#   LMG_BETAS   comma list of inverse temperatures beta (e.g. "24")
#   LMG_SWEEPS  measurement sweeps per (N,beta) task     (default 20000)
#   LMG_THERM   thermalization sweeps                    (default 4000)
#   LMG_BINSIZE bin size                                 (default 200)
#   LMG_J, LMG_H  couplings                              (default 1.0, 0.5)
#   LMG_SEED    integer base RNG seed (distinct streams) (default 1)
#   LMG_TAG     output prefix (job dir + results.json)   (default "lmg")
#   LMG_OUTDIR  directory for outputs                    (default ".")
#
# Writes  <LMG_OUTDIR>/<LMG_TAG>.results.json  (Carlo format; :Energy is E_sse/spin,
# so the physical oracle energy is e0 = Energy - J/(4N), applied downstream).

using Carlo, Carlo.JobTools, StochasticSeriesExpansion
include(joinpath(@__DIR__, "LMGSSE.jl")); using .LMGSSE

getenvf(k, d) = haskey(ENV, k) ? parse(Float64, ENV[k]) : d
getenvi(k, d) = haskey(ENV, k) ? parse(Int, ENV[k]) : d
parselist(k) = parse.(Int, split(ENV[k], ","))
parselistf(k) = parse.(Float64, split(ENV[k], ","))

Ns      = parselist("LMG_NS")
betas   = parselistf("LMG_BETAS")
sweeps  = getenvi("LMG_SWEEPS", 20000)
therm   = getenvi("LMG_THERM", 4000)
binsize = getenvi("LMG_BINSIZE", 200)
J       = getenvf("LMG_J", 1.0)
h       = getenvf("LMG_H", 0.5)
seed    = getenvi("LMG_SEED", 1)
tag     = get(ENV, "LMG_TAG", "lmg")
outdir  = get(ENV, "LMG_OUTDIR", ".")
mkpath(outdir)

println("== lmg_run == Ns=$Ns betas=$betas sweeps=$sweeps therm=$therm seed=$seed"); flush(stdout)

tm = TaskMaker()
tm.thermalization = therm
tm.sweeps = sweeps
tm.binsize = binsize
tm.model = LMGSSE.LMGModel
tm.J = J
tm.h = h
tm.seed = seed
for N in Ns, beta in betas
    tm.N = N
    tm.T = 1 / beta
    # Pre-size the operator string: <n> ~= 0.7*beta*N for this model (measured
    # across N = 1e2..1e4), and Carlo's default cutoff (N*T) is far below it.
    # Pre-sizing to 1.4*<n> skips the growth/resize phase during thermalization.
    tm.init_opstring_cutoff = ceil(Int, 1.4 * 0.7 * beta * N)
    task(tm)
end

job = JobInfo(
    joinpath(outdir, tag),
    StochasticSeriesExpansion.MC;
    run_time = "24:00:00",
    checkpoint_time = "5:00",
    tasks = make_tasks(tm),
)

t0 = time()
start(job, ARGS)
println("== lmg_run done in $(round(time()-t0, digits=1)) s =="); flush(stdout)
