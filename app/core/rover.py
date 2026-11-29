"""ArduRover (kara aracı, tekne, yelkenli, denge robotu) teşhis motoru — v1.1.24.

Analysis sınıfı araç tipi 'Rover' olduğunda uçuşa özgü adımlar (irtifa, stall, hava hızı, düşüş) yerine bu modülü çağırır:
  drives()      : hareket (sürüş) dönemleri — kurulu + hız/gaz
  phases()      : sürüş aşamaları (seyir, yerinde dönüş, geri, duruş)
  health()      : direksiyon, hız/gaz, navigasyon, sürüş sistemi, eğim alanları; pusula–gaz girişimi
  crash()       : kaza kanıtları (çarpışma yavaşlaması, devrilme/alabora, kaza denetimi, kontrolden çıkma, dönüp durma,
                  rotadan sapma, hareket hâlinde log kesilmesi)
  root_cause()  : kök neden zinciri (setup / steering / nav / stuck / compass / gps / ekf / motor / power / radio / battery / pilot …)
  params()      : Rover yapılandırma denetimi

Log alanları (ArduRover 3.x–4.6): STER (SteerIn, SteerOut, DesLatAcc, LatAcc, DesTurnRate, TurnRate [°/s]), THR (ThrIn, ThrOut [%],
DesSpeed, Speed [m/s], AccX/AccY), NTUN (WpDist, WpBrg, DesYaw, Yaw, XTrack; açılar sürüme göre derece ya da santiderece),
PIDS (dönüş hızı PID'i), PIDA (hız PID'i), WENC (tekerlek enkoderi), SAIL/WNDD (yelkenli), RCOU (SERVOn_FUNCTION ile eşlenir).
Tüm eşikler gerçek forum loglarıyla (tools_data/crashbench, Rover seti) ölçülerek seçildi; bkz. docs/kirim_test_sonuclari.md.
"""
from __future__ import annotations
import numpy as np

# Rover mod numaraları (ArduRover mode.h)
MANUAL, ACRO, STEERING, HOLD, LOITER, FOLLOW, SIMPLE, DOCK, CIRCLE, AUTO, RTL, SMART_RTL, GUIDED, INIT = 0, 1, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 16
AUTO_MODES = {AUTO, RTL, SMART_RTL, GUIDED, LOITER, FOLLOW, DOCK, CIRCLE}
NAV_MODES = {AUTO, RTL, SMART_RTL, GUIDED}          # NTUN rota takibinin anlamlı olduğu modlar
PILOT_MODES = {MANUAL, ACRO, STEERING, SIMPLE}

# SERVOn_FUNCTION
FN_STEER, FN_THR, FN_THR_L, FN_THR_R = 26, 70, 73, 74
FN_MAINSAIL, FN_WINGSAIL = 89, 128


def F(key, **kw):
    return {'k': key, 'a': kw}


def _fin(a):
    a = np.asarray(a, dtype=float)
    return a[np.isfinite(a)]


def _runs(t, mask, min_len=0.0):
    out = []; start = None
    for i in range(len(t)):
        if mask[i] and start is None: start = t[i]
        if not mask[i] and start is not None:
            if t[i] - start >= min_len: out.append((float(start), float(t[i])))
            start = None
    if start is not None and len(t) and t[-1] - start >= min_len: out.append((float(start), float(t[-1])))
    return out


def _wrap(d):
    return (np.asarray(d, dtype=float) + 180.0) % 360.0 - 180.0


def _deg(a):
    """NTUN açıları ArduRover 4.0'a kadar santiderece, 4.5'te Yaw santiderece/DesYaw derece: alan alan çevir."""
    a = np.asarray(a, dtype=float)
    f = _fin(a)
    return a / 100.0 if len(f) and np.nanmax(np.abs(f)) > 400 else a


# ----------------------------------------------------------------------------- araç tipi
def frame(L):
    """'boat' | 'sailboat' | 'balancebot' | 'skid' | 'omni' | 'ackermann'"""
    P = L.params
    fn = {int(P.get(f'SERVO{i}_FUNCTION', 0) or 0) for i in range(1, 17)}
    fc = int(P.get('FRAME_CLASS', 1) or 1)
    if fc == 3: return 'balancebot'
    if fc == 2 or 'SAIL' in L.msgs:
        return 'sailboat' if (P.get('SAIL_ENABLE', 0) or 0) >= 1 or FN_MAINSAIL in fn or FN_WINGSAIL in fn else 'boat'
    if int(P.get('FRAME_TYPE', 0) or 0) > 0: return 'omni'
    if FN_THR_L in fn or FN_THR_R in fn: return 'skid'
    return 'ackermann'


FRAME_NAMES = {
    'ackermann': ('Kara aracı (Ackermann direksiyon)', 'Ground vehicle (Ackermann steering)', 'مركبة أرضية (توجيه أكرمان)'),
    'skid': ('Kara aracı (kayarak dönüş / paletli)', 'Ground vehicle (skid steering / tracked)', 'مركبة أرضية (توجيه انزلاقي / مجنزرة)'),
    'omni': ('Çok yönlü (omni) kara aracı', 'Omni-directional ground vehicle', 'مركبة أرضية متعددة الاتجاهات'),
    'boat': ('Tekne / insansız deniz aracı', 'Boat / unmanned surface vessel', 'قارب / مركبة سطحية غير مأهولة'),
    'sailboat': ('Yelkenli', 'Sailboat', 'قارب شراعي'),
    'balancebot': ('Denge robotu', 'Balance bot', 'روبوت التوازن'),
}


def frame_name(k, lang='tr'):
    return FRAME_NAMES.get(k, FRAME_NAMES['ackermann'])[('tr', 'en', 'ar').index(lang) if lang in ('tr', 'en', 'ar') else 0]


def channels(L):
    """{'steer': 'C1', 'thr': 'C3', 'left': 'C1', 'right': 'C3', 'sail': ...} SERVOn_FUNCTION'dan."""
    P = L.params; out = {}
    names = {FN_STEER: 'steer', FN_THR: 'thr', FN_THR_L: 'left', FN_THR_R: 'right', FN_MAINSAIL: 'sail', FN_WINGSAIL: 'sail'}
    for i in range(1, 17):
        f = int(P.get(f'SERVO{i}_FUNCTION', 0) or 0)
        if f in names and names[f] not in out: out[names[f]] = f'C{i}'
    if not out and not P:
        out = {'steer': 'C1', 'thr': 'C3'}
    return out


# ----------------------------------------------------------------------------- yardımcılar
def speed_series(A):
    """(t, hız m/s) — THR.Speed (işaretli, geri gidişte negatif) yoksa GPS yer hızı."""
    L = A.L
    th = L.s('THR')
    if th.has('Speed') and len(th['Speed']) > 5: return th['t'], th['Speed'].astype(float)
    g = L.s('GPS')
    if g.has('Spd'):
        m = (g['Status'] >= 3) if g.has('Status') else np.ones(len(g['t']), bool)
        return g['t'][m], g['Spd'][m].astype(float)
    return np.array([]), np.array([])


def thr_series(A):
    L = A.L; th = L.s('THR')
    if th.has('ThrOut'): return th['t'], th['ThrOut'].astype(float)
    return np.array([]), np.array([])


def steer_norm(s):
    """STER.SteerOut 3.x'te −1…1, 4.x'te −4500…4500: −1…1'e çevir."""
    s = np.asarray(s, dtype=float); f = _fin(s)
    return s / 4500.0 if len(f) and np.nanmax(np.abs(f)) > 1.5 else s


def mode_at(L, t):
    """t anındaki mod numarası (dizi)."""
    t = np.asarray(t, dtype=float)
    if not L.modes: return np.full(len(t), -1)
    mt = np.array([m[0] for m in L.modes]); mn = np.array([int(m[1]) for m in L.modes])
    k = np.searchsorted(mt, t, side='right') - 1
    out = np.where(k >= 0, mn[np.clip(k, 0, len(mn) - 1)], -1)
    return out


def armed_mask(A, t):
    t = np.asarray(t); m = np.zeros(len(t), bool)
    for a, b in A.armed: m |= (t >= a) & (t <= b)
    return m


# ----------------------------------------------------------------------------- sürüş dönemleri
def drives(A):
    """Kurulu iken hareket: |hız| > 0,3 m/s ya da |gaz| > 8 % (≥3 s); 10 s'den kısa duruşlar birleştirilir."""
    L = A.L; out = []
    ts, sp = speed_series(A); tt, th = thr_series(A)
    if not A.armed and (len(tt) or len(ts)):
        # ARM/EV kaydı yok (eski sürüm ya da LOG_DISARMED): gaz çıkışı veren dönem kurulu sayılır
        act = _runs(tt, np.abs(th) > 3, 0.5) if len(tt) else []
        if act: A.armed = [(max(0.0, act[0][0] - 1.0), min(L.duration, act[-1][1] + 1.0))]
    cs = float(L.params.get('CRUISE_SPEED', 2.0) or 2.0)
    vmin = min(0.3, max(0.05, 0.5 * cs))            # çok yavaş araçlar (CRUISE_SPEED 0,1 m/s) için eşik
    A.rv = getattr(A, 'rv', None) or {}
    A.rv['vmin'] = vmin
    for a0, a1 in A.armed:
        got = []
        if len(ts):
            m = (ts >= a0) & (ts <= a1)
            if m.sum() > 3: got += _runs(ts[m], np.abs(sp[m]) > vmin, 3.0 if a1 - a0 > 15 else 1.0)
        if len(tt):
            m = (tt >= a0) & (tt <= a1)
            if m.sum() > 3: got += _runs(tt[m], np.abs(th[m]) > 8, 3.0 if a1 - a0 > 15 else 1.0)
        got.sort()
        for g in got:
            if out and g[0] - out[-1][1] < 10: out[-1] = (out[-1][0], max(out[-1][1], g[1]))
            else: out.append(g)
    if not out and A.track is not None:
        # THR yok (eski/tlog): konum izinden hız
        tr = A.track; t = tr['t']
        if len(t) > 3:
            from .analysis import hav
            d = hav(tr['lat'][:-1], tr['lon'][:-1], tr['lat'][1:], tr['lon'][1:]); dt = np.diff(t)
            v = np.r_[0, np.where(dt > 0, d / np.maximum(dt, 1e-3), 0)]
            out = _runs(t, (v > 0.5) & armed_mask(A, t), 5.0)
    return out


def phases(A):
    """Sürüş aşamaları: rv_drive (seyir), rv_pivot (yerinde dönüş), rv_reverse (geri), rv_stop (kurulu duruş)."""
    L = A.L; ts, sp = speed_series(A)
    if not len(ts) or not A.flights: return []
    st = L.s('STER')
    tr_ = np.interp(ts, st['t'], st['TurnRate']) if st.has('TurnRate') and len(st['t']) > 2 else np.zeros(len(ts))
    tt, th = thr_series(A)
    thr = np.interp(ts, tt, th) if len(tt) > 2 else np.full(len(ts), np.nan)
    lab = np.array(['ground'] * len(ts), dtype=object)
    arm = armed_mask(A, ts)
    lab[arm] = 'rv_stop'
    for a, b in A.flights:
        m = (ts >= a) & (ts <= b)
        lab[m] = 'rv_stop'
        vm = (getattr(A, 'rv', None) or {}).get('vmin', 0.3)
        lab[m & (sp > vm)] = 'rv_drive'
        lab[m & (sp < -vm)] = 'rv_reverse'
        lab[m & (np.abs(sp) <= max(0.4, vm)) & (np.abs(tr_) > 15)] = 'rv_pivot'
    segs = []; cur = None
    for i in range(len(ts)):
        if cur is None or lab[i] != cur['name']:
            if cur: cur['t1'] = float(ts[i]); segs.append(cur)
            cur = {'name': lab[i], 't0': float(ts[i]), 'i0': i}
        cur['i1'] = i
    if cur: cur['t1'] = float(ts[-1]); segs.append(cur)
    out = []
    for s in segs:
        if out and (s['t1'] - s['t0'] < 4) and s['name'] != 'ground':
            out[-1]['t1'] = s['t1']; out[-1]['i1'] = s['i1']; continue
        if out and out[-1]['name'] == s['name']:
            out[-1]['t1'] = s['t1']; out[-1]['i1'] = s['i1']; continue
        out.append(s)
    att = L.s('ATT')
    roll = np.interp(ts, att['t'], att['Roll']) if att.has('Roll') else np.full(len(ts), np.nan)
    pitch = np.interp(ts, att['t'], att['Pitch']) if att.has('Pitch') else np.full(len(ts), np.nan)
    for s in out:
        sl = slice(s['i0'], s['i1'] + 1)
        def mx(a):
            a = _fin(a[sl]); return float(a.max()) if len(a) else None
        def mn(a):
            a = _fin(a[sl]); return float(a.mean()) if len(a) else None
        s['stats'] = {'dur': float(s['t1'] - s['t0']), 'alt_max': None, 'alt_mean': None, 'vz_mean': None,
                      'thr_mean': mn(thr), 'as_mean': None, 'gs_mean': mn(np.abs(sp)), 'gs_max': mx(np.abs(sp)),
                      'turn_max': mx(np.abs(tr_)), 'roll_max': mx(np.abs(roll)), 'pitch_max': mx(np.abs(pitch))}
        s.pop('i0'); s.pop('i1')
    return out


def _moving(A, t):
    ts, sp = speed_series(A)
    if not len(ts): return A.in_flight(t)
    vm = (getattr(A, 'rv', None) or {}).get('vmin', 0.3)
    return A.in_flight(t) & (np.abs(np.interp(t, ts, sp)) > vm)


# ----------------------------------------------------------------------------- sağlık
def health(A):
    """Uçuşa özgü 'control' (istenen yatış=0 olduğundan eğimi hata sayardı) ve 'servo' alanlarını Rover alanlarıyla değiştirir."""
    L = A.L; P = L.params
    A.health.pop('control', None); A.health.pop('servo', None); A.health.pop('airspeed', None)
    A.rv = getattr(A, 'rv', None) or {}
    A.rv['frame'] = frame(L); A.rv['ch'] = channels(L)
    boat = A.rv['frame'] in ('boat', 'sailboat')
    st = L.s('STER'); th = L.s('THR'); nt = L.s('NTUN')
    # --- Direksiyon / dümen
    if st.has('TurnRate') and st.has('DesTurnRate'):
        t = st['t']; mov = _moving(A, t); md = mode_at(L, t)
        au = mov & np.isin(md, list(AUTO_MODES | {ACRO, STEERING}))
        so = steer_norm(st['SteerOut']) if st.has('SteerOut') else np.zeros(len(t))
        fnd = []; met = {}; sc = 100
        if au.sum() > 20:
            e = st['TurnRate'][au] - st['DesTurnRate'][au]
            rms = float(np.sqrt(np.nanmean(e ** 2))); met['turn_err_rms'] = rms
            sat = float((np.abs(so[au]) >= 0.97).mean() * 100); met['steer_sat_pct'] = sat
            # ters direksiyon: istenen ve gerçek dönüş hızı ters işaretli (|istenen| > 5 °/s örneklerde)
            big = np.abs(st['DesTurnRate'][au]) > 5
            if big.sum() > 20:
                agree = float(np.mean(np.sign(st['DesTurnRate'][au][big]) == np.sign(st['TurnRate'][au][big])))
                met['turn_sign_agree'] = agree
                if agree < 0.3:
                    sc -= 45; fnd.append(F('rv_steer_reversed', v=round(agree * 100)))
                    A.rv['steer_rev'] = float(t[au][big][0])
            if rms > 25: sc -= 25; fnd.append(F('rv_turn_err', v=round(rms, 1)))
            elif rms > 12: sc -= 10; fnd.append(F('rv_turn_err', v=round(rms, 1)))
            if sat > 25: sc -= 20; fnd.append(F('rv_steer_sat', v=round(sat, 1)))
            elif sat > 10: sc -= 8; fnd.append(F('rv_steer_sat', v=round(sat, 1)))
            # salınım (zikzak): düz giderken direksiyon çıkışı saniyede kaç kez işaret değiştiriyor
            straight = au & (np.abs(st['DesTurnRate']) < 3)
            if straight.sum() > 50:
                s_ = so[straight]; s_ = s_[np.abs(s_) > 0.08]
                if len(s_) > 30:
                    zc = float(np.sum(np.diff(np.sign(s_)) != 0)) / max(1.0, straight.sum() / 10.0)
                    met['steer_zc_hz'] = zc
                    amp = float(np.nanpercentile(np.abs(so[straight]), 90)); met['steer_amp'] = amp
                    if zc > 0.6 and amp > 0.25:
                        sc -= 18; fnd.append(F('rv_weave', v=round(zc, 2), a=round(amp * 100)))
                        A.rv['weave'] = True
        ff = P.get('ATC_STR_RAT_FF')
        if ff is not None and ff == 0 and P.get('ATC_STR_RAT_P', 0.2) <= 0.25:
            fnd.append(F('rv_str_ff_zero')); sc -= 5
        if met or fnd: A._dom('steering', sc, met, fnd)
    # --- Hız / gaz
    if th.has('ThrOut'):
        t = th['t']; ar = A.in_flight(t); md = mode_at(L, t)
        fnd = []; met = {}; sc = 100
        thr = th['ThrOut'].astype(float); sp = th['Speed'].astype(float) if th.has('Speed') else None
        if ar.sum() > 20:
            full = float((np.abs(thr[ar]) >= 98).mean() * 100); met['thr_full_pct'] = full
            met['thr_mean'] = float(np.nanmean(np.abs(thr[ar])))
            if full > 30: sc -= 20; fnd.append(F('rv_thr_full', v=round(full, 1)))
            elif full > 12: sc -= 8; fnd.append(F('rv_thr_full', v=round(full, 1)))
        if sp is not None and th.has('DesSpeed'):
            au = ar & np.isin(md, list(AUTO_MODES)) & (th['DesSpeed'] > min(0.3, 0.6 * A.rv.get('vmin', 0.3) / 0.5))
            if au.sum() > 10:
                ds = th['DesSpeed'][au]; v = sp[au]
                rel = float(np.nanmean(np.abs(ds - v)) / max(0.3, float(np.nanmean(ds))) * 100); met['speed_err_pct'] = rel
                if rel > 35: sc -= 20; fnd.append(F('rv_speed_err', v=round(rel)))
                elif rel > 20: sc -= 8; fnd.append(F('rv_speed_err', v=round(rel)))
                # ters gaz: istenen ileri, araç geri gidiyor
                fw = (ds > 0.05)
                back = float(np.mean(v[fw] < -max(0.05, 0.5 * float(np.nanmean(ds[fw]))))) if fw.sum() > 10 else 0
                met['reverse_pct'] = back * 100
                if back > 0.5:
                    sc -= 45; fnd.append(F('rv_thr_reversed', v=round(back * 100)))
                    A.rv['thr_rev'] = float(t[au][fw][0])
                # CRUISE_THROTTLE öğrenme: seyir hızında gerçek gaz
                cs = P.get('CRUISE_SPEED'); ct = P.get('CRUISE_THROTTLE')
                if cs and ct and cs > 0.2:
                    near = np.abs(v - cs) < max(0.2, cs * 0.15)
                    if near.sum() > 30:
                        real = float(np.nanmedian(np.abs(thr[au][near]))); met['cruise_thr_real'] = real
                        if abs(real - ct) > 20: sc -= 6; fnd.append(F('rv_cruise_thr', v=round(real), p='CRUISE_THROTTLE', c=round(ct)))
            # hız salınımı
            if au.sum() > 50:
                d = np.diff(sp[au]); zc = float(np.sum(np.diff(np.sign(d[np.abs(d) > 0.02])) != 0)) / max(1.0, au.sum() / 10.0)
                met['speed_osc_hz'] = zc
        # takılma: gaz yüksek, araç durgun (engel, çamur, tekerlek/şanzıman, ESC kurulmamış)
        if sp is not None and ar.sum() > 10:
            cs = float(P.get('CRUISE_SPEED', 2.0) or 2.0)
            stuck = ar & (np.abs(thr) > 45) & (np.abs(sp) < min(0.1, 0.3 * cs))
            rs = _runs(t, stuck, 2.0)
            met['stuck_n'] = len(rs)
            if rs:
                A.rv['stuck'] = rs
                sc -= min(30, 10 * len(rs)); fnd.append(F('rv_stuck', n=len(rs), t=rs[0][0]))
        if met or fnd: A._dom('speed', sc, met, fnd)
    # --- Navigasyon (rota takibi)
    if nt.has('XTrack'):
        t = nt['t']; md = mode_at(L, t)
        au = _moving(A, t) & np.isin(md, list(NAV_MODES))
        if au.sum() > 20:
            xt = np.abs(nt['XTrack'][au]); fnd = []; met = {}; sc = 100
            wr = float(P.get('WP_RADIUS', 2.0) or 2.0)
            rms = float(np.sqrt(np.nanmean(xt ** 2))); mxx = float(np.nanmax(xt))
            met.update(xtrack_rms=rms, xtrack_max=mxx, wp_radius=wr)
            lim = max(1.5, wr)
            if rms > lim * 1.5: sc -= 25; fnd.append(F('rv_xtrack', v=round(rms, 2), m=round(mxx, 1)))
            elif rms > lim * 0.75: sc -= 10; fnd.append(F('rv_xtrack', v=round(rms, 2), m=round(mxx, 1)))
            if nt.has('DesYaw') and nt.has('Yaw'):
                he = np.abs(_wrap(_deg(nt['DesYaw'][au]) - _deg(nt['Yaw'][au])))
                p90 = float(np.nanpercentile(he, 90)); met['heading_err_p90'] = p90
                if p90 > 60: sc -= 15; fnd.append(F('rv_head_err', v=round(p90)))
            A._dom('nav', sc, met, fnd)
    # --- Sürüş sistemi (motor / ESC çıkışları)
    o = L.s('RCOU'); ch = A.rv['ch']
    if o.has('C1'):
        m = A.in_flight(o['t']); fnd = []; met = {}; sc = 100
        if m.sum() < 10: m = armed_mask(A, o['t'])
        for role in ('steer', 'thr', 'left', 'right'):
            c = ch.get(role)
            if not c or not o.has(c) or m.sum() < 10: continue
            arr = _fin(o[c][m])
            if not len(arr): continue
            i = c[1:]; mn = P.get(f'SERVO{i}_MIN', 1100); mx = P.get(f'SERVO{i}_MAX', 1900)
            s_ = float(((arr <= mn + 5) | (arr >= mx - 5)).mean() * 100); met[f'{role}_sat_pct'] = s_
        if 'left' in ch and 'right' in ch and o.has(ch['left']) and o.has(ch['right']) and st.has('DesTurnRate'):
            # paletli/kayarak dönen araç: düz giderken sol ve sağ çıkış farkı (biri zayıf/sürtünmeli)
            dtr = np.interp(o['t'], st['t'], st['DesTurnRate'])
            straight = m & (np.abs(dtr) < 2)
            if straight.sum() > 50:
                trim = [P.get(f"SERVO{ch[k][1:]}_TRIM", 1500) for k in ('left', 'right')]
                l = o[ch['left']][straight] - trim[0]; r = o[ch['right']][straight] - trim[1]
                ok_ = (np.abs(l) > 40) & (np.abs(r) > 40)
                if ok_.sum() > 30:
                    imb = float(np.nanmedian(np.abs(l[ok_]) - np.abs(r[ok_]))); met['lr_imbalance_us'] = imb
                    if abs(imb) > 80: sc -= 15; fnd.append(F('rv_lr_imb', v=round(imb)))
        if met.get('thr_sat_pct', 0) > 20 or max(met.get('left_sat_pct', 0), met.get('right_sat_pct', 0)) > 20:
            sc -= 10
        # tekerlek enkoderi yönü: çıkış ileri (> trim+80 µs) iken tekerlek geri dönüyorsa enkoder ya da motor ters bağlı
        w = L.s('WENC')
        if w.has('RPM0') and len(w['t']) > 10:
            met['wheel_enc'] = True
            roles = [('left', 'RPM0'), ('right', 'RPM1')] if 'left' in ch else [('thr', 'RPM0')]
            for role, f in roles:
                c = ch.get(role)
                if not c or not o.has(c) or not w.has(f): continue
                trim = P.get(f'SERVO{c[1:]}_TRIM', 1500); rev = P.get(f'SERVO{c[1:]}_REVERSED', 0) == 1
                oo = o[c] - trim
                if rev: oo = -oo
                # enkoder ~1 s gecikebilir: her enkoder örneği için son 1,5 s'deki en büyük çıkışı al
                out = np.zeros(len(w['t']))
                for j, tj in enumerate(w['t']):
                    q = (o['t'] >= tj - 1.5) & (o['t'] <= tj)
                    if q.any(): out[j] = oo[q][int(np.argmax(np.abs(oo[q])))]
                ok_ = (np.abs(out) > 80) & (np.abs(w[f]) > 30)
                if ok_.sum() >= 5:
                    agree = float(np.mean(np.sign(out[ok_]) == np.sign(w[f][ok_])))
                    met[f'wenc_{role}_agree'] = agree
                    if agree < 0.3:
                        sc -= 40; fnd.append(F('rv_wenc_reversed', s=role, v=round(agree * 100)))
                        A.rv['thr_rev'] = float(w['t'][ok_][0]) if A.rv.get('thr_rev') is None else A.rv['thr_rev']
                        break
        if met or fnd: A._dom('drive', sc, met, fnd)
    # --- Eğim / alabora riski (kara aracında yokuş, teknede yalpa)
    att = L.s('ATT')
    if att.has('Roll'):
        m = A.in_flight(att['t'])
        if m.sum() > 10:
            r = float(np.nanpercentile(np.abs(att['Roll'][m]), 99)); p = float(np.nanpercentile(np.abs(att['Pitch'][m]), 99))
            fnd = []; sc = 100
            lim = 20 if boat else 30
            if max(r, p) > lim: sc -= min(40, (max(r, p) - lim) * 2); fnd.append(F('rv_tilt', r=round(r), p=round(p)))
            A._dom('attitude', sc, {'roll_p99': r, 'pitch_p99': p}, fnd)
    # --- Pusula: motor akımı/gaz ile manyetik alan değişimi (kara araçlarında en sık yön hatası)
    mg = L.s('MAG'); ekf = A.health.get('ekf')
    if mg.has('MagX') and th.has('ThrOut') and ekf is not None and not any(f['k'] == 'mag_interf' for f in ekf['findings']):
        fm = np.sqrt(mg['MagX'] ** 2 + mg['MagY'] ** 2 + mg['MagZ'] ** 2)
        thr = np.interp(mg['t'], th['t'], np.abs(th['ThrOut']))
        ok = np.isfinite(fm) & np.isfinite(thr) & A.in_flight(mg['t'])
        if ok.sum() > 50 and np.nanstd(thr[ok]) > 3:
            cor = float(np.corrcoef(thr[ok], fm[ok])[0, 1]); var = float((np.nanpercentile(fm[ok], 95) - np.nanpercentile(fm[ok], 5)) / max(1, np.nanmedian(fm[ok])) * 100)
            ekf['metrics']['mag_thr_corr'] = cor
            if abs(cor) > 0.5 and var > 8:
                ekf['findings'].append(F('mag_interf', c=round(cor, 2), v=round(var, 1)))
                ekf['score'] = max(0, ekf['score'] - 25)
                ekf['status'] = 'good' if ekf['score'] >= 80 else ('warn' if ekf['score'] >= 55 else 'bad')
    # --- Yön (heading) ile GPS rotası uyuşmazlığı: düz ve hızlı giderken (≥1 m/s, 3 s) |yaw − GPS course| > 45°
    g = L.s('GPS')
    if g.has('GCrs') and att.has('Yaw') and ekf is not None:
        gm = (g['Spd'] > 1.0) & A.in_flight(g['t']) if g.has('Spd') else np.zeros(len(g['t']), bool)
        if g.has('Status'): gm &= g['Status'] >= 3
        if gm.sum() > 20:
            yaw = np.interp(g['t'][gm], att['t'], np.unwrap(np.radians(att['Yaw']))) % (2 * np.pi)
            d = np.abs(_wrap(np.degrees(yaw) - g['GCrs'][gm]))
            tsp, sp = speed_series(A)
            fwd = np.interp(g['t'][gm], tsp, sp) > 0.3 if len(tsp) else np.ones(gm.sum(), bool)
            if fwd.sum() > 20:
                d = d[fwd]; tg = g['t'][gm][fwd]
                p50 = float(np.nanmedian(d)); ekf['metrics']['yaw_vs_course_med'] = p50
                rs = _runs(tg, d > 45, 3.0)
                if rs and (p50 > 25 or sum(b - a for a, b in rs) > 15):
                    A.rv['yaw_mis'] = rs[0][0]
                    ekf['findings'].append(F('rv_yaw_mismatch', v=round(p50), t=rs[0][0]))
                    ekf['score'] = max(0, ekf['score'] - 20)
                    ekf['status'] = 'good' if ekf['score'] >= 80 else ('warn' if ekf['score'] >= 55 else 'bad')


# ----------------------------------------------------------------------------- kaza kanıtları
def crash(A):
    """→ (score, evidence). Rover'da kaza = çarpışma, devrilme/alabora, kontrolden çıkma; kaza denetimi (araç takıldı) olay sayılır."""
    L = A.L; P = L.params; ev = []; score = 0
    A.rv = getattr(A, 'rv', None) or {}
    boat = A.rv.get('frame') in ('boat', 'sailboat')
    # ArduRover kaza denetimi (FS_CRASH_CHECK): araç ≥2 s gazla hareket edemedi ya da devrildi → HOLD/disarm
    tc = None
    for t, s, c in L.errors:
        if s == 12 and c != 0: tc = t; break
    for t, txt in L.texts:
        lo = txt.lower()
        if 'crash' in lo and 'crash_dump' not in lo and 'crashdump' not in lo:
            tc = t if tc is None else min(tc, t); break
    if tc is not None:
        score += 40; ev.append(F('rv_crashchk', t=float(tc)))
        A.rv['crashchk'] = float(tc)
    # çarpışma: hız ≥1,5 m/s'den ≤1 s içinde ≤%30'una düştü, gaz kesilmedi (pilot/otopilot durmak istemedi)
    ts, sp = speed_series(A); tt, thr = thr_series(A)
    th_ = L.s('THR'); acc_f = 'AccX' if th_.has('AccX') else ('AccY' if th_.has('AccY') else None)
    col = None
    if len(ts) > 20:
        asp = np.abs(sp)
        nxt = -1.0
        for i in np.flatnonzero(asp >= 1.5):
            t0 = ts[i]
            if t0 < nxt: continue
            if not A.in_flight(np.array([t0]))[0]: continue
            w = (ts > t0) & (ts <= t0 + 1.0)
            if not w.any(): continue
            if float(np.nanmin(asp[w])) <= 0.3 * asp[i]:
                k = np.flatnonzero(w)[int(np.argmin(asp[w]))]
                th0 = float(np.interp(t0, tt, np.abs(thr))) if len(tt) else 50.0
                th1 = float(np.interp(ts[k], tt, np.abs(thr))) if len(tt) else 50.0
                ds = float(np.interp(ts[k], th_['t'], th_['DesSpeed'])) if th_.has('DesSpeed') else asp[i]
                md = int(mode_at(L, [ts[k]])[0])
                wants = (md in PILOT_MODES and th1 > 15) or (md not in PILOT_MODES and ds > 0.5 * asp[i] and th1 > 15)
                # v1.1.24 gerçek loglar: gaz yönü hız yönüyle aynı olmalı (ters gazla frenleme/geri vitese geçiş çarpma değildir) ve
                # hız en az 1,5 s düşük kalmalı (tek örnekli GPS/hız sıçraması çarpma değildir)
                if len(tt):
                    s0 = float(np.interp(t0, tt, thr)); s1 = float(np.interp(ts[k], tt, thr))
                    if np.sign(s0) != np.sign(sp[i]) or np.sign(s1) != np.sign(sp[i]): wants = False
                w2 = (ts > ts[k]) & (ts <= ts[k] + 2.0)
                if w2.sum() >= 2 and float(np.nanmedian(asp[w2])) > 0.4 * asp[i]: wants = False
                if wants and th1 >= 0.5 * th0:
                    peak = None
                    if acc_f:
                        wa = (th_['t'] >= t0 - 0.2) & (th_['t'] <= ts[k] + 0.3)
                        if wa.any(): peak = float(np.nanmax(np.abs(th_[acc_f][wa])))
                    imu = L.s('IMU')
                    if imu.has('AccX'):
                        wi = (imu['t'] >= t0 - 0.2) & (imu['t'] <= ts[k] + 0.3)
                        if wi.any():
                            pk2 = float(np.nanmax(np.hypot(imu['AccX'][wi], imu['AccY'][wi])))
                            peak = max(peak or 0, pk2)
                    # ivme ölçülebiliyorsa darbe olmalı (≥6 m/s² yatay); yoksa araç yalnız yavaşlamıştır (çekiş/hız ölçümü)
                    if peak is not None and peak < 6.0: nxt = float(ts[k]) + 1.0; continue
                    col = {'t': float(ts[k]), 'v': float(asp[i]), 'acc': peak, 'mode': md}
                    break
    if col is not None:
        score += 45 + (15 if (col['acc'] or 0) > 15 else 0)
        ev.append(F('rv_collision', t=col['t'], v=round(col['v'], 1), a=round(col['acc'] or 0, 1)))
        A.rv['collision'] = col
    # devrilme / alabora: |yatış| ya da |yunuslama| > 60° (teknede 45°) ≥1 s; öncesinde düz
    att = L.s('ATT')
    if att.has('Roll') and A.armed:
        lim = 45 if boat else 60
        ang = np.maximum(np.abs(att['Roll']), np.abs(att['Pitch'])); arm = armed_mask(A, att['t'])
        rs = [r for r in _runs(att['t'], (ang > lim) & arm, 1.0)]
        for r in rs:
            pre = (att['t'] >= r[0] - 5) & (att['t'] < r[0] - 1)
            if pre.any() and float(np.nanmedian(ang[pre])) < 30:
                A.rv['rollover'] = r[0]
                score += 60; ev.append(F('rv_rollover', t=r[0], a=round(float(np.nanmax(ang[(att['t'] >= r[0]) & (att['t'] <= r[1])])))))
                break
    # kontrolden çıkma (runaway): otomatik modda hız ≥3 s boyunca istenenin 1,8 katı ve +1,5 m/s üstünde
    if th_.has('DesSpeed') and th_.has('Speed'):
        t = th_['t']; md = mode_at(L, t)
        m = A.in_flight(t) & np.isin(md, list(AUTO_MODES)) & (np.abs(th_['Speed']) > np.maximum(1.8 * np.abs(th_['DesSpeed']), np.abs(th_['DesSpeed']) + 1.5))
        rs = _runs(t, m, 3.0)
        if rs:
            score += 25; ev.append(F('rv_runaway', t=rs[0][0], d=round(rs[0][1] - rs[0][0], 1)))
            A.rv['runaway'] = rs[0][0]
    # dönüp durma (circling): otomatik modda 40 s içinde ≥2 tam tur ve hedefe yaklaşamıyor
    nt = L.s('NTUN')
    if att.has('Yaw') and nt.has('WpDist'):
        t = att['t']; md = mode_at(L, t)
        m = A.in_flight(t) & np.isin(md, list(NAV_MODES)) & _moving(A, t)
        if m.sum() > 50:
            yu = np.degrees(np.unwrap(np.radians(att['Yaw'])))
            tm = t[m]; ym = yu[m]
            step = max(1, int(len(tm) / max(1.0, tm[-1] - tm[0])))       # ~1 Hz
            for j in range(0, len(tm), step):
                k = np.searchsorted(tm, tm[j] + 40)
                if k >= len(tm) or tm[k - 1] - tm[j] < 30: continue
                if abs(ym[k - 1] - ym[j]) >= 720:
                    wd0 = float(np.interp(tm[j], nt['t'], nt['WpDist'])); wd1 = float(np.interp(tm[k - 1], nt['t'], nt['WpDist']))
                    if wd1 > wd0 - 2:
                        score += 25; ev.append(F('rv_circling', t=float(tm[j]), n=int(abs(ym[k - 1] - ym[j]) // 360)))
                        A.rv['circling'] = float(tm[j]); break
    # rotadan büyük sapma: |XTrack| > max(5 m, 3×WP_RADIUS) ≥3 s
    if nt.has('XTrack'):
        t = nt['t']; md = mode_at(L, t)
        lim = max(5.0, 3 * float(P.get('WP_RADIUS', 2.0) or 2.0))
        m = A.in_flight(t) & np.isin(md, list(NAV_MODES)) & (np.abs(nt['XTrack']) > lim)
        rs = _runs(t, m, 3.0)
        if rs:
            score += 20; ev.append(F('rv_offtrack', t=rs[0][0], v=round(float(np.nanmax(np.abs(nt['XTrack'][m]))), 1)))
            A.rv['offtrack'] = rs[0][0]
    # hareket hâlinde log kesildi (güç kaybı / kart resetlenmesi)
    if A.flights and A.armed and L.duration - A.armed[-1][1] < 1.0 and L.duration - A.flights[-1][1] < 2.0 and \
            not any(i == 11 for _, i in L.events):
        v_end = float(np.nanmean(np.abs(sp[ts >= L.duration - 2]))) if len(ts) and (ts >= L.duration - 2).any() else 0.0
        if v_end > 0.5 or not len(ts):
            score += 30; ev.append(F('cr_log_cut', t=float(L.duration)))
    return score, ev


def ground_issues(A):
    """Hareket yok ama araç kuruluyken açık bir sorun var mı? (forumdaki 'araç hareket etmiyor' loglarının çoğu)
    → [(kanıt, neden, t)]. Kurulmamış tezgâh/kalibrasyon logları ve ön kontrol (PreArm) reddi sorun sayılmaz."""
    L = A.L; out = []
    if not A.armed: return out
    th = L.s('THR')
    if th.has('ThrIn') and th.has('ThrOut'):
        t = th['t']; m = armed_mask(A, t) & (np.abs(th['ThrIn']) > 30) & (np.abs(th['ThrOut']) < 3)
        rs = _runs(t, m, 0.3)                       # kısa gaz darbeleri de sayılır (pilot defalarca dener); toplam ≥2 s
        if rs and sum(b - a for a, b in rs) >= 2.0:
            out.append((F('rv_nf_no_output', t=rs[0][0], d=round(sum(b - a for a, b in rs), 1)), 'setup', rs[0][0]))
    ts, sp = speed_series(A); tt, tho = thr_series(A)
    if len(tt) and len(ts):
        v = np.interp(tt, ts, np.abs(sp)); m = armed_mask(A, tt) & (np.abs(tho) > 20) & (v < 0.15)
        rs = _runs(tt, m, 0.5)
        if rs and sum(b - a for a, b in rs) >= 2.0:
            mm = (tt >= rs[0][0]) & (tt <= rs[0][1])
            out.append((F('rv_nf_no_move', t=rs[0][0], d=round(sum(b - a for a, b in rs), 1), v=round(float(np.nanmax(np.abs(tho[mm]))))),
                        'stuck', rs[0][0]))
    # EKF failsafe kurulu durumda ≥25 s sürdü (açılıştaki kısa failsafe sayılmaz)
    fs = []; t_on = None
    for t, s, c in sorted(L.errors):
        if s != 17: continue
        if c == 1 and t_on is None: t_on = t
        elif c == 0 and t_on is not None: fs.append((t_on, t)); t_on = None
    if t_on is not None: fs.append((t_on, L.duration))
    tot = sum(max(0.0, min(b, d) - max(a, c)) for a, b in fs for c, d in A.armed)
    if tot >= 25:
        out.append((F('rv_nf_ekf', t=float(fs[0][0])), 'ekf', float(fs[0][0])))
    return out


def severity(A, score, ev):
    """Rover olay derecesi: kanıt yoksa ve yalnız tek bir sağlık uyarısı varsa küçük uyarı."""
    ks = {e['k'] for e in ev}
    if ks & {'rv_collision', 'rv_rollover', 'rv_crashchk', 'rv_runaway', 'rv_circling', 'cr_log_cut', 'rv_nf_no_output', 'rv_nf_no_move', 'rv_nf_ekf'}: return 'serious'
    bad = {k for k, h in A.health.items() if h.get('status') == 'bad'}
    if bad & {'gps', 'ekf', 'power', 'rc', 'steering', 'speed'} or len(bad) >= 2: return 'serious'
    if ks & {'rv_offtrack'} and bad: return 'serious'
    return 'minor'


# ----------------------------------------------------------------------------- kök neden
def root_cause(A):
    L = A.L; P = L.params; rv = getattr(A, 'rv', None) or {}
    kind = A.verdict.get('kind')
    end = A.flights[-1][1] if A.flights else L.duration
    ev_t = [x for x in (rv.get('collision', {}).get('t') if rv.get('collision') else None, rv.get('rollover'), rv.get('crashchk'))
            if x is not None]
    if ev_t and kind == 'crash': end = min(end, max(ev_t) + 0.5) if max(ev_t) < end else end
    win0 = max(0, end - 240) if kind == 'crash' else (A.flights[0][0] if A.flights else 0)
    cands = []
    def first(xs):
        xs = [x for x in xs if x is not None]
        return min(xs) if xs else None
    # yapılandırma: ters direksiyon / ters gaz — en başta gelir
    tsu = first([rv.get('steer_rev'), rv.get('thr_rev')])
    if tsu is None and kind in ('crash', 'incident') and any(sev >= 2 for sev, _, _ in setup_issues(P, rv.get('frame') or frame(L))):
        tsu = A.flights[0][0] if A.flights else win0          # yapılandırma hatası baştan beri var
    if tsu is not None: cands.append(('setup', max(win0, tsu)))
    # GPS / EKF
    tg = first([t for t, s, c in L.errors if s in (7, 11) and c != 0 and t >= win0] +
               [t for t, x in L.texts if 'gps' in x.lower() and ('lost' in x.lower() or 'glitch' in x.lower()) and t >= win0])
    if tg is not None: cands.append(('gps', tg))
    te = first([t for t, s, c in L.errors if s in (16, 17) and c != 0 and t >= win0] +
               [t for t, x in L.texts if t >= win0 and ('variance' in x.lower() or 'ekf failsafe' in x.lower())] +
               [t for t, _, _, r in L.modes if r == 6 and t >= win0])
    if te is not None: cands.append(('ekf', te))
    # pusula: motor girişimi / yön–rota uyuşmazlığı / mag anomaly / yaw reset
    ekf = A.health.get('ekf', {})
    tcmp = first([rv.get('yaw_mis')] +
                 [t for t, x in L.texts if win0 - 30 <= t <= end + 1 and any(k in x.lower() for k in ('mag anomaly', 'compass error', 'compass variance', 'mag inconsistent', 'yaw reset', 'emergency yaw'))] +
                 [t for t, s, c in L.errors if s == 3 and c != 0 and t >= win0])
    if any(f['k'] == 'mag_interf' for f in ekf.get('findings', [])):
        tcmp = first([tcmp, rv.get('circling'), win0])
    if tcmp is not None: cands.append(('compass', max(win0, tcmp)))
    # batarya / radyo
    tb = first([t for t, s, c in L.errors if s == 6 and c != 0 and t >= win0] +
               [t for t, x in L.texts if 'battery' in x.lower() and ('low' in x.lower() or 'critical' in x.lower()) and t >= win0])
    if tb is not None: cands.append(('battery', tb))
    trd = first([t for t, s, c in L.errors if s in (2, 5) and c != 0 and t >= win0] +
                [t for t, _, _, r in L.modes if r == 3 and t >= win0] +
                [t for t, x in L.texts if t >= win0 and 'failsafe' in x.lower() and any(k in x.lower() for k in ('throttle', 'radio', 'rc '))
                 and not any(k in x.lower() for k in (' off', 'clear', 'gcs'))])
    if trd is not None: cands.append(('radio', trd))
    # hareketsiz logda kurulum / takılma / EKF sorunu
    for c, t in rv.get('ground', []): cands.append((c, t))
    # sağlık alanı 'kötü' ama hata mesajı yok: GPS / EKF sorunu sürüş boyunca
    for dom in ('gps', 'ekf'):
        if (A.health.get(dom) or {}).get('status') == 'bad' and not any(c[0] == dom for c in cands):
            cands.append((dom, A.flights[0][0] if A.flights else win0))
    # güç kesintisi
    if any(e['k'] == 'cr_log_cut' for e in A.verdict.get('evidence', [])): cands.append(('power', end - 0.1))
    # direksiyon / dümen: doyma + dönüş takip etmiyor ya da zikzak
    stx = A.health.get('steering', {})
    sk = {f['k'] for f in stx.get('findings', [])}
    if sk & {'rv_steer_sat', 'rv_turn_err', 'rv_weave'} and stx.get('status') in ('warn', 'bad'):
        cands.append(('steering', A.flights[0][0] if A.flights else win0))
    # navigasyon: dönüp durma / rotadan sapma (pusula/GPS sorunu yoksa)
    tn = first([rv.get('circling'), rv.get('offtrack')])
    if tn is not None: cands.append(('nav', tn))
    # devrilme: elle modda sürücü, otomatik modda dönüşte fazla hız / yanal ivme (ATC_TURN_MAX_G) → kontrol/ayar
    tro = rv.get('rollover')
    if tro is not None:
        cands.append(('pilot' if int(mode_at(L, [tro])[0]) in PILOT_MODES else 'control', tro - 0.3))
    # takılma / engel: kaza denetimi ya da çarpışma
    tk = first([rv.get('crashchk'), (rv.get('collision') or {}).get('t')] + [r[0] for r in rv.get('stuck', [])[:1]])
    if tk is not None: cands.append(('stuck', tk))
    # hız denetimi (kontrolden çıkma / hız takibi kötü)
    sp_ = A.health.get('speed', {})
    if rv.get('runaway') is not None: cands.append(('control', rv['runaway']))
    elif any(f['k'] == 'rv_speed_err' for f in sp_.get('findings', [])) and sp_.get('status') == 'bad':
        cands.append(('control', A.flights[0][0] if A.flights else win0))
    # motor / ESC: gaz tavanda, hız çok düşük, çarpışma yok (bir tarafın itkisi yok; sol/sağ dengesiz)
    dr = A.health.get('drive', {})
    if any(f['k'] == 'rv_lr_imb' for f in dr.get('findings', [])):
        cands.append(('motor', A.flights[0][0] if A.flights else win0))
    # pilot: elle modda çarpışma / devrilme; havada değil ama RC anahtarıyla kapatma
    col = rv.get('collision')
    if col and col.get('mode') in PILOT_MODES:
        cands.append(('pilot', col['t'] - 0.5))
    sw = A._switch_disarm(end) if hasattr(A, '_switch_disarm') else None
    if sw is not None: cands.append(('pilot', sw['t']))
    # titreşim (kara aracında nadiren neden; yalnız EKF ile birlikte)
    v = L.s('VIBE')
    if v.has('VibeZ'):
        m = (v['t'] >= win0) & (v['t'] <= end) & (np.maximum(v['VibeZ'], v['VibeX']) > 60) & A.in_flight(v['t'])
        if m.sum() > 20 and te is not None: cands.append(('vibration', float(v['t'][np.argmax(m)])))
    cands = [c for c in cands if c[1] <= end + 2]
    if not cands:
        A.root = {'cause': 'unknown', 'chain': [], 'prevent': 'unknown', 't': end}; return
    cands.sort(key=lambda c: c[1])
    pool = [c for c in cands if c[1] >= end - 120] or cands
    names = [c[0] for c in pool]
    # Öncelikler (uzman tecrübesi, Rover forumları):
    # 1) ters bağlanmış/ayarlanmış direksiyon veya gaz her şeyin başıdır
    # 2) yön (yaw) hatası: pusula/EKF sorunu varken dönüp durma ve rotadan sapma onun sonucudur
    # 3) takılma/çarpışma: öncesinde gerçek bir neden yoksa aracın önündeki engel ya da çekiş kaybı
    # 4) EKF genelde GPS/pusulanın sonucudur
    if 'setup' in names: primary = next(c for c in pool if c[0] == 'setup')
    elif 'power' in names and not [c for c in cands if c[0] != 'power']:
        # v1.1.24 gerçek loglar: Rover logu hareket hâlinde kesildiğinde (kullanıcı bataryayı söktü/log indirdi) başka bir neden
        # varsa asıl sorun odur; güç kesintisi yalnız tek bulgu ise ana neden sayılır
        primary = next(c for c in pool if c[0] == 'power')
    else:
        pool2 = [c for c in pool if c[0] != 'power'] or [c for c in cands if c[0] != 'power'] or pool
        primary = pool2[0]
        if primary[0] == 'ekf':
            primary = next((c for c in pool2 if c[0] in ('gps', 'compass')), next((c for c in pool2 if c[0] != 'ekf'), primary))
        # pusula yalnız 'manyetik girişim' bulgusuyla geldiyse (yön–rota uyuşmazlığı/mesaj yok) direksiyon bulgusunu ezmez
        weak_cmp = tcmp is not None and rv.get('yaw_mis') is None and not any(
            win0 - 30 <= t <= end + 1 and any(k in x.lower() for k in ('mag anomaly', 'compass error', 'compass variance', 'mag inconsistent', 'yaw reset', 'emergency yaw'))
            for t, x in L.texts)
        strong = [c for c in pool2 if c[0] in ('gps', 'ekf') or (c[0] == 'compass' and not (weak_cmp and primary[0] == 'steering'))]
        if primary[0] in ('nav', 'stuck', 'control', 'steering') and strong:
            primary = strong[0]
            if primary[0] == 'ekf': primary = next((c for c in pool2 if c[0] in ('gps', 'compass')), primary)
        if primary[0] == 'compass' and weak_cmp and any(c[0] == 'steering' for c in pool2):
            primary = next(c for c in pool2 if c[0] == 'steering')
        if primary[0] == 'steering' and 'nav' in names and A.rv.get('weave') is None:
            primary = next(c for c in pool2 if c[0] == 'nav')
        if primary[0] == 'stuck' and tro is not None:
            primary = next((c for c in pool2 if c[0] in ('control', 'pilot') and abs(c[1] - tro) < 1), primary)
        if primary[0] == 'stuck' and any(c[0] == 'pilot' for c in pool2):
            primary = next(c for c in pool2 if c[0] == 'pilot')
        if primary[0] in ('nav', 'stuck') and 'steering' in names and stx.get('status') == 'bad':
            primary = next(c for c in pool2 if c[0] == 'steering')
    chain = [{'t': t, 'step': n} for n, t in cands]
    for t, num, _, rsn in L.modes:
        if cands[0][1] - 1 <= t <= end:
            from . import knowledge as K
            chain.append({'t': t, 'step': 'mode', 'mode': K.mode_name(A.vehicle, num), 'reason': rsn})
    chain.append({'t': end, 'step': 'end_' + kind})
    chain.sort(key=lambda c: c['t'])
    A.root = {'cause': primary[0], 't': primary[1], 'chain': chain, 'prevent': primary[0], 'motor': None,
              'others': [c[0] for c in cands if c[0] != primary[0]]}


# ----------------------------------------------------------------------------- parametreler
def setup_issues(P, fr):
    """Uzmanların Rover forumunda en sık bulduğu yapılandırma hataları: [(önem, anahtar, kw)]. Önem 2 = aracı yanlış sürdürür."""
    out = []
    if not P: return out
    fns = {int(v): k[5:k.index('_FUNCTION')] for k, v in P.items() if k.startswith('SERVO') and k.endswith('_FUNCTION') and v}
    has_thr = any(f in fns for f in (70, 73, 74)) or any(33 <= f <= 40 for f in fns)
    has_str = 26 in fns or (73 in fns and 74 in fns) or any(33 <= f <= 40 for f in fns) or 89 in fns
    if fns and not has_thr: out.append((2, 'rv_pa_no_thr', {'p': 'SERVOn_FUNCTION'}))
    if fns and not has_str: out.append((2, 'rv_pa_no_steer', {'p': 'SERVOn_FUNCTION'}))
    # RC giriş trimi: gaz/direksiyon kanalı ortası 1500 civarı olmalı (kalibrasyonda çubuk altta kalırsa trim=min olur → araç sürekli ileri)
    for role, mp, dflt in (('thr', 'RCMAP_THROTTLE', 3), ('str', 'RCMAP_ROLL', 1)):
        ch = int(P.get(mp, dflt) or dflt)
        tr, mn, mx = P.get(f'RC{ch}_TRIM'), P.get(f'RC{ch}_MIN'), P.get(f'RC{ch}_MAX')
        if tr is None or mn is None or mx is None or mx - mn < 200: continue
        mid = (mn + mx) / 2
        if tr < mn - 5 or tr > mx + 5:            # trim aralığın dışında: kalibrasyon bozuk (ör. 999) → araç kendi kendine gider
            out.append((2, 'rv_pa_rc_trim', {'p': f'RC{ch}_TRIM', 'v': int(tr), 'm': int(mid)}))
        elif abs(tr - mid) > 0.3 * (mx - mn):     # uçta: geri vites yok kabul edilmiş olabilir (tekne) → bilgi
            out.append((1 if role == 'thr' else 2, 'rv_pa_rc_trim', {'p': f'RC{ch}_TRIM', 'v': int(tr), 'm': int(mid)}))
    # çıkış trimi: normal (PWM) ESC'de gaz çıkışlarının trimi ortada olmalı (ileri/geri); 950 gibi değer = sürekli tek yön
    if int(P.get('MOT_PWM_TYPE', 0) or 0) == 0:
        for f in (70, 73, 74):
            n = fns.get(f)
            if not n: continue
            tr, mn, mx = P.get(f'SERVO{n}_TRIM'), P.get(f'SERVO{n}_MIN'), P.get(f'SERVO{n}_MAX')
            if tr is None or mn is None or mx is None: continue
            if tr < mn - 1 or tr > mx + 1 or (mx - mn > 200 and abs(tr - (mn + mx) / 2) > 0.35 * (mx - mn) and abs(tr - mn) > 30):
                out.append((1, 'rv_pa_servo_trim', {'p': f'SERVO{n}_TRIM', 'v': int(tr)}))
    if int(P.get('MOT_PWM_TYPE', 0) or 0) in (3, 4):
        out.append((0, 'rv_pa_pwm_brushed', {'p': 'MOT_PWM_TYPE', 'v': int(P.get('MOT_PWM_TYPE'))}))
    prx = any(P.get(k, 0) for k in ('PRX_TYPE', 'PRX1_TYPE', 'PRX2_TYPE'))
    if prx and not P.get('AVOID_ENABLE', 0) and not P.get('OA_TYPE', 0):
        out.append((1, 'rv_pa_avoid_off', {'p': 'AVOID_ENABLE'}))
    wr = P.get('WP_RADIUS')
    if wr is not None and 0 < wr < 0.3: out.append((1, 'rv_pa_wp_tiny', {'p': 'WP_RADIUS', 'v': round(wr, 2)}))
    return out


def params(A, add):
    P = A.L.params
    if not P: return
    fr = (getattr(A, 'rv', None) or {}).get('frame') or frame(A.L)
    for sev, k, kw in setup_issues(P, fr): add(sev, k, **kw)
    if P.get('FS_ACTION', 1) == 0: add(2, 'rv_pa_fs_action', p='FS_ACTION')
    if P.get('FS_THR_ENABLE', 1) == 0: add(2, 'pa_thr_fs_off', p='FS_THR_ENABLE')
    if P.get('FS_CRASH_CHECK', 0) == 0 and fr not in ('boat', 'sailboat'): add(1, 'rv_pa_crash_off', p='FS_CRASH_CHECK')
    if P.get('FS_EKF_ACTION', 1) == 0: add(1, 'pa_ekf_fs_off', p='FS_EKF_ACTION')
    cs, ct = P.get('CRUISE_SPEED'), P.get('CRUISE_THROTTLE')
    if cs is not None and ct is not None and abs(cs - 2.0) < 1e-3 and abs(ct - 50) < 1e-3:
        add(1, 'rv_pa_cruise_default', p='CRUISE_SPEED')
    if ct is not None and ct >= 95: add(1, 'rv_pa_cruise_thr_high', p='CRUISE_THROTTLE', v=round(ct))
    wr = P.get('WP_RADIUS'); trn = P.get('TURN_RADIUS')
    if wr is not None and trn is not None and trn > 0 and wr < trn * 0.5: add(1, 'rv_pa_wp_radius', p='WP_RADIUS', v=round(wr, 2), r=round(trn, 2))
    if P.get('ATC_STR_RAT_FF', None) == 0 and P.get('ATC_STR_RAT_P', 0.2) <= 0.25: add(1, 'rv_pa_str_ff', p='ATC_STR_RAT_FF')
    if P.get('ATC_SPEED_P', None) == 0 and P.get('ATC_SPEED_I', None) == 0: add(1, 'rv_pa_speed_pid', p='ATC_SPEED_P')
    if fr == 'skid' and P.get('PIVOT_TURN_ANGLE', 1) == 0 and P.get('WP_PIVOT_ANGLE', 1) == 0:
        add(0, 'rv_pa_pivot_off', p='WP_PIVOT_ANGLE')
    if P.get('MOT_SLEWRATE', 100) == 0 and fr in ('ackermann', 'skid'): add(0, 'rv_pa_slew', p='MOT_SLEWRATE')
    np_ = P.get('NAVL1_PERIOD')
    if np_ is not None and (np_ < 4 or np_ > 20): add(1, 'rv_pa_l1', p='NAVL1_PERIOD', v=round(np_, 1))
    if P.get('ARMING_RUDDER', 0) == 2 and fr in ('ackermann', 'skid'): add(0, 'rv_pa_rudder_disarm', p='ARMING_RUDDER')
    if fr in ('boat', 'sailboat') and P.get('FS_CRASH_CHECK', 0) != 0: add(1, 'rv_pa_boat_crashchk', p='FS_CRASH_CHECK')
    if P.get('GPS_TYPE', 1) and P.get('EK3_SRC1_YAW', 1) == 2 and P.get('GPS_TYPE2', 0) == 0 and P.get('GPS_AUTO_CONFIG', 1) == 1:
        add(1, 'rv_pa_gps_yaw_single', p='EK3_SRC1_YAW')
