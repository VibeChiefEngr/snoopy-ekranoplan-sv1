trWT = trim(2; V = 15.0, h_te = 0.05)
prob = make_problem(sys, trWT)
names = [sys.ctrl.Kp_h, sys.ctrl.Kd_h, sys.ctrl.Ki_h, sys.ctrl.Kp_th, sys.ctrl.Kd_th, sys.ctrl.Ki_th, sys.ctrl.Kp_v, sys.ctrl.Ki_v]
set! = setp(prob, names)
for g in ([0,0,0,0,0,0,0,0.0], [0,0,0,0.3,0.05,0,0,0], [0,0,0,0.3,0.05,0.3,0,0], [0.3,0,0,0.3,0.05,0,0,0],[0.3,0.02,0.1,0.3,0.05,0.3,0,0],[0.3,0.02,0.1,0.3,0.05,0.3,0.25,0.15],[0,0,0,0,0,0,0.25,0.15])
    set!(prob, g); ev, _ = eigs_at(prob)
    println(g); foreach(println, modes_table(ev))
end
