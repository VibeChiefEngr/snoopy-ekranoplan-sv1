# Minimal JSON reader/writer (Julia stdlib only, so the suite runs on a bare juliaup install).
function parsejson(s::AbstractString)
    c = collect(s); i = Ref(1)
    v = _jval(c, i); v
end
_jws(c, i) = (while i[] <= length(c) && isspace(c[i[]]); i[] += 1; end)
function _jval(c, i)
    _jws(c, i); ch = c[i[]]
    if ch == '{'
        d = Dict{String,Any}(); i[] += 1; _jws(c, i)
        if c[i[]] == '}'; i[] += 1; return d end
        while true
            _jws(c, i); k = _jstr(c, i); _jws(c, i); @assert c[i[]] == ':'; i[] += 1
            d[k] = _jval(c, i); _jws(c, i)
            if c[i[]] == ','; i[] += 1; continue end
            @assert c[i[]] == '}'; i[] += 1; return d
        end
    elseif ch == '['
        a = Any[]; i[] += 1; _jws(c, i)
        if c[i[]] == ']'; i[] += 1; return a end
        while true
            push!(a, _jval(c, i)); _jws(c, i)
            if c[i[]] == ','; i[] += 1; continue end
            @assert c[i[]] == ']'; i[] += 1; return a
        end
    elseif ch == '"'; return _jstr(c, i)
    elseif ch == 't'; i[] += 4; return true
    elseif ch == 'f'; i[] += 5; return false
    elseif ch == 'n'; i[] += 4; return nothing
    elseif ch == 'N'; i[] += 3; return NaN
    else
        j = i[]; while i[] <= length(c) && (c[i[]] in "+-0123456789.eE"); i[] += 1; end
        return parse(Float64, String(c[j:i[]-1]))
    end
end
function _jstr(c, i)
    @assert c[i[]] == '"'; i[] += 1; io = IOBuffer()
    while c[i[]] != '"'
        if c[i[]] == '\\'
            i[] += 1; e = c[i[]]
            if e == 'n'; write(io, '\n') elseif e == 't'; write(io, '\t') elseif e == 'u'
                write(io, Char(parse(UInt32, String(c[i[]+1:i[]+4]); base=16))); i[] += 4
            else write(io, e) end
        else write(io, c[i[]]) end
        i[] += 1
    end
    i[] += 1; String(take!(io))
end
# writer: Dicts are written with sorted keys (deterministic diffs); NaN/Inf -> null
function tojson(io::IO, x, ind::Int=0)
    pad(n) = " "^n
    if x isa AbstractDict
        ks = sort(collect(keys(x)); by=string)
        isempty(ks) && (print(io, "{}"); return)
        println(io, "{")
        for (n, k) in enumerate(ks)
            print(io, pad(ind + 1), "\"", string(k), "\": "); tojson(io, x[k], ind + 1)
            println(io, n < length(ks) ? "," : "")
        end
        print(io, pad(ind), "}")
    elseif x isa AbstractVector || x isa Tuple
        if all(v -> v isa Number || v isa AbstractString || v === nothing || v isa Bool, x)
            print(io, "["); for (n, v) in enumerate(x); tojson(io, v, ind); n < length(x) && print(io, ", "); end; print(io, "]")
        else
            println(io, "[")
            for (n, v) in enumerate(x); print(io, pad(ind + 1)); tojson(io, v, ind + 1); println(io, n < length(x) ? "," : ""); end
            print(io, pad(ind), "]")
        end
    elseif x isa Bool; print(io, x ? "true" : "false")
    elseif x === nothing; print(io, "null")
    elseif x isa Integer; print(io, x)
    elseif x isa Real; isfinite(x) ? print(io, round(Float64(x); sigdigits=6)) : print(io, "null")
    else
        s = replace(string(x), "\\" => "\\\\", "\"" => "\\\"", "\n" => "\\n")
        print(io, "\"", s, "\"")
    end
end
tojson(x) = (io = IOBuffer(); tojson(io, x); String(take!(io)))
