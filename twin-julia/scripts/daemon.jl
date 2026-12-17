# dev daemon: keeps a warm Julia session; runs scratch/cmd_N.jl files as they appear, output -> scratch/cmd_N.out
ENV["GKSwstype"] = "100"
include(joinpath(@__DIR__, "..", "src", "OrlyonokTwin.jl"))
using .OrlyonokTwin
include(joinpath(@__DIR__, "..", "src", "analysis.jl"))
using Plots, Optimization, OptimizationOptimJL
plane, sys = build_model()
D0 = isempty(ARGS) ? joinpath(@__DIR__, "..", "scratch") : abspath(ARGS[1]); mkpath(D0)   # julia scripts/daemon.jl [dir]
println("DAEMON READY"); flush(stdout)
done = Set{String}()
while true
    for f in sort(filter(x -> endswith(x, ".jl"), readdir(D0)))
        f in done && continue
        push!(done, f); out = joinpath(D0, replace(f, ".jl" => ".out"))
        open(out, "w") do io
            redirect_stdout(io) do
                try
                    Base.include(Main, joinpath(D0, f)); println("\nOK")
                catch e
                    println("\nERR ", sprint(showerror, e)[1:min(end, 2000)])
                end
            end
        end
    end
    sleep(0.5)
end
