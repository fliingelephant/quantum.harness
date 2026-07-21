using Carlo.ResultTools
using DataFrames
using Measurements
using JSON
using Printf

prefix = ARGS[1]
df = DataFrame(ResultTools.dataframe(prefix * ".results.json"))

rows = []
for r in eachrow(df)
    e = r.Energy          # Measurement (value ± err), per site, ORACLE convention
    s = r.Sign
    push!(rows, Dict(
        "L" => r.L,
        "beta" => r.beta,
        "gauge" => get(r, :gauge, missing),
        "energy" => Measurements.value(e),
        "energy_err" => Measurements.uncertainty(e),
        "sign" => Measurements.value(s),
        "sign_err" => Measurements.uncertainty(s),
    ))
end
sort!(rows, by = x -> (x["L"], x["beta"]))
for x in rows
    @printf("L=%-3d beta=%-6.1f gauge=%s  e0/site=% .6f ± %.6f   <sign>=%.4f ± %.4f\n",
        x["L"], x["beta"], string(x["gauge"]),
        x["energy"], x["energy_err"], x["sign"], x["sign_err"])
end
open(prefix * ".summary.json", "w") do io
    JSON.print(io, rows, 2)
end
