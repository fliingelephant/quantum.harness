# toric_lattice.jl — pure combinatorics for the toric code on a torus/cylinder.
# No ITensors dependency (unit-testable standalone).  See toric_dmrg.jl header
# for the model + conventions (matches .knowledge/solvable/toric-code/ORACLE.md).

"Ordered edge list (snake by column x; within a column: verticals then the
horizontal edges leaving that column) and a (x,y,d)->1-based index map.
d=0 horizontal (+x), d=1 vertical (+y).  Both geometries periodic in y;
torus additionally periodic in x."
function build_edges(geom::Symbol, Lx::Int, Ly::Int)
    edges = Tuple{Int,Int,Int}[]
    for x in 0:Lx-1
        for y in 0:Ly-1
            push!(edges, (x, y, 1))            # vertical edge in column x (periodic y)
        end
        has_horiz = (geom == :torus) ? true : (x < Lx - 1)
        if has_horiz
            for y in 0:Ly-1
                push!(edges, (x, y, 0))        # horizontal edge column x -> x+1
            end
        end
    end
    idx = Dict{Tuple{Int,Int,Int},Int}(e => i for (i, e) in enumerate(edges))
    return edges, idx
end

"Edges of the star at vertex (x,y): N,S verticals (always) + E,W horizontals (if present)."
function star_edges(geom::Symbol, Lx::Int, Ly::Int, x::Int, y::Int)
    es = Tuple{Int,Int,Int}[]
    ym1 = mod(y - 1, Ly)
    push!(es, (x, y, 1))                        # N
    push!(es, (x, ym1, 1))                      # S
    if geom == :torus
        push!(es, (x, y, 0))                    # E
        push!(es, (mod(x - 1, Lx), y, 0))       # W
    else                                        # cylinder: horizontals only for x in 0..Lx-2
        (x <= Lx - 2) && push!(es, (x, y, 0))            # E
        (x - 1 >= 0)  && push!(es, (x - 1, y, 0))        # W
    end
    return es
end

"Edges of the plaquette whose SW corner is vertex (x,y): bottom,top horizontals + left,right verticals."
function plaquette_edges(geom::Symbol, Lx::Int, Ly::Int, x::Int, y::Int)
    yp1 = mod(y + 1, Ly)
    return [(x, y, 0),                          # bottom
            (x, yp1, 0),                        # top
            (x, y, 1),                          # left
            (mod(x + 1, Lx), y, 1)]             # right
end

"All stabilizer terms as vectors of (x,y,d) edge tuples: (stars, plaquettes)."
function stabilizers(geom::Symbol, Lx::Int, Ly::Int)
    stars = Vector{Tuple{Int,Int,Int}}[]
    plaqs = Vector{Tuple{Int,Int,Int}}[]
    for x in 0:Lx-1, y in 0:Ly-1
        push!(stars, star_edges(geom, Lx, Ly, x, y))
    end
    xmax = (geom == :torus) ? Lx - 1 : Lx - 2   # cylinder: no plaquettes past the open edge
    for x in 0:xmax, y in 0:Ly-1
        push!(plaqs, plaquette_edges(geom, Lx, Ly, x, y))
    end
    return stars, plaqs
end
