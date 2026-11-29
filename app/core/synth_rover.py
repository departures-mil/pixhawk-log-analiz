"""Sentetik ArduRover DataFlash (.BIN) logu (eğitim ve test için; gerçek sürüş değildir).

Senaryolar: normal (AUTO'da dikdörtgen görev), collision (engele çarpma + kırım kontrolü), reversed (ters direksiyon:
araç AUTO'da daire çizer), rollover (keskin dönüşte devrilme),
nooutput (araç kurulu, pilot gaz veriyor ama çıkış yok: araç hiç hareket etmez)."""
from __future__ import annotations
import math, random
from . import synth

SCENARIOS = ['normal', 'collision', 'reversed', 'rollover', 'nooutput']

RV_MSGS = dict(synth.MSGS)
RV_MSGS.update({
    'NTUN': (149, 'Qfffff', 'TimeUS,WpDist,WpBrg,DesYaw,Yaw,XTrack'),
    'STER': (151, 'Qffffff', 'TimeUS,SteerIn,SteerOut,DesLatAcc,LatAcc,DesTurnRate,TurnRate'),
    'THR': (152, 'Qfffff', 'TimeUS,ThrIn,ThrOut,DesSpeed,Speed,AccX'),
    'IMU': (153, 'QBffffff', 'TimeUS,I,GyrX,GyrY,GyrZ,AccX,AccY,AccZ'),
})


class Writer(synth.Writer):
    def __init__(self):
        saved = synth.MSGS
        synth.MSGS = RV_MSGS
        try:
            super().__init__()
        finally:
            synth.MSGS = saved

    def w(self, name, **kw):
        saved = synth.MSGS
        synth.MSGS = RV_MSGS
        try:
            super().w(name, **kw)
        finally:
            synth.MSGS = saved


PARAMS = {'FRAME_CLASS': 1, 'FRAME_TYPE': 0, 'SERVO1_FUNCTION': 26, 'SERVO3_FUNCTION': 70, 'CRUISE_SPEED': 2.0, 'CRUISE_THROTTLE': 40,
          'ATC_STR_RAT_FF': 0.2, 'ATC_STR_RAT_P': 0.2, 'ATC_STR_RAT_MAX': 120, 'ATC_SPEED_P': 0.2, 'ATC_SPEED_I': 0.2,
          'WP_RADIUS': 2.0, 'FS_ACTION': 2, 'FS_CRASH_CHECK': 1, 'CRASH_ANGLE': 0, 'ARMING_CHECK': 1, 'FS_THR_ENABLE': 1,
          'BATT_MONITOR': 4, 'SERVO1_REVERSED': 0, 'SERVO3_REVERSED': 0}


def generate(path, scenario='normal', seed=11, duration=420.0):
    rnd = random.Random(seed)
    W = Writer()
    us = lambda t: int(t * 1e6)
    W.w('MSG', TimeUS=us(0.1), Message='ArduRover V4.5.7 (synthetic)')
    W.w('MSG', TimeUS=us(0.2), Message='Frame: ACKERMANN')
    W.w('VER', TimeUS=us(0.2), BT=1, Maj=4, Min=5, Pat=7, FWT=0, FWS='ArduRover V4.5.7')
    for k, v in PARAMS.items():
        if scenario == 'reversed' and k == 'SERVO1_REVERSED': v = 0
        W.w('PARM', TimeUS=us(0.3), Name=k, Value=float(v))
    lat0, lng0 = 41.0, 29.0
    x = y = 0.0; yaw = 0.0; v = 0.0
    wps = [(60, 0), (60, 40), (0, 40), (0, 0)]
    wi = 0
    t_arm, t_auto, t_end = 5.0, 10.0, duration - 20
    crash_t = 0.55 * duration if scenario in ('collision', 'rollover') else None
    stopped = False; rolled = False; roll = 0.0
    W.w('EV', TimeUS=us(t_arm), Id=10)
    W.w('MODE', TimeUS=us(1.0), Mode=0, ModeNum=0, Rsn=26)
    if scenario != 'nooutput': W.w('MODE', TimeUS=us(t_auto), Mode=10, ModeNum=10, Rsn=2)
    dt = 0.1; t = 0.0; volt = 12.6; prev_v = 0.0
    while t < duration:
        t += dt
        armed = t_arm <= t < duration - 5 and not (stopped and t > crash_t + 8)
        auto = t_auto <= t < t_end and not stopped and scenario != 'nooutput'
        # hedef
        tx_, ty_ = wps[wi % len(wps)]
        dx, dy = tx_ - x, ty_ - y
        dist = math.hypot(dx, dy)
        if dist < 2.0 and auto: wi += 1
        brg = math.degrees(math.atan2(dy, dx)) % 360
        herr = (brg - yaw + 540) % 360 - 180
        des_rate = max(-60.0, min(60.0, herr * 1.5)) if auto else 0.0
        des_spd = (2.0 if abs(herr) < 45 else 1.0) if auto else 0.0
        steer = max(-1.0, min(1.0, des_rate / 60.0))
        act_rate = -des_rate if scenario == 'reversed' else des_rate
        thr = max(0.0, min(100.0, 40.0 * des_spd / 2.0 + (des_spd - v) * 20)) if auto else 0.0
        if crash_t and t >= crash_t and not stopped:
            if scenario == 'collision':
                v = max(0.0, v - 6.0 * dt * 5); thr = 95.0
                if v <= 0.01:
                    stopped = True
                    W.w('ERR', TimeUS=us(t), Subsys=12, ECode=1)
                    W.w('MSG', TimeUS=us(t), Message='Crash: Going to HOLD')
                    W.w('MODE', TimeUS=us(t), Mode=4, ModeNum=4, Rsn=19)
            elif scenario == 'rollover':
                des_rate = act_rate = 90.0; steer = 1.0
                roll = min(95.0, roll + 25 * dt)
                if roll > 90 and not rolled:
                    rolled = True; stopped = True; v = 0.0
                    W.w('ERR', TimeUS=us(t), Subsys=12, ECode=1)
                    W.w('MSG', TimeUS=us(t), Message='Crash: Going to HOLD')
                    W.w('MODE', TimeUS=us(t), Mode=4, ModeNum=4, Rsn=19)
        elif not stopped:
            v += (des_spd - v) * min(1.0, dt * 1.2)
        if stopped:
            v = 0.0; act_rate = 0.0
            thr = 0.0 if t > crash_t + 3 else thr
        yaw = (yaw + act_rate * dt) % 360
        x += v * math.cos(math.radians(yaw)) * dt; y += v * math.sin(math.radians(yaw)) * dt
        acc = (v - prev_v) / dt; prev_v = v
        lat = lat0 + y / 111320.0; lng = lng0 + x / (111320.0 * math.cos(math.radians(lat0)))
        n = rnd.gauss
        thr_in = (60.0 if int(t) % 4 < 2 else 0.0) if scenario == 'nooutput' and armed else 0.0
        W.w('THR', TimeUS=us(t), ThrIn=thr_in, ThrOut=thr + n(0, 0.5) if armed else 0.0, DesSpeed=des_spd, Speed=v + n(0, 0.03), AccX=acc)
        W.w('STER', TimeUS=us(t), SteerIn=0.0, SteerOut=(-steer if scenario == 'reversed' else steer), DesLatAcc=des_rate * v / 57.3,
            LatAcc=act_rate * v / 57.3, DesTurnRate=des_rate, TurnRate=act_rate + n(0, 1.0))
        W.w('ATT', TimeUS=us(t), DesRoll=0, Roll=(roll if rolled or (crash_t and t >= crash_t and scenario == 'rollover') else n(0, 0.4)),
            DesPitch=0, Pitch=n(0, 0.4), DesYaw=yaw, Yaw=yaw, ErrRP=0.01, ErrYaw=0.01)
        W.w('NTUN', TimeUS=us(t), WpDist=dist if auto else 0.0, WpBrg=brg, DesYaw=brg, Yaw=yaw, XTrack=n(0, 0.1) if auto else 0.0)
        W.w('IMU', TimeUS=us(t), I=0, GyrX=0, GyrY=0, GyrZ=math.radians(act_rate), AccX=acc + (40 if scenario == 'collision' and crash_t and abs(t - crash_t) < 0.15 else 0),
            AccY=n(0, 0.2), AccZ=-9.8 + n(0, 0.2))
        if abs(t * 10 - round(t * 10)) < 1e-6 and int(round(t * 10)) % 2 == 0:
            W.w('GPS', TimeUS=us(t), I=0, Status=3, GMS=int(t * 1000), GWk=2300, NSats=16, HDop=0.7, Lat=lat, Lng=lng, Alt=50.0,
                Spd=v, GCrs=yaw, VZ=0.0, Yaw=0)
            W.w('POS', TimeUS=us(t), Lat=lat, Lng=lng, Alt=50.0, RelHomeAlt=0.0, RelOriginAlt=0.0)
            volt -= 0.0006 * (1 + thr / 50)
            W.w('BAT', TimeUS=us(t), Inst=0, Volt=volt, VoltR=volt + 0.1, Curr=2 + thr * 0.15, CurrTot=t * 1.5, EnrgTot=0, Temp=25, Res=0.02)
            W.w('VIBE', TimeUS=us(t), IMU=0, VibeX=3 + n(0, 0.3), VibeY=3 + n(0, 0.3), VibeZ=4 + n(0, 0.3), Clip=0)
            W.w('POWR', TimeUS=us(t), Vcc=5.05, VServo=5.1, Flags=0, AccFlags=0)
            W.w('RCOU', TimeUS=us(t), C1=int(1500 + 400 * steer), C2=1500, C3=int(1500 + 5 * thr if armed else 1500), C4=1500, C5=1500, C6=1500, C7=1500, C8=1500)
            W.w('RCIN', TimeUS=us(t), C1=1500, C2=1500, C3=1500, C4=1500, C5=1500, C6=1500, C7=1500, C8=1500)
        if t_end <= t < t_end + dt * 1.5 and not stopped:
            W.w('MODE', TimeUS=us(t), Mode=4, ModeNum=4, Rsn=8)
    W.w('EV', TimeUS=us(duration - 5), Id=11)
    with open(path, 'wb') as f:
        f.write(bytes(W.buf))
    return path
