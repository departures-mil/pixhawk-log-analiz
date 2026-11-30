"""v1.1.26 arayüz metinleri (TR/EN/AR): çevrimdışı paketler kartı, bütünlük denetimi ve onarım, taşıma paketi, LAN'dan paket alma."""
U18 = {
    'pk_card': ('Çevrimdışı paketler', 'Offline packs', 'الحزم غير المتصلة'),
    'pk_card_help': ('Program önce çevrimiçi hizmetleri (yapay zekâ, çevrimiçi çeviri) kullanır; internet yoksa bu paketlerle tam '
                     'çalışır. Her paketin içinde tüm dosyaların listesi ve SHA-256 özeti tutulur; eksik ya da bozuk tek bir dosya '
                     'bile bulunup yalnız o dosya yeniden indirilir. İndirme kesilirse kaldığı yerden devam eder.',
                     'The program uses online services (AI, online translation) first; without internet it works fully with '
                     'these packs. Each pack keeps a list of all its files with SHA-256 digests; even a single missing or damaged '
                     'file is detected and only that file is downloaded again. Interrupted downloads resume where they stopped.',
                     'يستخدم البرنامج الخدمات المتصلة (الذكاء الاصطناعي، الترجمة المتصلة) أولًا، وعند انقطاع الإنترنت يعمل بالكامل '
                     'بهذه الحزم. تحتفظ كل حزمة بقائمة جميع ملفاتها مع بصمة SHA-256، فيُكتشف حتى ملف واحد مفقود أو تالف ويُعاد '
                     'تنزيل ذلك الملف وحده. ويُستأنف التنزيل المنقطع من حيث توقف.'),
    'pk_loc': ('Paket klasörü', 'Pack folder', 'مجلد الحزم'),
    'pk_loc_def': ('{p}  (varsayılan)', '{p}  (default)', '{p}  (الافتراضي)'),
    'pk_loc_change': ('Klasörü değiştir…', 'Change folder…', 'تغيير المجلد…'),
    'pk_loc_reset': ('Varsayılana dön', 'Back to default', 'العودة إلى الافتراضي'),
    'pk_loc_open': ('Klasörü aç', 'Open folder', 'فتح المجلد'),
    'pk_loc_pick': ('Paketlerin taşınacağı klasörü seçin (ör. D:\\ ya da harici disk)',
                    'Choose the folder to move the packs to (e.g. D:\\ or an external disk)',
                    'اختر المجلد الذي تُنقل إليه الحزم (مثل D:\\ أو قرص خارجي)'),
    'pk_loc_moving': ('Paketler yeni klasöre taşınıyor…', 'Moving packs to the new folder…', 'جارٍ نقل الحزم إلى المجلد الجديد…'),
    'pk_loc_done': ('Paketler taşındı ve doğrulandı: {p}', 'Packs moved and verified: {p}', 'نُقلت الحزم وتم التحقق منها: {p}'),
    'pk_auto': ('Eksik paketleri internet olduğunda arka planda kendiliğinden indir ve onar',
                'Download and repair missing packs automatically in the background when online',
                'تنزيل الحزم الناقصة وإصلاحها تلقائيًا في الخلفية عند توفر الإنترنت'),
    'pk_state': ('{n} paket kurulu · {mb} · son doğrulama: {t}', '{n} pack(s) installed · {mb} · last check: {t}',
                 '{n} حزمة مثبتة · {mb} · آخر تحقق: {t}'),
    'pk_never': ('henüz yok', 'not yet', 'لم يتم بعد'),
    'pk_verify': ('Paketleri doğrula', 'Verify packs', 'التحقق من الحزم'),
    'pk_verifying': ('Paket dosyaları SHA-256 ile doğrulanıyor…', 'Verifying pack files with SHA-256…', 'جارٍ التحقق من ملفات الحزم بـ SHA-256…'),
    'pk_repairing': ('Eksik/bozuk dosyalar onarılıyor: {n}', 'Repairing missing/damaged files: {n}', 'جارٍ إصلاح الملفات الناقصة/التالفة: {n}'),
    'pk_vres': ('{ok} dosya sağlam, {fix} dosya onarıldı, {left} sorun kaldı.', '{ok} file(s) intact, {fix} repaired, {left} problem(s) left.',
                '{ok} ملف سليم، و{fix} ملف تم إصلاحه، و{left} مشكلة متبقية.'),
    'pk_vres_off': ('İnternet yok: {n} dosya onarılamadı. Bağlantı gelince kendiliğinden onarılacak; ya da taşıma paketinden / aynı '
                    'ağdaki bilgisayardan yükleyin.',
                    'No internet: {n} file(s) could not be repaired. They will be repaired automatically when online; or load them '
                    'from a transfer package / a computer on the same network.',
                    'لا يوجد إنترنت: تعذّر إصلاح {n} ملف. سيتم إصلاحها تلقائيًا عند الاتصال، أو حمّلها من حزمة نقل / حاسوب على '
                    'الشبكة نفسها.'),
    'pk_bundle_make': ('Taşıma paketi oluştur…', 'Create transfer package…', 'إنشاء حزمة نقل…'),
    'pk_bundle_load': ('Taşıma paketinden yükle…', 'Load from transfer package…', 'التحميل من حزمة نقل…'),
    'pk_bundle_help': ('Yeni bilgisayara geçerken: kurulum + tüm çevrimdışı paketler + verileriniz (arşiv, ayarlar, antetler, çeviri '
                       'belleği) tek klasöre (USB / harici disk) yazılır. Yeni bilgisayarda klasördeki Setup çalıştırılınca her şey '
                       'internetsiz kurulur; hiçbir şey yeniden indirilmez. Gizli anahtarlar güvenlik için konmaz.',
                       'When moving to a new computer: setup + all offline packs + your data (archive, settings, letterheads, '
                       'translation memory) are written to one folder (USB / external disk). Running the Setup in that folder on the '
                       'new computer installs everything without internet; nothing is downloaded again. Secret keys are not included.',
                       'عند الانتقال إلى حاسوب جديد: يُكتب ملف التثبيت وجميع الحزم غير المتصلة وبياناتك (الأرشيف، الإعدادات، '
                       'الترويسات، ذاكرة الترجمة) في مجلد واحد (USB / قرص خارجي). وعند تشغيل ملف التثبيت على الحاسوب الجديد يُثبَّت كل '
                       'شيء دون إنترنت ولا يُعاد تنزيل أي شيء. لا تُضمَّن المفاتيح السرية.'),
    'pk_bundle_pick': ('Taşıma paketinin yazılacağı klasörü / USB sürücüsünü seçin', 'Choose the folder / USB drive for the transfer package',
                       'اختر المجلد / محرك USB لحزمة النقل'),
    'pk_bundle_src': ('Taşıma paketi klasörünü seçin (PixhawkTasima)', 'Choose the transfer package folder (PixhawkTasima)',
                      'اختر مجلد حزمة النقل (PixhawkTasima)'),
    'pk_bundle_space': ('Hedefte yeterli boş yer yok: {need} gerekli, {free} boş.', 'Not enough free space at the destination: {need} needed, {free} free.',
                        'لا توجد مساحة كافية في الوجهة: المطلوب {need} والمتاح {free}.'),
    'pk_bundle_making': ('Taşıma paketi hazırlanıyor…', 'Preparing transfer package…', 'جارٍ إعداد حزمة النقل…'),
    'pk_bundle_done': ('Taşıma paketi hazır ve doğrulandı: {p}\n{f} veri dosyası, {n} paket{s}.',
                       'Transfer package ready and verified: {p}\n{f} data file(s), {n} pack(s){s}.',
                       'حزمة النقل جاهزة وتم التحقق منها: {p}\n{f} ملف بيانات، {n} حزمة{s}.'),
    'pk_bundle_setup': (', kurulum dosyası dahil', ', setup included', '، مع ملف التثبيت'),
    'pk_bundle_nosetup': (' (internet olmadığı için kurulum dosyası eklenemedi; yeni bilgisayarda programı kurup "Taşıma paketinden yükle"yi kullanın)',
                          ' (setup could not be added without internet; install the program on the new computer and use "Load from transfer package")',
                          ' (تعذّر إضافة ملف التثبيت دون إنترنت؛ ثبّت البرنامج على الحاسوب الجديد واستخدم "التحميل من حزمة نقل")'),
    'pk_bundle_bad': ('Seçilen klasörde taşıma paketi bulunamadı (bundle.json yok).', 'No transfer package found in the selected folder (no bundle.json).',
                      'لم يتم العثور على حزمة نقل في المجلد المحدد (لا يوجد bundle.json).'),
    'pk_bundle_loading': ('Taşıma paketi doğrulanıp yükleniyor…', 'Verifying and loading transfer package…', 'جارٍ التحقق من حزمة النقل وتحميلها…'),
    'pk_bundle_loaded': ('Taşıma paketi yüklendi: {np} paket kuruldu, {a} kayıt eklendi, {u} güncellendi, {c} dosya kopyalandı.{k}',
                         'Transfer package loaded: {np} pack(s) installed, {a} record(s) added, {u} updated, {c} file(s) copied.{k}',
                         'تم تحميل حزمة النقل: ثُبّتت {np} حزمة، وأضيف {a} سجل، وحُدّث {u}، ونُسخ {c} ملف.{k}'),
    'pk_bundle_kept': ('\nBu bilgisayarda farklı olan {n} dosya korundu; taşınan kopyaları: {p}', '\n{n} file(s) that differ on this computer were kept; transferred copies: {p}',
                       '\nتم الإبقاء على {n} ملف مختلف على هذا الحاسوب؛ النسخ المنقولة: {p}'),
    'pk_bundle_restart': ('Ayarların tamamı programı yeniden açınca uygulanır.', 'All settings take effect after restarting the program.',
                          'تُطبَّق جميع الإعدادات بعد إعادة تشغيل البرنامج.'),
    'pk_lan': ('Aynı ağdaki bilgisayardan paketleri al', 'Get packs from a computer on the same network', 'جلب الحزم من حاسوب على الشبكة نفسها'),
    'pk_lan_none': ('Aynı ağda paket sunan bilgisayar bulunamadı (diğer bilgisayarda program açık olmalı, LAN kodu aynı olmalı).',
                    'No computer offering packs was found on the same network (the program must be open there with the same LAN code).',
                    'لم يُعثر على حاسوب يقدّم الحزم على الشبكة نفسها (يجب أن يكون البرنامج مفتوحًا هناك بنفس رمز الشبكة).'),
    'pk_lan_from': ('{n} bilgisayarından paketler alınıyor…', 'Getting packs from {n}…', 'جارٍ جلب الحزم من {n}…'),
    'pk_lan_done': ('Aynı ağdan {n} paket alındı ve doğrulandı.', '{n} pack(s) received from the local network and verified.',
                    'تم استلام {n} حزمة من الشبكة المحلية والتحقق منها.'),
    'pk_lan_same': ('Paketler zaten aynı ve sağlam; alınacak bir şey yok.', 'Packs are already identical and intact; nothing to get.',
                    'الحزم متطابقة وسليمة بالفعل؛ لا شيء لجلبه.'),
    'pk_cancel2': ('Durdur', 'Stop', 'إيقاف'),
    'pk_bg_dl': ('Çevrimdışı paket indiriliyor: {n}', 'Downloading offline pack: {n}', 'جارٍ تنزيل الحزمة غير المتصلة: {n}'),
    'pk_bg_done': ('Çevrimdışı paketler hazır: {n}', 'Offline packs ready: {n}', 'الحزم غير المتصلة جاهزة: {n}'),
    'pk_bg_fixed': ('Çevrimdışı paketlerde {n} eksik/bozuk dosya onarıldı.', '{n} missing/damaged file(s) in offline packs were repaired.',
                    'تم إصلاح {n} ملف ناقص/تالف في الحزم غير المتصلة.'),
    'pk_bg_disk': ('Çevrimdışı paket için yer yok: {need} gerekli, {free} boş. Ayarlar → Çevrimdışı paketler → Klasörü değiştir.',
                   'Not enough space for offline pack: {need} needed, {free} free. Settings → Offline packs → Change folder.',
                   'لا توجد مساحة للحزمة غير المتصلة: المطلوب {need} والمتاح {free}. الإعدادات ← الحزم غير المتصلة ← تغيير المجلد.'),
    'pk_title_app': ('Pixhawk Log Analiz', 'Pixhawk Log Analiz', 'Pixhawk Log Analiz'),
}
