# tfim-chain × qmc worker report

`status_runtime = COMPLETED`. The sign-free SSE ladder reached L=128; its β=4L energy is −1.273195289303274 ± 0.00005475937819177121 per site versus the exact −1.2732715032297468, with average sign 1.0. The next ×4 rung projects to 112.64 core·h, above the 100 core·h single-run cap.

## Setup

The calculation used the periodic Pauli-chain Hamiltonian H = −Σᵢ σᶻᵢσᶻᵢ₊₁ − Σᵢ σˣᵢ at J=h=1. It was represented without rescaling in the original σˣ eigenbasis and sampled by StochasticSeriesExpansion.jl 0.1.2 on Carlo.jl 0.3.4. Each accepted rung used β/L = 1, 2, 4, 80,000 aggregate measurement sweeps per β, 1,600 thermalization sweeps per independent MPI chain, and 32 MPI ranks.

## Accepted ladder evidence

| L | β reported | SSE e₀/L ± σ | Exact e₀/L | Relative error | Sign | Slurm job | Actual core·h |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 16 | −1.30746875 ± 0.0033620556165462846 | −1.3065629648763768 | 0.0006932579201866956 | 1.0 | 10006379 | 0.32666666666666666 |
| 8 | 32 | −1.2803176879882763 ± 0.0006974613945650215 | −1.2814577238707532 | 0.0008896398696894442 | 1.0 | 10006436 | 0.37333333333333335 |
| 32 | 128 | −1.2738082302317864 ± 0.00018588099184549807 | −1.2737510154435072 | 0.00004491834556788532 | 1.0 | 10006446 | 0.6133333333333333 |
| 128 | 512 | −1.273195289303274 ± 0.00005475937819177121 | −1.2732715032297468 | 0.00005985677546336448 | 1.0 | 10006452 | 7.04 |

At L=128, the β=2L→4L shift is 0.0002139060403793445, or 2.21 combined standard errors. No accepted run emitted an after-thermalization operator-string resize warning, and every accepted average sign was exactly 1.0.

## Budget and termination

All 14 submissions and retries consumed 36,642 CPU-seconds = 10.178333333333333 core·h. The largest single run used 7.04 core·h; the cell fuse did not trip. Scaling the L=128 cost by the observed ladder geometry factor 16 gives 112.64 core·h for L=512, so no L=512 job was submitted.

The isolated Julia Project.toml and Manifest.toml were fetched with the data. After verification, the 1.2 GB remote cell run directory was removed and its absence confirmed. Structured workflow deviations are recorded identically in `result.json` and the campaign `deviations.jsonl`.

![Accepted SSE ladder](ladder.png)

Rebuild the raw record and plot from the fetched manifests with:

```bash
python3 campaigns/solvable-benchmark/cells/tfim-chain--qmc/build_result.py
UV_CACHE_DIR=/tmp/tfim-qmc-uv-cache uv run --with matplotlib python campaigns/solvable-benchmark/cells/tfim-chain--qmc/plot_ladder.py
```
