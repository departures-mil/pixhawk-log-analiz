"""Plain-language judgements for recorded data."""
import numpy as np


def compass_status(data, source):
    error = data['residual']
    expected = np.linalg.norm(data['ref'], axis=1)
    valid = np.isfinite(error) & (expected > 0)
    signal = data['x'][np.isfinite(data['x'])]
    load_ok = len(signal) >= 30 and np.ptp(signal) > 1e-5
    status = 'VERİ YETERSİZ'
    evidence = 'GPS konumu ve ATT yönelimiyle eşleşen daha uzun bir uçuş bölümü seçin.'
    captions = ['Üç eksende ölçüm ve beklenen alan', 'Alan şiddeti', 'Kaynak değişiyor' if load_ok else 'Kaynak sabit veya eksik', 'Referans verisi yetersiz']
    if valid.sum() >= 30 and valid.mean() >= .5:
        ratio = error[valid] / expected[valid]
        high = np.mean(ratio > .30)
        status = 'BELİRGİN SAPMA' if high >= .25 else 'İNCELEYİN' if high >= .05 or ratio.max() > .6 else 'İYİ UYUM'
        idx = np.nanargmax(np.where(valid,error,np.nan))
        evidence = (f'Karşılaştırılabilen ölçümlerin %{100*high:.0f} kadarında fark, beklenen alanın %30’unu aştı. '
                    f'En büyük fark T+{data["t"][idx]:.1f} saniyede. ')
        evidence += ('Bu anı yakınlaştırıp yönelim ve diğer pusulayla karşılaştırın.' if status!='İYİ UYUM'
                     else 'Seçilen aralıkta ölçüm çoğunlukla beklenen alanla uyumlu.')
        captions[0] += ' · '+status
        captions[1] += f' · ortanca {np.median(data["norm"]):.0f} mG'
        captions[3] = f'Sapmanın en yüksek olduğu an T+{data["t"][idx]:.1f} s'
    model = data['model']
    if not load_ok:
        motor = f'{source or "Yük kaydı"} sabit veya eksik. Motor etkisi ölçülemedi. Değişen bir akım, gaz çıkışı veya devir kaydı seçin.'
    elif source.startswith('VIBE'):
        motor = 'Titreşim seçili. Motor ilişkisi için aynı zaman aralığında akım veya devir seçin.'
    elif model is None:
        motor = 'Motor ilişkisini sınamak için farklı yön ve güç seviyelerinde daha fazla eşleşen ölçüm gerekli.'
    elif model[3] < .8*model[2]:
        motor = 'Yükle ilişkili sapma görüldü. Aynı ilişkiyi başka uçuşta ve ikinci pusulada kontrol edin.'
    else:
        motor = 'Seçilen kaynakla düzeltme, kontrol bölümünde sınırlı fayda sağladı veya hatayı artırdı.'
    return status, evidence, motor, captions


DOMAINS = dict(gps='gps',vibe='vibration',fft='vibration',imu='vibration',bat='power',esc='power',
               att='control',pid='control',rcou='servo',motors='servo',sticks='rc',speed='airspeed',
               ekf='ekf',map='gps',nav='gps',rv_nav='gps',rv_drive='servo',rv_steer='servo')


def chart_status(analysis, key):
    from . import texts
    domain = DOMAINS.get(key.removeprefix('c_'))
    health = getattr(analysis,'health',{}).get(domain,{})
    if health and health.get('metrics'):
        state = {'good':'İYİ','warn':'DİKKAT','bad':'SORUN'}.get(health['status'],'İNCELEYİN')
        area = texts.T('dom_'+domain,'tr')
        findings = health.get('findings') or []
        reason = texts.render(findings[0],'tr') if findings else 'Bu sistem için kayıtlı analiz uyarısı yok.'
        return f'{state} · {area} · Tüm kayıt {health["score"]}/100. {reason}'
    if key=='c_mag':
        return 'PUSULA · Motor etkisini ve en büyük sapmanın saniyesini görmek için MagFit bölümünü açın.'
    verdict = getattr(analysis,'verdict',None)
    if verdict:
        return 'TÜM KAYIT · '+texts.T('v_'+texts.vkey(verdict),'tr')+' · Bu grafikte olay anını yakınlaştırıp önceki ölçümlerle karşılaştırın.'
    return 'VERİ YETERSİZ · Bu görünüm için doğrulanmış durum değerlendirmesi yok.'

def protection_assessment(data, source):
    """Maintenance triage for the selected compass and interval."""
    load = data['x']
    field = np.linalg.norm(data['ref'], axis=1)
    valid = np.isfinite(load) & np.isfinite(data['residual']) & (field > 0)
    insufficient = 'KARAR İÇİN VERİ YETERSİZ'
    if not source.endswith('.Curr'):
        return insufficient, 'İtki sisteminin akımını ölçen BAT kanalını seçin. Gaz, devir ve titreşim grafikleri ek ipucu verir.'
    if valid.sum() < 150 or valid.mean() < .8 or data['model'] is None:
        return insufficient, 'Geçerli akım, GPS ve yönelim içeren, dönüşlü ve farklı güç seviyelerinde kaydedilmiş bir uçuş bölümü seçin.'
    time = data['t'][valid]
    current = load[valid]
    low, high = np.percentile(current,[20,80])
    if high-low < max(1.,.1*np.percentile(abs(current),95)):
        return insufficient, 'Akım değişimi çok küçük. Doğru batarya kanalını ve akım ölçümünü kontrol edin.'
    # Independent low-to-high excursions, each plateau at least one second.
    consecutive = 0
    ready = False
    last_band = 0
    begin = time[0]
    for index,(stamp,amps) in enumerate(zip(time,current)):
        band = 1 if amps>=high else -1 if amps<=low else 0
        if index and stamp-time[index-1]>1.:
            ready = False
            last_band = 0
        if band != last_band:
            begin = stamp
            last_band = band
        if stamp-begin >= 1.:
            if band==-1:
                ready = True
            elif band==1 and ready:
                consecutive += 1
                ready = False
    if consecutive < 2:
        return insufficient, 'Seçimde iki ayrı düşükten yüksek akıma geçiş doğrulanamadı. Başka bir kayıt veya daha geniş aralık seçin.'
    _, slope, before, after = data['model']
    span = (high-low)*np.linalg.norm(slope)/np.median(field[valid])
    error = data['residual'][valid]/field[valid]
    evidence = f'{consecutive} yük artışı • {low:.1f}–{high:.1f} A • kontrol bölümünde hata {before:.0f} → {after:.0f} mG. '
    if span>=.15 and after<=.8*before and before-after>=.05*np.median(field[valid]):
        return 'KORUMA DÜZENİNİ İNCELETİN', evidence+'Önce pusula konumu ve akım kablolarının güzergâhı incelensin. Başka bir uçuşta aynı bulgu tekrarlanırsa koruma değişikliğini bakım sorumlusuyla değerlendirin.'
    if np.percentile(error,95)<.30 and span<.10:
        return 'DEĞİŞİM İÇİN BULGU YOK', evidence+'Bu pusula ve yük aralığında koruma değişikliği gerektiren bir belirti görülmedi.'
    return 'NEDENİ DOĞRULAYIN', evidence+'Sapma ile motor yükü arasındaki bağ kesinleşmedi. İkinci pusulayı, yönelim kaydını ve kalibrasyonu karşılaştırın.'
