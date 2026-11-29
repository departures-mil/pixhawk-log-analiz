"""ArduRover grafikleri (v1.1.24): direksiyon, hız/gaz, rota takibi, sürüş çıkışları + tekerlek enkoderi.
Her grafik log alanını etikette gösterir (ör. STER.DesTurnRate) ve grafik altı ders notu (LESSON) TR/EN/AR'dır.
Araç Rover değilse None döner (grafik listesinde görünmez)."""
from __future__ import annotations
import numpy as np
from . import charts as B
from . import rover as RV
from .rtexts import RT, LESSON

C = B.C
_g = B._g

RT.update({
    'c_overview_rv': ('Sürüş özeti panosu', 'Drive summary dashboard', 'لوحة ملخص السير'),
    'l_rv_thr': ('Gaz çıkışı', 'Throttle output', 'خرج الخانق'),
    'c_rv_steer': ('Direksiyon: istenen ve gerçek dönüş hızı', 'Steering: desired vs actual turn rate', 'التوجيه: معدل الدوران المطلوب والفعلي'),
    'c_rv_speed': ('Hız denetimi: istenen / gerçek hız ve gaz', 'Speed control: desired / actual speed and throttle', 'التحكم بالسرعة: السرعة المطلوبة / الفعلية والخانق'),
    'c_rv_nav': ('Rota takibi: yanal sapma, hedefe uzaklık, yön hatası', 'Path following: cross-track, distance to target, heading error', 'تتبّع المسار: الخطأ العرضي والمسافة إلى الهدف وخطأ الاتجاه'),
    'c_rv_drive': ('Sürüş çıkışları (SERVOn_FUNCTION) ve tekerlek enkoderi', 'Drive outputs (SERVOn_FUNCTION) and wheel encoders', 'مخرجات الدفع (SERVOn_FUNCTION) ومشفّرات العجلات'),
})

LESSON.update({
    'c_rv_steer': {
        'what': ('Otopilotun istediği dönüş hızı (STER.DesTurnRate) ile aracın gerçek dönüş hızı (STER.TurnRate) ve direksiyon çıkışı (STER.SteerOut, −1…+1). Direksiyon denetleyicisinin (ATC_STR_RAT_*) ne kadar iyi çalıştığını gösterir.',
                 'The turn rate the autopilot asked for (STER.DesTurnRate) versus the vehicle\'s actual turn rate (STER.TurnRate) and the steering output (STER.SteerOut, −1…+1). Shows how well the steering controller (ATC_STR_RAT_*) works.',
                 'معدل الدوران الذي طلبه الطيار الآلي (STER.DesTurnRate) مقابل معدل الدوران الفعلي (STER.TurnRate) وخرج التوجيه (STER.SteerOut، −1…+1). يبيّن جودة عمل متحكم التوجيه (ATC_STR_RAT_*).'),
        'normal': ('Gerçek eğri istenenin üstünde, gecikme kısa; düz giderken çıkış sıfır çevresinde sakin.', 'Actual follows desired with little lag; output calm around zero on straights.', 'المنحنى الفعلي يتبع المطلوب بتأخر قليل؛ والخرج هادئ حول الصفر على الخط المستقيم.'),
        'warn': ('Gerçek dönüş istenenin gerisinde, çıkış sık sık ±1\'e dayanıyor ya da düz yolda küçük zikzaklar.', 'Actual lags desired, output often at ±1, or small weaving on straights.', 'الفعلي متأخر عن المطلوب، والخرج كثيراً عند ±1، أو تعرّج بسيط على الخط المستقيم.'),
        'danger': ('İki eğri ters yönde (ters direksiyon), çıkış sürekli doygun ya da büyük salınım: araç rotayı tutamaz.', 'Curves in opposite directions (reversed steering), output permanently saturated or large oscillation: the vehicle cannot hold its path.', 'منحنيان متعاكسان (توجيه معكوس) أو خرج مشبع باستمرار أو تذبذب كبير: لا تستطيع المركبة الحفاظ على مسارها.')},
    'c_rv_speed': {
        'what': ('İstenen hız (THR.DesSpeed), gerçek hız (THR.Speed) ve gaz çıkışı (THR.ThrOut, %). CRUISE_SPEED/CRUISE_THROTTLE ve ATC_SPEED_* ayarını değerlendirirsiniz.',
                 'Desired speed (THR.DesSpeed), actual speed (THR.Speed) and throttle output (THR.ThrOut, %). Use it to judge CRUISE_SPEED/CRUISE_THROTTLE and ATC_SPEED_* tuning.',
                 'السرعة المطلوبة (THR.DesSpeed) والفعلية (THR.Speed) وخرج الخانق (THR.ThrOut، %). تُقيَّم به إعدادات CRUISE_SPEED/CRUISE_THROTTLE وATC_SPEED_*.'),
        'normal': ('Hız istenene yakın, gaz CRUISE_THROTTLE çevresinde ve tavana dayanmıyor.', 'Speed close to desired, throttle near CRUISE_THROTTLE and below the limit.', 'السرعة قريبة من المطلوبة والخانق قرب CRUISE_THROTTLE ودون الحد الأقصى.'),
        'warn': ('Hız salınıyor ya da istenenin altında kalıyor; gaz sık sık %100.', 'Speed oscillates or stays below desired; throttle often at 100%.', 'السرعة تتذبذب أو تبقى دون المطلوبة؛ والخانق كثيراً عند 100%.'),
        'danger': ('Gaz yüksek ama hız sıfır (takılma, engel, ESC), hız aniden sıfıra iner (çarpışma) ya da istenenin çok üstünde (kontrolden çıkma).', 'High throttle but zero speed (stuck, obstacle, ESC), speed suddenly drops to zero (collision) or far above desired (runaway).', 'خانق مرتفع وسرعة صفرية (تعلّق، عائق، ESC)، أو هبوط مفاجئ للسرعة إلى الصفر (اصطدام)، أو سرعة أعلى بكثير من المطلوبة (انفلات).')},
    'c_rv_nav': {
        'what': ('Görev/RTL sırasında rotadan yanal sapma (NTUN.XTrack), sıradaki noktaya uzaklık (NTUN.WpDist) ve istenen–gerçek yön farkı (NTUN.DesYaw − NTUN.Yaw). L1 navigasyon ayarının ve yön kestiriminin göstergesidir.',
                 'Cross-track error (NTUN.XTrack), distance to the next waypoint (NTUN.WpDist) and desired–actual heading difference (NTUN.DesYaw − NTUN.Yaw) during missions/RTL. Indicates L1 navigation tuning and heading estimation.',
                 'الخطأ العرضي (NTUN.XTrack) والمسافة إلى النقطة التالية (NTUN.WpDist) وفرق الاتجاه المطلوب والفعلي (NTUN.DesYaw − NTUN.Yaw) أثناء المهمة/RTL. مؤشر على ضبط ملاحة L1 وتقدير الاتجاه.'),
        'normal': ('Yanal sapma WP_RADIUS\'tan küçük, uzaklık testere dişi gibi düzenli azalıyor.', 'Cross-track below WP_RADIUS, distance decreasing in a regular saw-tooth.', 'الخطأ العرضي أقل من WP_RADIUS والمسافة تتناقص بانتظام على شكل أسنان المنشار.'),
        'warn': ('Yanal sapma sağa sola salınıyor (zikzak) ya da dönüşlerde büyüyor.', 'Cross-track swings left and right (weaving) or grows in turns.', 'الخطأ العرضي يتأرجح يميناً ويساراً (تعرّج) أو يكبر في المنعطفات.'),
        'danger': ('Uzaklık azalmıyor (dönüp durma), yön farkı sürekli büyük: pusula/EKF yön hatası ya da ters direksiyon.', 'Distance not decreasing (circling), heading error persistently large: compass/EKF heading error or reversed steering.', 'المسافة لا تتناقص (دوران مستمر) وفرق الاتجاه كبير باستمرار: خطأ اتجاه البوصلة/EKF أو توجيه معكوس.')},
    'c_rv_drive': {
        'what': ('SERVOn_FUNCTION ile eşlenmiş çıkışlar (26 direksiyon, 70 gaz, 73 sol gaz, 74 sağ gaz) µs olarak; varsa tekerlek enkoderi devri (WENC.RPM0/RPM1).',
                 'Outputs mapped by SERVOn_FUNCTION (26 steering, 70 throttle, 73 throttle left, 74 throttle right) in µs; wheel-encoder RPM (WENC.RPM0/RPM1) when fitted.',
                 'المخرجات المعيّنة عبر SERVOn_FUNCTION (26 توجيه، 70 خانق، 73 خانق أيسر، 74 خانق أيمن) بالميكروثانية؛ ودوران مشفّر العجلة (WENC.RPM0/RPM1) إن وُجد.'),
        'normal': ('Düz giderken sol ve sağ çıkış birbirine yakın; enkoder çıkışla aynı yönde.', 'Left and right outputs close on straights; encoder in the same direction as the output.', 'خرجا اليسار واليمين متقاربان على الخط المستقيم؛ والمشفّر بنفس اتجاه الخرج.'),
        'warn': ('Bir taraf sürekli daha yüksek (zayıf motor, sürtünme, palet gerginliği).', 'One side persistently higher (weak motor, drag, track tension).', 'جانب أعلى باستمرار (محرك ضعيف، احتكاك، شدّ الجنزير).'),
        'danger': ('Çıkış tavanda/tabanda kalıyor ya da enkoder ters işaretli: ESC/motor ters bağlı, enkoder pinleri ters.', 'Outputs stuck at max/min or encoder with the opposite sign: ESC/motor reversed, encoder pins swapped.', 'المخرجات عالقة عند الحد الأقصى/الأدنى أو المشفّر بإشارة معاكسة: ESC/محرك معكوس أو أطراف المشفّر مبدّلة.')},
})


def _base(ax, A, lg):
    B._style(ax, lg); B._phases(ax, A)


def _end(ax, A, lg, top=True):
    B._modes(ax, A, lg, label=top); B._crash(ax, A)
    ax.set_xlim(0, max(1.0, float(A.L.duration or 1)))


def _leg(ax, ncol=4, loc='upper left'):
    hs, ls = ax.get_legend_handles_labels()
    if hs: ax.legend(hs, ls, fontsize=5.8, loc=loc, ncol=min(ncol, len(hs)), framealpha=0.85, borderaxespad=0.3, handlelength=1.4)


def _title(ax, key, lg):
    ax.set_title(B.rt(key, lg), fontsize=9, loc='left')


def _evlines(axs, A):
    rv = getattr(A, 'rv', None) or {}
    marks = [(rv.get('collision') or {}).get('t'), rv.get('rollover'), rv.get('crashchk'), rv.get('circling'), rv.get('runaway')]
    for ax in axs:
        for t in marks:
            if t is not None: ax.axvline(t, color=C['red'], lw=0.8, ls='-.', alpha=0.8)


def chart_steer(A, lg):
    if A.vehicle != 'Rover': return None
    st = A.L.s('STER')
    if not st.has('TurnRate'): return None
    fig = B._fig(3.4)
    ax1 = fig.add_subplot(211); ax2 = fig.add_subplot(212, sharex=ax1)
    for ax in (ax1, ax2): _base(ax, A, lg)
    ax1.plot(*_g(st['t'], st['DesTurnRate']), color='#111827', lw=0.6, ls='--', label='STER.DesTurnRate')
    ax1.plot(*_g(st['t'], np.clip(st['TurnRate'], -200, 200)), color=C['blue'], lw=0.75, label='STER.TurnRate')
    ax1.set_ylabel('°/s', fontsize=7); _leg(ax1, 2)
    if st.has('SteerOut'):
        ax2.plot(*_g(st['t'], RV.steer_norm(st['SteerOut'])), color=C['orange'], lw=0.7, label='STER.SteerOut (−1…+1)')
    if st.has('SteerIn') and np.nanmax(np.abs(st['SteerIn'])) > 0:
        ax2.plot(*_g(st['t'], st['SteerIn'] / 4500.0), color=C['green'], lw=0.5, alpha=0.7, label='STER.SteerIn (RC)')
    for y in (-1, 1): ax2.axhline(y, color=C['red'], lw=0.5, ls=':')
    ax2.set_ylim(-1.15, 1.15); ax2.set_ylabel('−1…+1', fontsize=7); _leg(ax2, 2, 'lower left')
    _evlines((ax1, ax2), A); _end(ax1, A, lg, True); _end(ax2, A, lg, False)
    _title(ax1, 'c_rv_steer', lg)
    return B._png(fig)


def chart_speed(A, lg):
    if A.vehicle != 'Rover': return None
    th = A.L.s('THR'); P = A.L.params
    if not th.has('ThrOut'): return None
    fig = B._fig(3.4)
    ax1 = fig.add_subplot(211); ax2 = fig.add_subplot(212, sharex=ax1)
    for ax in (ax1, ax2): _base(ax, A, lg)
    if th.has('DesSpeed'): ax1.plot(*_g(th['t'], th['DesSpeed']), color='#111827', lw=0.6, ls='--', label='THR.DesSpeed')
    if th.has('Speed'): ax1.plot(*_g(th['t'], th['Speed']), color=C['green'], lw=0.8, label='THR.Speed')
    g = A.L.s('GPS')
    if g.has('Spd'): ax1.plot(*_g(g['t'], g['Spd']), color=C['orange'], lw=0.5, alpha=0.7, label='GPS.Spd')
    if P.get('CRUISE_SPEED'): ax1.axhline(float(P['CRUISE_SPEED']), color=C['blue'], lw=0.5, ls=':', label=f"CRUISE_SPEED={P['CRUISE_SPEED']:g}")
    ax1.set_ylabel('m/s', fontsize=7); _leg(ax1, 4, 'lower left')
    ax2.plot(*_g(th['t'], th['ThrOut']), color=C['red'], lw=0.7, label='THR.ThrOut %')
    if th.has('ThrIn') and np.nanmax(np.abs(th['ThrIn'])) > 0: ax2.plot(*_g(th['t'], th['ThrIn']), color=C['purple'], lw=0.5, alpha=0.7, label='THR.ThrIn (RC) %')
    if P.get('CRUISE_THROTTLE'): ax2.axhline(float(P['CRUISE_THROTTLE']), color=C['blue'], lw=0.5, ls=':', label=f"CRUISE_THROTTLE={P['CRUISE_THROTTLE']:g}")
    ax2.set_ylabel('%', fontsize=7); _leg(ax2, 3, 'lower left')
    _evlines((ax1, ax2), A); _end(ax1, A, lg, True); _end(ax2, A, lg, False)
    _title(ax1, 'c_rv_speed', lg)
    return B._png(fig)


def chart_nav(A, lg):
    if A.vehicle != 'Rover': return None
    nt = A.L.s('NTUN'); P = A.L.params
    if not nt.has('XTrack'): return None
    fig = B._fig(4.0)
    ax1 = fig.add_subplot(311); ax2 = fig.add_subplot(312, sharex=ax1); ax3 = fig.add_subplot(313, sharex=ax1)
    for ax in (ax1, ax2, ax3): _base(ax, A, lg)
    ax1.plot(*_g(nt['t'], nt['XTrack']), color=C['orange'], lw=0.75, label='NTUN.XTrack')
    wr = float(P.get('WP_RADIUS', 0) or 0)
    if wr:
        for y in (-wr, wr): ax1.axhline(y, color=C['blue'], lw=0.5, ls=':')
    ax1.set_ylabel('m', fontsize=7); _leg(ax1, 2)
    if nt.has('WpDist'): ax2.plot(*_g(nt['t'], nt['WpDist']), color=C['blue'], lw=0.75, label='NTUN.WpDist')
    ax2.set_ylabel('m', fontsize=7); _leg(ax2, 2)
    if nt.has('DesYaw') and nt.has('Yaw'):
        he = RV._wrap(RV._deg(nt['DesYaw']) - RV._deg(nt['Yaw']))
        ax3.plot(*_g(nt['t'], he), color=C['purple'], lw=0.6, label='NTUN.DesYaw − NTUN.Yaw')
        ax3.set_ylim(-185, 185); ax3.set_yticks([-180, -90, 0, 90, 180])
    ax3.set_ylabel('°', fontsize=7); _leg(ax3, 2)
    _evlines((ax1, ax2, ax3), A)
    for i, ax in enumerate((ax1, ax2, ax3)): _end(ax, A, lg, i == 0)
    _title(ax1, 'c_rv_nav', lg)
    return B._png(fig)


def chart_drive(A, lg):
    if A.vehicle != 'Rover': return None
    o = A.L.s('RCOU'); ch = RV.channels(A.L); w = A.L.s('WENC')
    if not o.has('C1'): return None
    hasw = w.has('RPM0') and np.nanmax(np.abs(w['RPM0'])) > 0
    fig = B._fig(3.6 if hasw else 2.6)
    ax1 = fig.add_subplot(211 if hasw else 111); _base(ax1, A, lg)
    names = {'steer': 'steer (26)', 'thr': 'throttle (70)', 'left': 'left (73)', 'right': 'right (74)', 'sail': 'sail'}
    cols = {'steer': C['orange'], 'thr': C['red'], 'left': C['blue'], 'right': C['green'], 'sail': C['purple']}
    for role, c in ch.items():
        if o.has(c): ax1.plot(*_g(o['t'], o[c]), color=cols.get(role, '#6B7280'), lw=0.7, label=f'RCOU.{c} · {names.get(role, role)}')
    ax1.set_ylabel('µs', fontsize=7); _leg(ax1, 4, 'lower left')
    axs = [ax1]
    if hasw:
        ax2 = fig.add_subplot(212, sharex=ax1); _base(ax2, A, lg); axs.append(ax2)
        for f, c in (('RPM0', C['blue']), ('RPM1', C['green'])):
            if w.has(f): ax2.plot(*_g(w['t'], w[f]), color=c, lw=0.7, label=f'WENC.{f}')
        ax2.axhline(0, color='#9CA3AF', lw=0.5); ax2.set_ylabel('RPM', fontsize=7); _leg(ax2, 2)
    _evlines(axs, A)
    for i, ax in enumerate(axs): _end(ax, A, lg, i == 0)
    _title(ax1, 'c_rv_drive', lg)
    return B._png(fig)


ALL = [('c_rv_steer', chart_steer), ('c_rv_speed', chart_speed), ('c_rv_nav', chart_nav), ('c_rv_drive', chart_drive)]
