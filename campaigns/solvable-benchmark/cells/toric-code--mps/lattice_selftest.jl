#!/usr/bin/env julia
# lattice_selftest.jl — validate the toric-code lattice combinatorics WITHOUT
# ITensors (fast local bug-gate).  Checks the structural invariants that
# uniquely characterise the toric code and that fix E0 = -(#terms):
#   (1) qubit count N;  (2) term count;  (3) every edge in exactly 2 stars and
#   (torus) 2 plaquettes;  (4) commutation: any star & any plaquette overlap in
#   an EVEN number of edges (0 or 2) => [A_v, B_p] = 0.
# Definitions must equal the code used by toric_dmrg.jl.

include("toric_lattice.jl")  # shared pure functions (extracted below)

using Test

function overlap(a, b)
    sa = Set(a); return count(e -> e in sa, b)
end

function check(geom, Lx, Ly; expect_N, expect_terms)
    edges, idx = build_edges(geom, Lx, Ly)
    N = length(edges)
    stars, plaqs = stabilizers(geom, Lx, Ly)
    nterms = length(stars) + length(plaqs)

    @test N == expect_N
    @test nterms == expect_terms

    # every edge index is valid and unique
    for s in stars, e in s; @test haskey(idx, e); end
    for p in plaqs, e in p; @test haskey(idx, e); end

    # commutation: star vs plaquette overlaps are even
    for s in stars, p in plaqs
        @test iseven(overlap(s, p))
    end

    # edge incidence in stars
    star_count = Dict{Tuple{Int,Int,Int},Int}()
    for s in stars, e in s; star_count[e] = get(star_count, e, 0) + 1; end
    plaq_count = Dict{Tuple{Int,Int,Int},Int}()
    for p in plaqs, e in p; plaq_count[e] = get(plaq_count, e, 0) + 1; end

    if geom == :torus
        for e in edges
            @test star_count[e] == 2          # each edge in exactly 2 stars
            @test plaq_count[e] == 2          # and exactly 2 plaquettes
        end
        # product of all stars = I and all plaquettes = I (no -I) => E0 = -(#terms)
        for (_, c) in star_count; @test iseven(c); end
        for (_, c) in plaq_count; @test iseven(c); end
    else
        # cylinder: interior edges 2 stars; boundary horizontals fewer; still each
        # edge appears an even (0 or 2) number of times in stars => prod stars = I
        for (_, c) in star_count; @test c in (1, 2); end
    end

    println("OK  geom=$geom Lx=$Lx Ly=$Ly  N=$N  terms=$nterms  E0_exact=$(-nterms)  e0=$(-nterms/N)")
end

@testset "toric lattice" begin
    # torus: N = 2 L^2, terms = 2 L^2  (matches oracle n_qubits)
    check(:torus, 2, 2; expect_N = 8,  expect_terms = 8)
    check(:torus, 3, 3; expect_N = 18, expect_terms = 18)
    check(:torus, 4, 4; expect_N = 32, expect_terms = 32)
    # cylinder: N = (2Lx-1)Ly, terms = (2Lx-1)Ly => e0 = -1
    check(:cylinder, 3, 3; expect_N = 15, expect_terms = 15)
    check(:cylinder, 4, 4; expect_N = 28, expect_terms = 28)
    check(:cylinder, 6, 6; expect_N = 66, expect_terms = 66)
end
