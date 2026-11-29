"""ArduRover uzman tecrübeleri (v1.1.24): ArduPilot Rover forumunda (discuss.ardupilot.org → Rover / Boat) ve ArduPilot Rover
belgelerinde geliştirici ekibinin ve deneyimli kullanıcıların gerçek sürüş/kaza loglarında tekrar tekrar verdiği teşhis ve öğütlerin
özeti (kendi sözlerimizle, alıntı değil). Biçim core/expert.py L ile aynıdır; her derste veh='Rover'."""

L = {
 'rv_reversed': dict(cause='setup', chart='c_rv_steer', icon='⇄', veh='Rover', params=['SERVO1_REVERSED', 'SERVO1_FUNCTION', 'SERVO3_FUNCTION'],
  title=('Ters direksiyon / ters gaz: ilk metrede belli olur', 'Reversed steering / throttle: obvious in the first metre', 'توجيه / خانق معكوس: يظهر في المتر الأول'),
  rule=('Rover forumunda "AUTO\'da araç çılgın gibi dönüyor" ya da "GUIDED\'da geri gidiyor" konularının çoğunda neden aynıdır: direksiyon ya da gaz ters bağlıdır. '
        'MANUAL\'da sürücü farkında olmadan telafi eder, ama otopilot düzeltmeye çalıştıkça hata büyür. Uzmanların ilk sorusu: "MANUAL\'da sağa verince tekerlek sağa dönüyor mu?"',
        'In most Rover forum threads titled "the rover spins like crazy in AUTO" or "it drives backwards in GUIDED" the cause is the same: steering or throttle is reversed. '
        'In MANUAL the driver compensates without noticing, but the harder the autopilot corrects the bigger the error. The experts\' first question: "In MANUAL, does steering right turn the wheels right?"',
        'في أغلب مواضيع منتدى Rover بعنوان "المركبة تدور بجنون في AUTO" أو "ترجع للخلف في GUIDED" يكون السبب واحداً: التوجيه أو الخانق معكوس. '
        'في MANUAL يعوّض السائق دون أن ينتبه، لكن كلما صحّح الطيار الآلي ازداد الخطأ. أول سؤال للخبراء: "في MANUAL هل ينعطف العجل يميناً عند التوجيه يميناً؟"'),
  look=('STER.DesTurnRate ile STER.TurnRate işaretleri; THR.DesSpeed artıyken THR.Speed eksiye mi gidiyor; WENC.RPM işareti RCOU çıkışıyla aynı mı?',
        'Signs of STER.DesTurnRate vs STER.TurnRate; does THR.Speed go negative while THR.DesSpeed is positive; does the WENC.RPM sign match the RCOU output?',
        'إشارتا STER.DesTurnRate وSTER.TurnRate؛ هل يصبح THR.Speed سالباً بينما THR.DesSpeed موجب؛ وهل تطابق إشارة WENC.RPM خرج RCOU؟'),
  fix=('Tekerlekler havadayken MANUAL\'da yönleri doğrulayın; SERVOn_REVERSED ile çevirin, sol/sağ karışmışsa 73/74\'ü değiştirin, enkoder ters ise WENC pinlerini değiştirin.',
       'Verify directions in MANUAL with the wheels off the ground; flip with SERVOn_REVERSED, swap 73/74 if left/right are mixed, swap the WENC pins if the encoder is reversed.',
       'تحقق من الاتجاهات في MANUAL والعجلات مرفوعة؛ اعكس بـ SERVOn_REVERSED، وبادل 73/74 إن اختلط اليسار واليمين، وبدّل أطراف WENC إن كان المشفّر معكوساً.')),
 'rv_tune_order': dict(cause='control', chart='c_rv_speed', icon='🎚', veh='Rover', params=['CRUISE_SPEED', 'CRUISE_THROTTLE', 'ATC_SPEED_P', 'ATC_STR_RAT_FF'],
  title=('Ayar sırası: önce hız, sonra direksiyon, en son navigasyon', 'Tuning order: speed first, then steering, navigation last', 'ترتيب الضبط: السرعة أولاً ثم التوجيه ثم الملاحة'),
  rule=('Geliştiricilerin Rover ayar rehberindeki sıra tartışılmaz: CRUISE_SPEED/CRUISE_THROTTLE ölçülür, ATC_SPEED_P/I ayarlanır; sonra ATC_STR_RAT_FF (ileri besleme) ve P/I; '
        'L1 (NAVL1_PERIOD) ancak bunlar bitince. Sırayı atlayan kullanıcıların "zikzak" ve "rota tutmuyor" şikâyetleri genelde alt katmandaki ayarsızlıktır.',
        'The order in the developers\' Rover tuning guide is not negotiable: measure CRUISE_SPEED/CRUISE_THROTTLE, tune ATC_SPEED_P/I; then ATC_STR_RAT_FF (feed-forward) and P/I; '
        'L1 (NAVL1_PERIOD) only after those. "Weaving" and "won\'t hold the line" complaints from users who skip steps are usually an untuned lower layer.',
        'الترتيب في دليل ضبط Rover من المطورين غير قابل للنقاش: قِس CRUISE_SPEED/CRUISE_THROTTLE واضبط ATC_SPEED_P/I؛ ثم ATC_STR_RAT_FF (التغذية الأمامية) وP/I؛ '
        'وL1 (NAVL1_PERIOD) بعدها فقط. شكاوى "التعرّج" و"لا يحافظ على الخط" ممن يتخطون الخطوات تعود عادة إلى طبقة سفلى غير مضبوطة.'),
  look=('THR.DesSpeed–THR.Speed (hız takibi), STER.DesTurnRate–STER.TurnRate (dönüş takibi), NTUN.XTrack (rota). En alttaki kötü olan önce düzeltilir.',
        'THR.DesSpeed–THR.Speed (speed tracking), STER.DesTurnRate–STER.TurnRate (turn tracking), NTUN.XTrack (path). Fix the lowest bad layer first.',
        'THR.DesSpeed–THR.Speed (تتبّع السرعة)، STER.DesTurnRate–STER.TurnRate (تتبّع الدوران)، NTUN.XTrack (المسار). أصلح الطبقة الأدنى السيئة أولاً.'),
  fix=('MANUAL\'da sabit gazla düz giderek hız/gaz çiftini ölçüp CRUISE_*\'a yazın; ACRO\'da tam direksiyonda dönüş hızını ölçüp ATC_STR_RAT_MAX ve FF\'i girin; sonra AUTO\'da L1.',
       'Drive straight at steady throttle in MANUAL and write the speed/throttle pair to CRUISE_*; measure the turn rate at full steering in ACRO for ATC_STR_RAT_MAX and FF; then L1 in AUTO.',
       'قُد مستقيماً بخانق ثابت في MANUAL واكتب زوج السرعة/الخانق في CRUISE_*؛ وقِس معدل الدوران عند التوجيه الكامل في ACRO لـ ATC_STR_RAT_MAX وFF؛ ثم L1 في AUTO.')),
 'rv_weave': dict(cause='steering', chart='c_rv_steer', icon='〰', veh='Rover', params=['NAVL1_PERIOD', 'NAVL1_DAMPING', 'ATC_STR_RAT_P', 'ATC_STR_RAT_D'],
  title=('Düz yolda zikzak (weaving)', 'Weaving on straights', 'التعرّج على الخط المستقيم'),
  rule=('Araç noktalar arasında sağa sola yalpalıyorsa uzmanlar önce STER\'e bakar: direksiyon çıkışı kendi başına salınıyorsa dönüş hızı kazancı (P/D) serttir; çıkış sakin ama '
        'rota salınıyorsa L1 periyodu kısadır. Kısa NAVL1_PERIOD küçük araçta işe yarar, büyük/ağır araçta zikzak yaptırır.',
        'If the vehicle snakes between waypoints, experts look at STER first: if the steering output oscillates on its own, the turn-rate gain (P/D) is too high; if the output is calm '
        'but the path oscillates, the L1 period is too short. A short NAVL1_PERIOD suits small vehicles but makes large/heavy ones weave.',
        'إذا تمايلت المركبة بين النقاط ينظر الخبراء أولاً إلى STER: إذا تذبذب خرج التوجيه بذاته فكسب معدل الدوران (P/D) مرتفع؛ وإذا كان الخرج هادئاً والمسار يتذبذب '
        'فدورة L1 قصيرة. NAVL1_PERIOD القصير يناسب المركبة الصغيرة ويجعل الكبيرة/الثقيلة تتعرّج.'),
  look=('STER.SteerOut salınım frekansı ve genliği (düz giderken), NTUN.XTrack işaret değiştirme sıklığı.', 'STER.SteerOut oscillation frequency and amplitude on straights, how often NTUN.XTrack changes sign.',
        'تردد وسعة تذبذب STER.SteerOut على الخط المستقيم، ومعدل تغيّر إشارة NTUN.XTrack.'),
  fix=('NAVL1_PERIOD\'u zikzak bitene kadar 1\'er artırın (tipik 6–10); direksiyon salınıyorsa ATC_STR_RAT_P\'yi düşürüp D\'yi sıfırlayın.',
       'Raise NAVL1_PERIOD by 1 until the weaving stops (typical 6–10); if the steering oscillates lower ATC_STR_RAT_P and zero D.',
       'ارفع NAVL1_PERIOD بمقدار 1 حتى يتوقف التعرّج (المعتاد 6–10)؛ وإن تذبذب التوجيه فخفّض ATC_STR_RAT_P واجعل D صفراً.')),
 'rv_circling': dict(cause='nav', chart='c_rv_nav', icon='🔄', veh='Rover', params=['WP_RADIUS', 'TURN_RADIUS', 'WP_OVERSHOOT', 'WP_SPEED'],
  title=('Noktanın etrafında dönüp durma', 'Circling the waypoint', 'الدوران حول النقطة'),
  rule=('"Araç noktaya ulaşamıyor, etrafında daire çiziyor" konularında üç neden öne çıkar: yön (heading) yanlış (pusula), WP_RADIUS aracın dönüş yarıçapından küçük, ya da hız dönüş için fazla. '
        'Pusula sağlamsa ikinci ve üçüncüye bakılır; araç fiziksel olarak o kadar dar dönemiyorsa noktayı hiç "yakalayamaz".',
        'In "the rover cannot reach the waypoint and circles it" threads three causes stand out: wrong heading (compass), WP_RADIUS smaller than the turn radius, or speed too high for the turn. '
        'If the compass is fine look at the second and third; a vehicle that physically cannot turn that tightly never "captures" the point.',
        'في مواضيع "لا تصل المركبة إلى النقطة وتدور حولها" تبرز ثلاثة أسباب: اتجاه خاطئ (البوصلة)، أو WP_RADIUS أصغر من نصف قطر دوران المركبة، أو سرعة عالية للانعطاف. '
        'إن كانت البوصلة سليمة فانظر إلى الثاني والثالث؛ فالمركبة التي لا تستطيع الدوران بهذا الضيق لا "تلتقط" النقطة أبداً.'),
  look=('NTUN.WpDist azalmıyor ve ATT.Yaw sürekli dönüyor mu; GPS rotası (GPS.GCrs) ile ATT.Yaw uyuşuyor mu; STER.SteerOut doygun mu?',
        'Is NTUN.WpDist not decreasing while ATT.Yaw keeps rotating; does the GPS course (GPS.GCrs) agree with ATT.Yaw; is STER.SteerOut saturated?',
        'هل NTUN.WpDist لا يتناقص بينما ATT.Yaw يدور باستمرار؛ هل يطابق مسار GPS (GPS.GCrs) قيمة ATT.Yaw؛ وهل STER.SteerOut مشبع؟'),
  fix=('WP_RADIUS ≥ TURN_RADIUS yapın, keskin dönüşlerde hızı düşürün (WP_SPEED / görevde DO_CHANGE_SPEED); yön uyuşmuyorsa önce pusulayı düzeltin.',
       'Make WP_RADIUS ≥ TURN_RADIUS, slow down for sharp turns (WP_SPEED / DO_CHANGE_SPEED in the mission); if the heading disagrees fix the compass first.',
       'اجعل WP_RADIUS ≥ TURN_RADIUS، وخفّض السرعة في المنعطفات الحادة (WP_SPEED / DO_CHANGE_SPEED في المهمة)؛ وإن لم يتطابق الاتجاه فأصلح البوصلة أولاً.')),
 'rv_compass_motor': dict(cause='compass', chart='c_mag', icon='🧲', veh='Rover', params=['COMPASS_USE', 'COMPASS_ORIENT', 'COMPASS_MOTCT'],
  title=('Pusula ve büyük motor akımları', 'Compass and large motor currents', 'البوصلة وتيارات المحركات الكبيرة'),
  rule=('Kara araçlarında pusula uçaklardan daha zor durumdadır: gövde çeliği, büyük fırçalı motorlar ve kalın güç kabloları pusulaya çok yakındır. Uzmanlar paletli araçlarda '
        'manyetik alanın gazla birlikte değiştiğini görünce tartışmayı kısa keser: pusulayı direğe taşıyın, iç pusulayı kapatın.',
        'On ground vehicles the compass has a harder life than on aircraft: chassis steel, big brushed motors and thick power cables sit close to it. When experts see the field '
        'changing with throttle on a skid-steer vehicle the discussion is short: move the compass up a mast, disable the internal compass.',
        'البوصلة في المركبات الأرضية في وضع أصعب منها في الطائرات: فولاذ الهيكل والمحركات الكبيرة ذات الفرش وكابلات الطاقة السميكة قريبة منها. وعندما يرى الخبراء أن المجال '
        'يتغيّر مع الخانق في مركبة انزلاقية يُختصر النقاش: انقل البوصلة إلى سارية وعطّل البوصلة الداخلية.'),
  look=('MAG.MagX/Y/Z büyüklüğü THR.ThrOut ile birlikte mi değişiyor; düz giderken ATT.Yaw ile GPS.GCrs farkı.', 'Does the MAG.MagX/Y/Z magnitude move with THR.ThrOut; the ATT.Yaw vs GPS.GCrs difference while driving straight.',
        'هل يتغير مقدار MAG.MagX/Y/Z مع THR.ThrOut؛ والفرق بين ATT.Yaw وGPS.GCrs أثناء السير المستقيم.'),
  fix=('Pusulayı en az 30–50 cm yukarı/uzağa alın; aracın üzerinde kalibre edin (büyük araçta "Large Vehicle MagCal"); CompassMot yapın; mümkünse GPS yönü (moving baseline) kullanın.',
       'Move the compass at least 30–50 cm up/away; calibrate on the vehicle ("Large Vehicle MagCal" for big vehicles); run CompassMot; use GPS yaw (moving baseline) if possible.',
       'أبعد البوصلة 30–50 سم على الأقل لأعلى/للخارج؛ وعايرها على المركبة ("Large Vehicle MagCal" للمركبات الكبيرة)؛ وأجرِ CompassMot؛ واستخدم اتجاه GPS (خط أساس متحرك) إن أمكن.')),
 'rv_gps_yaw': dict(cause='compass', chart='c_ekf', icon='🛰', veh='Rover', params=['EK3_SRC1_YAW', 'GPS_TYPE2', 'GPS_MB1_TYPE'],
  title=('GPS ile yön (moving baseline) ve EKF yön sıfırlamaları', 'GPS yaw (moving baseline) and EKF yaw resets', 'الاتجاه من GPS (خط أساس متحرك) وإعادات ضبط اتجاه EKF'),
  rule=('Pusulanın güvenilmediği araçlarda (çelik gövde, tekne) uzmanlar iki RTK alıcıyla GPS yönünü önerir. Ancak tek alıcıyla EK3_SRC1_YAW=2 seçmek ya da alıcıların sırasını '
        'karıştırmak "EKF yaw reset" mesajları ve rotadan sapmayla sonuçlanır.',
        'On vehicles where the compass cannot be trusted (steel chassis, boats) experts recommend GPS yaw with two RTK receivers. But choosing EK3_SRC1_YAW=2 with a single receiver, or '
        'mixing up the receiver order, ends in "EKF yaw reset" messages and path deviation.',
        'في المركبات التي لا يوثق فيها بالبوصلة (هيكل فولاذي، قوارب) يوصي الخبراء باتجاه GPS بجهازي RTK. لكن اختيار EK3_SRC1_YAW=2 بجهاز واحد أو خلط ترتيب الجهازين '
        'ينتهي برسائل "EKF yaw reset" وانحراف عن المسار.'),
  look=('MSG içinde "yaw reset", "GPS yaw"; GPS2/GPA yön doğruluğu; XKF4.SH (yön inovasyonu).', '"yaw reset" and "GPS yaw" in MSG; GPS2/GPA heading accuracy; XKF4.SH (heading innovation).',
        '"yaw reset" و"GPS yaw" في MSG؛ ودقة الاتجاه في GPS2/GPA؛ وXKF4.SH (ابتكار الاتجاه).'),
  fix=('İki alıcının anten mesafesini ve GPS_POS*/GPS_MB1_OFS değerlerini doğru girin; yön kaynağını pusula yedekli (EK3_SRC2_YAW=1) yapın.',
       'Enter the antenna separation and GPS_POS*/GPS_MB1_OFS correctly; keep a compass fallback for yaw (EK3_SRC2_YAW=1).',
       'أدخل المسافة بين الهوائيين وقيم GPS_POS*/GPS_MB1_OFS بدقة؛ واجعل البوصلة مصدراً احتياطياً للاتجاه (EK3_SRC2_YAW=1).')),
 'rv_crash_check': dict(cause='stuck', chart='c_rv_speed', icon='🧱', veh='Rover', params=['FS_CRASH_CHECK', 'CRASH_ANGLE'],
  title=('"Crash: Going to HOLD" gerçekte "araç takıldı" demektir', '"Crash: Going to HOLD" really means "the vehicle is stuck"', '"Crash: Going to HOLD" تعني فعلياً "المركبة عالقة"'),
  rule=('ArduRover\'ın kaza denetimi, gaz verildiği hâlde araç birkaç saniye ilerleyemezse ya da CRASH_ANGLE\'ı aşacak kadar devrilirse devreye girer. Forumda bu mesajı görenlerin '
        'çoğu aracın bir engele dayandığını, çamura saplandığını ya da ESC\'nin çıkış vermediğini (ör. kalibrasyonsuz ESC, ters gaz) bulur.',
        'ArduRover\'s crash check fires when the vehicle cannot move for a few seconds despite throttle, or tips past CRASH_ANGLE. Most forum users who see this message find '
        'the vehicle was against an obstacle, stuck in mud, or the ESC was not driving (e.g. uncalibrated ESC, reversed throttle).',
        'يتفعّل فحص الاصطدام في ArduRover عندما تعجز المركبة عن الحركة بضع ثوانٍ رغم الخانق أو تميل أكثر من CRASH_ANGLE. معظم من يرى هذه الرسالة في المنتدى يجد '
        'أن المركبة كانت مستندة إلى عائق أو عالقة في الطين أو أن ESC لا يعطي خرجاً (مثل ESC غير معاير أو خانق معكوس).'),
  look=('ERR Subsys 12 / "Crash" mesajı anında THR.ThrOut yüksek mi, THR.Speed ve WENC sıfır mı; öncesinde hız ani mi düştü (çarpışma) yoksa hiç mi artmadı (takılma)?',
        'At the ERR Subsys 12 / "Crash" message: is THR.ThrOut high, are THR.Speed and WENC zero; did speed drop suddenly before (collision) or never build up (stuck)?',
        'عند ERR Subsys 12 / رسالة "Crash": هل THR.ThrOut مرتفع وTHR.Speed وWENC صفريان؛ وهل هبطت السرعة فجأة قبلها (اصطدام) أم لم ترتفع أبداً (تعلّق)؟'),
  fix=('Engeli kaldırın ya da rotayı değiştirin; ESC\'yi kalibre edin; tekne ve yavaş araçta FS_CRASH_CHECK=0 düşünün; engel algılayıcı ekleyin.',
       'Remove the obstacle or change the route; calibrate the ESC; consider FS_CRASH_CHECK=0 on boats and very slow vehicles; add obstacle sensing.',
       'أزل العائق أو غيّر المسار؛ عاير ESC؛ وفكّر في FS_CRASH_CHECK=0 للقوارب والمركبات البطيئة جداً؛ وأضف استشعار العوائق.')),
 'rv_pivot': dict(cause='steering', chart='c_rv_drive', icon='↺', veh='Rover', params=['WP_PIVOT_ANGLE', 'WP_PIVOT_RATE', 'WP_PIVOT_DELAY'],
  title=('Paletli araçta yerinde dönüş (pivot)', 'Pivot turns on skid-steer vehicles', 'الدوران في المكان في المركبات الانزلاقية'),
  rule=('Paletli/kayarak dönen araçlar keskin köşeleri yerinde dönerek alır. Pivot açısı ve hızı araca göre değildir de; çok hızlı pivot paletleri kaydırır ve yönü taşırır, '
        'çok yavaşı güçsüz motorda hiç dönmez (gaz tavanda, dönüş yok).',
        'Skid-steer/tracked vehicles take sharp corners by turning on the spot. If pivot angle and rate do not suit the vehicle, a fast pivot slips the tracks and overshoots the heading, '
        'a slow one never starts on a weak motor (throttle at max, no rotation).',
        'تأخذ المركبات الانزلاقية/المجنزرة المنعطفات الحادة بالدوران في المكان. وإذا لم تناسب زاوية الدوران ومعدله المركبة فالدوران السريع يُزلق الجنازير ويتجاوز الاتجاه، '
        'والبطيء لا يبدأ أبداً مع محرك ضعيف (خانق عند الأقصى دون دوران).'),
  look=('Pivot sırasında sol/sağ RCOU çıkışları zıt yönde mi, STER.TurnRate istenene ulaşıyor mu, ATT.Yaw hedefi aşıyor mu?',
        'During a pivot are the left/right RCOU outputs opposite, does STER.TurnRate reach the demand, does ATT.Yaw overshoot the target?',
        'أثناء الدوران في المكان هل مخرجا RCOU الأيسر والأيمن متعاكسان، وهل يبلغ STER.TurnRate المطلوب، وهل يتجاوز ATT.Yaw الهدف؟'),
  fix=('WP_PIVOT_RATE\'i aracın ACRO\'da ölçülen dönüş hızının %70–80\'ine ayarlayın; WP_PIVOT_ANGLE 60° iyi başlangıçtır; WP_PIVOT_DELAY ile yön oturmasını bekletin.',
       'Set WP_PIVOT_RATE to 70–80% of the turn rate measured in ACRO; WP_PIVOT_ANGLE 60° is a good start; use WP_PIVOT_DELAY to let the heading settle.',
       'اضبط WP_PIVOT_RATE على 70–80% من معدل الدوران المقاس في ACRO؛ وWP_PIVOT_ANGLE 60° بداية جيدة؛ واستخدم WP_PIVOT_DELAY ليستقر الاتجاه.')),
 'rv_boat': dict(cause='nav', chart='c_rv_nav', icon='🚤', veh='Rover', params=['FRAME_CLASS', 'LOIT_RADIUS', 'FS_CRASH_CHECK'],
  title=('Teknede rüzgâr, akıntı ve konum tutma', 'Wind, current and station-keeping on boats', 'الرياح والتيار وتثبيت الموقع في القوارب'),
  rule=('Teknede kara aracından farklı olarak araç dururken bile sürüklenir. Uzmanlar FRAME_CLASS=2\'yi (tekne kipi) şart koşar, kaza denetimini kapattırır ve LOITER yarıçapını '
        'teknenin dönebildiği kadar büyük tutar. Dalgada pusula ve ivmeölçer de kara aracına göre daha gürültülüdür.',
        'Unlike a ground vehicle a boat drifts even when stopped. Experts insist on FRAME_CLASS=2 (boat behaviour), have the crash check turned off and keep the LOITER radius '
        'as large as the boat can turn. In waves the compass and accelerometers are also noisier than on land.',
        'بخلاف المركبة الأرضية ينجرف القارب حتى وهو متوقف. يشترط الخبراء FRAME_CLASS=2 (سلوك القارب)، ويطلبون تعطيل فحص الاصطدام وإبقاء نصف قطر LOITER '
        'بالقدر الذي يستطيع القارب الدوران فيه. وفي الأمواج تكون البوصلة ومقاييس التسارع أكثر ضجيجاً منها على اليابسة.'),
  look=('LOITER\'da NTUN.WpDist ve THR.ThrOut; rüzgâr/akıntıya karşı gaz tavana dayanıyor mu; ATT.Roll yalpa genliği.', 'NTUN.WpDist and THR.ThrOut in LOITER; does throttle saturate against wind/current; ATT.Roll rolling amplitude.',
        'NTUN.WpDist وTHR.ThrOut في LOITER؛ هل يتشبّع الخانق ضد الرياح/التيار؛ وسعة تمايل ATT.Roll.'),
  fix=('FRAME_CLASS=2, FS_CRASH_CHECK=0; LOIT_RADIUS\'u büyütün; itki yetmiyorsa CRUISE_* ve pervaneyi gözden geçirin; uçuş kartını su sıçramasından ve titreşimden koruyun.',
       'FRAME_CLASS=2, FS_CRASH_CHECK=0; increase LOIT_RADIUS; if thrust is short review CRUISE_* and the prop; protect the flight controller from spray and vibration.',
       'FRAME_CLASS=2 وFS_CRASH_CHECK=0؛ زد LOIT_RADIUS؛ وإن كان الدفع غير كافٍ فراجع CRUISE_* والمروحة؛ واحمِ لوحة التحكم من رذاذ الماء والاهتزاز.')),
 'rv_brushed': dict(cause='motor', chart='c_rv_drive', icon='⚙', veh='Rover', params=['MOT_PWM_TYPE', 'MOT_THR_MIN', 'MOT_PWM_FREQ'],
  title=('Fırçalı motor sürücüleri ve ölü bölge', 'Brushed motor drivers and the dead band', 'مشغلات المحركات ذات الفرش والمنطقة الميتة'),
  rule=('Ucuz fırçalı motor sürücüleri ve şanzımanlı araçlar düşük gazda hiç hareket etmez; hız denetimi o bölgede "gaz veriyorum ama gitmiyor" diye I terimini şişirir, sonra araç fırlar. '
        'Uzmanlar MOT_PWM_TYPE\'ın sürücüyle eşleşmesini ve MOT_THR_MIN ile ölü bölgenin atlanmasını ister.',
        'Cheap brushed drivers and geared vehicles do not move at low throttle; in that band the speed controller winds up its I term ("I\'m giving throttle but it won\'t go"), then the vehicle lurches. '
        'Experts want MOT_PWM_TYPE to match the driver and the dead band skipped with MOT_THR_MIN.',
        'لا تتحرك مشغلات الفرش الرخيصة والمركبات ذات التروس عند الخانق المنخفض؛ وفي هذا النطاق يضخّم متحكم السرعة حد I ("أعطي خانقاً ولا تتحرك") ثم تندفع المركبة. '
        'يطلب الخبراء أن يطابق MOT_PWM_TYPE المشغل وأن تُتخطى المنطقة الميتة بـ MOT_THR_MIN.'),
  look=('Kalkışta THR.ThrOut yükselirken THR.Speed ne zaman sıfırdan ayrılıyor; PIDA.I birikiyor mu?', 'At start-off, at what THR.ThrOut does THR.Speed leave zero; does PIDA.I wind up?',
        'عند بدء الحركة عند أي قيمة لـ THR.ThrOut يغادر THR.Speed الصفر؛ وهل يتراكم PIDA.I؟'),
  fix=('Aracın kımıldamaya başladığı gazı MOT_THR_MIN\'e yazın; sürücü türüne göre MOT_PWM_TYPE (3/4) ve frekans seçin; ESC kalibrasyonu yapın.',
       'Write the throttle at which the vehicle starts creeping into MOT_THR_MIN; choose MOT_PWM_TYPE (3/4) and frequency for the driver; calibrate the ESC.',
       'اكتب الخانق الذي تبدأ عنده المركبة بالحركة في MOT_THR_MIN؛ واختر MOT_PWM_TYPE (3/4) والتردد حسب المشغل؛ وعاير ESC.')),
 'rv_wheel_enc': dict(cause='setup', chart='c_rv_drive', icon='🛞', veh='Rover', params=['WENC_TYPE', 'WENC_CPR', 'WENC_RADIUS', 'WENC_POS_Y'],
  title=('Tekerlek enkoderi: yön, yarıçap ve kayma', 'Wheel encoders: direction, radius and slip', 'مشفّرات العجلات: الاتجاه ونصف القطر والانزلاق'),
  rule=('Enkoderli araçlarda EKF hızı tekerlekten alır. Enkoder ters sayıyorsa araç ileri giderken EKF geri gittiğini sanır ve navigasyon tamamen bozulur; yarıçap yanlışsa hız yanlış, '
        'paletli araçta kayma enkoderi güvenilmez kılar.',
        'With wheel encoders the EKF takes speed from the wheels. If an encoder counts backwards the EKF thinks the vehicle reverses while it drives forward and navigation collapses; a wrong '
        'radius gives a wrong speed, and track slip makes encoders unreliable on skid-steer vehicles.',
        'مع مشفّرات العجلات يأخذ EKF السرعة من العجلات. وإذا عدّ المشفّر عكسياً يظن EKF أن المركبة ترجع وهي تتقدم فتنهار الملاحة؛ ونصف القطر الخاطئ يعطي سرعة خاطئة، '
        'والانزلاق في المركبات الانزلاقية يجعل المشفّرات غير موثوقة.'),
  look=('WENC.RPM0/RPM1 işareti RCOU çıkışıyla aynı mı; WENC mesafesi GPS mesafesiyle uyumlu mu?', 'Does the WENC.RPM0/RPM1 sign match the RCOU output; does WENC distance agree with GPS distance?',
        'هل تطابق إشارة WENC.RPM0/RPM1 خرج RCOU؛ وهل تتفق مسافة WENC مع مسافة GPS؟'),
  fix=('Ters enkoderde A/B pinlerini değiştirin (ya da WENC_CPR\'yi eksi yapın); WENC_RADIUS\'u ölçün; paletli araçta enkoderi EKF hız kaynağı yapmadan önce kaymayı değerlendirin.',
       'For a reversed encoder swap the A/B pins (or make WENC_CPR negative); measure WENC_RADIUS; on tracked vehicles assess slip before using encoders as the EKF velocity source.',
       'للمشفّر المعكوس بدّل الطرفين A/B (أو اجعل WENC_CPR سالباً)؛ وقِس WENC_RADIUS؛ وفي المجنزرات قيّم الانزلاق قبل اعتماد المشفّرات مصدراً لسرعة EKF.')),
 'rv_failsafe': dict(cause='radio', chart='c_sticks', icon='📡', veh='Rover', params=['FS_ACTION', 'FS_THR_ENABLE', 'FS_TIMEOUT', 'FS_GCS_ENABLE'],
  title=('Rover failsafe: HOLD mu RTL mi?', 'Rover failsafe: HOLD or RTL?', 'طوارئ Rover: HOLD أم RTL؟'),
  rule=('Kara aracında en güvenli failsafe çoğunlukla HOLD\'dur (araç durur); RTL ancak eve giden yol temizse güvenlidir. FS_ACTION=0 olan araçlar radyo kaybında son komutla '
        'gitmeye devam eder; forumdaki "araç kaçtı" konularının bir kısmı budur.',
        'On a ground vehicle the safest failsafe is usually HOLD (the vehicle stops); RTL is safe only if the way home is clear. Vehicles with FS_ACTION=0 keep going on their last '
        'command after radio loss; some of the "my rover ran away" threads are exactly this.',
        'في المركبة الأرضية تكون HOLD غالباً أكثر طوارئ أماناً (تتوقف المركبة)؛ وRTL آمنة فقط إن كان طريق العودة خالياً. والمركبات ذات FS_ACTION=0 تستمر بآخر أمر '
        'بعد فقدان الراديو؛ وبعض مواضيع "هربت مركبتي" هي هذا بالضبط.'),
  look=('RCIN.C3 FS_THR_VALUE altına iniyor mu; MODE nedeni "Radio failsafe" mi; failsafe sonrası THR.ThrOut sıfıra iniyor mu?', 'Does RCIN.C3 drop below FS_THR_VALUE; is the MODE reason "Radio failsafe"; does THR.ThrOut go to zero after the failsafe?',
        'هل ينخفض RCIN.C3 تحت FS_THR_VALUE؛ وهل سبب MODE هو "Radio failsafe"؛ وهل يصبح THR.ThrOut صفراً بعد الطوارئ؟'),
  fix=('FS_ACTION=2 (HOLD) ya da 1 (RTL), FS_THR_ENABLE=1, FS_TIMEOUT 1,5 s; vericiyi kapatıp yerde test edin.', 'FS_ACTION=2 (HOLD) or 1 (RTL), FS_THR_ENABLE=1, FS_TIMEOUT 1.5 s; test on the ground by switching the transmitter off.',
       'FS_ACTION=2 (HOLD) أو 1 (RTL)، وFS_THR_ENABLE=1، وFS_TIMEOUT 1.5 ث؛ واختبر على الأرض بإطفاء جهاز الإرسال.')),
 'rv_power_rough': dict(cause='power', chart='c_bat', icon='🔌', veh='Rover', params=['BATT_MONITOR', 'BRD_VBUS_MIN'],
  title=('Sert zeminde log kesiliyor: konnektör ve besleme', 'Log stops on rough ground: connectors and supply', 'توقف السجل على الأرض الوعرة: الموصلات والتغذية'),
  rule=('Uçağın aksine kara aracı sürekli sarsılır. Sürüş sırasında log aniden biten ve disarm kaydı olmayan konularda uzmanlar önce gevşek batarya konnektörünü, ince BEC kablosunu ve '
        'motor çekişinde düşen kart gerilimini sorar.',
        'Unlike an aircraft a ground vehicle is shaken constantly. In threads where the log ends abruptly mid-drive with no disarm, experts first ask about a loose battery connector, '
        'a thin BEC lead and the board voltage sagging under motor load.',
        'بخلاف الطائرة تهتز المركبة الأرضية باستمرار. وفي المواضيع التي ينتهي فيها السجل فجأة أثناء السير دون فك تسليح يسأل الخبراء أولاً عن موصل بطارية مرتخٍ '
        'وسلك BEC رفيع وانخفاض جهد اللوحة تحت حمل المحرك.'),
  look=('POWR.Vcc (kart beslemesi) sürüşte düşüyor mu; BAT.Volt gazla birlikte ne kadar çöküyor; son saniyelerde IMU ivmesi sarsıntı gösteriyor mu?', 'Does POWR.Vcc (board supply) dip while driving; how far does BAT.Volt sag with throttle; does IMU acceleration show jolts in the last seconds?',
        'هل ينخفض POWR.Vcc (تغذية اللوحة) أثناء السير؛ وكم يهبط BAT.Volt مع الخانق؛ وهل تُظهر تسارعات IMU صدمات في الثواني الأخيرة؟'),
  fix=('Konnektörleri kilitli tipe çevirin, kabloları bağlayın; motor beslemesinden ayrı, yeterli akımlı bir BEC kullanın; kartı sönümleyiciyle monte edin.', 'Use locking connectors and tie the cables down; use a separate, adequately rated BEC from the motor supply; mount the board on dampers.',
       'استخدم موصلات بقفل واربط الكابلات؛ واستخدم BEC منفصلاً عن تغذية المحرك وبتيار كافٍ؛ وركّب اللوحة على مخمدات.')),
 'rv_avoid': dict(cause='stuck', chart='c_rv_speed', icon='🚧', veh='Rover', params=['AVOID_ENABLE', 'PRX1_TYPE', 'OA_TYPE', 'AVOID_MARGIN'],
  title=('Engelden kaçınma: algılayıcı yoksa görev rotası güvenli olmalı', 'Obstacle avoidance: without sensors the route must be safe', 'تجنّب العوائق: بدون حساسات يجب أن يكون المسار آمناً'),
  rule=('Otomatik görevdeki çarpışmaların çoğu otopilot arızası değil, rotaya giren bir engeldir. Uzmanlar ya rotayı engelden temizlemeyi ya da yakınlık algılayıcısı + BendyRuler/Dijkstra '
        'kaçınmasını önerir; geofence de ikinci emniyet katmanıdır.',
        'Most collisions in auto missions are not an autopilot failure but an obstacle in the route. Experts recommend either clearing the route or a proximity sensor plus BendyRuler/Dijkstra '
        'avoidance; a geofence is the second safety layer.',
        'معظم الاصطدامات في المهام الآلية ليست عطلاً في الطيار الآلي بل عائقاً في المسار. ينصح الخبراء إما بتنظيف المسار أو بحساس قرب مع تجنّب BendyRuler/Dijkstra؛ '
        'والسياج الجغرافي طبقة أمان ثانية.'),
  look=('Çarpışma anından önce THR.DesSpeed hâlâ yüksek mi (otopilot engeli görmedi); PRX mesajı var mı; görev noktası engelin içinden mi geçiyor (harita)?',
        'Before the impact is THR.DesSpeed still high (the autopilot did not see the obstacle); is there a PRX message; does the mission line pass through the obstacle (map)?',
        'قبل الاصطدام هل كان THR.DesSpeed ما زال مرتفعاً (لم يرَ الطيار الآلي العائق)؛ وهل توجد رسالة PRX؛ وهل يمر خط المهمة عبر العائق (الخريطة)؟'),
  fix=('Rotayı ve WP_RADIUS kesişimlerini haritada kontrol edin; PRX + OA_TYPE ve AVOID_ENABLE açın; FENCE ile sınır çizin; hızı görüş/algılama mesafesine göre seçin.',
       'Check the route and WP_RADIUS overlaps on the map; enable PRX + OA_TYPE and AVOID_ENABLE; draw a boundary with FENCE; choose speed for the sensing distance.',
       'افحص المسار وتقاطعات WP_RADIUS على الخريطة؛ وفعّل PRX مع OA_TYPE وAVOID_ENABLE؛ وارسم حدوداً بـ FENCE؛ واختر السرعة حسب مسافة الاستشعار.')),
 'rv_rtk': dict(cause='gps', chart='c_gps', icon='📍', veh='Rover', params=['GPS_TYPE', 'EK3_POSNE_M_NSE', 'GPS_INJECT_TO'],
  title=('RTK düzeltmesi kesilince araç neden kayıyor?', 'Why the vehicle shifts when RTK corrections drop', 'لماذا تنزاح المركبة عند انقطاع تصحيحات RTK؟'),
  rule=('Santimetre doğruluk isteyen (tarım, biçme, ölçüm) Rover görevlerinde RTK fix\'ten float\'a/3D\'ye düşüş konumu birkaç dakikada metrelerce kaydırır; EKF bu sıçramayı "GPS glitch" sayar. '
        'Uzmanlar telemetri bağlantısının ve baz istasyonu konumunun sabitliğini sorar.',
        'In Rover missions needing centimetre accuracy (farming, mowing, surveying) a drop from RTK fixed to float/3D shifts the position by metres within minutes; the EKF sees the jump as a "GPS glitch". '
        'Experts ask about the telemetry link and whether the base station position is fixed.',
        'في مهام Rover التي تتطلب دقة سنتيمترية (الزراعة، القص، المسح) يؤدي الهبوط من RTK fixed إلى float/3D إلى إزاحة الموقع أمتاراً خلال دقائق؛ ويعدّ EKF القفزة "GPS glitch". '
        'يسأل الخبراء عن وصلة القياس عن بُعد وثبات موقع المحطة الأرضية.'),
  look=('GPS.Status (6 = RTK fixed, 5 = float); GPA.HAcc; düzeltme gelişini gösteren MAV/RAD ve "GPS glitch" mesajları.', 'GPS.Status (6 = RTK fixed, 5 = float); GPA.HAcc; MAV/RAD showing correction flow and "GPS glitch" messages.',
        'GPS.Status (6 = RTK fixed، 5 = float)؛ GPA.HAcc؛ وMAV/RAD لتدفق التصحيحات ورسائل "GPS glitch".'),
  fix=('Telemetri/NTRIP bağlantısını güçlendirin, baz konumunu sabit girin; float\'a düşünce görevi duraklatan bir Lua/koşul kullanın; ikinci GPS ile karışım (GPS_AUTO_SWITCH).',
       'Strengthen the telemetry/NTRIP link and fix the base position; use a Lua script/condition that pauses the mission on float; blend with a second GPS (GPS_AUTO_SWITCH).',
       'قوِّ وصلة القياس/NTRIP وثبّت موقع المحطة؛ واستخدم سكربت Lua/شرطاً يوقف المهمة عند float؛ وادمج مع GPS ثانٍ (GPS_AUTO_SWITCH).')),
 'rv_rollover': dict(cause='control', chart='c_att', icon='🙃', veh='Rover', params=['ATC_TURN_MAX_G', 'CRUISE_SPEED', 'CRASH_ANGLE'],
  title=('Hızlı virajda devrilme', 'Rolling over in fast turns', 'الانقلاب في المنعطفات السريعة'),
  rule=('Yüksek ağırlık merkezli araçlar (kamyon, robot kollu platform) hızlı keskin dönüşte devrilir. Uzmanlar yanal ivmeyi ATC_TURN_MAX_G ile sınırlamayı ve görevde dönüşten önce '
        'hızı düşürmeyi öğütler; devrilme sonrasında kaza denetimi motorları keser.',
        'Vehicles with a high centre of gravity (trucks, platforms with arms) roll over in fast sharp turns. Experts advise limiting lateral acceleration with ATC_TURN_MAX_G and slowing '
        'before turns in the mission; after the rollover the crash check stops the motors.',
        'تنقلب المركبات ذات مركز الثقل المرتفع (الشاحنات، المنصات ذات الأذرع) في المنعطفات الحادة السريعة. ينصح الخبراء بتحديد التسارع الجانبي بـ ATC_TURN_MAX_G '
        'وخفض السرعة قبل المنعطفات في المهمة؛ وبعد الانقلاب يوقف فحص الاصطدام المحركات.'),
  look=('ATT.Roll dönüşte büyüyor mu; STER.LatAcc ve DesLatAcc; devrilme öncesi THR.Speed.', 'Does ATT.Roll grow in the turn; STER.LatAcc and DesLatAcc; THR.Speed before the rollover.',
        'هل يكبر ATT.Roll في المنعطف؛ وSTER.LatAcc وDesLatAcc؛ وTHR.Speed قبل الانقلاب.'),
  fix=('ATC_TURN_MAX_G\'yi düşürün (ör. 0,3–0,6), görevde dönüş öncesi hız sınırlayın, ağırlığı alçaltın; CRASH_ANGLE ile devrilmede motorların kesilmesini sağlayın.',
       'Lower ATC_TURN_MAX_G (e.g. 0.3–0.6), limit speed before turns in the mission, lower the mass; let CRASH_ANGLE cut the motors on a rollover.',
       'خفّض ATC_TURN_MAX_G (مثلاً 0.3–0.6)، وحدّد السرعة قبل المنعطفات في المهمة، واخفض الكتلة؛ واجعل CRASH_ANGLE يوقف المحركات عند الانقلاب.')),
}

GOLDEN = [
    ('Önce MANUAL\'da yönleri doğrulayın: sağ sağdır, ileri ileridir.', 'First verify directions in MANUAL: right is right, forward is forward.', 'تحقق أولاً من الاتجاهات في MANUAL: اليمين يمين والأمام أمام.'),
    ('Ayar sırası: CRUISE_* → hız PID → direksiyon FF/PID → L1.', 'Tuning order: CRUISE_* → speed PID → steering FF/PID → L1.', 'ترتيب الضبط: CRUISE_* ← PID السرعة ← FF/PID التوجيه ← L1.'),
    ('Dönüp duran araçta önce pusulaya, sonra WP_RADIUS\'a bakın.', 'For a circling rover check the compass first, then WP_RADIUS.', 'في المركبة الدائرة انظر إلى البوصلة أولاً ثم WP_RADIUS.'),
    ('"Crash" mesajı çoğu zaman "takıldım" demektir.', 'A "Crash" message usually means "I am stuck".', 'رسالة "Crash" تعني غالباً "أنا عالقة".'),
    ('Pusulayı motorlardan ve çelikten uzak bir direğe alın.', 'Put the compass on a mast away from motors and steel.', 'ضع البوصلة على سارية بعيدة عن المحركات والفولاذ.'),
    ('Kara aracında en güvenli failsafe çoğunlukla HOLD\'dur.', 'On a ground vehicle the safest failsafe is usually HOLD.', 'في المركبة الأرضية أكثر طوارئ أماناً غالباً HOLD.'),
    ('Teknede kaza denetimini kapatın, tekne kipini açın.', 'On a boat turn the crash check off and boat mode on.', 'في القارب عطّل فحص الاصطدام وفعّل نمط القارب.'),
    ('Zikzak varsa önce direksiyon salınımını, sonra L1\'i ayırt edin.', 'If it weaves, tell steering oscillation from L1 first.', 'إن وُجد تعرّج فميّز أولاً تذبذب التوجيه عن L1.'),
    ('Sarsıntı her şeyi gevşetir: konnektörleri kilitleyin.', 'Shaking loosens everything: lock your connectors.', 'الاهتزاز يُرخي كل شيء: اقفل الموصلات.'),
    ('Görev rotası engel içinden geçmesin; algılayıcı yoksa hız düşük olsun.', 'Never route through obstacles; without sensors keep speed low.', 'لا تمرر المسار عبر العوائق؛ وبدون حساسات أبقِ السرعة منخفضة.'),
]
