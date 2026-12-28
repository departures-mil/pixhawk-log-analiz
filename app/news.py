"""Sürüm notları ("Neler yeni" + release-notes.json). Yeni sürümde EN ÜSTE eklenir; tr/en/ar zorunlu."""

NEWS = [
    {
        'v': '1.1.51',
        'tr': 'Telemetri bağlantısı düğmesinden Pixhawk’a doğrudan USB, standart telemetri (SiK) veya RFD modemle bağlanabilirsiniz. COM portunu ve seri hızı seçin. Araçtan gelen MAVLink paketlerini kaydedip kaydı analiz ekranında açabilirsiniz.',
        'en': 'Connect to Pixhawk over USB, standard telemetry (SiK), or an RFD modem from Telemetry connection. Select the serial port and baud rate, record incoming MAVLink packets, and open the recording for analysis.',
        'ar': 'يمكن الاتصال بـ Pixhawk عبر USB أو مودم SiK أو RFD من زر اتصال القياس عن بعد. اختر المنفذ التسلسلي وسرعته، ثم سجّل حزم MAVLink الواردة وافتح التسجيل للتحليل.',
    },
    {
        'v': '1.1.50',
        'tr': (
            'MagFit, seçilen aralıkta motor etkisini değerlendirmek için yeterli veri bulamazsa erişilebilen '
            'orijinal kaydın tamamını da inceler. İki aralığın sonuçları ayrı gösterilir ve grafik seçilen aralığı izler.\n\n'
            'Akım ve devir kaynağı taraması eski CURR alanlarını ve ESC akımını da kapsar. İtki koluyla eşleştirilmemiş '
            'ölçümler gözlemsel karşılaştırma olarak sunulur. MagFit, eksik MAG, GPS veya ATT verisini ve zaman '
            'bakımından eşleşen örnek sayısını belirtir.'
        ),
        'en': (
            'When the selected interval has insufficient evidence to assess motor interference, MagFit also checks '
            'the complete original recording if available. The results are shown separately, and the plot follows '
            'the selected interval.\n\nSignal discovery includes legacy CURR fields and ESC current. Measurements '
            'without a propulsion assignment are reported as observations. MagFit identifies missing MAG, GPS or ATT '
            'data and reports the number of samples that overlap in time.'
        ),
        'ar': (
            'عندما لا تكفي بيانات الفترة المحددة لتقييم تأثير المحرك، يفحص MagFit التسجيل الأصلي الكامل إذا كان متاحًا. '
            'تُعرض نتائج الفترتين بشكل منفصل، ويظل الرسم مرتبطًا بالفترة المحددة.\n\n'
            'يشمل البحث حقول CURR القديمة وتيار وحدة التحكم في سرعة المحرك. تُعرض القياسات غير المرتبطة بمنظومة دفع '
            'محددة كملاحظات. يوضح MagFit بيانات MAG أو GPS أو ATT المفقودة ويعرض عدد العينات المتزامنة.'
        ),
    },
    {
        'v': '1.1.49',
        'tr': (
            'Çevrimdışı MagFit, benzinli ve elektrikli itkiyi ayrı değerlendirir. Hibrit VTOL araçlarda '
            'elektrikli kaldırma ve benzinli ileri itki kollarını ayrı gösterir. Doğrulanmış RPM kanalları '
            'varsa sürekli dönme aralıklarını kullanır ve hangi ölçümlerin eksik olduğunu belirtir.\n\n'
            'Uygun tam loglarda modelin, uyarlamada kullanılmayan bölümde sağladığı pusula hatası azalmasını aynı '
            'araç türü ve veri kaynağı ailesindeki arşiv kayıtlarının ortancası ve çeyrekleriyle karşılaştırır.\n\n'
            'Ana pencere normal açılışta tam ekran başlar. Ayarlar > Üst şerit bölümünde her düğmeyi '
            'ayrı ayrı gizleyip geri ekleyebilirsiniz. Dar pencerede sığmayan düğmeler menüye taşınır.'
        ),
        'en': (
            'Offline MagFit handles gasoline and electric propulsion separately. For hybrid VTOL aircraft, '
            'it reports electric lift and gasoline forward propulsion separately. It uses sustained rotation '
            'periods when verified RPM channels are available and identifies missing measurements.\n\n'
            'For eligible full logs, it compares the model’s compass error reduction on data held out '
            'from fitting with the archive median and quartiles for the same vehicle type and signal family.\n\n'
            'The main window starts in fullscreen on normal launch. In Settings > Toolbar, you can hide '
            'and restore each button individually. Buttons that don’t fit in narrow windows move to a menu.'
        ),
        'ar': (
            'يحلّل MagFit دون اتصال الدفع بالبنزين والدفع الكهربائي كلًّا على حدة. وفي طائرات VTOL الهجينة، '
            'يعرض نتائج الرفع الكهربائي والدفع الأمامي بالبنزين كلًّا على حدة. ويستخدم فترات الدوران المستمر عند '
            'توفر قنوات موثّقة لسرعة الدوران ويبيّن القياسات الناقصة.\n\n'
            'في السجلات الكاملة المؤهلة، يقارن مقدار انخفاض خطأ البوصلة في جزء من البيانات خُصّص للتقييم '
            'بوسيط الأرشيف وربيعياته لنوع المركبة نفسه وعائلة الإشارات نفسها.\n\n'
            'تفتح النافذة الرئيسية بملء الشاشة عند التشغيل العادي. من الإعدادات > شريط الأدوات يمكنك إخفاء '
            'كل زر وإعادته على حدة. وتنتقل الأزرار التي لا تتّسع لها النافذة الضيقة إلى قائمة.'
        ),
    },
    {'v': '1.1.48', 'tr': '1.1.48: MagFit sonuçları sade bir dille açıklanıyor. Ayrıntıları açarak dayanakları görebilir ve grafiklerde doğrudan tepe noktasına gidebilirsiniz.', 'en': '1.1.48: MagFit results are explained in plain language. Expand the supporting evidence and jump directly to the peak in charts.', 'ar': '1.1.48: تُشرح نتائج MagFit بلغة مبسطة. يمكنك توسيع قسم الأدلة الداعمة والانتقال مباشرةً إلى نقطة الذروة في الرسوم البيانية.'},
    {'v': '1.1.47', 'tr': '1.1.47 sürümünde MagFit sonuçları üç başlık altında gösterilir.\n\n1. Pusula sapması ve tepe zamanı\nÖlçülen pusula sapması ve sapmanın en yüksek değere ulaştığı zaman gösterilir. GPS zamanı mevcutsa tepe zamanı UTC olarak gösterilir.\n\n2. Motor etkisi\nMotorların pusula ölçümleri üzerindeki etkisi gösterilir.\n\n3. Manyetik koruma kararı\nManyetik korumaya ilişkin karar gösterilir.', 'en': 'In 1.1.47, MagFit presents its results under three headings.\n\n1. Compass deviation and peak time\nShows the measured compass deviation and when it peaked. The peak time is shown in UTC when GPS time is available.\n\n2. Motor influence\nShows the effect of the motors on compass readings.\n\n3. Magnetic protection decision\nShows the decision on magnetic protection.', 'ar': 'يعرض MagFit في الإصدار 1.1.47 نتائجه تحت ثلاثة عناوين.\n\n1. انحراف البوصلة ووقت الذروة\nيعرض الانحراف المقاس للبوصلة والوقت الذي بلغ فيه أقصى قيمة. يُعرض وقت الذروة بالتوقيت العالمي المنسق (UTC) عند توفر توقيت GPS.\n\n2. تأثير المحركات\nيعرض تأثير المحركات على قراءات البوصلة.\n\n3. قرار الحماية المغناطيسية\nيعرض القرار المتعلق بالحماية المغناطيسية.'},
    {'v': '1.1.46', 'tr': 'MagFit akım, gaz ve devir kayıtlarını otomatik inceler ve pusula ile manyetik koruma sonucunu gösterir.', 'en': 'Pixhawk now automatically selects the log source for offline MagFit. Manual source selection is no longer needed.', 'ar': 'يختار Pixhawk الآن مصدر السجل تلقائيًا لـ MagFit في وضع عدم الاتصال. لم يعد اختيار المصدر يدويًا ضروريًا.'},
    {'v': '1.1.45', 'tr': 'Pixhawk Log Analiz 1.1.45\n• Manyetik koruma için bakım değerlendirmesi ve renkli pusula sapması eklendi.\n• Motor verilerinin analiz için yeterli olup olmadığı belirtiliyor.\n• Tepe değerin kaydedildiği zaman gösteriliyor.\n• Analiz sonuçlarını yorumlamak için yönlendirmeler ve grafik durum özetleri eklendi.\nBu sürüm Windows kurucusu ve uygulama içi güncellemeler üzerinden dağıtılır.', 'en': 'Pixhawk Log Analiz 1.1.45\n• Adds a magnetic protection maintenance assessment and color-coded compass deviation.\n• The app indicates whether there is enough motor data for analysis.\n• The timestamp of the peak value is displayed.\n• Added guidance for interpreting analysis results and summaries of graph status.\nThis release is distributed through the Windows installer and in-app updates.', 'ar': 'Pixhawk Log Analiz 1.1.45\n• أضيف تقييم لصيانة الحماية المغناطيسية ومؤشرات ملونة لانحراف البوصلة.\n• يوضح التطبيق ما إذا كانت بيانات المحركات كافية للتحليل.\n• يُعرض وقت تسجيل قيمة الذروة.\n• أُضيفت إرشادات لتفسير نتائج التحليل وملخصات لحالة الرسوم البيانية.\nيُوزَّع هذا الإصدار عبر مُثبّت Windows والتحديثات داخل التطبيق.'},
    {'v': '1.1.44', 'tr': 'Pixhawk Log Analiz’de çevrimdışı MagFit ile motor ve pusula verilerini karşılaştırabilir, kalibrasyon kılavuzunu izleyebilirsiniz.', 'en': 'Pixhawk Log Analiz adds offline MagFit for comparing motor and compass data, along with a calibration guide.', 'ar': 'يتيح Pixhawk Log Analiz استخدام MagFit دون اتصال بالإنترنت لمقارنة بيانات المحركات والبوصلة، ويضم دليلًا للمعايرة.'},
    {'v': '1.1.43', 'tr': 'Pusula grafiğinde EKF’nin seçtiği pusulayı manyetik alan ve batarya akımıyla aynı zaman ekseninde izleyebilirsiniz.', 'en': 'The compass chart now shows the compass selected by the EKF alongside magnetic field strength and battery current.', 'ar': 'يعرض مخطط البوصلة البوصلة التي اختارها مرشح EKF مع شدة المجال المغناطيسي وتيار البطارية.'},
    {'v': '1.1.42', 'tr': 'Yeni sürüm bulunduğunda açılışta güncelleme veya erteleme seçeneği gösterilir.', 'en': 'Choose to install or defer a new update at startup.', 'ar': 'اختر تثبيت التحديث الجديد أو تأجيله عند بدء التشغيل.'},
    {'v': '1.1.41',
     'tr': 'Log asistanında İptal ile bekleyen yanıtı durdurup hemen yeni bir soru sorabilirsiniz. Geçen süre ve başarılı yanıtlarınızdan öğrenilen tahmini kalan süre gösterilir. LM Studio yanıtı için sabit süre sınırı kaldırıldı. Model bellekten çıkarılırsa aynı istek bir kez daha denenir. Gerçek Kaza Logları tablosunda otopilot (FC) modeline göre sıralama ve arama yapabilirsiniz.',
     'en': 'In the log assistant, cancel a pending answer and ask another question immediately. Elapsed time and an estimate based on successful replies are shown. LM Studio replies have no fixed time limit. If the model is unloaded, the assistant retries once. Sort and search Real Crash Logs by flight controller (FC).',
     'ar': 'يمكنك إلغاء الرد المنتظر وطرح سؤال آخر فورًا في مساعد السجل. يظهر الوقت المنقضي وتقدير للوقت المتبقي بناءً على الردود الناجحة. أُزيل الحد الزمني لردود LM Studio وتُعاد المحاولة مرة واحدة إذا أُزيل النموذج من الذاكرة. يمكنك فرز سجلات الحوادث الحقيقية والبحث فيها حسب وحدة التحكم بالطيران (FC).'},
    {'v': '1.1.40',
     'tr': 'Üst şeride çift tıklayarak pencereyi tam ekrana alabilirsiniz. Dar ve Mission Planner ile yan yana görünümde pencere düğmeleri sağ üstte belirgin kalır. GPS durumu soruları logdan doğrudan yanıtlanır. Log asistanı LM Studio bekleme durumunu ve deneme hatalarını gösterir.',
     'en': 'Double-click the title bar to go fullscreen. Window controls stay visible in narrow and Mission Planner side-by-side layouts. GPS status questions are answered directly from the log. The log assistant shows LM Studio wait status and request errors.',
     'ar': 'انقر نقرًا مزدوجًا على شريط العنوان لعرض ملء الشاشة. تبقى أزرار النافذة ظاهرة في العرض الضيق وعند العمل بجانب Mission Planner. تتم الإجابة عن حالة GPS مباشرةً من السجل. يعرض مساعد السجل حالة انتظار LM Studio وأخطاء الطلبات.'},
    {'v': '1.1.39',
     'tr': 'Log asistanı kalkış sayısını ve her kalkışın saatini gösterir. Yeni soru Mission Planner grafiğini yeniler. LM Studio yanıtlarında kullanılan model yazılır.',
     'en': 'The log assistant shows the takeoff count and each takeoff time. New questions refresh the Mission Planner chart. LM Studio responses show the model used.',
     'ar': 'يعرض مساعد السجل عدد مرات الإقلاع ووقت كل إقلاع. يحدّث السؤال الجديد رسم Mission Planner. تعرض الإجابات اسم نموذج LM Studio المستخدم.'},
    {'v': '1.1.38',
     'tr': 'Mission Planner ile Beraber Aç sekmesi Review a Log kaydını eşleştirir ve soruya uygun eğrileri Mission Planner grafiğine ekler. PID sağlığı hedef ve gerçek değerleri gösterir. Güncelleme uygulama içinden yapılır ve doğrulanmış yerel paketler yeniden kullanılır.',
     'en': 'Open with Mission Planner follows the Review a Log file and adds the requested curves directly to its chart. PID health compares target and actual values. Updates run in the app and reuse verified local packages.',
     'ar': 'يتابع تبويب «افتح مع Mission Planner» السجل المفتوح ويضيف المنحنيات المطلوبة إلى الرسم. تقارن صحة PID القيم المطلوبة والفعلية. تجري التحديثات داخل التطبيق مع إعادة استخدام الحزم المحلية المتحقّق منها.'},
    {'v': '1.1.37', 'tr': 'Windows uygulamasında Ctrl+F ile ekrandaki kelimeleri arayabilirsiniz.', 'en': 'Use Ctrl+F to find words on the current screen in the Windows app.', 'ar': 'يمكنك البحث عن الكلمات في الشاشة الحالية لتطبيق ويندوز باستخدام Ctrl+F.'},
    {'v': "1.1.36",
     'tr': "Ayarlar menüsündeki güncelleme düğmesi artık 'Check and download if available' olarak güncellendi.",
     'en': "The update button in the Settings menu has been changed to 'Check and download if available'.",
     'ar': "تم تغيير زر التحديث في قائمة الإعدادات إلى 'Check and download if available'."},
    {'v': '1.1.35',
     'tr': 'Windows yayın akışı LM Studio GLM ile yerelden başlatılıp doğrulanabilir. Üst şeritteki Güncelle düğmesi tek tıkla yeni sürümü kontrol eder ve indirmeyi başlatır.',
     'en': 'The Windows release workflow can start locally with LM Studio GLM. The top-bar Update button checks for a new version and starts downloading in one click.',
     'ar': 'يمكن بدء نشر نسخة ويندوز محليًا عبر GLM في LM Studio. يتحقق زر التحديث في الشريط العلوي من الإصدار الجديد ويبدأ تنزيله بنقرة واحدة.'},
    {'v': '1.1.34',
     'tr': 'Log Bankası’nda normal ve olaylı uçuşları yan yana açın. Grafikler kalkışa veya seçtiğiniz mod geçişine hizalanır. Dosya adlarında uçuş sınıfı görünür ve aynı boyuttaki farklı dosyalar korunur.',
     'en': 'Compare normal and incident flights side by side in the Log Bank. Align charts on takeoff or a selected mode transition. Exported filenames show the flight outcome, and distinct same-size logs are retained.',
     'ar': 'قارن الرحلات العادية ورحلات الحوادث جنبًا إلى جنب في بنك السجلات. حاذِ الرسوم عند الإقلاع أو عند تغيير الوضع المختار. تعرض أسماء الملفات المصدّرة فئة الرحلة، وتُحفظ السجلات المختلفة المتساوية في الحجم.'},
    {'v': "1.1.33",
     'tr': "Ayarlar’daki güncelleme düğmesi artık tek tıkla denetim yapılıp varsa güncellemenin indirileceğini belirtiyor.",
     'en': "The update button in Settings now explicitly states that it checks for updates and downloads them on a single click.",
     'ar': "يشير زر التحديث في الإعدادات الآن بوضوح إلى أنه يقوم بالتحقق من التحديثات وحمّلها عند النقر مرة واحدة."},
    {'v': '1.1.32',
     'tr': 'Uçuş bilgileri formunda Tümünü temizle, cevapları ve notu tek tıkla boşaltır. Otomatik analiz, formu açık logdan yeniden doldurup analizi başlatır.',
     'en': 'In Flight Information, Clear all empties the answers and note in one click. Automatic analysis refills the form from the open log and starts analysis.',
     'ar': 'في نموذج معلومات الرحلة، يمسح زر مسح الكل الإجابات والملاحظة بنقرة واحدة. يعيد التحليل التلقائي تعبئة النموذج من السجل المفتوح ويبدأ التحليل.'},
    {'v': '1.1.31',
     'tr': 'Uçuş bilgileri formu açılan logun parametreleri ve kayıtlarıyla otomatik doldurulur. Olay Zaman Çizelgesi, ARM, ilk motor testi, kalkış, uçuş ve iniş için kanıtları, ilgili parametre değerlerini ve grafiği gösterir. Grafiklerde sürükleyerek aralık seçin. İlk kullanım yardımı ve Ayarlar’da İpuçları ve Püf Noktaları eklendi.',
     'en': 'The flight information form fills from the current log. Event Timeline shows evidence, related parameter values and charts for arming, the first motor test, takeoff, flight and landing. Drag to focus a chart range. First-use guidance and Tips and Tricks in Settings are available.',
     'ar': 'يُملأ نموذج معلومات الرحلة من السجل الحالي. يعرض الخط الزمني أدلة التسليح وأول اختبار للمحرك والإقلاع والطيران والهبوط مع المعاملات والرسوم المرتبطة. اسحب لتحديد نطاق الرسم. أضيف شرح عند أول استخدام وقسم نصائح وحيل في الإعدادات.'},
    {'v': '1.1.30',
     'tr': 'Güncelle düğmesi tek tıklamayla yeni sürümü denetler ve varsa indirmeyi başlatır. Ayarlar’daki güncelleme düğmesi de aynı şekilde çalışır.',
     'en': 'One click on Update checks for a new version and starts downloading it when available. The update button in Settings works the same way.',
     'ar': 'تتحقق نقرة واحدة على زر التحديث من وجود إصدار جديد وتبدأ تنزيله عند توفره. ويعمل زر التحديث في الإعدادات بالطريقة نفسها.'},
    {'v': '1.1.29',
     'tr': 'Yeni "Log Bankası" sayfası: herkese açık kaynaklardan (ArduPilot forumu, GitHub, Zenodo, ALFA vb.) toplanan gerçek Plane, Copter ve Rover logları; araç ve sınıfa (kırım / kırım tehlikesi / normal) göre süzülür, tek tıkla indirilip analiz edilir. Her logun yanında kaynak bağlantısı, paylaşan kişi, lisans ve uzman yorumu görünür; kendi logunuzun listelenmesini istemiyorsanız "Kaldırma talebi" düğmesi vardır. '
           'İndirme yüzde, MB, kalan MB ve hızla gösterilir; yalnız seçtiğiniz log iner. Yerel banka klasörünüz (varsayılan D:\\PixhawkLogBankasi) varsa internet olmadan da çalışır; süzgeçtekileri bir klasöre toplu kaydedebilirsiniz. README üç dilde yenilendi.',
     'en': 'New "Log Bank" page: real Plane, Copter and Rover logs collected from public sources (ArduPilot forum, GitHub, Zenodo, ALFA, etc.), filtered by vehicle and class (crash / near-crash / normal) and downloaded and analysed with one click. Each log shows its source link, who shared it, licence and expert comment; a "Request removal" button exists if you do not want your log listed. '
           'Downloads show percentage, MB, MB left and speed, and only the log you pick is downloaded. With a local bank folder (default D:\\PixhawkLogBankasi) it works without internet too, and you can save the filtered logs to a folder in bulk. The README was rewritten in three languages.',
     'ar': 'صفحة جديدة «بنك السجلات»: سجلات Plane وCopter وRover حقيقية جُمعت من مصادر عامة (منتدى ArduPilot وGitHub وZenodo وALFA وغيرها)، تُصفّى حسب المركبة والفئة (تحطم / خطر تحطم / عادي) وتُنزَّل وتُحلَّل بنقرة واحدة. يظهر لكل سجل رابط المصدر ومن شاركه والترخيص وتعليق الخبراء، وهناك زر «طلب إزالة» لمن لا يريد إدراج سجله. '
           'يعرض التنزيل النسبة والميغابايت والمتبقي والسرعة، ولا يُنزَّل إلا السجل الذي تختاره. ومع وجود مجلد بنك محلي (الافتراضي D:\\PixhawkLogBankasi) يعمل دون إنترنت، ويمكن حفظ السجلات المصفّاة دفعة واحدة في مجلد. وأُعيدت كتابة README بثلاث لغات.'},
    {'v': '1.1.28',
     'tr': 'Çevrimdışı çeviri artık bilgisayardaki bütün programlarla ORTAK: TranslateGemma (Google, havacılık yönergesi ve terim sözlüğüyle, en yüksek kalite) '
           've hızlı yedek NLLB-200, Falcon Ofis, Kitaplık, Sınav Hazırlama vb. ile aynı klasörden (D:\\ClaudeCevrimdisiPaketler\\yerel-zeka) kullanılır. '
           'Öbür programlar indirdiyse hiçbir şey yeniden inmez; başka program o an indiriyorsa Pixhawk bekler ve o indirmenin yüzdesini, MB\'ını ve hızını '
           'gösterir — aynı dosya iki kez inmez. Eksik ortak paketler internet olduğunda arka planda kendiliğinden iner. Eski NLLB-200 3.3B paketi kuruluysa '
           'yedek olarak kullanılmaya devam eder, yeniden indirilmez. TranslateGemma ekran kartıyla (Vulkan) çalışır, yoksa işlemciyle.',
     'en': 'Offline translation is now SHARED with every program on this computer: TranslateGemma (Google, with aviation instructions and the glossary, '
           'highest quality) and the fast fallback NLLB-200 are used from the same folder as Falcon Ofis, Kitaplık, Sınav Hazırlama etc. '
           '(D:\\ClaudeCevrimdisiPaketler\\yerel-zeka). If another program already downloaded them nothing is downloaded again; if another program is '
           'downloading right now, Pixhawk waits and shows that download\'s percentage, MB and speed — the same file is never downloaded twice. Missing '
           'shared packs download automatically in the background when online. An installed old NLLB-200 3.3B pack stays as a fallback and is not '
           'downloaded again. TranslateGemma uses the graphics card (Vulkan), otherwise the processor.',
     'ar': 'أصبحت الترجمة دون اتصال مشتركة بين جميع البرامج على هذا الحاسوب: يُستخدم TranslateGemma (من Google، بتوجيهات الطيران والمسرد، أعلى جودة) '
           'والبديل السريع NLLB-200 من المجلد نفسه الذي يستخدمه Falcon Ofis وKitaplık وSınav Hazırlama وغيرها (D:\\ClaudeCevrimdisiPaketler\\yerel-zeka). '
           'إذا نزّلها برنامج آخر فلا يُنزَّل شيء من جديد؛ وإذا كان برنامج آخر ينزّلها الآن ينتظر Pixhawk ويعرض نسبة ذلك التنزيل وحجمه بالميغابايت وسرعته — '
           'لا يُنزَّل الملف نفسه مرتين. تُنزَّل الحزم المشتركة الناقصة تلقائيًا في الخلفية عند توفر الإنترنت. تبقى حزمة NLLB-200 3.3B القديمة المثبتة بديلًا '
           'ولا يُعاد تنزيلها. يعمل TranslateGemma ببطاقة الرسوميات (Vulkan)، وإلا بالمعالج.'},
    {'v': '1.1.27',
     'tr': 'Çevrimdışı paketler artık bütün programlarla ortak klasörde: siz başka bir klasör seçmediyseniz NLLB-200 ve OCR paketleri sistem dışı diske (D:\\ClaudeCevrimdisiPaketler\\pixhawk) yeniden indirilmeden taşınır; kopyalanıp doğrulandıktan sonra C: sürücüsündeki eski kopya silinir. Eksik paketler eskisi gibi arka planda kendiliğinden iner, bitince sağ altta bildirim çıkar.',
     'en': 'Offline packs now live in the folder shared by all programs: unless you chose a folder yourself, the NLLB-200 and OCR packs are moved to the non-system disk (D:\\ClaudeCevrimdisiPaketler\\pixhawk) without downloading again; the old copy on C: is deleted after copying and verification. Missing packs still download automatically in the background, with a notification at the bottom right when done.',
     'ar': 'أصبحت الحزم غير المتصلة في المجلد المشترك بين جميع البرامج: ما لم تختر مجلدًا بنفسك، تُنقل حزم NLLB-200 وقراءة النصوص إلى قرص غير قرص النظام (D:\\ClaudeCevrimdisiPaketler\\pixhawk) دون إعادة تنزيلها، وتُحذف النسخة القديمة من C: بعد النسخ والتحقق. وما زالت الحزم الناقصة تُنزَّل تلقائيًا في الخلفية مع إشعار أسفل يمين الشاشة عند الانتهاء.'},
    {'v': '1.1.26',
     'tr': 'Çevrimdışı paketler kalıcı ve taşınabilir: Ayarlar → Çevrimdışı paketler kartından paket klasörünü D:\\ ya da harici diske taşıyabilirsiniz (paketler kopyalanıp doğrulanır, sonra eski kopya silinir)\n'
           'Eksik tek dosya bile kalmaz: her paketin içinde tüm dosyaların listesi ve SHA-256 özeti tutulur. Program açılışta paketleri denetler, haftada bir ayrıntılı doğrular; eksik ya da bozuk dosyayı bulup yalnız o dosyayı yeniden indirir. "Paketleri doğrula" düğmesi kaç dosyanın sağlam olduğunu ve kaçının onarıldığını gösterir\n'
           'İnternet olduğunda eksik en iyi paketler (NLLB-200 3.3B çeviri, Tesseract OCR) arka planda kendiliğinden iner; bağlantı koparsa kaldığı yerden devam eder, internet yoksa 10 dakikada bir yeniden dener. Yüzde, MB, kalan MB ve hız gösterilir; bitince sağ altta bildirim çıkar\n'
           'Yeni bilgisayara geçiş: "Taşıma paketi oluştur" kurulum dosyasını, tüm çevrimdışı paketleri ve verilerinizi (arşiv, ayarlar, antetler, çeviri belleği) tek klasöre (USB / harici disk) yazar. Yeni bilgisayarda o klasördeki Setup çalıştırılınca her şey internetsiz kurulur, hiçbir şey yeniden indirilmez. Program zaten kuruluysa "Taşıma paketinden yükle" kullanılır; mevcut veriler silinmez ve ezilmez. Gizli anahtarlar güvenlik için pakete konmaz\n'
           'Aynı ağdaki bilgisayardan paket alma: internet olmadan, aynı modem/router üzerindeki diğer bilgisayardan paketler kaldığı yerden devam ederek ve her dosya SHA-256 ile doğrulanarak alınır',
     'en': 'Offline packs are now permanent and portable: from Settings → Offline packs you can move the pack folder to D:\\ or an external disk (packs are copied and verified, then the old copy is deleted)\n'
           'Not even a single file goes missing: each pack keeps a list of all its files with SHA-256 digests. The program checks the packs at start-up and verifies them in depth weekly; a missing or damaged file is found and only that file is downloaded again. The "Verify packs" button shows how many files are intact and how many were repaired\n'
           'When online, missing best packs (NLLB-200 3.3B translation, Tesseract OCR) download automatically in the background; an interrupted download resumes where it stopped, and without internet it retries every 10 minutes. Percent, MB, remaining MB and speed are shown, with a notification at the bottom right when done\n'
           'Moving to a new computer: "Create transfer package" writes the setup file, all offline packs and your data (archive, settings, letterheads, translation memory) to one folder (USB / external disk). Running the Setup in that folder on the new computer installs everything without internet; nothing is downloaded again. If the program is already installed, use "Load from transfer package"; existing data is never deleted or overwritten. Secret keys are not included for security\n'
           'Get packs from a computer on the same network: without internet, packs are received from another computer on the same modem/router, resuming where they stopped and verifying every file with SHA-256',
     'ar': 'أصبحت الحزم غير المتصلة دائمة وقابلة للنقل: من الإعدادات ← الحزم غير المتصلة يمكنك نقل مجلد الحزم إلى D:\\ أو قرص خارجي (تُنسخ الحزم ويُتحقق منها ثم تُحذف النسخة القديمة)\n'
           'لن يبقى حتى ملف واحد ناقصًا: تحتفظ كل حزمة بقائمة جميع ملفاتها مع بصمة SHA-256. يفحص البرنامج الحزم عند بدء التشغيل ويتحقق منها بالتفصيل أسبوعيًا، فيكتشف الملف الناقص أو التالف ويعيد تنزيل ذلك الملف وحده. ويعرض زر "التحقق من الحزم" عدد الملفات السليمة وعدد ما تم إصلاحه\n'
           'عند توفر الإنترنت تُنزَّل أفضل الحزم الناقصة (ترجمة NLLB-200 3.3B، والتعرف الضوئي Tesseract OCR) تلقائيًا في الخلفية؛ ويُستأنف التنزيل المنقطع من حيث توقف، ودون إنترنت تُعاد المحاولة كل 10 دقائق. تُعرض النسبة المئوية والميغابايت والمتبقي والسرعة، مع إشعار أسفل اليمين عند الانتهاء\n'
           'الانتقال إلى حاسوب جديد: يكتب "إنشاء حزمة نقل" ملف التثبيت وجميع الحزم غير المتصلة وبياناتك (الأرشيف، الإعدادات، الترويسات، ذاكرة الترجمة) في مجلد واحد (USB / قرص خارجي). وعند تشغيل ملف التثبيت في ذلك المجلد على الحاسوب الجديد يُثبَّت كل شيء دون إنترنت ولا يُعاد تنزيل أي شيء. وإذا كان البرنامج مثبتًا يُستخدم "التحميل من حزمة نقل"؛ ولا تُحذف البيانات الموجودة ولا يُكتب فوقها. لا تُضمَّن المفاتيح السرية حفاظًا على الأمان\n'
           'جلب الحزم من حاسوب على الشبكة نفسها: دون إنترنت، تُستلم الحزم من حاسوب آخر على المودم/الموجّه نفسه مع الاستئناف من حيث توقفت والتحقق من كل ملف بـ SHA-256'},
    {'v': '1.1.25',
     'tr': 'Gerçek Kaza Logları kütüphanesine 23 yeni gerçek Rover/tekne logu eklendi (toplam 102 ölçülen Rover logu). Daha önce indirilemeyen büyük loglar (150–870 MB) ve Google Drive klasörü olarak paylaşılan loglar artık alınıyor\n'
           'Rover teşhisi yeni loglarla yeniden ölçüldü: sorunlu ↔ normal ayrımında doğruluk %68, normal sürüşü doğru tanıma %100; sonuçlar docs/rover_test_sonuclari.md dosyasında',
     'en': '23 new real Rover/boat logs were added to the Real Crash Logs library (102 measured Rover logs in total). Large logs (150–870 MB) that could not be downloaded before and logs shared as Google Drive folders are now collected\n'
           'Rover diagnosis was re-measured with the new logs: 68% accuracy separating problem drives from normal ones, 100% of normal drives recognised correctly; results in docs/rover_test_sonuclari.md',
     'ar': 'أُضيف 23 سجلاً حقيقياً جديداً للمركبات الأرضية والقوارب إلى مكتبة سجلات الحوادث الحقيقية (102 سجل Rover مقيس إجمالاً). أصبحت السجلات الكبيرة (150–870 ميغابايت) التي تعذّر تنزيلها سابقاً والسجلات المشاركة كمجلدات Google Drive تُجمع الآن\n'
           'أُعيد قياس تشخيص Rover بالسجلات الجديدة: دقة 68% في التمييز بين السير المضطرب والسير الطبيعي، والتعرف الصحيح على 100% من حالات السير الطبيعي؛ النتائج في الملف docs/rover_test_sonuclari.md'},
    {'v': '1.1.24',
     'tr': 'ArduRover desteği: kara araçları (Ackermann, skid-steer, omni, balancebot) ile tekne ve yelkenlilerin logları artık ayrı kurallarla incelenir. Sürüş bölümleri (seyir, yerinde dönüş, geri, duruş), direksiyon, hız, navigasyon, tahrik ve duruş sağlık kartları, Rover modları ve metinlerde "uçuş" yerine "sürüş"\n'
           'Kaza teşhisi: kaza denetimi (FS_CRASH_CHECK), çarpışma (hız düşüşü + darbe ivmesi, gaz yönü doğrulamalı), devrilme/alabora, kontrolden çıkma, hedef etrafında dönüp durma, rotadan sapma; araç hiç hareket etmediğinde "gaz verildi ama çıkış yok", "gaz çıkışı var ama araç gitmiyor" ve uzun EKF failsafe bulguları\n'
           'Kök nedenler: kurulum hatası (ters direksiyon/gaz, RC/servo trim, çıkış görevi yok, fırçalı sürücü, kaçınma kapalı, çok küçük WP_RADIUS), direksiyon ayarı, navigasyon, takılma/engel ile ortak nedenler (GPS, EKF, pusula, güç, radyo)\n'
           'Rover grafikleri ve Log Gezgini görünümleri (direksiyon, hız, navigasyon, tahrik, PID), motor yönleri bankasında Rover/tekne çerçeveleri, 16 uzman dersi ve 10 altın kural, 98 yeni sınav sorusu, ders kitabında Rover bölümü, alıştırma ve derslerde sürüşe uygun sorular\n'
           'Forum, ArduPilot hata kayıtları ve açık depolardan toplanan gerçek Rover loglarıyla ölçüldü (Gerçek Kaza Logları kütüphanesinde "Rover" süzgeci); mod geçiş nedenleri tablosu ArduPilot kaynağına göre düzeltildi',
     'en': 'ArduRover support: logs of ground vehicles (Ackermann, skid-steer, omni, balancebot), boats and sailboats are now analysed with their own rules. Drive phases (cruise, pivot turn, reverse, stop), steering, speed, navigation, drivetrain and attitude health cards, Rover modes, and "drive" instead of "flight" in the texts\n'
           'Crash diagnosis: crash check (FS_CRASH_CHECK), collision (speed drop + impact acceleration, with throttle direction check), rollover/capsize, runaway, circling around the target, path deviation; when the vehicle never moved, "throttle applied but no output", "throttle output but the vehicle does not move" and prolonged EKF failsafe findings\n'
           'Root causes: setup error (reversed steering/throttle, RC/servo trim, no output function, brushed driver, avoidance off, very small WP_RADIUS), steering tuning, navigation, stuck/obstacle, plus the common causes (GPS, EKF, compass, power, radio)\n'
           'Rover charts and Log Browser views (steering, speed, navigation, drivetrain, PID), Rover/boat frames in the motor order bank, 16 expert lessons and 10 golden rules, 98 new exam questions, a Rover chapter in the textbook, drive-appropriate questions in practice and lessons\n'
           'Measured with real Rover logs collected from the forum, ArduPilot issues and public repositories ("Rover" filter in the Real Crash Logs library); the mode-change reason table was corrected against the ArduPilot source',
     'ar': 'دعم ArduRover: تُحلَّل الآن سجلات المركبات الأرضية (أكرمان، التوجيه الانزلاقي، أومني، المركبة المتوازنة) والقوارب والقوارب الشراعية بقواعد خاصة بها. مراحل السير (السير، الدوران في المكان، الرجوع، التوقف)، وبطاقات سلامة التوجيه والسرعة والملاحة ونظام الدفع والوضعية، وأوضاع Rover، و"السير" بدلاً من "الطيران" في النصوص\n'
           'تشخيص الحوادث: فحص الاصطدام (FS_CRASH_CHECK)، والاصطدام (انخفاض السرعة مع تسارع الصدمة والتحقق من اتجاه الخانق)، والانقلاب/الغرق الجانبي، والانفلات، والدوران حول الهدف، والانحراف عن المسار؛ وعندما لا تتحرك المركبة إطلاقاً: "طُبّق الخانق دون خرج"، و"يوجد خرج للخانق والمركبة لا تتحرك"، وحماية EKF المطوّلة\n'
           'الأسباب الجذرية: خطأ الإعداد (توجيه/خانق معكوس، تقليم RC/المؤازر، غياب وظيفة المخرج، مشغل بفرش، تجنب العوائق معطل، WP_RADIUS صغير جداً)، وضبط التوجيه، والملاحة، والتعلّق/العائق، إضافة إلى الأسباب المشتركة (GPS وEKF والبوصلة والطاقة والراديو)\n'
           'رسوم Rover البيانية وعروض مستعرض السجل (التوجيه، السرعة، الملاحة، نظام الدفع، PID)، وهياكل Rover/القوارب في بنك ترتيب المحركات، و16 درساً من الخبراء و10 قواعد ذهبية، و98 سؤال امتحان جديداً، وفصل Rover في الكتاب التعليمي، وأسئلة مناسبة للسير في التمارين والدروس\n'
           'قيس بسجلات Rover حقيقية جُمعت من المنتدى وسجلات أخطاء ArduPilot والمستودعات العامة (مرشح "Rover" في مكتبة سجلات الحوادث الحقيقية)؛ وصُحّح جدول أسباب تغيير الوضع وفق مصدر ArduPilot'},
    {'v': '1.1.23',
     'tr': 'Uçuş bilgileri formu yeniden düzenlendi: sorular "Olay", "Güç sistemi", "Gövde ve donanım" ve "Pilot ve uçuş yeri" başlıklı katlanabilir bölümlerde; her bölümde kaç sorunun cevaplandığı görünür, açık/kapalı durumu hatırlanır, "Tümünü aç / kapat" düğmesi var\n'
           'Çok seçenekli sorular artık düzenli açılır listeler: gövde tipi Sabit kanat / VTOL / Multikopter başlıkları altında, otopilot Pixhawk / CubePilot / Holybro / CUAV / mRo / Matek gruplarında, GPS modülleri üreticiye göre gruplu. Liste en uzun seçeneğe göre genişler, metin kesilmez\n'
           'Otopilot, GPS, motor hacmi ve hücre sayısında kutuya yazınca içinde geçen seçenekler süzülür; listede olmayan değer de yazılabilir. Ayarlar\'da eklediğiniz seçenekler "Eklediğiniz seçenekler" başlığında görünür',
     'en': 'The flight information form has been reorganised: questions sit in collapsible sections "Event", "Power system", "Airframe and avionics" and "Pilot and location"; each section shows how many questions are answered, its open/closed state is remembered, and there is an "Expand / Collapse all" button\n'
           'Multiple-choice questions are now tidy drop-down lists: airframe type grouped under Fixed wing / VTOL / Multicopter, autopilot under Pixhawk / CubePilot / Holybro / CUAV / mRo / Matek, GPS modules grouped by manufacturer. The list widens to the longest option so no text is cut off\n'
           'For autopilot, GPS, engine displacement and cell count, typing filters the options containing the text; a value not in the list can also be typed. Options you added in Settings appear under "Options you added"',
     'ar': 'أُعيد تنظيم نموذج معلومات الرحلة: الأسئلة ضمن أقسام قابلة للطي "الحادثة" و"منظومة الدفع" و"الهيكل والإلكترونيات" و"الطيار وموقع الطيران"؛ يعرض كل قسم عدد الأسئلة المُجاب عنها، وتُحفظ حالة الفتح/الطي، مع زر "توسيع / طي الكل"\n'
           'أصبحت الأسئلة متعددة الخيارات قوائم منسدلة مرتبة: نوع الهيكل مجمّع تحت جناح ثابت / VTOL / متعدد المراوح، والطيار الآلي تحت Pixhawk / CubePilot / Holybro / CUAV / mRo / Matek، ووحدات GPS حسب الشركة المصنعة. تتسع القائمة لأطول خيار فلا يُقطع أي نص\n'
           'في الطيار الآلي وGPS وسعة المحرك وعدد الخلايا، تؤدي الكتابة إلى تصفية الخيارات التي تحتوي النص، ويمكن أيضاً كتابة قيمة غير موجودة في القائمة. تظهر الخيارات التي أضفتها في الإعدادات تحت "خيارات أضفتها"'},
    {'v': '1.1.22',
     'tr': 'Güncelleme indirmesi artık takılıp kalmaz: 30 saniye veri gelmezse bağlantı kendiliğinden yenilenir ve indirme kaldığı yerden devam eder (en çok 5 deneme), program kapanıp açılsa da yarım kalan dosya baştan inmez\n'
           'Yavaş bağlantıda pencerede "yeniden bağlanılıyor (2/5)" yazar; olmazsa açık bir hata gösterilir, %0\'da sonsuza dek beklemez. Her adım güncelleme klasöründeki updater.log dosyasına yazılır',
     'en': 'Update downloads no longer get stuck: if no data arrives for 30 seconds the connection is renewed and the download resumes where it stopped (up to 5 tries); a half-finished file is not downloaded again even after restarting the program\n'
           'On a slow connection the window shows "reconnecting (2/5)"; if it still fails a clear error is shown instead of waiting at 0% forever. Every step is written to updater.log in the update folder',
     'ar': 'لم يعد تنزيل التحديث يتوقف: إذا لم تصل بيانات لمدة 30 ثانية يُجدَّد الاتصال ويُستأنف التنزيل من حيث توقف (حتى 5 محاولات)، ولا يُعاد تنزيل الملف غير المكتمل حتى بعد إعادة تشغيل البرنامج\n'
           'عند بطء الاتصال تعرض النافذة "جارٍ إعادة الاتصال (2/5)"؛ وإذا استمر الفشل تظهر رسالة خطأ واضحة بدلاً من الانتظار عند 0% إلى ما لا نهاية. تُسجَّل كل خطوة في ملف updater.log في مجلد التحديث'},
    {'v': '1.1.21',
     'tr': 'Yeni "Çeviri Merkezi": metin, Word, PDF, TXT, ekran görüntüsü ve taranmış bakım formlarını Türkçe, İngilizce ve Arapça arasında havacılık literatürüne uygun resmî dille çevirir\n'
           'Önce çevrimiçi en kaliteli motor (kendi Gemini/Claude anahtarınız; yoksa anahtarsız yapay zekâ ve Google), internet yoksa bilgisayarınızdaki çevrimdışı Meta NLLB-200 3.3B modeli. "Yalnız çevrimdışı" seçilirse gizli belge hiçbir sunucuya gönderilmez\n'
           'Her çeviride havacılık sözlüğü, sayı ve parametre adı denetimi; "En yüksek" kalitede taslak ikinci bir havacılık editörü turundan geçer. Kendi terimlerinizi ekleyebilir, düzelttiğiniz çeviriyi hafızaya kaydedebilirsiniz (bir sonraki çeviride her motordan önce gelir)\n'
           'Word belgelerinde resimler, tablolar, antet ve kalın/italik gibi biçimler korunur; Arapçada sayfa sağdan sola düzenlenir, yalnız resim içeren paragraflar ortalanır. PDF\'te metin aynı yere aynı punto ve renkle yazılır; taranmış sayfa OCR ile okunup çevirisi arkasına eklenir\n'
           'OCR: önce çevrimiçi görü modeli, internet yoksa Tesseract 5 (tessdata_best: Türkçe, İngilizce, Arapça). Panodan yapıştırma, koyu tema ekran görüntüsü desteği; OCR\'de bozulan parametre adları (O ASSIST SPEED → Q_ASSIST_SPEED) otomatik onarılır\n'
           'Çevrimdışı paketler tek tıkla indirilir: yüzde, MB, kalan MB ve hız gösterilir, yarıda kalırsa kaldığı yerden devam eder, her parça SHA-256 ile doğrulanır. Parametre ve log mesajı çevirileri de artık internet yokken çevrimdışı modelle çalışır',
     'en': 'New "Translation Centre": translates text, Word, PDF, TXT, screenshots and scanned maintenance forms between Turkish, English and Arabic in formal language faithful to aviation terminology\n'
           'The best online engine first (your own Gemini/Claude key; otherwise key-free AI and Google), and without internet the offline Meta NLLB-200 3.3B model on your computer. With "Offline only" a confidential document is never sent to any server\n'
           'Every translation is checked against the aviation glossary, numbers and parameter names; at "Highest" quality the draft goes through a second aviation-editor pass. Add your own terms and save your corrections to memory (they come before any engine next time)\n'
           'In Word documents images, tables, letterhead and bold/italic formatting are kept; Arabic pages are laid out right-to-left and image-only paragraphs are centred. In PDFs text is written in the same place with the same size and colour; a scanned page is read by OCR and its translation is added after it\n'
           'OCR: online vision model first, Tesseract 5 (tessdata_best: Turkish, English, Arabic) without internet. Paste from clipboard and dark-theme screenshots supported; parameter names broken by OCR (O ASSIST SPEED → Q_ASSIST_SPEED) are repaired automatically\n'
           'Offline packs download in one click with percentage, MB, MB left and speed; an interrupted download resumes and every part is verified with SHA-256. Parameter and log-message translations now also work offline with the offline model',
     'ar': 'جديد "مركز الترجمة": يترجم النصوص وملفات Word وPDF وTXT ولقطات الشاشة ونماذج الصيانة الممسوحة ضوئياً بين التركية والإنجليزية والعربية بلغة رسمية ملتزمة بمصطلحات الطيران\n'
           'أفضل محرك متصل أولاً (مفتاح Gemini/Claude الخاص بك، وإلا الذكاء الاصطناعي المجاني وGoogle)، ودون إنترنت نموذج Meta NLLB-200 3.3B غير المتصل على حاسوبك. مع "غير متصل فقط" لا يُرسل المستند السري إلى أي خادم\n'
           'تُدقَّق كل ترجمة وفق قاموس الطيران والأرقام وأسماء المعاملات؛ وفي الجودة "الأعلى" تمر المسودة بجولة ثانية لمحرر طيران. أضف مصطلحاتك واحفظ تصحيحاتك في الذاكرة (تتقدم على أي محرك في المرة التالية)\n'
           'في مستندات Word تُحفظ الصور والجداول والترويسة وتنسيق الخط العريض والمائل؛ وتُنسَّق الصفحات العربية من اليمين إلى اليسار وتُوسَّط الفقرات التي تحتوي صوراً فقط. وفي PDF يُكتب النص في المكان نفسه بالحجم واللون نفسيهما؛ وتُقرأ الصفحة الممسوحة ضوئياً بالتعرف الضوئي وتُضاف ترجمتها بعدها\n'
           'التعرف الضوئي: نموذج رؤية متصل أولاً، وTesseract 5 (tessdata_best: التركية والإنجليزية والعربية) دون إنترنت. يدعم اللصق من الحافظة ولقطات الشاشة الداكنة؛ وتُصلَح أسماء المعاملات التي أفسدها التعرف الضوئي (O ASSIST SPEED ← Q_ASSIST_SPEED) تلقائياً\n'
           'تُنزَّل الحزم غير المتصلة بنقرة واحدة مع النسبة المئوية والميغابايت والمتبقي والسرعة؛ ويُستأنف التنزيل المتقطع ويُتحقق من كل جزء بـ SHA-256. وتعمل ترجمات المعاملات ورسائل السجل الآن دون إنترنت بالنموذج غير المتصل'},
    {'v': '1.1.20',
     'tr': 'Motor Yönleri Bankası artık öğretici: 61 çerçevenin her birinde her motorun çıkış parametresi (SERVOn_FUNCTION değeri ve hangi SERVOn çıkışı) ile logda sinyalinin okunacağı alan (RCOU.Cn, 15–18 için RCO2, 19+ için RCO3; ESC telemetrisi varsa ESC[n].RPM/Curr/Temp) yazıyor\n'
           'Her araçla kurulum parametreleri birlikte geliyor: Q_ENABLE, Q_FRAME_CLASS/TYPE ya da FRAME_CLASS/TYPE, Q_M_/MOT_ PWM ve spin değerleri, kuyruk/eğim servoları, gaz kanalları; her biri ne işe yarar açıklamasıyla\n'
           'Log açıksa motor çıkışları logun kendi SERVOn_FUNCTION değerlerinden okunur ve parametrenin logdaki değeri gösterilir; "Bu motorların sinyallerini Log Gezgini\'nde aç" bağlantısı ilgili RCOU/ESC alanlarını tek tıkla çizer\n'
           'Adım adım "logda motor sinyali nasıl okunur" anlatımı (doyum, dengesizlik, motor durması belirtileri) ve uçuş öncesi kontrol listesi',
     'en': 'The Motor Order Bank is now a tutorial: for each of the 61 frames every motor shows its output parameter (SERVOn_FUNCTION value and which SERVOn output) and the log field to read its signal from (RCOU.Cn, RCO2 for 15–18, RCO3 for 19+; ESC[n].RPM/Curr/Temp with ESC telemetry)\n'
           'Setup parameters come with every vehicle: Q_ENABLE, Q_FRAME_CLASS/TYPE or FRAME_CLASS/TYPE, Q_M_/MOT_ PWM and spin values, tail/tilt servos, throttle channels, each with what it does\n'
           'With a log open, motor outputs are read from the log\'s own SERVOn_FUNCTION values and each parameter\'s value in the log is shown; the "Open these motor signals in the Log Browser" link plots the matching RCOU/ESC fields in one click\n'
           'Step-by-step "how to read motor signals in a log" (saturation, imbalance, motor-stop signs) and a pre-flight checklist',
     'ar': 'أصبح بنك ترتيب المحركات تعليمياً: لكل هيكل من الهياكل الـ61 يظهر لكل محرك معامل مخرجه (قيمة SERVOn_FUNCTION وأي مخرج SERVOn) والحقل الذي تُقرأ منه إشارته في السجل (RCOU.Cn، وRCO2 للقنوات 15–18، وRCO3 لما بعد 19؛ وESC[n].RPM/Curr/Temp مع قياسات ESC)\n'
           'تأتي معاملات الإعداد مع كل مركبة: Q_ENABLE وQ_FRAME_CLASS/TYPE أو FRAME_CLASS/TYPE وقيم PWM والدوران لـ Q_M_/MOT_ وسيرفوهات الذيل/الإمالة وقنوات الخانق، مع شرح وظيفة كل منها\n'
           'عند فتح سجل تُقرأ مخارج المحركات من قيم SERVOn_FUNCTION في السجل نفسه وتُعرض قيمة كل معامل فيه؛ ورابط "افتح إشارات هذه المحركات في مستعرض السجل" يرسم حقول RCOU/ESC المطابقة بنقرة واحدة\n'
           'شرح خطوة بخطوة لـ"كيف تُقرأ إشارات المحركات في السجل" (علامات التشبع وعدم التوازن وتوقف المحرك) وقائمة تحقق قبل الطيران'},
    {'v': '1.1.19',
     'tr': 'Eğitim bölümünde yeni "Motor Yönleri Bankası": ArduPilot\'un desteklediği bütün çerçevelerin motor numarası, dönüş yönü ve motor testi sırası resimli olarak (61 çerçeve)\n'
           'QuadPlane/VTOL (quad X/+/H, yaw torku olmayan NYT, hexa, octa, X8, Y6B/Y6F, tri/tilt-rotor, tailsitter), bütün multikopter çerçeveleri (Betaflight/DJI/saat yönü sıralı X, V kuyruk, A kuyruk, Y4, X8, Y6, deca, dodecahexa, tri) ile tek ve çift motorlu uçak ve paletli kara aracı\n'
           'Veriler ArduPilot\'un kendi kaynak kodundaki motor tanımlarından üretildi. Mavi = saat yönünün tersi, yeşil = saat yönü; büyük rakam motor numarası, harf Mission Planner motor testi sırası; üst-alt motorlar ayrı gösterilir\n'
           'Her çerçevede Q_FRAME_CLASS/TYPE ya da FRAME_CLASS/TYPE değerleri, SERVOx_FUNCTION numaraları ve motor testi kontrol listesi. "Açık logdaki çerçeve" düğmesi logun parametrelerinden doğru resmi açar',
     'en': 'New "Motor Order Bank" in the Training section: motor number, rotation direction and motor-test order for every frame ArduPilot supports, with pictures (61 frames)\n'
           'QuadPlane/VTOL (quad X/+/H, no-yaw-torque NYT, hexa, octa, X8, Y6B/Y6F, tri/tilt-rotor, tailsitter), every multicopter frame (Betaflight/DJI/clockwise-ordered X, V-tail, A-tail, Y4, X8, Y6, deca, dodecahexa, tri), plus single and twin-motor plane and skid-steer rover\n'
           'Generated from the motor definitions in ArduPilot\'s own source code. Blue = counter-clockwise, green = clockwise; big number = motor number, letter = Mission Planner motor-test order; top and bottom motors shown separately\n'
           'Each frame lists its Q_FRAME_CLASS/TYPE or FRAME_CLASS/TYPE values, SERVOx_FUNCTION numbers and a motor-test checklist. The "Frame of the open log" button opens the right picture from the log\'s parameters',
     'ar': 'جديد في قسم التدريب "بنك ترتيب المحركات": رقم المحرك واتجاه الدوران وترتيب اختبار المحركات لكل الهياكل التي يدعمها ArduPilot مع الصور (61 هيكلاً)\n'
           'QuadPlane/VTOL (رباعي X/+/H، وNYT بلا عزم انعراج، وسداسي وثماني وX8 وY6B/Y6F وثلاثي/مراوح مائلة وtailsitter)، وكل هياكل متعدد المراوح (X بترتيب Betaflight/DJI/عقارب الساعة، ذيل V، ذيل A، Y4، X8، Y6، عشاري، dodecahexa، ثلاثي)، إضافة إلى طائرة بمحرك واحد أو اثنين ومركبة أرضية بتوجيه انزلاقي\n'
           'مولَّدة من تعريفات المحركات في الشيفرة المصدرية لـ ArduPilot. الأزرق = عكس عقارب الساعة، الأخضر = مع عقارب الساعة؛ الرقم الكبير رقم المحرك والحرف ترتيب اختبار المحركات في Mission Planner؛ المحركات العلوية والسفلية معروضة منفصلة\n'
           'لكل هيكل قيم Q_FRAME_CLASS/TYPE أو FRAME_CLASS/TYPE وأرقام SERVOx_FUNCTION وقائمة تحقق لاختبار المحركات. زر "هيكل السجل المفتوح" يفتح الصورة الصحيحة من معاملات السجل'},
    {'v': '1.1.18',
     'tr': 'Yeni "✂ Kes": içinde birden fazla kayıt olan logda yalnız çalışmak istediğiniz kısmı (ör. kırımın yaşandığı ikinci kayıt) seçin. Kayıtlar numaralı gösterilir; tek tıkla ya da grafikte fareyle sürükleyerek aralık seçilir\n'
           'Kesilen kısım silinmez: saklanır, analizden ve bütün grafiklerden (Grafikler, Log Gezgini, harita, 3B tekrar…) çıkarılır; çalışılan aralık grafiği baştan sona kaplar. "↺ Tamamını geri getir" ile her an geri gelir\n'
           'Aynı log yeniden açıldığında kesim kendiliğinden uygulanır (isterseniz kapatabilirsiniz). Saat ve Mission Planner zaman eşlemesi kesimden sonra da doğru kalır\n'
           'Uçuş bilgileri formu: gövde tipi, otopilot, GPS/pusula modülü, motor hacmi, hücre sayısı gibi sorularda bütün seçenekler açılır liste yerine aynı anda görünür; listede olmayanı "Diğer" kutusuna yazabilirsiniz. Seçenekler artık sağdan taşıp kesilmiyor',
     'en': 'New "✂ Cut": in a log that holds several records, select only the part you want to work on (e.g. the second record where the crash happened). Records are shown numbered; pick a range with one click or by dragging on the chart\n'
           'The cut part is not deleted: it is kept aside and removed from the analysis and from every chart (Charts, Log Browser, map, 3D replay…); the range you work on fills the chart from edge to edge. "↺ Restore the whole log" brings it back any time\n'
           'When the same log is opened again the cut is applied automatically (you can turn this off). Clock time and Mission Planner time mapping stay correct after cutting\n'
           'Flight information form: for questions such as airframe type, autopilot, GPS/compass module, engine size and cell count all options are now visible at once instead of a drop-down; type anything not listed into the "Other" box. Options no longer overflow and get cut off on the right',
     'ar': 'جديد "✂ قص": في سجل يحوي عدة تسجيلات اختر الجزء الذي تريد العمل عليه فقط (مثل التسجيل الثاني الذي وقع فيه الحادث). تُعرض التسجيلات مرقّمة؛ يُختار النطاق بنقرة واحدة أو بالسحب على الرسم\n'
           'الجزء المقصوص لا يُحذف: يُحفظ جانباً ويُزال من التحليل ومن جميع الرسوم (الرسوم، مستعرض السجل، الخريطة، الإعادة ثلاثية الأبعاد…)؛ ويملأ النطاق المختار الرسم من طرفه إلى طرفه. يعود في أي وقت عبر "↺ استعادة السجل كاملاً"\n'
           'عند فتح السجل نفسه مرة أخرى يُطبَّق القص تلقائياً (يمكن إيقاف ذلك). يبقى وقت الساعة ومطابقة زمن Mission Planner صحيحين بعد القص\n'
           'نموذج معلومات الرحلة: في أسئلة مثل نوع الهيكل والطيار الآلي ووحدة GPS/البوصلة وسعة المحرك وعدد الخلايا تظهر جميع الخيارات معاً بدل القائمة المنسدلة؛ واكتب ما ليس في القائمة في خانة "أخرى". لم تعد الخيارات تتجاوز الحافة اليمنى وتُقطع'},
    {'v': '1.1.17',
     'tr': '160 yeni gerçek Plane (VTOL dahil) logu toplandı; çoğu sorunsuz normal uçuş (sürüm/beta test konuları dahil). Artık 271 ölçülebilir Plane logu var: 125 kırım/olay, 146 normal uçuş\n'
           'Kör test: program bu logları hiç görmeden ölçüldü; normal uçuşu tanıma %74 çıktı (yanlış alarm fazlaydı)\n'
           'Yeni kurallar: kırım kanıtı yokken inişten sonra log en az 40 saniye daha sürüyorsa (uçak yerde, pilot yanına gidip kapatıyor) olay "küçük uyarı" sayılır; log kesildiğinde uçak yerde duruyorsa (inişten sonra batarya söküldü) "güç kaybı" alarmı verilmez\n'
           'Sonuç: 271 Plane logunda normal uçuşu tanıma %85, kırım yakalama %82, doğruluk %84. Havadayken kesilen loglar hâlâ kırımdan ayrılamıyor; bu durumda program uyarır ama kesin hüküm vermez',
     'en': '160 new real Plane (incl. VTOL) logs collected, mostly trouble-free normal flights (including release/beta test threads). There are now 271 measurable Plane logs: 125 crash/incident, 146 normal flights\n'
           'Blind test: the program was measured on these logs before seeing them; recognising normal flights came out at 74% (too many false alarms)\n'
           'New rules: with no crash evidence, if the log continues at least 40 seconds after landing (aircraft on the ground, pilot walks over and disarms) the event counts as a "minor warning"; if the log is cut while the aircraft is stopped on the ground (battery unplugged after landing) no "power loss" alarm is raised\n'
           'Result on 271 Plane logs: recognising normal flights 85%, crash detection 82%, accuracy 84%. Logs cut while airborne still cannot be told apart from crashes; the program warns but does not give a firm verdict',
     'ar': 'جُمع 160 سجل Plane حقيقي جديد (بما في ذلك VTOL)، معظمها رحلات طبيعية بلا مشاكل (بما فيها مواضيع اختبار الإصدارات التجريبية). يوجد الآن 271 سجل Plane قابل للقياس: 125 حادث/واقعة و146 رحلة طبيعية\n'
           'اختبار أعمى: قيس البرنامج على هذه السجلات قبل أن يراها؛ فكان التعرف على الرحلات الطبيعية 74% (إنذارات كاذبة كثيرة)\n'
           'قواعد جديدة: عند عدم وجود دليل على حادث، إذا استمر السجل 40 ثانية على الأقل بعد الهبوط (الطائرة على الأرض والطيار يتوجه إليها لنزع التسليح) تُعدّ الواقعة "تحذيرًا بسيطًا"؛ وإذا انقطع السجل والطائرة متوقفة على الأرض (فُصلت البطارية بعد الهبوط) فلا يُطلق إنذار "فقدان الطاقة"\n'
           'النتيجة على 271 سجل Plane: التعرف على الرحلات الطبيعية 85%، اكتشاف الحوادث 82%، الدقة 84%. لا تزال السجلات التي تنقطع أثناء الطيران غير قابلة للتمييز عن الحوادث؛ ينبّه البرنامج دون حكم قاطع'},
    {'v': '1.1.16',
     'tr': 'Plane (VTOL dahil) kök neden teşhisi güçlendi: 147 uzman etiketli gerçek Plane logunda doğru kök neden %55 → %63; kırım yakalama (%90) ve normal uçuşu tanıma (%82) korundu\n'
           'Hava hızı sensörü takılı olmayan ya da kullanılmayan uçaklarda program artık sıfır okuyan sensör yerine otopilotun kullandığı tahmini hava hızını (CTUN/TECS) kullanıyor; her uçuşta görülen sahte "düşük hava hızı / stall" uyarısı kalktı\n'
           'VTOL motor itki kaybı: dikey uçuşta bir kaldırma motoru tavanda kalıp araç ardından devriliyorsa kök neden "motor" olarak, motor numarasıyla bulunur\n'
           'Stall: hız düştükten hemen sonra başlayan kontrol kaybı stall olarak teşhis edilir. RC kaybı: "Throttle failsafe" mesajları ve alıcı RSSI\'sinin uçuşta sıfıra düşmesi yakalanır\n'
           'Uçuşta 100°\'yi aşan yatış (ters dönme) tek başına kontrol kaybı belirtisi sayılır; sabit kanatta pusula, başka bir neden varken kök neden gösterilmez',
     'en': 'Stronger Plane (incl. VTOL) root-cause diagnosis: on 147 expert-labelled real Plane logs the correct root cause rose from 55% to 63%; crash detection (90%) and recognising normal flights (82%) kept\n'
           'On planes without an airspeed sensor (or with it disabled) the program now uses the autopilot\'s own airspeed estimate (CTUN/TECS) instead of a sensor reading zero; the false "low airspeed / stall" warning seen on every flight is gone\n'
           'VTOL motor thrust loss: if a lift motor stays at maximum in vertical flight and the aircraft then tips over, the root cause is found as "motor", with the motor number\n'
           'Stall: a loss of control that starts right after the speed dropped is diagnosed as a stall. RC loss: "Throttle failsafe" messages and receiver RSSI dropping to zero in flight are detected\n'
           'A bank beyond 100° in flight (inverted) counts as a sign of loss of control on its own; on fixed wing the compass is not shown as root cause when another cause is present',
     'ar': 'تشخيص أقوى للسبب الجذري في Plane (بما في ذلك VTOL): في 147 سجل Plane حقيقي موسوم من الخبراء ارتفع السبب الجذري الصحيح من 55% إلى 63%؛ مع الحفاظ على اكتشاف الحوادث (90%) والتعرف على الرحلات الطبيعية (82%)\n'
           'في الطائرات التي لا تحمل حساس سرعة هواء (أو المعطّل) يستخدم البرنامج الآن تقدير الطيار الآلي لسرعة الهواء (CTUN/TECS) بدل حساس يقرأ صفرًا؛ وزال التحذير الكاذب "سرعة هواء منخفضة / انهيار" الذي كان يظهر في كل رحلة\n'
           'فقدان دفع محرك VTOL: إذا بقي محرك رفع عند الحد الأقصى أثناء الطيران العمودي ثم انقلبت الطائرة، يُكتشف السبب الجذري "محرك" مع رقم المحرك\n'
           'الانهيار (Stall): فقدان السيطرة الذي يبدأ مباشرة بعد انخفاض السرعة يُشخَّص كانهيار. فقدان التحكم اللاسلكي: تُكتشف رسائل "Throttle failsafe" وهبوط RSSI المستقبل إلى الصفر أثناء الطيران\n'
           'الميل الذي يتجاوز 100° أثناء الطيران (الانقلاب) يُعدّ وحده علامة على فقدان السيطرة؛ وفي الأجنحة الثابتة لا تُعرض البوصلة كسبب جذري عند وجود سبب آخر'},
    {'v': '1.1.15',
     'tr': 'Plane (VTOL dahil) teşhisi: normal uçuşların yanlışlıkla "ciddi olay" diye işaretlenmesi büyük ölçüde giderildi. 147 uzman etiketli gerçek Plane logunda normal uçuşu tanıma %70 → %82, kırım yakalama değişmedi (%90)\n'
           'Yeni kurallar: hiçbir kırım kanıtı yokken toplam 400 saniyeden uzun uçup inen uçakta ayar/hava hızı/servo bulguları artık "küçük uyarı" sayılır; uçuş bittikten en az 5 saniye sonra yerde sakin disarm edilmesi normal iniş kabul edilir\n'
           'Uçuş kartının "crash_dump.bin" arıza dökümü mesajı artık araç kırımı sanılmıyor\n'
           'Forum yazışmaları yeniden okunarak 4 log etiketi düzeltildi (aynı logun iki konuda paylaşılması dahil). Toplam 659 gerçek logda doğruluk %87, normal uçuşu tanıma %89',
     'en': 'Plane (incl. VTOL) diagnosis: normal flights wrongly flagged as a "serious incident" are largely fixed. On 147 expert-labelled real Plane logs, recognising normal flights 70% → 82%, crash detection unchanged (90%)\n'
           'New rules: with no crash evidence, a plane that flew more than 400 seconds in total and landed now gets its tuning/airspeed/servo findings as a "minor warning"; a calm disarm on the ground at least 5 seconds after the flight ended counts as a normal landing\n'
           'The flight controller\'s "crash_dump.bin" fault-dump message is no longer mistaken for a vehicle crash\n'
           'Forum threads were re-read and 4 log labels corrected (including one log shared in two threads). On all 659 real logs: accuracy 87%, recognising normal flights 89%',
     'ar': 'تشخيص Plane (بما في ذلك VTOL): عولج إلى حد كبير وسم الرحلات الطبيعية خطأً بأنها "حادثة خطيرة". في 147 سجل Plane حقيقي موسوم من الخبراء، ارتفع التعرف على الرحلات الطبيعية من 70% إلى 82%، ولم يتغير اكتشاف الحوادث (90%)\n'
           'قواعد جديدة: عند عدم وجود أي دليل على حادث، تُعدّ نتائج الضبط/سرعة الهواء/المؤازرات لطائرة طارت أكثر من 400 ثانية إجمالًا ثم هبطت "تحذيرًا بسيطًا"؛ ونزع التسليح الهادئ على الأرض بعد 5 ثوانٍ على الأقل من انتهاء الطيران يُعدّ هبوطًا طبيعيًا\n'
           'لم تعد رسالة ملف تفريغ الأعطال "crash_dump.bin" الخاص بوحدة التحكم تُعدّ حادثًا للمركبة\n'
           'أُعيدت قراءة مواضيع المنتدى وصُحّحت 4 وسوم سجلات (منها سجل واحد نُشر في موضوعين). على جميع السجلات الحقيقية الـ659: الدقة 87%، والتعرف على الرحلات الطبيعية 89%'},
    {'v': '1.1.14',
     'tr': 'Yeni "Log Gezgini" sayfası (Mission Planner\'daki "Review a Log" gibi): sağda logdaki bütün mesajlar ve alt alanları ağaç halinde (ATT ▸ Roll…, IMU[0]/[1], BAT[0], ESC[n]); işaretlediğiniz alan grafiğe eklenir, sol ya da sağ eksen seçilebilir, her alanın açıklaması ve birimi görünür\n'
           'Grafikte uçuş modu renk şeritleri, hatalar, MSG mesajları, olaylar ve parametre sınır çizgileri (hız, yatış, THR_MAX, batarya, servo/RC); veri tablosu, harita ve parametreler sekmeleri\n'
           'Hazır grafikler (genel, stall, TECS, servolar, geçiş, VTOL motorları, titreşim, batarya, GPS, RC) ve "Kırım anına git"\n'
           'Programın bulduğu sorunlu bölgeler grafikte işaretlenir; tıklayınca ne olduğu ve logda nereye bakılacağı yazar. "Uzman adımları" kök nedene göre logun nasıl okunacağını adım adım gösterir; "Alıştırma" kipinde teşhisi önce siz koyarsınız\n'
           '249 yeni gerçek log uzman yorumlarına göre etiketlendi (forumun Plane/QuadPlane kategorileri ve ArduPilot GitHub kayıtları dahil); toplam 659 ölçülebilir gerçek log, bunların 147\'si Plane\n'
           'Yeni teşhis kuralları: uçarken disarm düğmesiyle motorların kesilmesi pilot hatası olarak bulunur; Plane\'de log çarpmayla kesildiyse yanlışlıkla "güç kaybı" denmez\n'
           'Gerçek Kaza Logları kütüphanesi ve uzman dersleri yeni loglarla genişledi',
     'en': 'New "Log Browser" page (like "Review a Log" in Mission Planner): every message in the log and its fields as a tree on the right (ATT ▸ Roll…, IMU[0]/[1], BAT[0], ESC[n]); tick a field to add it to the chart, choose the left or right axis, and see each field\'s description and unit\n'
           'Flight mode colour bands, errors, MSG messages, events and parameter limit lines (speed, bank, THR_MAX, battery, servo/RC) on the chart; data table, map and parameters tabs\n'
           'Ready-made charts (overview, stall, TECS, servos, transition, VTOL motors, vibration, battery, GPS, RC) and "Go to crash"\n'
           'Problem regions found by the program are marked on the chart; click one to see what happened and where to look in the log. "Expert steps" walks you through reading the log for the root cause; in "Practice" mode you make the diagnosis first\n'
           '249 new real logs labelled from expert comments (including the forum\'s Plane/QuadPlane categories and ArduPilot GitHub issues); 659 measurable real logs in total, 147 of them Plane\n'
           'New diagnosis rules: cutting the motors with the disarm switch in flight is found as pilot error; on Plane, a log cut by impact is no longer mistaken for "power loss"\n'
           'The Real Crash Logs library and expert lessons grew with the new logs',
     'ar': 'صفحة جديدة "متصفح السجل" (مثل "Review a Log" في Mission Planner): جميع رسائل السجل وحقولها على شكل شجرة في اليمين (ATT ▸ Roll…، IMU[0]/[1]، BAT[0]، ESC[n])؛ حدّد حقلًا لإضافته إلى الرسم، واختر المحور الأيسر أو الأيمن، وشاهد وصف كل حقل ووحدته\n'
           'أشرطة ألوان أوضاع الطيران والأخطاء ورسائل MSG والأحداث وخطوط حدود المعاملات (السرعة، الميل، THR_MAX، البطارية، المؤازرات/RC) على الرسم؛ وتبويبات جدول البيانات والخريطة والمعاملات\n'
           'رسوم جاهزة (عام، انهيار السرعة، TECS، المؤازرات، الانتقال، محركات VTOL، الاهتزاز، البطارية، GPS، RC) و"اذهب إلى لحظة الحادث"\n'
           'تُعلَّم المناطق المشكلة التي وجدها البرنامج على الرسم؛ انقر عليها لترى ما حدث وأين تنظر في السجل. "خطوات الخبير" ترشدك خطوة بخطوة لقراءة السجل حسب السبب الجذري؛ وفي وضع "التمرين" تضع التشخيص أولًا\n'
           'وُسم 249 سجلًا حقيقيًا جديدًا حسب تعليقات الخبراء (بما في ذلك فئات Plane/QuadPlane في المنتدى وسجلات ArduPilot على GitHub)؛ 659 سجلًا حقيقيًا قابلًا للقياس إجمالًا، منها 147 لطائرات Plane\n'
           'قواعد تشخيص جديدة: قطع المحركات بمفتاح نزع التسليح أثناء الطيران يُكتشف كخطأ طيار؛ وفي Plane لم يعد انقطاع السجل بسبب الاصطدام يُعدّ خطأً "فقدان طاقة"\n'
           'توسعت مكتبة سجلات الحوادث الحقيقية ودروس الخبراء بالسجلات الجديدة'},
    {'v': '1.1.13',
     'tr': 'Gerçek Kaza Logları: sütun başlığına tıklayınca tablo o sütuna göre sıralanır, tekrar tıklayınca sıra tersine döner (MB sayısal sıralanır, boşlar sonda)\n'
           'Yeni süzgeçler, birlikte kullanılabilir: araç (yalnız Plane, yalnız Copter…), yalnız kırım ya da yalnız normal uçuş, kök neden (uzman teşhisine, program teşhisine, ikisinden birine ya da ikisinin aynı olduğuna göre), programın doğru bildiği ya da yanıldığı konular\n'
           '"Süzgeçleri temizle" ile hepsi tek tıkla sıfırlanır; seçili satırın uzman paneli her zaman o satırla eşleşir',
     'en': 'Real Crash Logs: click a column header to sort the table by that column, click again to reverse (MB sorts numerically, empty values last)\n'
           'New filters that work together: vehicle (Plane only, Copter only…), crashes only or normal flights only, root cause (by expert diagnosis, program diagnosis, either, or both agreeing), threads the program got right or wrong\n'
           '"Clear filters" resets everything in one click; the expert panel always matches the selected row',
     'ar': 'سجلات الحوادث الحقيقية: انقر على عنوان العمود لترتيب الجدول حسبه، وانقر مرة أخرى لعكس الترتيب (يُرتَّب MB رقميًا والقيم الفارغة في الأخير)\n'
           'عوامل تصفية جديدة تعمل معًا: المركبة (Plane فقط، Copter فقط…)، الحوادث فقط أو الرحلات الطبيعية فقط، السبب الجذري (حسب تشخيص الخبراء أو البرنامج أو أيهما أو عند اتفاقهما)، المواضيع التي أصاب فيها البرنامج أو أخطأ\n'
           '"مسح عوامل التصفية" يعيد كل شيء بنقرة واحدة؛ ولوحة الخبراء تطابق دائمًا الصف المحدد'},
    {'v': '1.1.12',
     'tr': 'Uzman tecrübeleri: ArduPilot forumundaki yüzlerce gerçek kırım konusunda deneyimli üyelerin ve geliştirici ekibin verdiği teşhis ve öğütler 32 derse ve 10 altın kurala dönüştürüldü (Türkçe, İngilizce, Arapça)\n'
           'Her ders: uzmanların kuralı, logda nereye bakılacağı, ne yapılacağı ve ilgili parametreler; uzmanların bu konuya kaç gerçek konuda değindiği de yazılır\n'
           'Gerçek Kaza Logları sayfası yenilendi: bir konuyu seçince uzman teşhisi, diğer olasılıklar, programın teşhisi ve o konudan çıkan dersler yanda görünür; derse göre filtreleyip gerçek örnekleri listeleyebilirsiniz\n'
           'Analiz özetinde "Uzmanlar ne diyor?" bölümü: bulunan kök nedenle ilgili uzman kuralları ve logda nereye bakılacağı\n'
           '136 yeni gerçek log uzman yorumlarına göre etiketlendi (toplam 461); teşhis kuralları iyileşti: doğruluk %86 → %89, normal uçuşu tanıma %70 → %85\n'
           'Yeni kök neden: pilot / kullanım hatası (gaz kolu dipteyken Stabilize\'e geçiş); kanıtsız küçük olaylar artık "ciddi" sayılmıyor\n'
           'Soru Bankası\'na "Uzman tecrübeleri" konusunda 96 yeni soru; eğitim kitabına "Uzman tecrübeleri" bölümü eklendi',
     'en': 'Expert experience: the diagnoses and advice given by experienced members and the development team in hundreds of real crash threads on the ArduPilot forum were turned into 32 lessons and 10 golden rules (Turkish, English, Arabic)\n'
           'Each lesson: the experts\' rule, where to look in the log, what to do and the related parameters; it also shows in how many real threads experts raised it\n'
           'Real Crash Logs page renewed: select a thread to see the expert diagnosis, other possibilities, the program\'s diagnosis and the lessons from that thread; filter by lesson to list real examples\n'
           '"What do the experts say?" in the analysis summary: expert rules for the root cause found and where to look in the log\n'
           '136 new real logs labelled from expert comments (461 in total); diagnosis rules improved: accuracy 86% → 89%, recognising normal flights 70% → 85%\n'
           'New root cause: pilot / handling error (switching to Stabilize with the throttle low); minor incidents without evidence are no longer rated "serious"\n'
           '96 new questions under "Expert experience" in the Question Bank; an "Expert experience" chapter in the training book',
     'ar': 'خبرة الخبراء: حُوِّلت التشخيصات والنصائح التي قدّمها الأعضاء ذوو الخبرة وفريق التطوير في مئات مواضيع الحوادث الحقيقية في منتدى ArduPilot إلى 32 درسًا و10 قواعد ذهبية (بالتركية والإنجليزية والعربية)\n'
           'كل درس: قاعدة الخبراء، وأين تنظر في السجل، وماذا تفعل، والمعاملات المعنية؛ ويُذكر أيضًا في كم موضوع حقيقي أشار إليه الخبراء\n'
           'تجديد صفحة سجلات الحوادث الحقيقية: اختر موضوعًا لترى تشخيص الخبراء والاحتمالات الأخرى وتشخيص البرنامج والدروس المستفادة منه؛ ويمكنك التصفية حسب الدرس لعرض أمثلة حقيقية\n'
           'قسم "ماذا يقول الخبراء؟" في ملخص التحليل: قواعد الخبراء للسبب الجذري المكتشف وأين تنظر في السجل\n'
           'وُسم 136 سجلًا حقيقيًا جديدًا حسب تعليقات الخبراء (461 إجمالًا)؛ وتحسنت قواعد التشخيص: الدقة من 86% إلى 89%، والتعرف على الرحلات الطبيعية من 70% إلى 85%\n'
           'سبب جذري جديد: خطأ الطيار / الاستخدام (التبديل إلى Stabilize والخانق في الأسفل)؛ ولم تعد الحوادث الصغيرة بلا أدلة تُعدّ "خطيرة"\n'
           '96 سؤالًا جديدًا في موضوع "خبرة الخبراء" في بنك الأسئلة؛ وفصل "خبرة الخبراء" في كتاب التدريب'},
    {'v': '1.1.11',
     'tr': 'Yeni "Sınav" sekmesi: sınav hazırlama, eğitimci ve öğrenci bölümleri tek yerde; soru sayısını siz seçersiniz, soruları tek tek ekleyebilir ya da "Otomatik doldur" diyebilirsiniz\n'
           'Görselli grafik soruları: gerçek kırım ve normal uçuşlardan 271 grafikle 391 soru; bir kısmında cevabı ele veren işaretler gizli, bir kısmında programın gerçek işaretli grafiği var; öğrencinin grafiği yorumlayıp yazdığı açık uçlu sorular da var. Açık logdan ya da senaryodan yeni görselli soru üretilebilir\n'
           'Kâğıt sınav: sınav kodlu soru kitapçığı, telefon kamerasıyla okunan QR\'lı cevap anahtarı ve optik form PDF olarak hazırlanır\n'
           'Optik okuma: formların fotoğrafını ya da taramasını seçin veya aynı Wi-Fi\'daki telefonla çekin; anında puanlanır ve öğrenci numarasıyla sınıf listesine eşlenir\n'
           'Telefonla sınav: öğrenciler aynı Wi-Fi\'da QR\'ı okutup sınav koduyla girer; cevaplar canlı izlenir, süre bitince teslim edilir\n'
           'Yorum soruları eğitimci tarafından 0 / 0,5 / 1 puanlanır (program anahtar kavramlara göre öneri verir); Soru Bankası ve Alıştırma Modu da görselli ve yorum sorularını destekler',
     'en': 'New "Exam" tab: exam building, instructor and student sections in one place; you choose the number of questions, add questions one by one or press "Auto-fill"\n'
           'Chart questions with images: 391 questions with 271 charts from real crash and normal flights; some hide the tell-tale marks, others show the program\'s real annotated chart; there are also open questions where the student writes an interpretation. New image questions can be generated from the open log or a scenario\n'
           'Paper exam: a coded question booklet, an answer key with a QR that a phone camera reads, and an answer sheet are produced as PDFs\n'
           'Answer-sheet scanning: pick photos or scans of the sheets, or shoot them with a phone on the same Wi-Fi; each is scored at once and matched to the class list by student number\n'
           'Phone exam: students on the same Wi-Fi scan the QR and enter with the exam code; answers are followed live and submitted when time runs out\n'
           'Interpretation answers are graded 0 / 0.5 / 1 by the instructor (the program suggests a score from key concepts); the Question Bank and Practice Mode also support image and interpretation questions',
     'ar': 'تبويب جديد "الاختبار": إعداد الاختبار وقسما المدرّب والطالب في مكان واحد؛ تختار عدد الأسئلة وتضيفها واحدًا واحدًا أو تضغط "ملء تلقائي"\n'
           'أسئلة الرسوم مع صور: 391 سؤالًا مع 271 رسمًا من رحلات حقيقية انتهت بحادث أو طبيعية؛ بعضها يخفي العلامات الدالة على الجواب وبعضها يعرض رسم البرنامج الحقيقي المعلَّم؛ وهناك أسئلة مفتوحة يكتب فيها الطالب تفسيره. ويمكن توليد أسئلة جديدة من السجل المفتوح أو من سيناريو\n'
           'الاختبار الورقي: كراسة أسئلة برمز الاختبار ومفتاح إجابة برمز QR تقرؤه كاميرا الهاتف وورقة إجابة ضوئية بصيغة PDF\n'
           'قراءة أوراق الإجابة: اختر صور الأوراق أو مسوحاتها أو صوّرها بهاتف على نفس شبكة Wi-Fi؛ تُصحَّح فورًا وتُطابَق مع قائمة الصف برقم الطالب\n'
           'الاختبار بالهاتف: يمسح الطلاب على نفس شبكة Wi-Fi رمز QR ويدخلون برمز الاختبار؛ تُتابَع الإجابات مباشرة وتُسلَّم عند انتهاء الوقت\n'
           'يصحّح المدرّب أسئلة التفسير 0 / 0.5 / 1 (ويقترح البرنامج درجة حسب المفاهيم الأساسية)؛ ويدعم بنك الأسئلة ووضع التدريب أيضًا أسئلة الصور والتفسير'},
    {'v': '1.1.10', 'tr': 'Yeni "Soru Bankası" sayfası: 529 soru — 16 konuda (temel, modlar, GPS, EKF, pusula, titreşim, güç, RC, motorlar, kontrol, uçak, kopter, VTOL, failsafe, analiz yöntemi, Mission Planner) 3 seviyede 126 öğretici soru, her şıkkın neden doğru / yanlış olduğunu anlatan açıklamalarla; ayrıca log mesajı ve kritik parametre kütüphanelerinden üretilen sorular\nBankanın tamamı görülebilir ve düzenlenebilir: üç dilde arama, konu / seviye / tür süzgeci, yeni soru ekle, düzenle, kopyala, sil, hazır soruya geri dön; .pxbank olarak dışa / içe aktar; değişiklikler diğer cihazlarla eşitlenir\nAlıştırma Modu yenilendi: kaynak (karışık / soru bankası / açık log / yanlışlarımı tekrar et), konu, seviye ve soru sayısı seçilir; her sorunun konusu, seviyesi ve kaynağı gösterilir\nSınav ve Sertifika: sınavlar artık soru bankasından (isteğe bağlı açık logla karışık) konu ve seviye seçilerek 3–100 soruyla hazırlanabilir', 'en': 'New "Question Bank" page: 529 questions — 126 tutorial questions in 16 topics (basics, modes, GPS, EKF, compass, vibration, power, RC, motors, control, plane, copter, VTOL, failsafe, analysis method, Mission Planner) at 3 levels, with explanations of why each option is right or wrong; plus questions generated from the log message and critical parameter libraries\nThe whole bank can be viewed and edited: search in three languages, topic / level / type filters, add, edit, duplicate, delete, revert to the built-in question; export / import as .pxbank; changes sync to your other devices\nPractice Mode renewed: choose source (mixed / question bank / open log / review my mistakes), topic, level and number of questions; each question shows its topic, level and source\nExam & Certificate: exams can now be built from the question bank (optionally mixed with the open log) by topic and level, with 3–100 questions', 'ar': 'صفحة جديدة "بنك الأسئلة": 529 سؤالاً — 126 سؤالاً تعليمياً في 16 موضوعاً (الأساسيات، الأوضاع، GPS، EKF، البوصلة، الاهتزاز، الطاقة، RC، المحركات، التحكم، الطائرة، المروحية، VTOL، الأمان، منهجية التحليل، Mission Planner) بثلاثة مستويات مع شرح سبب صحة أو خطأ كل خيار؛ إضافة إلى أسئلة مولّدة من مكتبتي رسائل السجل والمعاملات الحرجة\nيمكن عرض البنك كاملاً وتعديله: بحث باللغات الثلاث، تصفية حسب الموضوع / المستوى / النوع، إضافة سؤال جديد وتعديله ونسخه وحذفه والعودة إلى السؤال الجاهز؛ تصدير / استيراد بصيغة .pxbank؛ وتُزامَن التغييرات مع أجهزتك الأخرى\nتجديد وضع التدريب: اختيار المصدر (مختلط / بنك الأسئلة / السجل المفتوح / مراجعة أخطائي) والموضوع والمستوى وعدد الأسئلة؛ ويُعرض موضوع كل سؤال ومستواه ومصدره\nالاختبار والشهادة: يمكن الآن إنشاء الاختبارات من بنك الأسئلة (مع السجل المفتوح اختيارياً) حسب الموضوع والمستوى بعدد 3–100 سؤال'},
    {'v': '1.1.9',
     'tr': 'Log Mesajları Kütüphanesi araması güçlendi: yalnız mesaj ve alan adlarında değil, açıklamalarda ve alan açıklamalarında da arar; Türkçe, İngilizce ve Arapça çevirilerin üçünde birden\n'
           'Harf/aksan duyarsız (titresim = titreşim) ve eş anlamlılarla (gerilim = voltaj = voltage, pusula = compass…); çok kelimeli aramada hepsini içerenler en üstte\n'
           'Listede eşleşen alanlar gösterilir (ör. VIBE ↳ VibeX, VibeY); ayrıntıda aranan kelimeler sarıyla vurgulanır, eşleşen alan satırları işaretlenir ve kelime başka dilde bulunduysa o dildeki açıklama da yazılır',
     'en': 'Stronger Log Messages Library search: it looks not only in message and field names but in descriptions and field descriptions too, in Turkish, English and Arabic at once\n'
           'Accent-insensitive (titresim = titreşim) with synonyms (voltage = gerilim = voltaj, compass = pusula…); with several words, messages containing all of them come first\n'
           'The list shows the matching fields (e.g. VIBE ↳ VibeX, VibeY); the details highlight the searched words, mark matching field rows and show the description in the language where the word was found',
     'ar': 'بحث أقوى في مكتبة رسائل السجل: لا يبحث في أسماء الرسائل والحقول فقط بل في الشروح وشروح الحقول أيضاً، باللغات التركية والإنجليزية والعربية معاً\n'
           'لا يتأثر بالتشكيل والحروف الخاصة (titresim = titreşim) ويدعم المرادفات (الجهد = voltage = gerilim، البوصلة = compass…)؛ وعند البحث بعدة كلمات تظهر الرسائل التي تحويها كلها أولاً\n'
           'تعرض القائمة الحقول المطابقة (مثل VIBE ↳ VibeX، VibeY)؛ وفي التفاصيل تُظلَّل الكلمات المبحوث عنها وتُميَّز صفوف الحقول المطابقة ويُعرض الشرح باللغة التي وُجدت فيها الكلمة'},
    {'v': '1.1.8',
     'tr': 'Yeni "Video ve OSD" sayfası: kamera / yer çekimi videosu logla eşlenir (kayıt saatinden otomatik, olay seçerek ya da ±0,1 sn ince ayarla)\n'
           'Grafiğe, haritaya ya da mod tablosuna tıklayınca video o ana gider; video oynarken grafik imleci, harita ve 3B tekrar birlikte ilerler\n'
           'İkinci video girişi (FPV gözlük / DVR, OSD\'li) ve logdan çizilen OSD: mod, irtifa, hız, batarya, yapay ufuk, GPS, stickler, uyarılar (öğeler seçilebilir)\n'
           'Birleştirilmiş MP4 kaydetme: tek video, resim içinde resim ya da yan yana; isteğe bağlı harita + irtifa paneli; tüm video, yalnız uçuş ya da kırım anı ±30 sn\n'
           'Yeni "Kendi Grafiğim" sayfası: istediğin log alanlarını ya da formülleri (ör. RCOU.C3 - RCOU.C1, BAT.Volt * BAT.Curr) çiz; mod bantları ve saat dahil; grafikler kaydedilir\n'
           'Full Parameter List\'ten istediğin parametreyi grafiğe eşik çizgisi olarak ekle; görünen aralıkta en düşük / en yüksek / ortalama ve eşiğin üstünde / altında geçen süre',
     'en': 'New "Video & OSD" page: a camera / ground video is synced to the log (automatically from its recording time, by picking an event or by ±0.1 s nudges)\n'
           'Click a chart, the map or the mode table and the video jumps there; while the video plays the chart cursor, map and 3D replay move with it\n'
           'Second video input (FPV goggles / DVR with OSD) and an OSD drawn from the log: mode, altitude, speed, battery, horizon, GPS, sticks, warnings (items selectable)\n'
           'Save a merged MP4: single video, picture-in-picture or side by side; optional map + altitude panel; whole video, flight only or crash moment ±30 s\n'
           'New "My Chart" page: plot any log fields or formulas (e.g. RCOU.C3 - RCOU.C1, BAT.Volt * BAT.Curr) with mode bands and clock time; charts are saved\n'
           'Add any Full Parameter List parameter as a limit line; min / max / mean in the visible range and time spent above / below the limit',
     'ar': 'صفحة جديدة "الفيديو و OSD": يُزامَن فيديو الكاميرا / التصوير الأرضي مع السجل (تلقائياً من وقت التسجيل أو باختيار حدث أو بضبط ±0.1 ث)\n'
           'انقر على الرسم أو الخريطة أو جدول الأوضاع فينتقل الفيديو إلى تلك اللحظة؛ وأثناء التشغيل يتحرك مؤشر الرسم والخريطة والإعادة ثلاثية الأبعاد معه\n'
           'مدخل فيديو ثانٍ (نظارة FPV / DVR مع OSD) وOSD مرسوم من السجل: الوضع والارتفاع والسرعة والبطارية والأفق الاصطناعي وGPS والعصي والتحذيرات (عناصر قابلة للاختيار)\n'
           'حفظ MP4 مدمج: فيديو واحد أو صورة داخل صورة أو جنباً إلى جنب؛ لوحة خريطة + ارتفاع اختيارية؛ الفيديو كاملاً أو الطيران فقط أو لحظة السقوط ±30 ث\n'
           'صفحة جديدة "رسمي الخاص": ارسم أي حقول من السجل أو صيغ (مثل RCOU.C3 - RCOU.C1 وBAT.Volt * BAT.Curr) مع أشرطة الأوضاع والوقت؛ تُحفظ الرسوم\n'
           'أضف أي معامل من Full Parameter List كخط حدّ؛ الأدنى / الأعلى / المتوسط في النطاق الظاهر والزمن فوق / تحت الحد'},
    {'v': '1.1.7',
     'tr': 'Her değerin kaynağı: grafiklerdeki her çizgi logdaki MESAJ.ALAN adıyla (ör. RCOU.C3, ATT.Roll), eşik çizgileri parametre adı ve değeriyle (ör. Q_M_SPIN_MAX, BATT_CAPACITY) yazılı\n'
           'Her grafiğin altında kaynak şeridi: kullanılan log alanları ve bu logdaki parametre değerleri (rapora da girer)\n'
           'Yeni "Kaynak" sekmesi: her alanın ve parametrenin anlamı, değeri, varsayılanı ve Mission Planner\'da nerede bulunduğu (Review a Log / Full Parameter List)\n'
           'Tablolarda kaynak: sağlık özeti, temel bilgiler, uçuş aşamaları, mod tablosu ve motor olayları hangi alan ve parametreden okunuyor',
     'en': 'Source of every value: each chart line is labelled with its log MESSAGE.FIELD (e.g. RCOU.C3, ATT.Roll), limit lines with the parameter name and value (e.g. Q_M_SPIN_MAX, BATT_CAPACITY)\n'
           'A source strip under every chart: the log fields used and this log\'s parameter values (also in the report)\n'
           'New "Source" tab: meaning, value, default of each field and parameter and where to find it in Mission Planner (Review a Log / Full Parameter List)\n'
           'Sources in tables: health summary, key facts, flight phases, mode table and motor events show which field and parameter they come from',
     'ar': 'مصدر كل قيمة: كل خط في الرسوم موسوم باسم رسالة.حقل من السجل (مثل RCOU.C3 وATT.Roll)، وخطوط الحدود باسم المعامل وقيمته (مثل Q_M_SPIN_MAX وBATT_CAPACITY)\n'
           'شريط المصدر أسفل كل رسم: حقول السجل المستخدمة وقيم المعاملات في هذا السجل (ويظهر في التقرير أيضاً)\n'
           'تبويب "المصدر" الجديد: معنى كل حقل ومعامل وقيمته وقيمته الافتراضية ومكانه في Mission Planner (Review a Log / Full Parameter List)\n'
           'المصادر في الجداول: ملخص الصحة والمعلومات الأساسية ومراحل الطيران وجدول الأوضاع وأحداث المحركات تبيّن الحقل والمعامل المقروء منه'},
    {'v': '1.1.6',
     'tr': 'Güncelleme düzeltmesi: güncellerken açılan siyah "find" penceresi ve takılma giderildi; güncelleme arka planda sessizce biter ve program yeni sürümle açılır',
     'en': 'Update fix: the black "find" window that opened and hung during updating is gone; the update finishes silently in the background and the app reopens on the new version',
     'ar': 'إصلاح التحديث: أُزيلت نافذة "find" السوداء التي كانت تظهر وتتوقف أثناء التحديث؛ يكتمل التحديث بصمت في الخلفية ويُعاد فتح البرنامج بالإصدار الجديد'},
    {'v': '1.1.5',
     'tr': 'Uçuş modları her yerde: her mod kendi renginde bant, adı ve gerçek saatiyle; mod tablosu (başlangıç, bitiş, süre, değişim nedeni, modun ne yaptığı)\n'
           'Motor çıkışları sekmesi: motorlar yeriyle isimli (ör. M4 · Arka sağ), yerleşim çizimi, durma / tam güce kilitlenme uyarısı ve olay anı yakın çekimi\n'
           'Kanallar görevleriyle: Roll, Pitch, Yaw, Gaz (kanatçık, V kuyruk, elevon…); ters kanal işareti; kumanda stick hareketleri ve mod anahtarı grafiği\n'
           '20 grafik: özet panosu, hız ve rüzgâr, TECS, PID, navigasyon, GPS doğruluğu, titreşim spektrumu, IMU/baro, batarya mAh, ESC, EKF yenilikleri\n'
           'Grafikler etkileşimli: yakınlaştır, kaydır, PNG kaydet, imleçle harita/3B aynı ana gider, Shift+tıklama ile ölçüm cetveli\n'
           'Mission Planner sekmesi: Review Log alanları, ilgili ayarlar, önemli anların TimeUS değeri ve hazır grafik dosyası\n'
           'Harita moda göre renkli, 3B tekrarda mod renkli rota ve kumanda çubukları; raporda mod tablosu ve motor olayları',
     'en': 'Flight modes everywhere: each mode as a coloured band with its name and clock time; mode table (start, end, duration, reason, what the mode does)\n'
           'Motor outputs tab: motors named by position (e.g. M4 · Rear right), layout drawing, stopped / pinned-at-full-power warning and close-up of the event\n'
           'Channels by function: Roll, Pitch, Yaw, Throttle (aileron, V-tail, elevon…); reversed channel mark; transmitter stick movements and mode switch chart\n'
           '20 charts: summary dashboard, speed and wind, TECS, PID, navigation, GPS accuracy, vibration spectrum, IMU/baro, battery mAh, ESC, EKF innovations\n'
           'Interactive charts: zoom, pan, save PNG, cursor moves map/3D to the same moment, Shift+click measuring ruler\n'
           'Mission Planner tab: Review Log fields, related parameters, TimeUS of key moments and a preset graph file\n'
           'Map coloured by mode, 3D replay with mode-coloured track and sticks; mode table and motor events in the report',
     'ar': 'أوضاع الطيران في كل مكان: كل وضع شريط ملوّن باسمه ووقته الفعلي؛ جدول الأوضاع (البداية، النهاية، المدة، سبب التغيير، وظيفة الوضع)\n'
           'تبويب مخارج المحركات: المحركات مسماة حسب موقعها (مثل M4 · خلفي أيمن)، رسم التوزيع، تحذير التوقف أو العلوق عند القدرة القصوى ولقطة مقرّبة للحدث\n'
           'القنوات حسب الوظيفة: الدوران، الميلان، الانعراج، الخانق (الجنيح، ذيل V، الإليفون…)؛ علامة القناة المعكوسة؛ رسم حركات عصي التحكم ومفتاح الوضع\n'
           '20 رسماً: لوحة الملخص، السرعة والرياح، TECS، PID، الملاحة، دقة GPS، طيف الاهتزاز، IMU/البارومتر، mAh البطارية، ESC، ابتكارات EKF\n'
           'رسوم تفاعلية: تكبير، تحريك، حفظ PNG، المؤشر ينقل الخريطة وثلاثي الأبعاد إلى اللحظة نفسها، مسطرة قياس بـ Shift+نقر\n'
           'تبويب Mission Planner: حقول Review Log، المعاملات المرتبطة، قيمة TimeUS للحظات المهمة وملف رسوم جاهز\n'
           'الخريطة ملوّنة حسب الوضع، الإعادة ثلاثية الأبعاد بمسار ملوّن وعصي التحكم؛ جدول الأوضاع وأحداث المحركات في التقرير'},
    {'v': '1.1.4',
     'tr': 'Dört seviyeli karar: Kaza · Ciddi sorun · Küçük uyarı · Normal (küçük uyarılar artık kaza gibi gösterilmez)\n'
           'Kontrolsüz düşüş algılama (yükseklik kaybı, hız, açı) ve VTOL/çok motorlu araçta motor kaybı; motor numarası çıkış eşlemesinden\n'
           'İtki/ağırlık oranı, havada kalma gücü ve tahmini uçuş süresi; aynı aracın önceki uçuşlarıyla karşılaştırma\n'
           'Kalibre edilmiş güven yüzdesi (gerçek kazalarda ölçülen isabet); yapay zekâ yalnız log ölçümlerine dayanır\n'
           'Raporda resmî olay raporu bölümü (olay özeti, zaman çizelgesi, kök neden, öneriler, imza/onay)\n'
           'Bozuk son kayıtlı ve kurulu (armed) başlayan loglar doğru okunur',
     'en': 'Four-level verdict: Crash · Serious problem · Minor warning · Normal (minor warnings no longer look like crashes)\n'
           'Uncontrolled descent detection (height loss, speed, attitude) and motor loss on VTOL/multirotor; motor number from output mapping\n'
           'Thrust-to-weight, hover power and estimated endurance; comparison with the same aircraft\'s previous flights\n'
           'Calibrated confidence (hit rate measured on real crashes); AI explanations grounded only in log measurements\n'
           'Formal incident report section (summary, timeline, root cause, recommendations, signature/approval)\n'
           'Logs with a corrupt last record or starting already armed are read correctly',
     'ar': 'قرار بأربعة مستويات: تحطم · مشكلة خطيرة · تحذير بسيط · طبيعي (لم تعد التحذيرات البسيطة تظهر كتحطم)\n'
           'كشف الهبوط غير المتحكم به (فقدان الارتفاع، السرعة، الزاوية) وفقدان المحرك في VTOL ومتعدد المحركات؛ رقم المحرك من تعيين المخارج\n'
           'نسبة الدفع إلى الوزن وقدرة التحليق وزمن الطيران المتوقع؛ مقارنة مع الرحلات السابقة لنفس الطائرة\n'
           'نسبة ثقة معايرة (دقة مقاسة على حوادث حقيقية)؛ شروح الذكاء الاصطناعي تستند فقط إلى قياسات السجل\n'
           'قسم تقرير حادث رسمي (ملخص، تسلسل زمني، السبب الجذري، توصيات، توقيع/اعتماد)\n'
           'تُقرأ بشكل صحيح السجلات ذات السجل الأخير التالف أو التي تبدأ والطائرة مسلحة'},
    {'v': '1.1.3',
     'tr': 'Güncellemeler artık tamamen kendiliğinden: yeni sürüm arka planda sessizce indirilir, program kapanınca pencere açmadan kurulur; bir sonraki açılışta yeni sürüm gelir. Hemen kurmak için Güncelle → «Şimdi kur ve yeniden aç». Kurulum gereken güncellemeler de sessiz yapılır. Kayıtlara dokunulmaz.',
     'en': 'Updates are now fully automatic: the new version downloads quietly in the background and installs without any window when the program closes; the next start opens the new version. To install right away: Update → «Install now and reopen». Updates that need the installer also run silently. Records are not touched.',
     'ar': 'أصبحت التحديثات تلقائية بالكامل: يُنزَّل الإصدار الجديد بهدوء في الخلفية ويُثبَّت دون أي نافذة عند إغلاق البرنامج، ويُفتح الإصدار الجديد في المرة التالية. للتثبيت فوراً: تحديث ← «ثبّت الآن وأعد الفتح». التحديثات التي تحتاج إلى برنامج التثبيت تتم بصمت أيضاً. لا تُمَسّ السجلات.'},
    {'v': '1.1.2',
     'tr': 'Sürüm rozeti tam sürümü gösterir (v1.1.2)',
     'en': 'The version badge shows the full version (v1.1.2)',
     'ar': 'تعرض شارة الإصدار رقم الإصدار كاملاً (v1.1.2)'},
    {'v': '1.1.1',
     'tr': 'Daha gerçekçi teşhis: 326 gerçek kaza/uçuş loguyla ölçüldü (uzman yanıtlarıyla etiketli); doğruluk %86\n'
           '"Teşhis doğru muydu?" düğmesi: geri bildiriminiz teşhisleri geliştirir (kişisel veri gönderilmez)\n'
           'Kaçan kazalar: takla, uçuşta log kesilmesi, yön kontrolü kaybı; motor doygunluğu ve motor numarasıyla kanıt\n'
           'Sabit kanat: ters/yetersiz kumanda yüzeyi, ağırlık merkezi, hava hızı kalibrasyonu; batarya iç direnci, titreşim frekansı\n'
           'Eksik log kayıtları için uyarı ve güven yüzdesi; öğrenen ikinci görüş (ML)',
     'en': 'More realistic diagnosis: measured on 326 real crash/flight logs (expert-labelled); accuracy 86%\n'
           '"Was the diagnosis right?" button: your feedback improves diagnoses (no personal data sent)\n'
           'Missed crashes: flips, log cut in flight, yaw control loss; motor saturation with motor number as evidence\n'
           'Fixed wing: reversed/weak control surface, centre of gravity, airspeed calibration; battery internal resistance, vibration frequency\n'
           'Warning and confidence percentage for missing log data; learning second opinion (ML)',
     'ar': 'تشخيص أكثر واقعية: تم القياس على 326 سجل تحطم/طيران حقيقي (مصنفة من الخبراء)؛ الدقة 86%\n'
           'زر "هل كان التشخيص صحيحاً؟": ملاحظاتك تحسّن التشخيص (لا تُرسل بيانات شخصية)\n'
           'الحوادث الفائتة: الانقلاب، انقطاع السجل أثناء الطيران، فقدان التحكم في الانعراج؛ تشبع المحركات مع رقم المحرك كدليل\n'
           'الجناح الثابت: سطح تحكم معكوس/ضعيف، مركز الثقل، معايرة سرعة الهواء؛ المقاومة الداخلية للبطارية، تردد الاهتزاز\n'
           'تحذير ونسبة ثقة عند نقص بيانات السجل؛ رأي ثانٍ متعلم (تعلم آلي)'},
    {'v': '1.1.0',
     'tr': 'Yeni Falcon görünümü, renk şeması seçici (eski görünüm: Klasik), koyu/açık tema ve yazı boyutu\n'
           'Sağ üstte Eşitle · Wi-Fi · Güncelle · tema · dil | Küçült · Orta · Tam ekran · Kapat; program tam ekran açılır\n'
           'Güncelleme: yalnızca değişen kısımlar (yama), SHA-256 doğrulaması; yüzde, MB, kalan ve hız\n'
           'Eşitlemede hiçbir kayıt silinmez ya da ezilmez: uzak silme arşivlenir, çakışmada eski hal yedeğe alınır\n'
           'İlk açılış rehberi, "Neler yeni", Kullanım Limitleri (yapay zekâ çağrıları), otomatik hata raporu',
     'en': 'New Falcon look, colour scheme picker (previous look: Classic), dark/light theme and font size\n'
           'Top right: Sync · Wi-Fi · Update · theme · language | Minimize · Half · Full screen · Close; opens full screen\n'
           'Updates: changed parts only (patch), SHA-256 verified; percent, MB, remaining and speed\n'
           'Sync never deletes or overwrites a record: remote deletions are archived, the older side of a conflict is backed up\n'
           'First-run guide, "What\'s new", Usage limits (AI calls), automatic error reports',
     'ar': 'مظهر Falcon الجديد، منتقي أنظمة الألوان (المظهر السابق: الكلاسيكي)، سمة داكنة/فاتحة وحجم الخط\n'
           'أعلى اليمين: مزامنة · Wi-Fi · تحديث · السمة · اللغة | تصغير · نصف · ملء الشاشة · إغلاق؛ يفتح بملء الشاشة\n'
           'التحديث: الأجزاء المتغيرة فقط (رقعة) مع تحقق SHA-256؛ النسبة والميغابايت والمتبقي والسرعة\n'
           'المزامنة لا تحذف أي سجل ولا تستبدله: الحذف البعيد يُؤرشف، والنسخة الأقدم عند التعارض تُحفظ احتياطياً\n'
           'دليل التشغيل الأول، "ما الجديد"، حدود الاستخدام (استدعاءات الذكاء الاصطناعي)، تقارير الأخطاء التلقائية'},
]


def notes_for(v):
    for n in NEWS:
        if n['v'] == str(v):
            return {k: n[k] for k in ('tr', 'en', 'ar')}
    return None
