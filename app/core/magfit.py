"""Passive DataFlash diagnosis. All vectors in body axes, mG."""
import numpy as np


def instances(log, base):
    return sorted(k for k in log.msgs if k.startswith(base+'[')) or ([base] if log.s(base) else [])


def sources(log):
    return [k+'.'+f for base, fields in [('BAT',['Curr']), ('CTUN',['ThO']),
            ('RPM',['rpm1','rpm2','RPM','Rpm']), ('VIBE',['VibeX','VibeY','VibeZ'])]
            for k in instances(log,base) for f in fields if log.s(k).has(f)]


def sample(s, key, t, gap=.45):
    if not s.has(key):
        return np.full(t.shape, np.nan)
    order = np.argsort(s.t)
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


def fit(x, err, yaw):
    # Compare constant offset against offset + load on later, unseen samples.
    mask = np.isfinite(x)&np.isfinite(err).all(axis=1)
    x,err,yaw = x[mask],err[mask],yaw[mask]
    split = len(x)*2//3
    if len(x)<150 or len(np.unique(np.floor(np.rad2deg(yaw)%360/45)))<6:
        return 'Farklı yönlerde daha uzun kayıt gerekli.',None
    train,test = x[:split],x[split:]
    lo,hi = np.percentile(train,[10,90])
    if hi-lo<1e-5 or np.ptp(np.percentile(test,[10,90]))<.15*(hi-lo):
        return 'İki bölümde de değişen yük gerekli.',None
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
    msg = ('Yük modeli hatayı azalttı.' if after<before else 'Yük modeli iyileşme sağlamadı.')
    return (f'{msg} Son üçte birde medyan vektör hatası  {before:.1f} → {after:.1f} mG. '
            f'İlk bölümde {lo:.2f} → {hi:.2f} arası tahmini değişim {np.linalg.norm(coef[1]):.1f} mG.',
            (coef[0]-coef[1]*lo/(hi-lo),coef[1]/(hi-lo),before,after))


def analyze(log,mag,source,start,end):
    s = log.s(mag)
    if not all(s.has('Mag'+a) for a in 'XYZ'):
        raise ValueError('Üç eksenli MAG kaydı bulunamadı. DataFlash BIN seçin.')
    use = (s.t>=start)&(s.t<=end)
    xyz = np.column_stack([s['Mag'+a] for a in 'XYZ']).astype(float)
    ok = use & np.isfinite(xyz).all(axis=1)&(np.linalg.norm(xyz,axis=1)>0)
    if s.has('Health'):
        ok &= s['Health']==1
    if ok.sum()<10:
        raise ValueError('Bu aralıkta en az 10 geçerli MAG örneği gerekli.')
    t,xyz = s.t[ok],xyz[ok]
    norm = np.linalg.norm(xyz,axis=1)
    notes = [f'{len(t):,} örnek • {use.sum()-ok.sum()} geçersiz • Alan medyanı {np.median(norm):.1f} mG']
    x = sample(log.s(source.rsplit('.',1)[0]),source.rsplit('.',1)[1],t) if source else np.full(t.shape,np.nan)
    if '[' in mag:
        from .charts2 import _active_compass
        selection = _active_compass(log)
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
    try:
        ref,yaw = reference(log,t)
    except (ValueError,ImportError,IndexError) as exc:
        notes.append(f'Alan referansı yok. {exc}')
    residual = np.linalg.norm(xyz-ref,axis=1)
    if np.isfinite(residual).any():
        i = np.nanargmax(residual)
        notes.append(f'En büyük vektör farkı {residual[i]:.1f} mG • T+{t[i]:.2f} s • ATT ve GPS kaydını da inceleyin.')
    ix = np.isfinite(x)
    if ix.sum()<30 or np.ptp(x[ix])<1e-5:
        notes.append('Yük kaydı eksik veya sabit. İlişki hesaplanamadı.')
    else:
        if np.std(norm[ix])>1e-6:
            notes.append(f'Kaynak ile alan büyüklüğü arasındaki korelasyon r = {np.corrcoef(x[ix],norm[ix])[0,1]:+.2f}.')
        if np.isfinite(residual).any():
            msg,model = fit(x,ref-xyz,yaw)
            notes.append(msg)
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
    return dict(preview=preview,t=t,xyz=xyz,norm=norm,x=x,ref=ref,residual=residual,model=model,notes=notes)
