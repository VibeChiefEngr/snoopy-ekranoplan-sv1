# run_all.jl - trim, stability, step/gust/wave responses, replay + refit, plots.
# Run: julia --project=. scripts/run_all.jl   (first run ~4-6 min of compilation)
ENV["GKSwstype"] = "100"
include(joinpath(@__DIR__, "..", "src", "OrlyonokTwin.jl"))
using .OrlyonokTwin
include(joinpath(@__DIR__, "..", "src", "analysis.jl"))
using Plots, Optimization, OptimizationOptimJL

plane, sys = build_model()
include(joinpath(@__DIR__, "..", "src", "experiments.jl"))
