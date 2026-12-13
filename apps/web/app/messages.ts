export const languages = ["ru", "kk", "en"] as const;
export type Locale = (typeof languages)[number];
export function messages(lang: Locale) {
  const data = `how|Как это работает|Қалай жұмыс істейді|How it works
refs|Эталоны|Үлгілер|References
pricing|Тарифы|Тарифтер|Pricing
partners|Для вузов|ЖОО үшін|Universities
start|Попробовать|Бастау|Try it
progress|Мой прогресс|Жетістіктерім|My progress
tag|ИИ-наставник по архитектуре|Сәулет бойынша ЖИ тәлімгері|AI architecture tutor
lead|Учит видеть.|Көруге үйретеді.|Learn to see.
accent|Не рисует.|Сен үшін сызбайды.|Draw it yourself.
desc|Загрузи фото рисунка, чертежа или макета. ИИ отметит ошибки и объяснит по шагам, как исправить их своими руками.|Суреттің, сызбаның не макеттің фотосын жүкте. ЖИ қателерді белгілеп, оларды өз қолыңмен қалай түзетуге болатынын қадамдап түсіндіреді.|Upload a drawing, plan or model. Your AI tutor marks mistakes and shows you how to fix them by hand, one step at a time.
check|Проверить работу|Жұмысты тексеру|Review my work
scroll|Листай вниз|Төмен айналдыр|Scroll down
view|Аксонометрия|Аксонометрия|Axonometry
pause|Остановить движение|Қозғалысты тоқтату|Pause motion
play|Включить движение|Қозғалысты қосу|Resume motion
academic_drawing|Академический рисунок|Академиялық сурет|Academic drawing
technical_drawing|Черчение|Сызу|Drafting
axonometry|Аксонометрия|Аксонометрия|Axonometry
composition|Композиция|Композиция|Composition
model_photo|Макетирование|Макет жасау|Model making
privacy|Конфиденциальность|Құпиялық|Privacy
city|Алматы, Казахстан|Алматы, Қазақстан|Almaty, Kazakhstan
menu|Меню|Мәзір|Menu
language|Язык|Тіл|Language
demo|Демо-режим|Демо режимі|Demo mode
example|Пример|Мысал|Example
problem|Пока работа ждёт проверки|Жұмыс тексерілгенше|While you wait for feedback
q|Очередь|Кезек|Waiting
q1|К следующей паре ты уже забыл, где сомневался. Сверь построение, пока карандаш в руке.|Келесі сабаққа дейін қай тұста күмәнданғаныңды ұмытуың мүмкін. Қарындаш қолыңда тұрғанда тексер.|By the next class, you may forget what felt wrong. Check it while the pencil is still in your hand.
q2|За час с репетитором. Пример стоимости индивидуального занятия в Алматы.|Репетитормен бір сағат. Алматыдағы жеке сабақ бағасының мысалы.|An illustrative hourly rate for private tutoring in Almaty.
q3|Без рубрики кафедры чат может предложить новую картинку. Здесь ты получаешь разметку и работаешь сам.|Кафедра өлшемдерінсіз чат жаңа сурет ұсынуы мүмкін. Мұнда белгіленген қатені өзің түзетесің.|Without a rubric, a chatbot may offer a new image. Here you get annotations and make the corrections yourself.
s1|Загрузи фото|Фото жүкте|Upload a photo
s2|Изучи разметку|Белгілерді қара|Read the annotations
s3|Исправь сам|Өзің түзет|Revise by hand
p1|Сними весь лист при ровном свете. Держи камеру параллельно бумаге.|Парақты біркелкі жарықта толық түсір. Камераны қағазға параллель ұста.|Frame the whole sheet in even light. Keep the camera parallel to the paper.
p2|Сверь рёбра с линией схода, сравни ширину граней и проверь границу тени.|Қырлардың бағытын, жақтардың енін және көлеңке шекарасын тексер.|Check edge directions, compare face widths and locate the shadow boundary.
p3|Продли рёбра куба. Сравни ширину граней. Отдели тень вторым слоем штриха.|Текше қырларын соз. Жақтарының енін салыстыр. Көлеңкені тағы бір қабат штрихпен айқында.|Extend the cube edges. Compare face widths. Add a second layer of hatching to the shadow.
live|Разбери свою работу|Жұмысыңды талда|Review a study
library|Эталонная база|Үлгілер қоры|Reference library
ethics|Только работы с открытой лицензией или согласием автора. Каждый эталон проверяет методист.|Тек ашық лицензиясы бар немесе авторы рұқсат берген жұмыстар. Әр үлгіні әдіскер тексереді.|Only open licences or explicit author consent. An educator reviews every reference.
trajectory|Твоя траектория|Даму жолың|Your skill map
weak|Эллипсы требуют внимания|Эллипске көңіл бөл|Focus on ellipses
practice|За 15 минут впиши 8 эллипсов в прямоугольники. Сверь симметрию по обеим осям.|15 минутта 8 тіктөртбұрышқа эллипс сыз. Екі ось бойымен симметриясын тексер.|Draw 8 ellipses inside rectangles in 15 minutes. Check symmetry along both axes.
perspective|Перспектива|Перспектива|Perspective
proportions|Пропорции|Пропорциялар|Proportions
tone|Светотень|Жарық пен көлеңке|Shading
ellipses|Эллипсы|Эллипстер|Ellipses
line_quality|Линия|Сызық|Line quality
section_drawing|Разрезы|Тіліктер|Sections
cleanliness|Аккуратность|Ұқыптылық|Neatness
standards_gost|Стандарты|Стандарттар|Standards
free|Бесплатно|Тегін|Free
freeBody|3 проверки фото в неделю|Аптасына 3 фотоны тексеру|3 photo reviews per week
monthly|Подготовка|Дайындық|Practice
month|мес|ай|mo
unlimited|Безлимитные проверки. Рисунок и черчение к экзаменам, оценка из 100.|Шексіз тексеру. Емтиханға арналған сурет пен сызу, 100 балдық баға.|Unlimited reviews. Exam practice in drawing and drafting, scored out of 100.
intense|Интенсив|Қарқынды курс|Intensive
intenseBody|6 месяцев подготовки перед творческими экзаменами|Шығармашылық емтиханға 6 ай дайындық|6 months of preparation for creative entrance exams
studio|Для студий|Студияларға|For studios
universities|Вузам и колледжам|ЖОО мен колледждерге|Universities and colleges
from|от|бастап|from
offices|Архитектурным бюро|Сәулет бюроларына|Architecture practices
teacherBody|ИИ отмечает технические ошибки до занятия. В примере преподаватель экономит до 60% времени на проверку.|ЖИ сабаққа дейін техникалық қателерді көрсетеді. Мысалда оқытушы тексеру уақытының 60%-ына дейін үнемдейді.|AI flags technical mistakes before class. Our example illustrates up to 60% less review time.
bureauBody|Рейтинг по реальным работам с согласия студентов. Доступ — 50 000 ₸/мес. Подбор стажёра — 100 000 ₸.|Студенттердің келісімімен жұмыстарға негізделген рейтинг. Айына 50 000 ₸. Тағылымгер іріктеу — 100 000 ₸.|A portfolio ranking based on work shared with consent. Access costs ₸50,000/month. A filled internship costs ₸100,000.
wait|Ранний доступ|Ерте қолжетімділік|Early access
join|Записаться|Тіркелу|Join the list
thanks|Ты в списке раннего доступа.|Сен ерте қолжетімділік тізіміндесің.|You’re on the early access list.
role|Роль|Рөл|Role
applicant|Абитуриент|Талапкер|Applicant
student|Студент|Студент|Student
teacher|Преподаватель|Оқытушы|Teacher
bureau|Бюро|Бюро|Practice
failure|Не удалось выполнить запрос. Попробуй ещё раз.|Сұрау орындалмады. Қайталап көр.|Request failed. Try again.
note100|Оси согласованы, контур читается, силуэт уравновешен.|Осьтер үйлескен, контуры анық, пішіні теңгерілген.|Consistent axes, clear contours and a balanced silhouette.
note80|Сверь направления рёбер и пропорции граней.|Қырлардың бағыты мен жақтардың пропорциясын тексер.|Check edge directions and face proportions.
note50|Сначала выстрой общие пропорции и оси.|Алдымен негізгі пропорциялар мен осьтерді белгіле.|Start with overall proportions and axes.
choose|Выбрать фото|Фото таңдау|Choose photo
or|Или выбери пример|Немесе үлгіні таңда|Or choose an example
kind|Дисциплина|Пән|Subject
uni|Вуз или студия (необязательно)|ЖОО немесе студия (міндетті емес)|University or studio (optional)
drop|Перетащи фото сюда|Фотоны осында апар|Drop a photo here
formats|JPEG, PNG, WebP или HEIC до 10 МБ|JPEG, PNG, WebP немесе HEIC, 10 МБ дейін|JPEG, PNG, WebP or HEIC up to 10 MB
uploadNotice|Фото хранится 24 часа. В рабочем режиме снимок передаётся в Gemini.|Фото 24 сағат сақталады. Жұмыс режимінде сурет Gemini жүйесіне жіберіледі.|Photos are kept for 24 hours. Live reviews send the photo to Gemini.
pending|Сверяем работу с рубрикой…|Жұмысты өлшемдермен салыстырып жатырмыз…|Checking the rubric…
history|История разборов|Талдау тарихы|Review history
empty|Здесь появится твой первый разбор.|Алғашқы талдауың осында көрсетіледі.|Your first review will appear here.
review|Разбор работы|Жұмысты талдау|Work review
retry|Другая работа|Басқа жұмыс|Review another
expired|Срок хранения фото истёк.|Фотосуретті сақтау мерзімі аяқталды.|This photo has expired.
fix|План исправления|Түзету жоспары|Correction plan
exercise|Упражнения|Жаттығулар|Exercises
save|Сохранить фото|Фотоны сақтау|Keep photo
saved|Фото сохранено|Фото сақталды|Photo saved
details|Баллы по критериям|Өлшемдер бойынша ұпайлар|Rubric scores
used|Эталоны в сравнении|Салыстыру үлгілері|References used
unavailable|Сервис анализа недоступен. Показан пример, метки условные.|Талдау қызметі қолжетімсіз. Мысалдағы белгілер шартты.|The review service is unavailable. These sample marks are illustrative.
mock|Пример ответа. Метки не отражают ошибки на твоём фото.|Жауап үлгісі. Белгілер фотодағы нақты қателерді көрсетпейді.|Sample feedback. These marks do not diagnose your photo.
minute|мин|мин|min
limit|Лимит проверок исчерпан. Попробуй позже.|Тексеру шегіне жеттің. Кейін қайтала.|Review limit reached. Try again later.
invalid|Проверь формат, расширение и размер фото.|Фото пішімін, кеңейтімін және өлшемін тексер.|Check the image format, file extension and size.
queue|Очередь работ|Жұмыстар кезегі|Review queue
group|Карта ошибок группы|Топтың қателер картасы|Group error map
time|Экономия времени|Үнемделген уақыт|Time saved
all|Все ошибки|Барлық қателер|All issues
top|Студенты в топ-10%|Үздік 10% студент|Top 10% of students
skills|Динамика навыков|Дағдылар өзгерісі|Skills over time
noScore|Мало данных|Дерек жеткіліксіз|Insufficient data
groupExample|Пример расчёта для 10 работ. С разметкой проверка занимает 40 минут вместо 100.|10 жұмысқа арналған мысал. Белгілермен тексеру 100 минуттың орнына 40 минут алады.|Illustration for 10 submissions. With annotations, review takes 40 minutes instead of 100.
privacy1|Фото и разметка|Фото және белгілер|Photos and annotations
privacy2|Мы исправляем ориентацию, удаляем EXIF и храним полноразмерное фото на сервере 24 часа. Сохранённые вручную фото остаются до запроса на удаление. Без сохранения файл удаляется при ближайшей очистке после истечения срока.|Бағдарды түзетіп, EXIF деректерін өшіреміз. Фото серверде 24 сағат сақталады. Өзің сақтаған фото жоюды сұрағанша қалады. Басқа файлдар мерзімі біткен соң келесі тазалау кезінде жойылады.|We correct orientation, strip EXIF and keep the full-size photo on the server for 24 hours. Saved photos remain until you request deletion. Other files are deleted at the next cleanup after expiry.
privacy3|В рабочем режиме уменьшенное фото отправляется в Google Gemini для поиска сходства и анализа вместе с рубрикой и эталонами. Действуют условия Google. Не загружай лица и персональные данные. В демо без ключа фото остаётся на сервере проекта.|Жұмыс режимінде кішірейтілген фото үлгілермен және өлшемдермен бірге Google Gemini жүйесіне салыстыру мен талдау үшін жіберіледі. Google шарттары қолданылады. Бет-жүз бен жеке деректерді жүктеме. Кілтсіз демода фото жоба серверінде қалады.|In live mode the resized photo goes to Google Gemini for matching and assessment with the rubric and references. Google’s terms apply. Avoid faces and personal details. In offline demo mode the photo stays on our server.
privacy4|Случайный идентификатор и язык хранятся в браузере. Баллы, текст, хэш и история хранятся на сервере до удаления по запросу. Email и роль используются для раннего доступа. Загрузки не публикуются автоматически.|Кездейсоқ идентификатор мен тіл браузерде сақталады. Ұпай, мәтін, хэш пен тарих серверде жоюды сұрағанша сақталады. Email мен рөл ерте қолжетімділік үшін қажет. Жұмыстар автоматты түрде жарияланбайды.|A random ID and language are saved in your browser. Scores, text, hash and history remain on the server until deletion is requested. Email and role are used for early access. Uploads are never published automatically.
moderation|Модерация|Модерация|Moderation
candidates|Кандидаты|Үміткерлер|Candidates
approve|Одобрить|Мақұлдау|Approve
reject|Отклонить|Қабылдамау|Reject
permission|Нужно разрешение|Рұқсат қажет|Permission needed
consent|Автор разрешил публикацию и анализ|Автор жариялау мен талдауға рұқсат берді|Author permits publication and analysis
license|Проверенная лицензия|Тексерілген лицензия|Verified licence
notes|Заметка методиста|Әдіскердің пікірі|Review notes
login|Войти|Кіру|Sign in
logout|Выйти|Шығу|Sign out
token|Токен администратора|Әкімші токені|Admin token
reindex|Обновить индекс|Индексті жаңарту|Reindex
source|Источник|Дереккөз|Source
score|Баллы|Ұпай|Score
unknown|Не указано|Көрсетілмеген|Unknown
none|Очередь пуста|Кезек бос|No candidates
open|Открыть|Ашу|Open
done|Готово|Дайын|Done
precision|Метки показывают примерную область. Сверь направление линий и пропорции с натурой.|Белгілер шамамен көрсетілген. Сызықтардың бағыты мен пропорцияларды түпнұсқамен салыстыр.|Marks show approximate areas. Check directions and proportions against the subject.
calibration|Для сравнения использованы учебные плейсхолдеры.|Салыстыру үшін шартты оқу үлгілері қолданылды.|The comparison includes illustrative placeholders.
contact|Связаться|Байланысу|Get in touch
shop|Подбор материалов скоро появится|Материалдар тізімі жақында шығады|Materials guide coming soon
`;
  return Object.fromEntries(
    data
      .trim()
      .split("\n")
      .map((row) => {
        const parts = row.split("|");
        return [parts[0], parts[1 + languages.indexOf(lang)]];
      }),
  );
}
