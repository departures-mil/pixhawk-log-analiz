"""Passive DataFlash diagnosis. All vectors in body axes, mG."""
import numpy as np
from .compass_selection import active_compass
from . import magfit_bank


def instances(log, base):
    indexed = sorted(k for k in log.msgs if k.startswith(base+'['))
    if log.s(base) and all(log.s(base) is not log.s(key) for key in indexed):
        indexed.append(base)
    return indexed


def sources(log):
    return list(dict.fromkeys(_source_aliases(log).values()))


def _source_aliases(log):
    aliases, seen = {}, {}
    for base, fields in [('BAT',['Curr']), ('CURR',['Curr']), ('CTUN',['ThO','ThrOut']),
            ('RPM',['rpm1','rpm2','RPM1','RPM2','RPM','Rpm','rpm']), ('ESC',['RPM','Curr']),
            ('VIBE',['VibeX','VibeY','VibeZ'])]:
        for key in dict.fromkeys([*instances(log, base), base]):
            series = log.s(key)
            for field in fields:
                if field in series:
                    name = f'{key}.{field}'
                    aliases[name] = seen.setdefault((id(series), field), name)
    return aliases


def sample(s, key, t, gap=.45):
    if not t.size or not s.has(key) or len(s[key]) != len(s.t):
        return np.full(t.shape, np.nan)
    finite = np.flatnonzero(np.isfinite(s.t))
    if not finite.size:
        return np.full(t.shape, np.nan)
    order = finite[np.argsort(s.t[finite], kind='stable')]
    a = s.t[order]
    j = np.searchsorted(a,t).clip(0,len(a)-1)
    i = np.maximum(0,j-1)
    k = np.where(abs(t-a[i]) < abs(t-a[j]),i,j)
    return np.where(abs(t-a[k]) <= gap,s[key][order[k]],np.nan)


def reference(log,t):
    from .magfit_earth import field_ned
    gps = log.s('GPS')
    lat,lon,status = [sample(gps,k,t,1.) for k in ('Lat','Lng','Status')]
    valid = (status>=3)&(abs(lat)<90)&(abs(lon)<180)&((lat!=0)|(lon!=0))
    if not valid.any():
        raise ValueError('Seçimde geçerli GPS konumu yok.')
    n,e,d = field_ned(np.median(lat[valid]),np.median(lon[valid]))
    r,p,y = [np.deg2rad(sample(log.s('ATT'),k,t,.18)) for k in ('Roll','Pitch','Yaw')]
    a = n*np.cos(y)+e*np.sin(y)
    b = e*np.cos(y)-n*np.sin(y)
    c = a*np.sin(p)+d*np.cos(p)
    field = np.column_stack((a*np.cos(p)-d*np.sin(p),b*np.cos(r)+c*np.sin(r),c*np.cos(r)-b*np.sin(r)))
    field[~valid] = np.nan
    if not np.isfinite(field).any():
        raise ValueError('GPS ve ATT zamanları örtüşmüyor veya ATT eksik.')
    return field,y


MIN_MATCHES = 150


def fit(x, err, yaw):
    message, model, _ = _fit(x, err, yaw)
    return message, model


def _fit(x, err, yaw):
    # Compare constant offset against offset + load on later, unseen samples.
    mask = np.isfinite(x)&np.isfinite(err).all(axis=1)
    x,err,yaw = x[mask],err[mask],yaw[mask]
    split = len(x)*2//3
    if len(x) < MIN_MATCHES:
        return 'Farklı yönlerde daha uzun kayıt gerekli.', None, 'too_few_matches'
    if len(np.unique(np.floor(np.rad2deg(yaw)%360/45))) < 6:
        return 'Farklı yönlerde daha uzun kayıt gerekli.', None, 'heading_coverage'
    train,test = x[:split],x[split:]
    lo,hi = np.percentile(train,[10,90])
    if hi-lo<1e-5 or np.ptp(np.percentile(test,[10,90]))<.15*(hi-lo):
        return 'İki bölümde de kaynak değerinin değişmesi gerekli.', None, 'variation_between_sections'
    z = (x-lo)/(hi-lo)
    X = np.column_stack((np.ones(split),z[:split]))
    weights = np.ones(split)
    for _ in range(5):
        w = np.sqrt(weights[:,None])
        coef = np.linalg.lstsq(X*w,err[:split]*w,rcond=None)[0]
        dist = np.linalg.norm(err[:split]-X@coef,axis=1)
        weights = np.minimum(1,1.5*np.median(dist).clip(.01)/dist.clip(.01))
    base = np.median(err[:split],axis=0)
    def score(v):
        return np.median(np.linalg.norm(v,axis=1))
    before = score(err[split:]-base)
    after = score(err[split:]-coef[0]-z[split:,None]*coef[1])
    msg = ('Kaynaklı model hatayı azalttı.' if after<before else 'Kaynaklı model iyileşme sağlamadı.')
    return (f'{msg} Son üçte birde medyan vektör hatası  {before:.1f} → {after:.1f} mG. '
            f'İlk bölümde {lo:.2f} → {hi:.2f} arası tahmini değişim {np.linalg.norm(coef[1]):.1f} mG.',
            (coef[0]-coef[1]*lo/(hi-lo),coef[1]/(hi-lo),before,after), None)


def analyze(log,mag,source,start,end,*,activity=None,source_notes=True,allow_sparse=False):
    s = log.s(mag)
    if not all(('Mag'+a in s if allow_sparse else s.has('Mag'+a)) for a in 'XYZ'):
        raise ValueError('Üç eksenli MAG kaydı bulunamadı. DataFlash BIN seçin.')
    use = (s.t>=start)&(s.t<=end)
    xyz = np.column_stack([s['Mag'+a] for a in 'XYZ']).astype(float)
    ok = use & np.isfinite(xyz).all(axis=1)&(np.linalg.norm(xyz,axis=1)>0)
    if s.has('Health'):
        ok &= s['Health']==1
    if ok.sum()<10 and not allow_sparse:
        raise ValueError('Bu aralıkta en az 10 geçerli MAG örneği gerekli.')
    t,xyz = s.t[ok],xyz[ok]
    order = np.argsort(t, kind='stable')
    t, xyz = t[order], xyz[order]
    norm = np.linalg.norm(xyz,axis=1)
    notes = [f'{len(t):,} geçerli MAG örneği • {use.sum()-ok.sum()} geçersiz']
    if len(norm):
        notes[0] += f' • Alan medyanı {np.median(norm):.1f} mG'
    x = sample(log.s(source.rsplit('.',1)[0]),source.rsplit('.',1)[1],t) if source else np.full(t.shape,np.nan)
    if activity is not None:
        x[~activity[ok][order]] = np.nan
    if '[' in mag:
        selection = active_compass(log)
        if selection:
            times,values = selection
            idx = np.searchsorted(times,t,side='right')-1
            chosen = values[np.maximum(idx,0)]
            known = (idx>=0)&np.isfinite(chosen)&(chosen<255)
            if known.any():
                share = np.mean(chosen[known]==float(mag.split('[')[1][:-1]))
                notes.append(f'XKF4.PI ve XKFS.MI • Bilinen seçimlerde {mag} kullanım oranı %{share*100:.1f}.')
        else:
            notes.append('EKF pusula seçimi kayıttan doğrulanamadı.')
    ref = np.full_like(xyz,np.nan)
    model = None
    reference_error = ''
    try:
        ref,yaw = reference(log,t)
    except (ValueError,ImportError,IndexError) as exc:
        reference_error = str(exc)
        notes.append(f'Alan referansı yok. {exc}')
    residual = np.linalg.norm(xyz-ref,axis=1)
    if np.isfinite(residual).any():
        i = np.nanargmax(residual)
        notes.append(f'En büyük vektör farkı {residual[i]:.1f} mG • T+{t[i]:.2f} s • ATT ve GPS kaydını da inceleyin.')
    ix = np.isfinite(x)
    motor_fit_blocker = None
    matched = ix & np.isfinite(residual)
    if len(t) < 10:
        motor_fit_blocker = 'sparse_mag'
    elif not ix.any():
        motor_fit_blocker = 'missing_input'
    elif not np.isfinite(residual).any():
        motor_fit_blocker = 'reference'
    elif matched.sum() < MIN_MATCHES:
        motor_fit_blocker = 'too_few_matches'
    elif np.ptp(x[matched])<1e-5:
        motor_fit_blocker = 'variation'
    if motor_fit_blocker is not None:
        if source or source_notes:
            notes.append('Bu aralıkta kaynakla ilişki hesaplanamadı.')
    else:
        if np.std(norm[ix])>1e-6:
            notes.append(f'Kaynak ile alan büyüklüğü arasındaki korelasyon r = {np.corrcoef(x[ix],norm[ix])[0,1]:+.2f}.')
        if np.isfinite(residual).any():
            msg,model,motor_fit_blocker = _fit(x,ref-xyz,yaw)
            notes.append(msg)
    if source_notes:
        if source.endswith('.Curr') and model is not None and model[3]<model[2]:
            notes.append('Önce kablo güzergâhını ve pusula konumunu kontrol edin. Akım ilişkisini başka logda doğrulayın.')
        elif source.startswith('VIBE'):
            notes.append('Titreşimle eşzamanlılık için montajı ve RPM kaydını karşılaştırın.')
        else:
            notes.append('Diğer pusulayı, BAT.Curr ve varsa RPM kaydını aynı aralıkta karşılaştırın.')
    preview = np.full_like(residual,np.nan)
    if model is not None:
        good = np.flatnonzero(np.isfinite(residual)&np.isfinite(x))
        test = good[len(good)*2//3:]
        preview[test] = np.linalg.norm(ref[test]-xyz[test]-model[0]-x[test,None]*model[1],axis=1)
    return dict(preview=preview,t=t,xyz=xyz,norm=norm,x=x,ref=ref,residual=residual,
                model=model,notes=notes,motor_fit_blocker=motor_fit_blocker,
                reference_error=reference_error, matched_samples=int(matched.sum()))

AUTO_SOURCE = 'Otomatik'
SYSTEMS = {'auto': 'Otomatik', 'electric': 'Elektrikli', 'gas': 'Benzinli itici',
           'hybrid': 'Hibrit VTOL', 'unknown': 'Belirlenemedi'}
NO_MAPPING = 'disabled'


def source_kind(key):
    family = key.partition('.')[0].partition('[')[0]
    if family == 'ESC' and key.endswith('.Curr'):
        return 'esc_current'
    return {'BAT': 'current', 'CURR': 'current', 'RPM': 'rpm', 'ESC': 'rpm',
            'CTUN': 'command', 'VIBE': 'vibration'}.get(family, '')


def _electric_outputs(log, available):
    from .motorguide import esc_field
    motors = {*range(33, 41), *range(82, 86)}
    return [esc_field(ch) for ch in range(1, 33)
            if log.params.get(f'SERVO{ch}_FUNCTION') in motors and esc_field(ch) in available]


def propulsion_system(log, selected, info, electric_outputs):
    from .profiles import Q_MODES

    if selected in ('electric', 'gas', 'hybrid'):
        return selected, 'Bu log için MagFit seçimi'
    power = info.get('power')
    if info.get('power_confirmed') == power and power in ('electric', 'gas', 'hybrid'):
        return power, 'Uçuş bilgileri formunda seçilen motor tipi'
    ice, vtol = (log.params.get(k) for k in ('ICE_ENABLE', 'Q_ENABLE'))
    if ice == 1 and vtol in (1, 2):
        return 'hybrid', f'ICE_ENABLE=1 ve Q_ENABLE={vtol:g}'
    q_seen = log.vehicle == 'Plane' and any(number in Q_MODES for _, number, _, _ in log.modes)
    if ice == 1 and (vtol == 0 or vtol is None) and not q_seen and not electric_outputs:
        return 'gas', 'ICE_ENABLE=1, etkin VTOL kaydı bulunmadı'
    if ice == 0 and vtol not in (1, 2) and not q_seen and electric_outputs and not log.params.get('EFI_TYPE'):
        return 'electric', 'ICE_ENABLE=0 ve motor çıkışlarına eşlenmiş ESC telemetrisi'
    return 'unknown', ('İtki türünü doğrulayan uçuş bilgisi veya yeterli yapılandırma kaydı yok. '
                       'Batarya, RPM ve VTOL modu tek başına güç sistemini belirlemez. Bu log için sistemi seçin.')


def _ice_rpm(log, available):
    channel = log.params.get('ICE_RPM_CHAN')
    if log.params.get('ICE_ENABLE') != 1 or channel not in (1, 2):
        return ''
    # Older logs contain two named fields, newer logs carry a zero-based instance.
    indexed = f'RPM[{int(channel)-1}].'
    named = f'rpm{int(channel)}'
    candidates = [key for key in available if key.lower() == f'rpm.{named}'
                  or (key.startswith(indexed) and key.split('.')[1].lower() in ('rpm', named))]
    return candidates[0] if len(candidates) == 1 else ''


def _rotation_activity(log, times, keys, threshold=0):
    active = np.zeros(len(times), dtype=bool)
    if not len(times):
        return active, []
    for key in keys:
        group, field = key.split('.')
        active |= sample(log.s(group), field, times) > threshold
    # Break runs at recording gaps and ignore isolated positive readings.
    cuts = np.flatnonzero((active[1:] != active[:-1]) | (np.diff(times) > .9)) + 1
    periods = []
    for first, last in zip(np.r_[0, cuts], np.r_[cuts, len(times)]):
        if not active[first]:
            continue
        if times[last-1] - times[first] < 1:
            active[first:last] = False
        else:
            periods.append((times[first], times[last-1]))
    return active, periods


def fit_supported(data):
    model = data['model']
    if model is None or not 0 <= model[3] < .8*model[2]:
        return False
    valid = np.isfinite(data['x']) & np.isfinite(data['residual'])
    if valid.sum() < MIN_MATCHES:
        return False
    low, high = np.percentile(data['x'][valid], [20, 80])
    return high > low


def _observation(log, mag, keys, start, end):
    best = None
    for key in keys:
        candidate = analyze(log, mag, key, start, end, source_notes=False, allow_sparse=True)
        candidate['source'] = key
        valid = np.isfinite(candidate['x'])
        matched = valid & np.isfinite(candidate['residual'])
        # Prefer usable evidence, then a calculated model, then temporal coverage.
        score = (fit_supported(candidate), candidate['model'] is not None, matched.sum(), valid.sum())
        if best is None or score > best_score:
            best, best_score = candidate, score
    return compare_whole_log(log, best, start, end) if best is not None else None


def analyze_propulsion(log, mag, source, start, end, *, system='auto', info=None, mappings=None):
    """Assess the selection and, when needed, the available original recording."""
    data = _propulsion_scope(log, mag, source, start, end, system, info, mappings)
    if data['motor_assessed'] and not data['requested_missing']:
        return data
    cut = getattr(log, 'cut', None)
    original = cut.get('full') if cut else log
    if original is None:
        data['full_note'] = 'Orijinal tam kayıt açık değil. Tam .BIN kaydını açın.'
    elif original.truncated:
        data['full_note'] = 'Okuma tamamlanmadığı için orijinal kaydın tamamı değerlendirilemedi.'
    elif not np.isfinite(original.duration) or original.duration <= 0:
        data['full_note'] = 'Orijinal tam kayıt için geçerli bir süre bulunamadı.'
    elif original is not log or start > 0 or end < log.duration:
        if all('Mag'+axis in original.s(mag) for axis in 'XYZ'):
            data['full_recording'] = _propulsion_scope(
                original, mag, source, 0, original.duration, system, info, mappings)
        else:
            data['full_note'] = f'Orijinal kayıtta {mag} pusulasına ait üç eksenli veri bulunamadı.'
    return data


def _propulsion_scope(log, mag, source, start, end, system, info, mappings):
    aliases = _source_aliases(log)
    available = list(dict.fromkeys(aliases.values()))
    mappings = {role: aliases.get(key, key) for role, key in (mappings or {}).items()}
    source = aliases.get(source, source)
    electric = _electric_outputs(log, available)
    system, reason = propulsion_system(log, system, info or {}, electric)
    displayed = source if source in available else ''
    data = analyze(log, mag, '', start, end, source_notes=False, allow_sparse=True)
    offset = (getattr(log, 'cut', None) or {}).get('t0', 0)
    data.update(source='', system=system, system_reason=reason,
                evidence=[], bank_comparison=None, unassigned=[], requested_source=source,
                requested_missing=source != AUTO_SOURCE and not displayed,
                bounds=(start+offset, min(end, log.duration)+offset if log.duration > 0 else end+offset),
                time_offset=offset,
                measured_sources=[key for key in available if source_kind(key) in ('current', 'esc_current', 'rpm')])
    times = log.s(mag).t
    selected = (times >= start) & (times <= end)
    configured_ice = _ice_rpm(log, available)

    def override(role, kind):
        key = mappings.get(role)
        return key if key in available and source_kind(key) == kind else ''

    lift_rpm = override('lift_rpm', 'rpm')
    pusher = ('' if mappings.get('pusher_rpm') == NO_MAPPING else
              override('pusher_rpm', 'rpm') or configured_ice)
    shared_outputs = system == 'hybrid' and any(log.params.get(key, 0) > 0
                     for key in ('Q_TAILSIT_ENABLE', 'Q_TILT_ENABLE', 'Q_TILT_MASK'))
    lift_keys = ([lift_rpm] if lift_rpm else
                 [] if shared_outputs or mappings.get('lift_rpm') == NO_MAPPING else electric)
    current = override('lift_current', 'current')
    conflict = system == 'hybrid' and pusher in lift_keys
    if conflict:
        lift_keys = [key for key in lift_keys if key != pusher]

    def branch(label, keys, activity_keys, origin, threshold=0):
        mask, periods = _rotation_activity(log, times, activity_keys, threshold)
        visible_periods = [(max(a, start), min(b, end)) for a, b in periods if b >= start and a <= end]
        scope = ('RPM ile belirlenen dönme aralıkları' if visible_periods else
                 'Seçilen aralıkta sürekli dönme kaydı bulunamadı' if activity_keys else
                 'Etkinlik aralığı doğrulanamadı, seçilen aralık kullanıldı')
        if threshold and visible_periods:
            scope += f' (ICE_RPM_THRESH={threshold:g} dev/dk üzeri)'
        fits = []
        for key in keys:
            fit_data = analyze(log, mag, key, start, end, activity=mask if activity_keys else None,
                               source_notes=False, allow_sparse=True)
            fit_data.update(source=key, bank_comparison=None)
            if activity_keys and not visible_periods and len(fit_data['t']) >= 10:
                fit_data['motor_fit_blocker'] = 'no_rotation'
            if not activity_keys or (selected.any() and mask[selected].all()):
                compare_whole_log(log, fit_data, start, end)
            fits.append(fit_data)
        data['evidence'].append(dict(label=label, scope=scope, periods=visible_periods, fits=fits, origin=origin))

    if system in ('electric', 'hybrid'):
        branch('Elektrikli kaldırma' if system == 'hybrid' else 'Elektrikli itki',
               [key for key in [current, *lift_keys] if key], lift_keys,
               'Kullanıcı eşlemesi' if lift_rpm else 'SERVOn_FUNCTION ve karşılık gelen ESC kanalı' if lift_keys else '')
    if system in ('gas', 'hybrid'):
        threshold = (log.params.get('ICE_RPM_THRESH') or 0) if pusher == configured_ice else 0
        threshold = threshold if np.isfinite(threshold) and threshold > 0 else 0
        pusher_keys = [pusher] if pusher and not conflict else []
        branch('Benzinli itici', pusher_keys, pusher_keys,
               'Kullanıcı eşlemesi' if override('pusher_rpm', 'rpm') else 'ICE_RPM_CHAN', threshold)
    if conflict:
        data['unassigned'].append('Aynı RPM kanalı iki kola eşlendi. Her kol için ayrı kanal doğrulayın.')
    if system in ('electric', 'hybrid') and not current:
        data['unassigned'].append('Kaldırma/itki devresini ölçen BAT.Curr kanalı doğrulanmadı. Toplam akım bir motora atanamaz.')
    if system in ('electric', 'hybrid') and not lift_keys:
        data['unassigned'].append(
            'Tiltrotor/tailsitter çıkışları birden fazla uçuş evresinde kullanılabilir. Kaldırma devrini doğrulayın.'
            if shared_outputs else 'Elektrikli kolun RPM kaydı yok veya motor çıkışıyla eşleştirilemedi.')
    if system in ('gas', 'hybrid') and (not pusher or conflict):
        data['unassigned'].append('İtici RPM kaydı yok veya ICE_RPM_CHAN ile eşleştirilemedi. '
                                  'Uçuş modu ve gaz komutu RPM kanalının hangi motora ait olduğunu göstermez.')
    if system == 'gas' and any(source_kind(key) == 'current' for key in available):
        data['unassigned'].append('Batarya akımı ölçülmüş. Kayıt, yardımcı elektrik devresi ile ateşleme veya itki yükünü ayırmaya yetmiyor.')
    if system == 'hybrid':
        data['unassigned'].append('İki kol eşzamanlı çalışabilir. Kaynakla eşzamanlı sapma, nedeni tek başına ayırmaz.')
    if system in ('gas', 'hybrid') and pusher and not conflict:
        data['unassigned'].append('İtici devri dönmeyi gösterir. Yanma veya ateşleme durumu bu ölçümden doğrulanamaz.')
    fits = [fit_data for entry in data['evidence'] for fit_data in entry['fits']]
    assessed = [any(fit_supported(fit) for fit in entry['fits']) for entry in data['evidence']]
    data['motor_assessed'] = bool(assessed) and all(assessed)
    mapped = {fit['source'] for fit in fits}
    measured_kinds = ('rpm',) if system == 'gas' else ('current', 'esc_current', 'rpm')
    candidates = [key for key in data['measured_sources']
                  if key not in mapped and source_kind(key) in measured_kinds
                  and (source == AUTO_SOURCE or key == source)]
    observation = None
    if not data['motor_assessed'] or (displayed and displayed in candidates):
        observation = _observation(log, mag, candidates, start, end)
        if observation is not None:
            data['observation'] = observation
    if source == AUTO_SOURCE and not displayed and fits:
        displayed = next((fit_data['source'] for fit_data in fits if fit_supported(fit_data)),
                         fits[0]['source'])
    if source == AUTO_SOURCE and not displayed and observation is not None:
        displayed = observation['source']
    if source == AUTO_SOURCE and not displayed and system in ('electric', 'gas'):
        context = [key for key in available if source_kind(key) == 'current']
        command = next((key for key in available if source_kind(key) == 'command'), '')
        displayed = (command if system == 'gas' and command else
                     context[0] if len(context) == 1 else '')
    if displayed:
        trace = (observation if observation is not None and observation['source'] == displayed else
                 next((fit_data for fit_data in fits if fit_data['source'] == displayed), None))
        if trace is None:
            trace = analyze(log, mag, displayed, start, end, source_notes=False, allow_sparse=True)
            trace['model'] = None
            trace['preview'][:] = np.nan
            data['context'] = True
        for field in ('x', 'model', 'preview'):
            data[field] = trace[field]
        data['source'] = displayed
    return data


def analyze_selection(log, mag, source, start, end):
    data = _analyze_selection(log, mag, source, start, end)
    return compare_whole_log(log, data, start, end)


def compare_whole_log(log, data, start, end):
    data['bank_comparison'] = None
    if (data['model'] is not None and not log.truncated and not getattr(log, 'cut', None)
            and start <= 0 < log.duration <= end and np.isfinite(log.duration)):
        groups = magfit_bank.read_bank()
        source = data['source']
        vehicle = log.vehicle
        if vehicle == 'Plane' and log.params.get('Q_ENABLE') in (1, 2):
            vehicle = 'QuadPlane'
        if magfit_bank.reference_group(vehicle, source, groups) is None:
            data['notes'].append('Arşiv karşılaştırması yapılamadı. Aynı araç türü ve veri kaynağı ailesi '
                                 'için yeterli referans log kaydı yok.')
        else:
            data['bank_comparison'] = magfit_bank.compare_model(vehicle, source, data['model'], groups)
            if vehicle == 'QuadPlane' and data['bank_comparison'] is not None:
                data['notes'].append('VTOL Plane arşiv grubu kullanıldı.')
    return data


def _analyze_selection(log, mag, source, start, end, *, measured_kinds=()):
    """Choose by sensor type, overlap and usable variation, independent of anomaly size."""
    from .chart_status import protection_assessment
    if source != AUTO_SOURCE:
        data = analyze(log, mag, source, start, end)
        data['source'] = source
        return data
    times = log.s(mag).t
    times = times[(times >= start) & (times <= end)]
    ranked = []
    auto_blocker = 'missing_input'
    for key in sources(log):
        group, column = key.rsplit('.',1)
        kind = source_kind(key)
        if kind == 'vibration' or (measured_kinds and kind not in measured_kinds) or not len(times):
            continue
        values = sample(log.s(group),column,times)
        valid = values[np.isfinite(values)]
        if len(valid) < 30:
            if auto_blocker == 'missing_input':
                auto_blocker = 'auto_sparse'
            continue
        low, high = np.percentile(valid,[5,95])
        minimum = 1. if kind in ('current', 'rpm') else .01
        if high-low < minimum:
            auto_blocker = 'variation'
            continue
        priority = {'current': 0, 'rpm': 1}.get(kind, 2)
        ranked.append((priority,-len(valid),key))
    fallback = None
    for priority, _, key in sorted(ranked):
        data = analyze(log, mag, key, start, end, source_notes=not measured_kinds)
        data['source'] = key
        if priority == 0 and not measured_kinds:
            # Exclude ground/disarmed periods from the maintenance decision when logged.
            boundaries = sorted((float(t),bool(state)) for t,state in log.arm)
            boundaries = [item for i,item in enumerate(boundaries) if i == 0 or item[1] != boundaries[i-1][1]]
            periods = [(max(start,t),min(end,boundaries[i+1][0] if i+1<len(boundaries) else end))
                       for i,(t,state) in enumerate(boundaries) if state]
            for a,b in sorted(periods,key=lambda v:v[1]-v[0],reverse=True):
                if b-a < 60:
                    continue
                try:
                    segment = analyze(log,mag,key,a,b)
                except ValueError:
                    continue
                decision = protection_assessment(segment,key)
                if decision[0] != 'KARAR İÇİN VERİ YETERSİZ':
                    data['decision'] = (decision[0],f'T+{a:.0f}–{b:.0f} s • '+decision[1])
                    return data
            if not boundaries and protection_assessment(data,key)[0] != 'KARAR İÇİN VERİ YETERSİZ':
                return data
            if boundaries:
                data['decision'] = ('KARAR İÇİN VERİ YETERSİZ','')
        if fallback is None or (fallback['model'] is None and data['model'] is not None):
            fallback = data
    if fallback is not None:
        return fallback
    data = analyze(log,mag,'',start,end)
    data['source'] = ''
    data['motor_fit_blocker'] = auto_blocker
    return data
