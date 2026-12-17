#!/usr/bin/env python3
"""Run one SITL flight: start physics, start arduplane (JSON), arm, wait for the scenario, collect
script telemetry (NAMED_VALUE_FLOAT + STATUSTEXT) to CSV. Usage: fly_sitl.py RUNNAME [PARAM=VAL ...] [--scenario turns2]"""
import os, sys, time, subprocess, signal, csv, argparse
from pymavlink import mavutil
ap = argparse.ArgumentParser(); ap.add_argument('name'); ap.add_argument('sets', nargs='*'); ap.add_argument('--scenario', default='turns2')
ap.add_argument('--tend', default='70'); ap.add_argument('--chop', default='0'); ap.add_argument('--rudfail', action='store_true')
A = ap.parse_intermixed_args()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AP = os.path.expanduser('~/snoopy/sitl/ardupilot'); BIN = f'{AP}/build/sitl/bin/arduplane'
RUN = f'{ROOT}/logs/{A.name}'; os.makedirs(f'{RUN}/scripts', exist_ok=True)
subprocess.run(['cp', f'{ROOT}/lua/snoopy_popup.lua', f'{RUN}/scripts/'])
parm = open(f'{ROOT}/params/snoopy_sitl.parm').read()
for s in A.sets: k, v = s.split('='); parm += f'\n{k} {v}'
open(f'{RUN}/run.parm', 'w').write(parm + '\n')
py = sys.executable
phys = subprocess.Popen(['nice', '-n', '10', py, f'{ROOT}/model/snoopy_physics.py', '--log', f'{RUN}/physics.csv', '--scenario', A.scenario, '--tend', A.tend, '--chop', A.chop] + (['--rudfail'] if A.rudfail else []),
                        stdout=open(f'{RUN}/physics.out', 'w'), stderr=subprocess.STDOUT)
time.sleep(1.0)
sitl = subprocess.Popen(['nice', '-n', '10', BIN, '--model', 'JSON:127.0.0.1', '--speedup', '1', '--defaults', f'{RUN}/run.parm', '-I0', '--home', '-35.36,149.16,584,0', '-w'],
                        cwd=RUN, stdout=open(f'{RUN}/sitl.out', 'w'), stderr=subprocess.STDOUT)
out = open(f'{RUN}/telem.csv', 'w', newline=''); W = csv.writer(out); W.writerow(['time_boot_s', 'name', 'value', 'text'])
try:
    m = mavutil.mavlink_connection('tcp:127.0.0.1:5760', retries=60); m.wait_heartbeat(timeout=60)
    m.mav.request_data_stream_send(m.target_system, m.target_component, mavutil.mavlink.MAV_DATA_STREAM_ALL, 10, 1)
    armed = False; t_arm_try = time.time() + 20; t0 = time.time()
    while True:
        msg = m.recv_match(blocking=True, timeout=1.0)
        if phys.poll() is not None: break
        if time.time() - t0 > 900: print('wall timeout'); break
        if not armed and time.time() > t_arm_try:
            m.mav.command_long_send(m.target_system, m.target_component, mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM, 0, 1, 21196, 0, 0, 0, 0, 0)
            t_arm_try = time.time() + 3
        if msg is None: continue
        ty = msg.get_type()
        if ty == 'HEARTBEAT' and msg.get_srcSystem() == m.target_system:
            armed = bool(msg.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED)
        elif ty == 'NAMED_VALUE_FLOAT':
            W.writerow([msg.time_boot_ms / 1000, msg.name, msg.value, ''])
        elif ty == 'STATUSTEXT':
            W.writerow(['', 'TEXT', '', msg.text]); print('TEXT', msg.text, flush=True)
            if 'SGT:' in msg.text and 'loaded' in msg.text:
                # script params only exist once the script has run: set the SGT_* overrides over MAVLink, like a GCS
                for s_ in A.sets:
                    k, v = s_.split('=')
                    if k.startswith(('SGT_', 'SGG_')):
                        m.mav.param_set_send(m.target_system, m.target_component, k.encode(), float(v), mavutil.mavlink.MAV_PARAM_TYPE_REAL32)
                        print('PARAM_SET', k, v, flush=True)
        elif ty == 'PARAM_VALUE' and msg.param_id.startswith(('SGT_', 'SGG_')):
            print('PARAM_VALUE', msg.param_id, msg.param_value, flush=True); W.writerow(['', 'PARAM', msg.param_value, msg.param_id])
finally:
    out.close()
    for p in (sitl, phys):
        if p.poll() is None: p.send_signal(signal.SIGINT); time.sleep(0.5); p.kill()
print('done', A.name)
