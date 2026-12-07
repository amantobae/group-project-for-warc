# Кодбук для ручной разметки (шаг 5, валидация)

Разметчики A и B работают **независимо** и не смотрят файлы друг друга. Каждый открывает свой лист (`validation/A/<field>.csv` или `validation/B/<field>.csv`) и для каждого ответа ставит отметки.

Все примеры ниже — реальные фрагменты из отчётов. Ответы, которые попали в листы разметки, в примеры не брались.

## Общие правила

1. **Можно ставить несколько опций.** Поставьте `1` в каждой подходящей колонке, остальные оставьте пустыми.
2. **Если ничего не подходит**, ничего не отмечайте и напишите в `other` короткую причину, например `other: advice to professor` или `other: unclear`. Строка без единой отметки и с пустым `other` считается неразмеченной и выпадает из подсчёта.
3. **Activities: только темы без метода работы.** Если в ответе перечислено только, *над чем* работали («thesis, arguments, structure»), а *как* работали не сказано, напишите в `other`: `topics only`. Если метод назван хотя бы для одной темы, отметьте этот метод.
4. **Отменённая или пустая сессия** (студент не пришёл, сессия отменена, работать было не над чем): в `other` пишется `no session`, опции не ставятся.
5. Отмечайте **по смыслу**, а не по ключевым словам. «He didn't shy away from asking questions» означает активного студента, а не пассивного.
6. Отмечайте только то, что **написано в ответе**, и не додумывайте. Если в ответе одна общая фраза, ставьте только то, что она прямо говорит.
7. Можно одновременно отметить опцию и что-то написать в `other`, если часть ответа не подходит ни под одну опцию.
8. Не меняйте `row_id` и текст ответа. Сохраняйте файл в CSV (UTF-8, разделитель — запятая). В LibreOffice выбирайте «Keep current format».

После разметки запускается `evaluate_validation.py`. Расхождения A и B вручную не разбираются: консенсус — ответы, где A и B совпали (решение команды).

---

## activities_took_place — *как* проходила работа на сессии

Опции описывают **метод работы**. Тема работы (тезис, аргументы, источники) уже есть в поле `session_focus`, отдельно её не отмечаем (см. правило 3).

### Outlining / restructuring
Составляли или переделывали план (outline, reverse outline), меняли порядок частей, перестраивали абзацы или аргументы.
- ✅ «we restructured both arguments together»
- ✅ «did the reverse outline»
- ❌ «requirements of the structure»: названа только тема, метода нет → `other: topics only`.

### Explained concepts, examples, essay type
Репетитор объяснял понятие, правило или требования жанра (argumentative, synthesis, cause-effect…), показывал примеры, рисовал схему на доске.
- ✅ «I explained the basics of argumentative essays»
- ✅ «we actively used the whiteboard for mind mapping»
- ❌ «analysis of the Synthesis essay»: жанр назван, но не сказано, что его объясняли → `other: topics only`.

### Brainstorming
Вместе генерировали идеи, искали тему или аргументы, делали free writing или mind map ради идей.
- ✅ «so we worked on generating ideas»
- ✅ «Tutee was generating ideas»
- ❌ «simply needed some guidance on structuring his ideas»: идеи уже были, их упорядочивали → **Outlining / restructuring**. Это решение команды: organizing ideas относится к структуре.

### Feedback, revision & editing
Репетитор давал комментарии, указывал на ошибки, вместе правили предложения, грамматику, формулировки или разбирали комментарии профессора.
- ✅ «I pointed out a grammatical error to him»
- ✅ «We worked on making some sentences clearer»
- ❌ «we went through her essay together»: прочитали текст, но не сказано про комментарии или правки → **Read the draft together**.

### Read the draft together (incl. aloud)
Читали или просматривали черновик студента вместе, в том числе вслух.
- ✅ «We went through Sati's draft»
- ✅ «so we read it together»
- ❌ «made a draft outline for further writing»: составляли план, а не читали черновик → **Outlining / restructuring**.

### Guiding questions / discussion
Репетитор задавал наводящие вопросы, обсуждали вопросы студента, шла открытая дискуссия по тексту или теме.
- ✅ «I asked critical questions»
- ✅ «discuss a couple of questions that she had prepared»
- ❌ «why limiting freedom might be beneficial»: это содержание эссе, а не метод → `other: topics only`.

### Set agenda / plan next steps
В начале ставили цели и agenda по запросу студента, в конце обсуждали, что делать дальше.
- ✅ «We set an agenda based on student's requests»
- ✅ «I asked him about next steps»
- ❌ «The session did go according to our agenda»: это оценка хода сессии, а не действие → ничего не ставить, `other: evaluation, not activity`.

---

## reason_for_rating — почему поставлена такая оценка

### Progress on content
За сессию продвинулся сам текст: появились или улучшились идеи, структура, тезис, аргументы, язык; сработали приёмы репетитора.
- ✅ «The student successfully completed the first stages of his writing»
- ✅ «we made a lot of grammatical improvements»
- ❌ «the tutee got ideas how to improve own paper»: текст ещё не изменился, студент понял, *как* его улучшить → **Student knows next steps / how to improve**.

### Student knows next steps / how to improve
Студент ушёл с пониманием, что делать дальше, с планом доработки, или понял, в чём проблемы текста.
- ✅ «tutee knows what to do next»
- ✅ «Created a roadmap for revision»
- ❌ «The tutee got a clear idea of the prompt»: прояснили задание, а не следующие шаги → **Questions, concerns or assignment clarified**.

### Student engaged & comfortable
Студент был активен, вовлечён, открыт к обсуждению, сам задавал вопросы, ему было комфортно, он остался доволен.
- ✅ «he was open to discussion»
- ✅ «greatly participated in discussions»
- ❌ «All questions were answered»: речь о том, что вопросы закрыты, а не об активности → **Questions, concerns or assignment clarified**.

### Session goals achieved
Цели и agenda сессии выполнены. Сюда же относится общая положительная оценка без конкретной причины («effective», «productive», «went well»).
- ✅ «We reached overall objectives of the session that we put in the beginning»
- ✅ «everything was done in accordance with the set agenda»
- ❌ «Session was helpful for student as he already revised his essay during session»: названа конкретная причина, работа над текстом → **Progress on content**.

### Questions, concerns or assignment clarified
Ответили на вопросы студента, сняли его беспокойство, разобрали задание, prompt или комментарии профессора.
- ✅ «We also went through every comment of the professor»
- ✅ «The tutee got a clear idea of the prompt»
- ❌ «as the student was highly engaged in completing assignments I gave him»: «assignments» здесь — задания репетитора, речь о вовлечённости → **Student engaged & comfortable**.

### Limitations: time / lateness
Сессию ограничило время: студент опоздал, сессия была короткой, закончилась раньше, пришлось спешить.
- ✅ «The student was late to the session»
- ✅ «Session was a 25 mins long»
- ❌ «Student was late and did not come prepared»: опоздание отмечаем здесь, а неподготовленность — `other: unprepared`. Отдельной опции для неё нет, поэтому `other` нужно заполнить. Отдельно: «The session went beyond the limit of 45 mins» без жалобы на нехватку времени — это не ограничение.

### Student passive / reluctant
Студент был пассивен, неохотно участвовал, стеснялся, молчал, сопротивлялся изменениям.
- ✅ «The student was a bit reluctant»
- ✅ «The tutee was not actively involved in the session but was quite reluctant to introduce any changes»
- ❌ «He didn't shy away from asking questions»: отрицание, студент как раз активен → **Student engaged & comfortable**.

---

## main_reason_for_challenges — главная причина трудностей студента

### Essay structure/organization
Проблемы с устройством текста: план, порядок частей, абзацы, введение и заключение, переходы, фокус.
- ✅ «her essay had broken structure»
- ✅ «the paragraphs became overloaded»
- ❌ «The student struggled because she was not familiar with structure of argumentative essay»: причина — незнакомый жанр → **Unfamiliar essay type (genre)**.

### Thesis, ideas & argumentation
Трудности с тезисом, с тем, чтобы придумать или развить идеи и аргументы, с глубиной анализа, пересказ вместо анализа.
- ✅ «Coming up with the arguments»
- ✅ «overreliance on the retelling»
- ❌ «He makes the quotes do the analysis for him»: проблема в работе с цитатами → **Evidence/sources/citations**.

### Understanding the prompt or readings
Студент не понял задание, prompt, инструкции или требования профессора, или не понял прочитанный текст.
- ✅ «Not properly understanding a prompt»
- ✅ «The main challenge was figuring out how to approach the prompt»
- ❌ «he hadn't fully read the assigned texts»: текст не прочитан, то есть не подготовился, а не не понял → **Low independent effort / AI reliance**.

### Lack of experience/skills
Мало опыта академического письма вообще: первое эссе, нет навыков, новичок. Конкретный жанр не назван.
- ✅ «It was her first time to write an essay»
- ✅ «Just the lack of experience»
- ❌ «This likely made the writing process feel overwhelming»: описано состояние студента → **Emotional/motivation**.

### Evidence/sources/citations
Поиск, выбор и интеграция источников и цитат, объяснение доказательств, оформление ссылок, плагиат.
- ✅ «making sure evidence was cited properly»
- ✅ «connecting information from multiple sources»
- ❌ «not properly comprehending what is a thesis statement» → **Thesis, ideas & argumentation**.

### Unfamiliar essay type (genre)
Студент не знает требований конкретного жанра: argumentative, synthesis, cause-effect, literature review, motivation letter и т.п.
- ✅ «Writing argumentative essay for the first time»
- ✅ «Not properly understanding what is a synthesis essay»
- ❌ «It was her first academic essay»: жанр не назван, речь об опыте вообще → **Lack of experience/skills**.

### Language: clarity, grammar, English
Грамматика, словарь, неуклюжие или неясные предложения, многословие, слабый английский.
- ✅ «Awkwardness of his sentences»
- ✅ «He haven't studied in English before»
- ❌ «This made the essay less focused»: проблема в фокусе текста, а не в языке → **Essay structure/organization**.

### Time management/planning
Не хватило времени, поздно начал, близкий дедлайн; если сказано, почему нет черновика, то из-за времени.
- ✅ «Not having spent enough time on the draft»
- ✅ «Tutee had lack of time that's why he did not write the full draft»
- ❌ «I also think he haven't started working on his draft paper»: причина (время) не названа → **Low independent effort / AI reliance**.

### No significant challenge
Репетитор прямо пишет, что серьёзных трудностей не было.
- ✅ «He didnt have any challenges»
- ✅ «No visible challenges were noticed»
- ❌ «I believe she is doing very well but just overthinking»: трудность всё-таки названа → **Emotional/motivation**.

### Emotional/motivation
Неуверенность, страх, стресс, тревога, низкая мотивация, перегруженность, усталость.
- ✅ «She wasn't really confident about her essay»
- ✅ «I think that student is afraid of giving his ideas»
- ❌ «Not understanding what a motivational letter is»: «motivational» здесь — название жанра → **Unfamiliar essay type (genre)**.

### Low independent effort / AI reliance
Студент не подготовился, не принёс материал, не прочитал тексты, пропускает занятия, пассивно ждёт решения от репетитора, использует AI вместо своей работы.
- ✅ «she said that she usually uses AI on initial stages of writing»
- ✅ «The student did not show anything for us to work with»
- ❌ «Tutee has problems with understanding the class material»: старается, но не понимает → **Understanding the prompt or readings**.

---

## suggested_next_steps — что студенту делать дальше

### Revise structure / develop ideas
Доработать план, порядок, абзацы, переходы, введение и заключение; развить или упорядочить идеи.
- ✅ «The tutee should focus on creating detailed outlines before writing»
- ✅ «checking transitions between paragraphs»
- ❌ «includes clearer links to the source text»: речь о связи с источником → **Strengthen thesis, arguments & evidence**.

### Practice & independent work
Больше практиковаться, писать регулярно, самостоятельно заниматься, укреплять уверенность, планировать время, начинать заранее, читать для общего развития.
- ✅ «She needs to practice more»
- ✅ «I think continuing with activities like free writing»
- ❌ «The professor could give more clear feedback to the tutee»: совет профессору, а не студенту → `other: advice to professor`.

### Strengthen thesis, arguments & evidence
Доработать тезис, аргументы, анализ, подкрепить доказательствами и цитатами, перечитать тексты курса ради содержания.
- ✅ «Explain how quotations support the argument»
- ✅ «be able to draft a strong thesis statement»
- ❌ «will help strengthen both clarity»: речь о ясности языка → **Language: grammar / vocabulary / clarity**.

### Clarify requirements: prompt, professor, class
Перечитать prompt и требования, сходить к профессору или на office hours, задавать вопросы на занятиях.
- ✅ «She should review the prompt carefully»
- ✅ «Increase the communication with professor during office hours in order to seek advice»
- ❌ «he should reread the text to go further with the prompt he chose»: перечитать нужно текст ради содержания, а не prompt → **Strengthen thesis, arguments & evidence**.

### Come back to WARC / more sessions
Прийти в WARC ещё раз, записаться на сессии, работать с репетиторами. Сюда же относятся советы «профессорам стоит направлять студентов в WARC».
- ✅ «Seniors should visit WARC»
- ✅ «To have a WARC tutor to discuss her work on all the stages of development»
- ❌ «The tutee needs to revise his arguments one more time indepedendtely»: самостоятельная доработка без WARC → **Strengthen thesis, arguments & evidence**.

### Nothing needed / already addressed
Трудности уже решены на сессии, студент справляется, дальнейшие шаги не нужны.
- ✅ «Her challenges were addressed during the session»
- ✅ «She is doing very good!»
- ❌ «These challenges should be addressed by adding the explanation»: это будущий шаг, а не решённая проблема → **Strengthen thesis, arguments & evidence**.

### Revise draft / get feedback
Переписать или доработать черновик целиком, присылать черновики, получать обратную связь, peer review.
- ✅ «perhaps send him a couple of drafts before the deadline»
- ✅ «then coming back for the peer-reviewing again»
- ❌ «giving her an example of such a paper might be a good idea»: совет дать образец работы, такой опции нет → `other: sample papers`.

### Language: grammar / vocabulary / clarity
Поработать над грамматикой, словарём, ясностью и простотой предложений, сходить на English Help.
- ✅ «I advised the student to visit English Help sessions as well»
- ✅ «Try to be simpler as possible when it comes to sentences»
- ❌ «Learn more about composition»: composition — это устройство текста → **Revise structure / develop ideas**.
