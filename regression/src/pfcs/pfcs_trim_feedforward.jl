# PFCS trim feedforward: level-flight trim tables theta_ff(h), de_ff(h) at V_REF (regenerated from the CAD mass/CG every run)
pfcs_trim_feedforward(tab, h_ref) = (_lin(tab[1], tab[2], h_ref), _lin(tab[1], tab[3], h_ref))
