# add to pipeline/dodo.py next to the other FAST tasks (uses the same stage()/W()/L() helpers as _fast):
def task_servo_gate():
    t = stage('servo_gate', 'servo_gate.py', [W('params'), L('servo_gate.py'), L('servo_model.py'), L('servo_consts.json')] + COMMON,
              'ES08MA II torque SF >= 3 / rate / reach per channel at 13 and 16 m/s, surface geometry from work/params.json', 'fast'); t.pop('name'); return t
# the stage file must be in pipeline/lib/ (servo_gate.py, servo_model.py, servo_consts.json); `python3 lib/servo_gate.py` runs it standalone.
