using Pkg
Pkg.activate(@__DIR__)
Pkg.add(["ModelingToolkit","OrdinaryDiffEq","DataInterpolations","CSV","DataFrames","Plots",
         "Optimization","OptimizationOptimJL","SciMLBase","ModelingToolkitStandardLibrary"])
Pkg.precompile()
println("SETUP DONE")
