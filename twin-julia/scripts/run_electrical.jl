# run_electrical.jl - electrical system + COTS sizing study (does not touch run_all.jl outputs)
# Run: julia --project=. scripts/run_electrical.jl
ENV["GKSwstype"] = "100"
include(joinpath(@__DIR__, "..", "src", "OrlyonokTwin.jl"))
using .OrlyonokTwin
include(joinpath(@__DIR__, "..", "src", "analysis.jl"))
using Plots
plane, sys = build_model()
include(joinpath(@__DIR__, "..", "src", "electrical.jl"))
include(joinpath(@__DIR__, "..", "src", "electrical_experiments.jl"))
