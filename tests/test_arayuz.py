"""Gerçek pencere (offscreen): üst çubuk sırası, tam ekran, ayarlar sırası (iletişim EN SONDA), klasik şema, dil/RTL."""
from PySide6.QtCore import Qt


def test_starts_fullscreen(win):
    assert win.isFullScreen()
    win.toggle_half(); assert win.half and not win.isFullScreen()
    win.toggle_half(); assert win.isFullScreen()


def test_topbar_order(win):
    tb = win.topbar
    al = tb.al
    ws = [al.itemAt(i).widget() for i in range(al.count()) if al.itemAt(i).widget() is not None]
    assert ws.pop(0) is tb.more
    quick = [win.q_open, win.q_telemetry, win.q_companion, win.q_info, win.q_cut, win.q_solve, win.q_rep,
             win.q_find, win.q_settings]
    assert ws[:len(quick)] == quick
    rest = ws[len(quick):]
    assert rest[0] is tb.sync_btn and rest[1] is tb.lan_btn and rest[2] is tb.upd_btn and rest[3] is tb.theme_btn
    assert rest[4].property('fc') == 'lang-switch'
    wc = rest[-1]
    names = [b.property('fcWin') for b in wc.findChildren(type(tb.b_min))]
    assert names == ['minimize', 'half', 'fullscreen', 'close']


def test_narrow_and_paired_titlebar_keeps_window_controls(win, qapp, monkeypatch):
    from PySide6.QtTest import QTest
    from app.core import mpreview

    bar = win.topbar
    page = win.pages['mp_companion']
    monkeypatch.setattr(page, 'scan', lambda: None)
    monkeypatch.setattr(page, 'following', page.following)
    monkeypatch.setattr(page, 'arrange_on_match', page.arrange_on_match)
    monkeypatch.setattr(mpreview, 'arrange', lambda *args: True)
    try:
        win.showNormal()
        controls = (bar.more, win.q_find, win.q_settings, bar.upd_btn, bar.b_min, bar.b_full, bar.b_close)
        for width in (620, 320):
            win.resize(width, 580)
            qapp.processEvents()
            assert bar.width() == width
            for button in controls:
                assert button.isVisible()
                assert bar.rect().contains(button.mapTo(bar, button.rect().topLeft()))
                assert bar.rect().contains(button.mapTo(bar, button.rect().bottomRight()))
        assert bar.b_half.isHidden() and win.q_open.isHidden()
        assert bar.b_min.x() < bar.b_full.x() < bar.b_close.x()
        bar._fill_more_menu()
        actions = {a.text(): a for a in bar.more_menu.actions()}
        assert bar.sync_btn.toolTip() in actions and bar.lan_btn.toolTip() in actions
        assert any(a.menu() and len(a.menu().actions()) == 3 for a in actions.values())
        actions[win.q_companion.toolTip()].trigger()
        assert win.stack.currentWidget() is win.pages['mp_companion']
        win.q_settings.click()
        assert win.stack.currentWidget() is win.pages['settings']
        win.q_find.click()
        assert win.find_panel.isVisible()
        win.find_panel.close()
        calls = []
        monkeypatch.setattr(bar.ctl, 'run', lambda **kw: calls.append(kw))
        bar.upd_btn.click()
        assert calls == [{'refresh': True}]
        bar.b_min.click()
        assert win.isMinimized()
        win.showNormal()
        qapp.processEvents()

        QTest.mouseDClick(bar, Qt.LeftButton, pos=bar.title.geometry().center())
        qapp.processEvents()
        assert win.isFullScreen()
        # Paired layout stays compact on a screen wide enough for the entire toolbar.
        win.showNormal()
        win.resize(1600, 800)
        qapp.processEvents()
        assert win.q_open.isVisible() and bar.lang_btns['tr'].isVisible()
        monkeypatch.setattr(page, 'hwnd', 1)
        page.side_by_side()
        qapp.processEvents()
        assert win.q_open.isHidden() and all(b.isVisible() for b in controls)
        QTest.mouseClick(bar.b_full, Qt.LeftButton)
        qapp.processEvents()
        assert win.isFullScreen() and not bar.paired
    finally:
        page.timer.stop()
        win.goto('analysis')
        win.start()


def test_settings_contact_last_and_core_cards(win):
    from PySide6.QtWidgets import QScrollArea, QFrame
    sa = win.pages['settings'].findChild(QScrollArea)
    lay = sa.widget().layout()
    ws = [lay.itemAt(i).widget() for i in range(lay.count()) if lay.itemAt(i).widget() is not None]
    keys = [w.property('fcCard') for w in ws if isinstance(w, QFrame) and w.property('fcCard')]
    assert keys[0] == 'look'
    for k in ('usage', 'crash', 'about'):
        assert k in keys, keys
    assert keys[-1] == 'contact' and ws[-1].property('fcCard') == 'contact'      # Admin ile iletişim EN SONDA


def test_toolbar_buttons_can_be_removed_and_restored(win, qapp):
    from PySide6.QtTest import QTest
    from app.core.settings import Settings

    win.goto('settings')
    bar = win.topbar
    checks = win.pages['settings'].toolbar_checks
    assert checks.keys() == bar.buttons.keys()
    try:
        bar.set_paired(True)
        for key, checkbox in checks.items():
            assert checkbox.text()
            checkbox.setChecked(False)
            assert not bar.is_enabled_in_toolbar(key)
            assert bar.buttons[key].isHidden()
        assert set(Settings()['toolbar_hidden']) == checks.keys()
        bar._fill_more_menu()
        assert bar.more_menu.isEmpty()
        win.goto('analysis')
        QTest.keyClick(win, Qt.Key_Comma, Qt.ControlModifier)
        assert win.stack.currentWidget() is win.pages['settings']
        for checkbox in checks.values():
            checkbox.setChecked(True)
        qapp.processEvents()
        assert Settings()['toolbar_hidden'] == []
        assert all(bar.buttons[key].isVisible() for key in ('settings', 'update', 'minimize', 'fullscreen', 'close'))
    finally:
        for checkbox in checks.values():
            checkbox.setChecked(True)
        bar.set_paired(False)
        win.goto('analysis')


def test_klasik_scheme_is_old_look(win):
    from fccore import style
    assert 'klasik' in style.schemes() and style.schemes()[0] == 'falcon'
    assert style.scheme() == 'falcon'                       # varsayılan
    style.set_scheme('klasik')
    assert style.tok('bg').lower() == '#0f172a' and style.tok('sidebar-bg').lower() == '#0b1222'
    style.set_scheme('falcon')


def test_appearance_selection_persists_and_recolors(win, qapp, tmp_path):
    from PySide6.QtWidgets import QDialog
    from fccore import storage, style
    from fccore.scheme_picker import SchemePicker

    original = storage.path()
    dialog = QDialog(win)
    dialog.resize(100, 100)
    try:
        storage.use(str(tmp_path))
        style.apply()
        picker = win.pages['settings'].findChild(SchemePicker)
        schemes = {b.sid: b for b in picker.btns}
        assert schemes['falcon'].isChecked() and style.theme() == 'dark'
        dialog.show()
        qapp.processEvents()
        surfaces = (win.topbar, win.root, dialog)
        before = [w.grab().toImage() for w in surfaces]
        schemes['klasik'].click()
        assert schemes['klasik'].isChecked()
        assert all(w.grab().toImage() != old for w, old in zip(surfaces, before))
        style.set_theme('light')
        storage.use(str(tmp_path))
        style.apply()
        assert style.scheme() == 'klasik' and style.theme() == 'light'
        assert schemes['klasik'].isChecked()
        schemes['falcon'].click()
        assert storage.get('scheme') == 'falcon'
    finally:
        dialog.close()
        storage.use(original)
        style.apply()


def test_language_switch_rtl_and_rebuild(win, qapp):
    from fccore import i18n
    i18n.set('ar'); qapp.processEvents()
    assert qapp.layoutDirection() == Qt.RightToLeft
    assert win.settings['lang'] == 'ar' and 'التحليل' in win.nav_btns[0].text()
    i18n.set('en'); qapp.processEvents()
    assert qapp.layoutDirection() == Qt.LeftToRight and 'Analysis' in win.nav_btns[0].text()
    i18n.set('tr'); qapp.processEvents()
    assert 'Analiz' in win.nav_btns[0].text()


def test_light_theme_recolors_old_html(win, qapp):
    from fccore import style
    from app.ui import kabuk
    style.set_theme('light')
    assert '#0F172A' in kabuk.themed_html('<span style="color:#F8FAFC">x</span>')
    style.set_theme('dark')
    assert kabuk.themed_html('<span style="color:#F8FAFC">x</span>').count('#F8FAFC') == 1


def test_usage_counts_ai_calls(win):
    from fccore import usage
    before = usage.data()['c'].get('ai.gemini', 0)
    win.usage.add_generic('gemini', 10, 5, {})
    win.usage.add_generic('free', 1, 1, {})
    assert usage.data()['c']['ai.gemini'] == before + 1 and usage.data()['c'].get('ai.pollinations', 0) >= 1


def test_crash_report_has_trail(win, monkeypatch):
    from app.core import crash
    sent = []
    import fccore.contact as C
    monkeypatch.setattr(C, 'post_async', lambda o, use_mail=False, done=None: sent.append(o))
    crash.note('open uçuş_42.BIN')
    crash.send_core('[ui] ValueError: x  key AIzaSyABCDEFGHIJKLMNOP')
    assert sent and sent[0]['tur'] == 'cokme' and 'Son işlemler' in sent[0]['mesaj'] and 'AIza***' in sent[0]['mesaj']


def test_onboarding_offers_only_supported_ai(win):
    from fccore import onboarding
    assert set(onboarding.AI) == {'gemini', 'anthropic'}
    from app.ui import kabuk
    kabuk._on_ai(win.settings, {'provider': 'gemini', 'key': 'AIzaTEST123456789'})
    assert win.settings['gemini_key'] == 'AIzaTEST123456789' and win.settings['ai_provider'] == 'gemini'


def test_interactive_charts_modes_mp(win, qapp, tmp_path):
    """v1.1.5: grafikler etkileşimli tuvalde (Figure), mod tablosu dolu, Mission Planner sekmesi alanları gösteriyor."""
    import time
    from app.core import synth, loader, analysis
    p = str(tmp_path / 'n.BIN'); synth.generate(p, 'normal', duration=300.0)
    A = analysis.Analysis(loader.load(p)); win.A = A
    pg = win.pages['charts']; pg.on_analysis(A)
    pg.show_key('c_motors')
    for _ in range(200):
        qapp.processEvents(); time.sleep(0.02)
        if pg.view.canvas is not None or pg.view.msg.isVisible() and 'yok' in pg.view.msg.text(): break
    pg.show_key('c_alt')
    for _ in range(200):
        qapp.processEvents(); time.sleep(0.02)
        if pg.view.canvas is not None and pg.view.fig is not None: break
    assert pg.view.canvas is not None and pg.view.taxes
    assert pg.mt.rowCount() >= 1
    assert 'GPS.Alt' in pg.mp.toPlainText() or 'ATT' in pg.mp.toPlainText()
    pg.view.set_cursor(50.0); pg._mode_dbl(0, 0)
    assert win.pages['map'].mcol.count() == 2
    # v1.1.7: kaynak sekmesi log alanını ve Mission Planner yolunu gösterir; grafiğin altında kaynak şeridi var
    src = pg.src.toPlainText()
    assert 'GPS.Alt' in src and 'Review a Log' in src
    assert any('GPS.Alt' in t_.get_text() for t_ in pg.view.fig.texts)
    assert 'MODE.Mode' in pg.mt_src.text()


def _lavfi(path, dur=4, created=None):
    import subprocess
    from app.core.vidsync import ffmpeg_exe
    args = [ffmpeg_exe(), '-y', '-hide_banner', '-loglevel', 'error', '-f', 'lavfi', '-i', f'testsrc=size=320x240:rate=10:duration={dur}',
            '-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-preset', 'ultrafast']
    if created: args += ['-metadata', f'creation_time={created}']
    subprocess.run(args + [path], check=True)


def test_custom_chart_and_video_pages(win, qapp, tmp_path):
    """v1.1.8: Kendi Grafiğim (alan + formül + parametre eşiği, kayıt) ve Video ve OSD (eşleme, grafikten videoya gitme)."""
    import time
    from app.core import synth, loader, analysis, vidsync as V
    p = str(tmp_path / 'n.BIN'); synth.generate(p, 'normal', duration=300.0)
    A = analysis.Analysis(loader.load(p)); win.A = A
    cc = win.pages['custom']; cc.on_analysis(A)
    assert cc.fl.count() > 20 and cc.pl.count() > 0
    cc.set_spec({'series': [{'expr': 'ATT.Roll - ATT.DesRoll', 'panel': 1}, {'expr': 'GPS.Spd', 'panel': 2}],
                 'params': [{'name': cc.pl.item(0).data(256), 'panel': 2}]})
    cc.draw()
    for _ in range(300):
        qapp.processEvents(); time.sleep(0.02)
        if cc.view.canvas is not None and cc.st.rowCount(): break
    assert cc.view.taxes and cc.st.rowCount() == 2
    cc.name.setText('pytest'); cc._save()
    assert any(x['title'] == 'pytest' for x in win.settings['custom_charts'])
    vp = win.pages['video']; vp.on_analysis(A)
    vp.goto_log_time(10.0)  # video yokken sessiz geçer
    f = str(tmp_path / 'v.mp4'); _lavfi(f)
    vp.vids[0] = V.probe(f); vp.which.setCurrentIndex(0); vp._which(); vp._labels()
    vp.offsp.setValue(100.0)
    win.pages['charts']._clicked(102.0)
    for _ in range(100):
        qapp.processEvents(); time.sleep(0.02)
        if vp.frame is not None: break
    assert vp.frame is not None and abs(vp.vt - 2.0) < 0.3, vp.vt
    assert abs(vp.log_t() - 102.0) < 0.3
    vp.stop()


def test_msglib_search_descriptions_all_languages(win, qapp):
    """v1.1.9: log mesajları aramasında açıklamalar ve üç dildeki çeviriler de aranır (aksan duyarsız, eş anlamlılarla)."""
    import json
    from app.core import msgsearch as MS
    from app.core.paths import res
    I = MS.Index(json.load(open(res('data', 'logmsgs.json'), encoding='utf-8')))
    for q in ('titreşim', 'titresim', 'vibration', 'اهتزاز', 'VIBE.VibeX'):
        assert I.search(q) and I.search(q)[0][0] == 'VIBE', q
    r = dict(I.search('batarya gerilim'))
    assert 'BAT' in r and 'Volt' in r['BAT']['fields']
    assert I.search('gps hdop')[0][1]['fields'][0].lower() == 'hdop'
    assert not I.search('xyzzq')
    assert '<span' in MS.highlight('Titreşim seviyesi', 'titresim', str)
    pg = win.pages['msgs']; pg.q.setText('titreşim'); qapp.processEvents()
    ks = [pg.list.item(i).data(256) for i in range(pg.list.count())]
    assert ks[0] == 'VIBE' and 'VibeX' in pg.list.item(0).text()
    assert '<span' in pg.view.toHtml() or 'FDE047' in pg.view.toHtml()
    pg.q.setText('')


def test_question_bank_edit_practice_exam(win, qapp, tmp_path):
    """v1.1.10: soru bankası (öğretici + kütüphane soruları), düzenleme/gizleme/geri alma, içe/dışa aktarma, alıştırma ve sınav."""
    from app.core import qbank as QB, exam as X
    ar = win.archive
    bank = QB.load(ar)
    assert len(bank) > 400 and len({q['id'] for q in bank}) == len(bank)
    assert sum(1 for q in bank if q['origin'] == 'builtin') >= 120
    for q in bank:
        assert QB.validate(q) is None, q['id']
    assert QB.validate({'q': QB.tri(''), 'opts': [], 'ans': 0}) == 'q'
    # düzenle: yerleşik soru değişir, 'mod' işaretlenir, geri alınır
    e = dict(next(q for q in bank if q['id'] == 'e02')); e['q'] = QB.tri('Değişmiş soru')
    QB.save(ar, e)
    assert next(q for q in QB.load(ar) if q['id'] == 'e02').get('mod')
    QB.delete(ar, 'g01'); assert 'g01' not in {q['id'] for q in QB.load(ar)}
    assert next(q for q in QB.load(ar, include_hidden=True) if q['id'] == 'g01').get('hidden')
    QB.restore(ar, 'e02'); QB.restore(ar, 'g01')
    b2 = {q['id']: q for q in QB.load(ar)}
    assert 'g01' in b2 and not b2['e02'].get('mod')
    # yeni kullanıcı sorusu + dışa/içe aktarma
    u = {'id': QB.new_id(), 'topic': 'gps', 'level': 1, 'src': 'GPS.NSats',
         'q': QB.tri('Kaç uydu?'), 'opts': [QB.tri('10'), QB.tri(''), QB.tri('3')], 'ans': 0, 'exp': QB.tri('Açıklama')}
    QB.save(ar, u)
    uq = next(q for q in QB.load(ar) if q['id'] == u['id'])
    assert uq['origin'] == 'user' and len(uq['opts']) == 2
    p = str(tmp_path / 'b.pxbank'); QB.export_file(p, [uq])
    assert QB.import_file(ar, p) == (1, 0)
    it = QB.to_item(uq, 'ar')
    assert it['opts'][it['ans']] == '10' and it['bank_id'] == u['id']
    # sayfa: arama, seçim (Arapça dahil)
    pg = win.pages['qbank']; win.goto('qbank'); qapp.processEvents()
    pg.q.setText('titreşim'); qapp.processEvents()
    assert pg.rows and pg._cur() is not None and pg.view.toPlainText()
    pg.q.setText(''); qapp.processEvents()
    for q in QB.load(ar):
        if q['origin'] == 'user': QB.delete(ar, q['id'])
    # alıştırma: bankadan
    pr = win.pages['practice']; pr.start_bank(ids={'e02', 'g01', 'v01', 'c01', 'p01'}); qapp.processEvents()
    assert 1 <= len(pr.qs) <= 5 and all(x.get('bank_id') in {'e02', 'g01', 'v01', 'c01', 'p01'} for x in pr.qs)
    # sınav: bankadan, konu süzgeçli
    qs = X.bank_questions(ar, 'tr', 12, topics={'gps'})
    assert len(qs) == 12 and all(x['topic'] == 'gps' for x in qs)
