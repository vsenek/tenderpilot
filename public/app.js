'use strict';
const i18n = (() => {
// Non-DOM consumers use the original English messages.
if(!document.createTreeWalker)return {set:(e,value)=>e.textContent=value,placeholder:()=> 'Unknown'};
const ru = {
  'Source':'Источник',
  'TED + my documents':'TED и мои документы',
  'Sample bids':'Учебные примеры',
  'Bid status':'Статус тендера',
  'Language pair in my profile':'Языковая пара из профиля',
  'First seen today in TED':'Впервые найдено сегодня в TED',
  'Reset filters':'Сбросить фильтры',
  'Results':'Найдено',
  'How estimates work':'Как считаем',
  'For review':'К рассмотрению',
  'At target or above':'Маржа не ниже цели',
  'Check terms':'Уточнить условия',
  'Below target or loss':'Ниже цели или убыток',
  'All':'Все',
  'Open online version ↗':'Открыть онлайн-версию ↗',
  'Offline view. TED updates are available online.':'Статическая версия. Обновление TED доступно онлайн.',
  'No matches. Change the filters or search.':'Ничего не найдено. Измените условия или поисковый запрос.',
  'No notices in this source.':'В этом источнике пока нет тендеров.',
  'Try examples':'Открыть примеры',
  'Last checked':'Проверено',
  'No guaranteed volume.':'Нет гарантированного объёма.',

  'Send the full text of all selected documents to OpenAI for this review only.':'Отправить полный текст всех выбранных документов в OpenAI только для этого разбора.',
  'Server rules':'Правила сервера','Rules + OpenAI':'Правила + OpenAI',
  'AI extraction unavailable. Showing local matches only.':'OpenAI недоступен. Показаны результаты проверки по правилам.',
  'The server saves reviews. Use public or redacted documents.':'Сервер сохраняет разборы. Используйте открытые или обезличенные документы.',
  'New today':'Новые за сегодня','Pilot & sample':'Пилот и пример разбора','Privacy & terms':'Условия и данные',
  'Missing source word count':'Нет объёма в исходных словах','Buyer price unknown':'Нет цены заказчика',
  'Advance unknown':'Аванс не указан','Missing payment term':'Нет срока оплаты',
  'Language directions':'Языковые пары','Requirements by document':'Требования по документам',
  'Select up to six public files (4 MiB total). Files stay on this device.':'До шести публичных файлов (всего 4 МиБ). Обработка на устройстве.',
  'Check the document or paste its text.':'Проверьте документ или вставьте текст.',
  'Use up to six files, 4 MiB total.':'До шести файлов общим размером до 4 МиБ.',
  "TenderPilot · Agency workspace": "TenderPilot · Кабинет бюро",
  "TenderPilot": "TenderPilot",
  "Tender radar": "Тендеры",
  "Bid review": "Разбор заявки",
  "Product case": "О проекте",
  "Agency profile": "Профиль бюро",
  "Refresh TED": "Обновить TED",
  "Potential matches": "Могут подойти",
  "Language matches": "Совпадают языки",
  "Meets target": "Маржа не ниже цели",
  "Missing terms": "Не хватает данных",
  "Excluded": "Исключены",
  "My documents": "Мои документы",
  "All notices": "Все тендеры",
  "Try sample bids": "Посмотреть примеры",
  "History": "История",
  "New review": "Новый разбор",
  "Review a tender": "Разбор тендера",
  "Close": "Закрыть",
  "Tender text": "Текст тендера",
  "Use example": "Вставить пример",
  "Analyze tender": "Разобрать тендер",
  "View source": "Открыть исходник",
  "Add to radar": "Добавить в тендеры",
  "Was this review useful?": "Разбор был полезен?",
  "Yes": "Да",
  "No": "Нет",
  "Contract terms": "Условия договора",
  "Expand a term to check the original wording.": "Раскройте условие, чтобы увидеть цитату из документа.",
  "Quote planner": "Расчёт цены",
  "EUR · excl. VAT": "EUR · без НДС",
  "Proposed quote (€)": "Цена предложения (€)",
  "Source words": "Слов в оригинале",
  "All-in cost (€/word)": "Себестоимость (€/слово)",
  "Fixed costs (€)": "Постоянные расходы (€)",
  "Target margin (%)": "Целевая маржа (%)",
  "Advance (%)": "Аванс (%)",
  "Pay suppliers on day": "День оплаты исполнителям",
  "Collect balance on day": "День получения остатка",
  "Job profit": "Прибыль",
  "Margin": "Маржа",
  "Cash needed": "Нужно средств",
  "Use minimum quote": "Применить минимальную цену",
  "Cash position": "Остаток средств",
  "Day 0 is acceptance. Any advance arrives by day 0. Costs are paid together, and same-day flows are netted. Opening cash is zero. Penalties and financing costs are excluded.": "День 0 — приёмка работы. К этому моменту аванс уже поступил. Все расходы оплачиваются в один день. Поступления и расходы за день суммируются. Начальный остаток равен нулю. Штрафы и стоимость финансирования не учтены.",
  "Export review": "Скачать разбор",
  "TenderPilot / Product case · Pre-pilot": "TenderPilot / О проекте · До запуска пилота",
  "Can a translation agency afford to win this tender?": "Хватит ли бюро переводов денег на выполнение контракта?",
  "I built TenderPilot with coding agents to test a specific pricing decision. An agency may have enough translators to deliver a job and still lack the cash to pay them before the buyer settles the invoice.": "Я создал TenderPilot с помощью ИИ-агентов, чтобы проверить, как бюро рассчитывает цену заявки. Даже если переводчиков хватает, у бюро может не оказаться денег на оплату их работы до расчёта с заказчиком.",
  "Try the fictional manual tender.": "Попробуйте пример с переводом инструкции.",
  "The buyer offers €9,600. At €7,300 in costs, a 25% margin requires €9,733.34. The quote exceeds the budget by €133.34.": "Заказчик предлагает 9 600 €. При расходах 7 300 € для маржи 25% нужна цена 9 733,34 €. Это на 133,34 € выше бюджета.",
  "Change fixed costs from €500 to €400. The margin now reaches 25%, but the agency needs €7,200 between days 15 and 60. Set the advance to 75% to close the gap. The buyer would have to agree to that term.": "Снизьте постоянные расходы с 500 до 400 €. Маржа достигнет 25%, но с 15-го по 60-й день бюро потребуется 7 200 €. Аванс 75% закроет кассовый разрыв, если заказчик согласится на это условие.",
  "What I chose to automate": "Что я автоматизировал",
  "The server locates six contract terms and shows the original wording. An optional model can propose passages. Code checks each quote against the source, flags conflicting amounts and calculates cash flows in cents. Eligibility and the final bid stay with the estimator.": "Сервер находит шесть условий договора и показывает цитаты. При подключении модели она может предложить фрагменты текста. Код сверяет цитаты с оригиналом, отмечает расхождения в суммах и считает денежные потоки в центах. Специалист бюро проверяет допуск и решает, какую цену предложить.",
  "Where extraction failed": "Где возникли ошибки",
  "Two UK notices put the answer below its label. Using the full excerpt recovered both misses, taking the rules from 8 to 10 matches on 10 labeled excerpts. Eight checks concern dates, one checks word count and one checks lot value. This development set leaves full-document performance and live model accuracy open.": "В двух британских объявлениях значение стояло под названием поля. Когда правила стали учитывать весь фрагмент, число совпадений выросло с 8 до 10 на 10 размеченных фрагментах. Восемь проверок касались дат, одна — количества слов и одна — стоимости лота. Точность на полных документах и при подключённой модели ещё предстоит проверить.",
  "What would change the product decision": "Как проверить пользу продукта",
  "Ask five estimators to price comparable jobs with their spreadsheets and this tool. Measure time to a correct decision and missed exclusions. Investigate any decision-changing error before expanding. Look for an estimator who returns with a second job within a week. No pilot outcomes yet.": "Пять специалистов рассчитают цены сопоставимых заказов в своих таблицах и в TenderPilot. Сравним время до верного решения и число пропущенных ограничений. До расширения пилота разберём каждую ошибку, повлиявшую на решение. Проверим, вернётся ли кто-то со вторым заказом в течение недели. Результатов пилота пока нет.",
  "Agency settings and estimates stay in this browser. Radar deadlines use UTC.": "Настройки бюро и расчёты хранятся в этом браузере. Сроки подачи указаны по UTC.",
  "Enter the language directions and costs your team can deliver. Replace the example rates before quoting.": "Укажите языковые пары и расходы бюро. Перед расчётом замените ставки из примера своими.",
  "Agency name": "Название бюро",
  "Language pairs · ISO codes, comma separated": "Языковые пары · коды ISO через запятую",
  "Business type": "Тип участника",
  "Agency": "Бюро",
  "Individual": "Частный специалист",
  "Services": "Услуги",
  "Written translation": "Письменный перевод",
  "Translation and interpreting": "Письменный и устный перевод",
  "Cost per word (€)": "Себестоимость слова (€)",
  "Standard quote (€/word)": "Стандартная ставка (€/слово)",
  "Fixed cost per bid (€)": "Расходы на заявку (€)",
  "Max words per job": "Максимум слов на заказ",
  "Available cash (€)": "Свободные средства (€)",
  "Cancel": "Отмена",
  "Save and match": "Сохранить и подобрать тендеры",
  "Review history": "История разборов"
};
Object.assign(ru,{
"Commercial companies only. Confirm rates and volumes in the RFQ.":"Только для коммерческих организаций. Сверьте ставки и объёмы с запросом цен.",
"Multiple sublots. Quote one language direction at a time. Check supplier criteria.":"Лот разбит на части. Укажите цену для каждого направления перевода отдельно. Проверьте требования к поставщику.",
"Confirm whether translation can be offered separately from equipment and interpreting.":"Уточните, можно ли предложить письменный перевод отдельно от оборудования и устного перевода.",
"Check delivery and printing requirements in the annexes.":"Проверьте требования к доставке и печати в приложениях.",
"Verify lot structure. Scope also includes accommodation and transport.":"Проверьте состав лотов. В закупку входят проживание и транспорт.",
"Individual collaborator. Daily fees depend on residence.":"Для частного специалиста. Дневная ставка зависит от места жительства.",
"External collaborator call. Check individual eligibility.":"Ищут внешнего специалиста. Проверьте условия для частных исполнителей.",
"Individual translator. Estimated volume across six briefs.":"Для частного переводчика. Указан примерный объём шести записок.",
"Language":"Язык","Filter results":"Фильтр тендеров","Search":"Поиск","Search buyers or titles":"Поиск по заказчику или названию","Paste the tender notice or relevant clauses…":"Вставьте объявление или отдельные условия…",
"Back to notices":"Вернуться к тендерам","Sample values only.":"Данные для примера.","Fictional examples · 80,000 words each. Costs come from your profile.":"В каждом примере 80 000 слов. Расходы взяты из профиля бюро.",
"Example agency":"Пример бюро","Fictional example":"Учебный пример","Sample":"Пример","Example":"Пример","Product documentation":"Документация продукта","Training manuals":"Учебные пособия","Retail catalogue":"Каталог товаров","Fictional terms for comparing quotes. Change the inputs below.":"Условные данные для сравнения цен. Измените значения ниже.",
"Deadline passed":"Срок подачи истёк","Deadline unverified":"Срок не подтверждён","Confirm exact lot deadline and time zone":"Сверьте точное время подачи по лоту и часовой пояс","Companies only":"Только для компаний","Individual applicants only":"Только для частных специалистов","Language mismatch":"Языки не совпадают","Volume above capacity":"Превышен лимит объёма","Interpreting outside profile":"Устный перевод вне профиля","Confirm languages":"Уточните языки","Loss":"Убыток","Below target":"Маржа ниже цели","Unknown":"Нет данных","Need volume":"Уточните объём","Need quote":"Укажите цену","Rate too low":"Ставка слишком низкая","Target above capacity":"Нужный объём превышает лимит","Cash need unknown":"Потребность в средствах неизвестна",
"Indicative quote at your standard rate. The buyer has not committed to this price.":"Расчёт по стандартной ставке. Заказчик эту цену не подтверждал.",
"Buyer volume unconfirmed. Enter a scenario in source words. Leave the quote blank to apply your standard rate.":"Заказчик не подтвердил объём. Укажите число слов в оригинале. Для расчёта по стандартной ставке оставьте цену пустой.",
"Open UNGM notice":"Открыть в UNGM","Open TED notice":"Открыть в TED","Your quote (€)":"Ваша цена (€)","Client pays on day":"День оплаты заказчиком","Check input values":"Проверьте значения","Quote":"Цена","Break-even":"Порог окупаемости","Target quote":"Целевая цена","Profit":"Прибыль","Open bid review":"Разобрать заявку","Save estimate":"Сохранить расчёт","Remove from radar":"Удалить из списка","Reset terms":"Сбросить условия","Save to radar":"Сохранить в тендерах",
"No results here. Choose All notices to inspect exclusions or edit the agency profile.":"Ничего не найдено. Выберите «Все тендеры», чтобы проверить причины исключения, или измените профиль бюро.",
"Checking TED for translation and interpreting notices…":"Ищем тендеры на письменный и устный перевод в TED…",
"Storage unavailable. Changes last until reload.":"Хранилище недоступно. Изменения пропадут при перезагрузке.",
"TED metadata. Confirm lot, time zone, languages, volumes and eligibility in the original notice.":"Данные TED. Сверьте лот, часовой пояс, языки, объём и условия участия с оригиналом.",
"Local":"В браузере","My document":"Мой документ","Imported tender":"Загруженный тендер","Radar":"Тендеры","Browser rules":"Проверка в браузере","Translation tender":"Тендер на перевод","Tender review":"Разбор тендера","Technical manual · EN to DE":"Техническая инструкция · EN → DE",
"Review":"Проверить","No bid":"Не участвовать","Renegotiate":"Обсудить условия","Reprice":"Пересчитать цену","Review funding":"Проверить финансирование","Review eligibility":"Проверить допуск",
"Submission deadline":"Срок подачи","Budget":"Бюджет","Payment term (days)":"Срок оплаты в днях","Penalties":"Штрафы","Eligibility":"Условия участия","Unconfirmed":"Нет подтверждения","No single supporting passage found.":"Не удалось найти однозначную цитату.",
"Payment exceeds 30 days. Check the funding gap.":"Срок оплаты больше 30 дней. Проверьте кассовый разрыв.","Confirm the penalty trigger and cap.":"Уточните основания и предел штрафа.","Verify eligibility before preparing the bid.":"Перед подготовкой заявки проверьте условия участия.","Browser rules only. Check dates and terms against the full notice.":"Разбор выполнен в браузере. Сверьте даты и условия с полным текстом.",
"No guaranteed volume. Confirm the order size before pricing.":"Объём не гарантирован. Уточните размер заказа перед расчётом цены.",
"The isolated document parser is unavailable. Use readable text or TXT.":"Изолированный обработчик документов недоступен. Вставьте читаемый текст или выберите TXT.","Multiple lots. Select the applicable lot and terms before pricing.":"Несколько лотов. Выберите конкретный лот и его условия перед расчётом.","Framework value is not a guaranteed order or lot price. Confirm the actual scope.":"Стоимость рамочного соглашения не гарантирует заказ или цену лота. Уточните объём.","Exact submission cutoff differs or is incomplete by lot. Confirm the original notice.":"Точные сроки подачи различаются или указаны не для всех лотов. Сверьте исходное объявление.","Submission cutoff has passed. Check for an extension.":"Срок подачи истёк. Проверьте продление.","Server connected":"Сервер подключён","Browser only · text and TXT":"В браузере · текст и TXT","The server saves reviews and may send content to OpenAI. Use public or redacted documents.":"Сервер сохраняет разборы и может отправлять текст в OpenAI. Используйте открытые или обезличенные документы.","Local pattern matching. Use one term per line. PDF and DOCX require the server.":"Поиск по шаблонам в браузере. Каждое условие вводите с новой строки. Для PDF и DOCX нужен сервер.",
"Check prefilled amounts and dates. Costs, margin, advance and supplier timing are example assumptions. Convert working days to calendar days.":"Проверьте суммы и даты. Расходы, маржа, аванс и сроки оплаты взяты из примера. Переведите рабочие дни в календарные.",
"Check all fields and enter missing values in EUR.":"Проверьте поля и укажите недостающие суммы в евро.","Reading tender…":"Читаем документ…","Choose a file up to 4 MB.":"Выберите файл до 4 МБ.","Use up to 80,000 characters.":"Максимум 80 000 символов.","Paste the text or start the server for PDF and DOCX.":"Вставьте текст или запустите сервер для PDF и DOCX.","Paste text or select a document.":"Вставьте текст или выберите документ.",
"Loading…":"Загрузка…","History stores reviews. Save estimates to the radar in this browser to restore them.":"Чтобы восстановить расчёт, сохраните его в тендерах в этом браузере.","History clears on reload. Save estimates to the radar in this browser to restore them.":"История очистится при перезагрузке. Чтобы восстановить расчёт, сохраните его в тендерах в этом браузере.","No saved reviews yet.":"Сохранённых разборов пока нет.","Could not load history.":"Не удалось загрузить историю.","Feedback saved.":"Ответ сохранён.","Feedback failed. Retry?":"Ответ не отправлен. Повторить?"
});
Object.assign(ru,{
  'Delete review':'Удалить разбор','Delete failed.':'Не удалось удалить разбор.',
  'Choose TXT, PDF or DOCX.':'Выберите TXT, PDF или DOCX.',
  'UNGM archive':'Архив UNGM','TED live':'Актуальные данные TED','Cached TED':'Копия TED','TED unavailable':'TED недоступен',
  'Archive only':'Только архив','Standard rate estimate':'Расчёт по стандартной ставке',
  'Enter the advance explicitly (0 if none). Convert working days to calendar days.':'Укажите аванс (0, если его нет). Переведите рабочие дни в календарные.',
  'New tender':'Новый тендер','No active results. Check filters, import a tender or try sample bids.':'Ничего не найдено. Проверьте фильтры, загрузите тендер или откройте примеры.',
  'Cached TED results are separate from active notices.':'Копия TED доступна отдельно от текущих тендеров.',
  'Saved on this device.':'Сохранено на этом устройстве.',
  'Saving to radar stores excerpts and estimates in this browser.':'При сохранении в тендерах цитаты и расчёты останутся в этом браузере.',
  'Deadline needs verification':'Требуется проверка срока','Available cash unknown':'Остаток средств неизвестен'
});
const messages = [
 [/^(.+) · (.+) · ([\d.]+)% target$/, '$1 · $2 · цель $3%'],
 [/^Unpriced work uses your €([\d.]+)\/word rate.*$/, 'Если объём известен, а цена нет, используем ставку $1 €/слово. Минимальный объём рассчитан для письменного перевода. Раскройте тендер, чтобы ввести свои данные.'],
 [/^Costs, margin and supplier timing come from (.*)\. Edits here apply to this bid only\.$/,'Расходы, маржа и срок оплаты исполнителям взяты из профиля «$1». Правки действуют только для этой заявки.'],
 [/^Your scenario .* on day (\d+)\. Same-day payments net\.$/,'Введите суммы без НДС. День оплаты всех расходов — $1. Поступления и расходы за день суммируются.'],
 [/^Day (\d+)$/,'День $1'],[/^(-?[\d.]+)% margin$/,'Маржа $1%'],[/^([\d,]+) words for target$/,'Слов для целевой маржи — $1'],
 [/^(€.+) min\.$/,'Минимум $1'],[/^-€(.+) profit$/,'Убыток €$1'],[/^(€.+) profit$/,'Прибыль $1'],[/^(€.+) cash needed$/,'Нужно $1'],[/^Short by (.+)$/,'Не хватает $1'],
 [/^Minimum quote for (.+?)% margin is /,'Минимальная цена при марже $1% — '],
 [/This exceeds the stated budget by /,'Превышение бюджета — '],[/Proposed quote exceeds budget\./,'Цена выше бюджета.'],[/Raise your quote by /,'Увеличьте цену на '],
 [/Funding shortfall:? /,'Не хватает '],[/^8 UNGM notices · snapshot 31 Dec 2026\. /,'8 тендеров UNGM на 31 декабря 2026 г. '],
 [/^8 UNGM notices · 31 Dec 2026\./,'8 тендеров UNGM на 31 декабря 2026 г.'],
 [/(\d+) dated TED results · checked /,'Тендеров TED со сроком подачи — $1. Проверено '],[/Confirm unknown language pairs\./,'Уточните неизвестные языковые пары.'],
 [/TED unavailable\. Showing cached results from /,'TED недоступен. Показаны данные от '],[/TED unavailable\. Showing saved UNGM notices only\./,'TED недоступен. Показаны только сохранённые тендеры UNGM.'],[/TED connection failed/,'Ошибка подключения к TED'],
 [/^Request failed \((\d+)\).*$/,'Ошибка запроса ($1). Проверьте формат и размер файла.']
];
function translate(text){
  if(Object.hasOwn(ru,text))return ru[text];
  if(text.includes(' · ') && !text.startsWith('8 UNGM') && !text.startsWith('Your scenario') && !text.endsWith('% target'))
    return text.split(' · ').map(translate).join(' · ');
  for(const key of ['Quote','Break-even','Target quote','Profit','Cash needed']){
    if(text.startsWith(key+' '))return ru[key]+' '+translate(text.slice(key.length+1));
  }
  for(const label of ['Submission deadline','Budget','Source words','Payment term (days)','Penalties','Eligibility']){
    if(text==='Confirm '+label.toLowerCase()+' in the original document.')return 'Сверьте с оригиналом поле «'+ru[label]+'».';
  }
  let result=text;
  for(const [pattern,replacement] of messages)result=result.replace(pattern,replacement);
  return result.replace(/^Example agency · /,'Пример бюро · ').replace('«Example agency»','«Пример бюро»');
}
let lang=typeof navigator!=='undefined' && navigator.language.startsWith('en')?'en':'ru';
try{const saved=localStorage.getItem('pilot.lang');if(['ru','en'].includes(saved))lang=saved}catch{}
const original=new WeakMap();
function update(node){
  if(!original.has(node))original.set(node,node.data);
  const source=original.get(node);
  node.data=lang==='ru'?source.replace(/\S.*\S|\S/,translate):source;
}
function set(element,value){
  element.textContent=value;
  if(element.firstChild)update(element.firstChild);
}
const buttons=document.querySelectorAll('#languages button');
function apply(next){
  lang=next;
  document.documentElement.lang=lang;
  buttons.forEach(b=>b.setAttribute('aria-pressed',String(b.lang===lang)));
  const walker=document.createTreeWalker(document.documentElement,NodeFilter.SHOW_TEXT);
  while(walker.nextNode()){
    const node=walker.currentNode;
    if(original.has(node))update(node);
  }
  for(const node of document.querySelectorAll('[placeholder],[aria-label]')){
    for(const attr of ['placeholder','aria-label']){
      const key='data-original-'+attr;
      if(!node.hasAttribute(attr))continue;
      if(!node.hasAttribute(key))node.setAttribute(key,node.getAttribute(attr));
      const source=node.getAttribute(key);
      node.setAttribute(attr,lang==='ru'?translate(source):source);
    }
  }
}
const walker=document.createTreeWalker(document.documentElement,NodeFilter.SHOW_TEXT);
while(walker.nextNode()){
  const node=walker.currentNode;
  if(node.data.trim())original.set(node,node.data);
}
buttons.forEach(b=>b.onclick=()=>{
  apply(b.lang);
  try{localStorage.setItem('pilot.lang',lang)}catch{}
});
apply(lang);
return {set,placeholder:()=>lang==='ru'?ru.Unknown:'Unknown',get lang(){return lang}};
})();

const el=id=>document.getElementById(id);
function put(id,value){i18n.set(el(id),value)}
function add(parent,tag,text=''){
  const child=document.createElement(tag);
  i18n.set(child,text);
  parent.append(child);
  return child;
}
const sample=['Technical manual · English to German','Submission deadline: 18 February 2027, 17:00 CET.','Budget: EUR 9,600 excluding VAT.','Volume: 80,000 source words.','Payment: within 60 calendar days of acceptance.','Penalties: 0.5% per day of delay, capped at 10%.','Requirements: ISO 17100 certification and two references.'].join('\n');
const patterns={
  deadline:['Submission deadline',/(?:deadline(?: on)?|closing date|срок подачи)\s*:?\s*(.+)/i],
  budget:['Budget',/(?:budget|value|бюджет|цена)\s*:?\s*((?:€|EUR|GBP|USD|£|\$)?\s*[\d][\d ,.]*\s*(?:EUR|€|USD|GBP|руб|₽)?)/i],
  words:['Source words',/(\d[\d ,]*)\s*(?:source )?(?:words|слов)/i],
  payment_days:['Payment term (days)',/(?:pay|оплат).*?(\d+)\s*(?:calendar |working |рабочих |календарных )?(?:days|дней)/i],
  penalties:['Penalties',/((?:penalt|штраф|неустойк).*)/i],
  requirements:['Eligibility',/((?:requirement|eligibility|требован).*)/i]
};
let online=false,current,scenario,workspaceId='',parserAvailable=false;
const historyItems=[], sources=new Map();
function exactReceiptDeadline(text){
  const labels=[...text.matchAll(/^[ \t]*Deadline for receipt of tenders:[^\r\n]*/gim)];
  if(!labels.length)return undefined;
  const marks=[...text.matchAll(/^[ \t]*(?:\d+(?:\.\d+)*\.[ \t]*)?Lot:[ \t]*LOT-(\d+)\b/gim)];
  if(marks.length){
    if(new Set(marks.map(m=>m[1].replace(/^0+/,''))).size!==marks.length||labels.some(m=>m.index<marks[0].index))return null;
    if(marks.some((m,i)=>labels.filter(l=>l.index>=m.index&&l.index<(marks[i+1]?.index??text.length)).length!==1))return null;
  }else if(labels.length!==1||new Set(Array.from(text.matchAll(/\b(?:sub[ -]?)?lot[\s:–-]+(\d+(?:\.\d+)*)/gi),m=>m[1])).size>1)return null;
  const dates=[];
  for(const label of labels){
    const m=label[0].match(/:\s*(\d{2})\/(\d{2})\/(\d{4})[ \t]+(\d{2}:\d{2}:\d{2})[ \t]+\(UTC([+-]\d{2}:\d{2})\)/i);
    if(!m)return null;
    const day=m[3]+'-'+m[2]+'-'+m[1],offset=m[5].slice(1).split(':').map(Number);
    const time=m[4].split(':').map(Number);
    if(time[0]>23||time[1]>59||time[2]>59)return null;
    const valid=Date.parse(day+'T00:00:00Z'),stamp=Date.parse(day+'T'+m[4]+m[5]);
    if(!Number.isFinite(valid)||new Date(valid).toISOString().slice(0,10)!==day||!Number.isFinite(stamp)||offset[1]>59||offset[0]+offset[1]/60>14)return null;
    dates.push(stamp);
  }
  if(new Set(dates).size!==1)return null;
  return {value:new Date(dates[0]).toISOString(),evidence:labels[0][0].trim()};
}
function local(text){
  const risks=[], fields={};
  const exact=exactReceiptDeadline(text);
  for(const [key,[label,pattern]] of Object.entries(patterns)){
    if(key==='deadline'&&exact!==undefined){
      fields[key]=exact??{value:null,evidence:null};
      if(exact===null)risks.push('Exact submission cutoff differs or is incomplete by lot. Confirm the original notice.');
      continue;
    }
    const prefix=/number of words (?:to be translated is|are approximately)\s+([0-9., ]*\d)/i;
    const lines=text.split(/\r?\n/).filter(line=>key==='words'?
      !/words?\s*(?:per|\/)\s*(?:day|hour|week|month|year)|слов\s+в\s+(?:день|час|неделю|месяц|год)/i.test(line)&&(pattern.test(line)||prefix.test(line)):pattern.test(line));
    const evidence=lines.length===1 ? lines[0] : null;
    let value=evidence ? (evidence.match(pattern)||evidence.match(prefix))[1].trim() : null;
    // Do not fill the planner with the last number of a range or a second lot.
    if(evidence&&['budget','words','payment_days'].includes(key)){
      const amounts=evidence.match(/(?:\d{1,3}(?:[., '  ]\d{3})+|\d+)(?:[.,]\d{1,2})?/g)||[];
      if(amounts.length!==1||!value.replace(/[, ]/g,'').includes(amounts[0].replace(/[, ]/g,'')))value=null;
    }
    if(key==='words'&&value)value=value.replace(/[., ]/g,'');
    fields[key]={value,evidence};
    if(!value) risks.push('Confirm '+label.toLowerCase()+' in the original document.');
  }
  const lots=new Set(Array.from(text.matchAll(/\b(?:sub[ -]?)?lot[\s:–-]+(\d+(?:\.\d+)*)(?![\d.])/gi),m=>m[1].replace(/^0+(?=\d)/,'')));
  if(lots.size>1){
    for(const key of ['budget','words','payment_days'])fields[key]={value:null,evidence:null};
    risks.push('Multiple lots. Select the applicable lot and terms before pricing.');
  }else if(/\bframework agreement\b/i.test(text)&&fields.budget.value!==null){
    fields.budget={value:null,evidence:null};
    risks.push('Framework value is not a guaranteed order or lot price. Confirm the actual scope.');
  }
  if(fields.words.value!==null && /\bno\s+(?:guaranteed\s+(?:minimum\s+)?(?:volume|quantity|word\s+count)|minimum\s+(?:volume|quantity|word\s+count)\s+(?:is\s+)?guaranteed)\b/i.test(text)){
    fields.words={value:null,evidence:null};
    risks.push('No guaranteed volume. Confirm the order size before pricing.');
  }
  if(+fields.payment_days.value>30) risks.push('Payment exceeds 30 days. Check the funding gap.');
  if(fields.penalties.value) risks.push('Confirm the penalty trigger and cap.');
  if(fields.requirements.value) risks.push('Verify eligibility before preparing the bid.');
  risks.push('Browser rules only. Check dates and terms against the full notice.');
  const expired=exact&&Date.parse(exact.value)<=Date.now();
  if(expired)risks.push('Submission cutoff has passed. Check for an extension.');
  return {id:'local-'+Date.now()+'-'+Math.random().toString(36).slice(2),mode:'Browser rules',fields,risks,decision:expired?'No bid':'Review'};
}
async function api(path,body){
  const response=await fetch('/api/'+path,body?{method:'POST',headers:{'Content-Type':'application/json',...(workspaceId?{'X-Pilot-Workspace':workspaceId}:{})},body:JSON.stringify(body)}:{cache:'no-store',signal:AbortSignal.timeout(6000)});
  if(response.ok&&(path==='history'||workspaceId&&online)){
    const id=response.headers.get('X-Pilot-Workspace');
    if(!/^[a-f0-9]{64}$/.test(id)||(workspaceId&&workspaceId!==id))throw Error('Reload to verify account.');
    workspaceId=id;
    if(path==='history'){
      el('aiOption').hidden=response.headers.get('X-Pilot-AI')!=='openai';
      parserAvailable=response.headers.get('X-Pilot-Parser')==='available';
    }
  }
  if(!response.ok) throw Error('Request failed ('+response.status+'). Check the file format and size.');
  if(path!=='feedback') return response.json();
}
function connect(ok){
  online=ok;
  if(!ok){el('aiOption').hidden=true;el('useAI').checked=false;parserAvailable=false}
  put('mode',ok?'Server connected':'Browser only · text and TXT');
  put('privacy',ok?'The server saves reviews. Use public or redacted documents.':'Local pattern matching. Use one term per line. PDF and DOCX require the server.');
  if(!ok&&location.hostname?.endsWith('chatgpt.site')){
    put('mode','PDF · DOCX · TXT');
    put('privacy','Select up to six public files (4 MiB total). Files stay on this device.');
    el('upload').accept='.txt,.pdf,.docx';return;
  }
  el('upload').accept=ok&&parserAvailable?'.txt,.pdf,.docx':'.txt';
  if(ok&&!parserAvailable)put('privacy','The isolated document parser is unavailable. Use readable text or TXT.');
}
function euroBudget(value){
  if(!value || !/^(?:(?:€|EUR|евро)\s*[\d., '  ]+|[\d., '  ]+\s*(?:€|EUR|евро))$/i.test(value)) return '';
  return Number(value.replace(/[^\d.,]/g,'').replace(/[.,](?=\d{3}(?:[.,]|$))/g,'').replace(',','.'))||'';
}
function render(review){
  current=review;
  if(typeof workspace!=='undefined')workspace.onReview(review);
  const source=sources.get(review.id);
  if(el('meter'))el('meter').textContent=review.usage?'ID '+review.id+' · '+review.usage.ms+' ms · '+review.usage.characters+' chars':'';
  put('kind',(source===sample?'Fictional example':'Translation tender')+' · '+(review.mode==='hybrid'?'Rules + OpenAI':review.mode==='rules'?'Server rules':review.mode));
  put('name',source===sample?'Technical manual · EN to DE':'Tender review');
  el('editor').hidden=true;
  el('edit').hidden=!source;
  put('verdict',review.decision);
  put('risks','');
  for(const risk of review.risks) add(el('risks'),'li',risk);
  put('terms','');
  for(const [key,[label]] of Object.entries(patterns)){
    const detail=add(el('terms'),'details');
    const summary=add(detail,'summary',label+(review.fields[key].source==='openai'?' · OpenAI':''));
    if(review.fields[key].value)add(summary,'strong').textContent=review.fields[key].value;
    else add(summary,'strong','Unconfirmed');
    if(review.fields[key].evidence)add(detail,'blockquote').textContent=(review.fields[key].documents?.length?'#'+review.fields[key].documents.join(', ')+' · ':'')+review.fields[key].evidence;
    else add(detail,'blockquote','No single supporting passage found.');
  }
  el('planner').reset();
  if(review.directions){
    const d=add(el('terms'),'details');
    add(d,'summary','Language directions');
    if(!Object.keys(review.directions).length)add(d,'p','Confirm languages');
    for(const [pair,quote] of Object.entries(review.directions))add(d,'blockquote').textContent=pair+' · '+quote;
  }
  if(review.conditions?.length){
    const d=add(el('terms'),'details');add(d,'summary','Requirements by document');
    for(const c of review.conditions)add(d,'blockquote').textContent='#'+c.document+' · '+c.quote;
  }
  el('price').value=euroBudget(review.fields.budget.value);
  const words=String(review.fields.words.value||'');
  el('words').value=/^(?:\d+|\d{1,3}(?:[ .,']\d{3})+)$/.test(words)?words.replace(/\D/g,''):'';
  const payment=review.fields.payment_days;
  el('collect').value=/working|business|рабоч/i.test(payment.evidence)?'':payment.value??'';
  el('advance').value=source===sample?'0':'';
  put('assumptions','Check prefilled amounts and dates. Costs, margin, advance and supplier timing are example assumptions. Convert working days to calendar days.');
  el('feedback').hidden=review.mode==='Browser rules';
  put('question','Was this review useful?');
  el('yes').hidden=el('no').hidden=false;
  if(typeof workspace!=='undefined'){workspace.applyProfile();workspace.restore(review)}
  calculate();
}
function euros(cents){return (cents/100).toLocaleString('en-IE',{style:'currency',currency:'EUR'})}
function calculate(){
  const inputs=Object.fromEntries(Array.from(el('planner').elements,input=>[input.id,input.valueAsNumber]));
  const {price,cost:costs,floor:minimum,gap,ledger}=forecast(inputs,{...inputs,days:inputs.collect});
  const valid=gap!==null&&minimum!==null&&el('planner').checkValidity();
  el('results').hidden=!valid;
  put('invalid',valid?'':'Check all fields and enter missing values in EUR.');
  put('verdict',current.decision);
  if(!valid){scenario=null;return;}
  scenario={inputs,price,costs,minimum,gap,ledger,units:'EUR inputs; calculated amounts in cents'};
  put('profit',euros(price-costs));
  put('margin',((price-costs)*100/price).toFixed(1)+'%');
  put('gap',euros(gap));
  let note='Minimum quote for '+inputs.target+'% margin is '+euros(minimum)+'. ';
  const budget=Math.round(euroBudget(current.fields.budget.value)*100);
  if(budget && minimum>budget) note+='This exceeds the stated budget by '+euros(minimum-budget)+'.';
  else if(budget && price>budget) note+='Proposed quote exceeds budget.';
  else if(price<minimum) note+='Raise your quote by '+euros(minimum-price)+'.';
  scenario.recommendation=current.decision;
  if(current.decision !== 'No bid'){
    const action = budget && minimum > budget ? 'Renegotiate' :
        price < minimum || (budget && price > budget) ? 'Reprice' :
        gap > 0 ? 'Review funding' : 'Review eligibility';
    put('verdict',action);
    scenario.recommendation=action;
  }

  if(typeof workspace!=='undefined') note+=workspace.cashNote(gap);
  put('advice',note);
  el('apply').hidden=price>=minimum || minimum>1e11;
  put('ledger','');
  const max=Math.max(1,...ledger.map(row=>Math.abs(row.balance)));
  for(const row of ledger){
    const line=add(el('ledger'),'div');
    line.className='row';
    add(line,'span','Day '+row.day);
    const track=add(line,'div');
    track.className='track';
    const bar=add(track,'i');
    bar.style.width=Math.abs(row.balance)*100/max+'%';
    if(row.balance<0) bar.className='loss';
    add(line,'b',euros(row.balance));
  }
}
function edit(text){
  el('useAI').checked=false;
  el('editor').hidden=false;
  put('status','');
  el('source').value=text;
  el('upload').value='';
  el('source').focus();
}
el('new').onclick=()=>{edit('');el('editor').scrollIntoView({block:'nearest'})};
el('sample').onclick=()=>edit(sample);
el('edit').onclick=()=>edit(sources.get(current.id));
el('cancel').onclick=()=>{el('editor').hidden=true};
el('upload').onchange=()=>{el('useAI').checked=false;if(el('upload').files.length) el('source').value=''};
el('source').oninput=()=>{el('useAI').checked=false;el('upload').value=''};
el('run').onclick=async()=>{
  const useAI=online&&!el('aiOption').hidden&&el('useAI').checked===true;
  el('useAI').checked=false;
  const files=Array.from(el('upload').files||[]);
  let text=el('source').value.trim();
  el('run').disabled=true;
  put('status','Reading tender…');
  try{
    if(files.length>6||files.reduce((t,f)=>t+f.size,0)>4194304)throw Error('Use up to six files, 4 MiB total.');
    let payload={text},parts=[];
    if(files.length){
      const attachments=[];
      for(const file of files){
        if(!/\.(?:txt|pdf|docx)$/i.test(file.name))throw Error('Choose TXT, PDF or DOCX.');
        if(online&&!parserAvailable&&!/\.txt$/i.test(file.name))throw Error("The isolated document parser is unavailable. Use readable text or TXT.");
        if(!online||/\.txt$/i.test(file.name)){
          const value=await readPublicFile(file);
          if(!value.trim())throw Error('Check the document or paste its text.');
          parts.push(value);attachments.push({text:value});
        }else{
          const bytes=new Uint8Array(await file.arrayBuffer());
          let data='';
          for(let i=0;i<bytes.length;i+=16384)data+=String.fromCharCode(...bytes.subarray(i,i+16384));
          attachments.push({filename:file.name,base64:btoa(data)});
        }
      }
      payload=attachments.length===1?attachments[0]:{attachments};
      text=parts.length===files.length?parts.join('\n\n'):'';
    }else if(!text)throw Error('Paste text or select a document.');
    if(text.length>80000)throw Error('Use up to 80,000 characters.');
    let review;
    if(online){
      if(useAI)payload.use_ai=true;
      try{review=await api('analyze',payload)}
      catch(error){
        if(!text || !(error instanceof TypeError)) throw error;
        connect(false);
      }
    }
    if(!review){review=local(text);historyItems.unshift(review)}
    if(text) sources.set(review.id,text);
    if(!review.directions)review.directions=languagePairs(text);
    if(!review.conditions)review.conditions=(parts.length?parts:[text]).flatMap((p,i)=>p.split(/\r?\n/).filter(l=>/must|shall|ISO\s*\d|mandatory|requirement|требован|обязан|должен/i.test(l)).map(l=>({document:i+1,quote:l.slice(0,360)}))).slice(0,20);
    if(parts.length)for(const f of Object.values(review.fields))if(f.evidence&&!f.documents)f.documents=parts.flatMap((p,i)=>p.includes(f.evidence)?[i+1]:[]);
    render(review);
  }catch(error){put('status',error.message)}
  finally{el('run').disabled=false}
};
el('planner').oninput=calculate;
el('planner').onsubmit=event=>event.preventDefault();
el('apply').onclick=()=>{el('price').value=(scenario.minimum/100).toFixed(2);calculate()};
el('download').onclick=()=>{
  const link=document.createElement('a');
  link.href=URL.createObjectURL(new Blob([JSON.stringify({review:current,scenario},null,2)],{type:'application/json'}));
  link.download='tender-review.json';
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),2000);
};
el('history').onclick=async()=>{
  el('drawer').showModal();
  put('items','');
  put('storage','Loading…');
  try{
    const reviews=online?[...historyItems,...await api('history')]:historyItems;
    put('storage',online?'History stores reviews. Save estimates to the radar in this browser to restore them.':'History clears on reload. Save estimates to the radar in this browser to restore them.');
    if(!reviews.length) put('items','No saved reviews yet.');
    for(const review of reviews){
      const button=add(el('items'),'button',[review.decision,review.fields.deadline.value,review.fields.budget.value,review.mode].filter(Boolean).join(' · '));
      button.onclick=()=>{render(review);el('drawer').close()};
      const remove=add(el('items'),'button','Delete review');
      remove.className='deleteReview';
      remove.onclick=async()=>{
        if(!confirm(i18n.lang==='ru'?'Удалить разбор из истории? Копия в тендерах сохранится.':'Delete from history? A pinned radar copy will remain.'))return;
        remove.disabled=true;
        try{
          const index=historyItems.indexOf(review);
          if(index>=0)historyItems.splice(index,1);
          else await api('delete',{id:review.id});
          sources.delete(review.id);
          button.remove();remove.remove();
          if(current.id===review.id)render(example);
          if(!el('items').children.length)put('items','No saved reviews yet.');
        }catch{remove.disabled=false;put('storage','Delete failed.')}
      };
    }
  }catch{put('storage','Could not load history.')}
};
el('close').onclick=()=>el('drawer').close();
for(const choice of ['yes','no']){
  el(choice).onclick=async()=>{
    const review=current;
    try{
      await api('feedback',{id:review.id,useful:choice==='yes'});
      if(current!==review) return;
      put('question','Feedback saved.');
      el('yes').hidden=el('no').hidden=true;
    }catch{if(current===review) put('question','Feedback failed. Retry?')}
  };
}
const example=local(sample);
sources.set(example.id,sample);
async function initialize(){
  connect(false);
  if(location.protocol.startsWith('http')&&!location.hostname.endsWith('github.io')&&!location.hostname.endsWith('chatgpt.site')){
    try{connect(Array.isArray(await api('history')))}catch{connect(false)}
  }
  render(example);
  window.workspace=startRadar();
  calculate();
  el('createBid').disabled=el('new').disabled=el('history').disabled=el('profile').disabled=false;
}

function languagePairs(text){
  const codes='EN FR DE IT ES RU AR ZH PT KO EL PL NL UK TR BG HR HU RO SL CS DA ET FI GA LV LT MT SK SV'.split(' ');
  const names='english french german italian spanish russian arabic chinese portuguese korean greek polish dutch ukrainian turkish bulgarian croatian hungarian romanian slovenian czech danish estonian finnish irish latvian lithuanian maltese slovak swedish'.split(' ');
  const lookup=Object.fromEntries(names.map((n,i)=>[n,codes[i]]));
  Object.assign(lookup,{английского:'EN',английский:'EN',русского:'RU',русский:'RU',немецкого:'DE',немецкий:'DE',французского:'FR',французский:'FR',испанского:'ES',испанский:'ES'});
  const out={};
  for(const [quote,left,right] of text.matchAll(/([\p{L}]+)(?:\s*(?:→|->|–|-)\s*|\s+(?:into|to|на)\s+)([\p{L}]+)/giu)){
    const a=lookup[left.toLowerCase()]||left.toUpperCase(),b=lookup[right.toLowerCase()]||right.toUpperCase();
    if(codes.includes(a)&&codes.includes(b)&&a!==b)out[a+'-'+b]=quote;
  }
  for(const [quote,to,from,second] of text.toLowerCase().matchAll(/\binto ([a-z]+) from ([a-z]+)(?: and ([a-z]+))?\b/g)){
    for(const src of [from,second])if(lookup[src]&&lookup[to]&&src!==to)out[lookup[src]+'-'+lookup[to]]=quote;
  }
  return out;
}
async function readPublicFile(file){
  if(/\.txt$/i.test(file.name))return file.text();
  try{
    if(/\.pdf$/i.test(file.name)){
      const pdf=await import('./pdf.min.mjs');
      pdf.GlobalWorkerOptions.workerSrc=new URL('./pdf.worker.min.mjs',location.href).href;
      const task=pdf.getDocument({data:new Uint8Array(await file.arrayBuffer()),isEvalSupported:false,useSystemFonts:false,disableFontFace:true});
      try{
        const doc=await task.promise;
        if(doc.numPages>80)throw Error();
        let text='';
        for(let i=1;i<=doc.numPages;i++){
          const page=await (await doc.getPage(i)).getTextContent();
          const value=page.items.map(t=>t.str+(t.hasEOL?'\n':' ')).join('').trim();
          if(!value||text.length+value.length>80000)throw Error();
          text+=value+'\n';
        }
        return text;
      }finally{await task.destroy()}
    }
    const bytes=new Uint8Array(await file.arrayBuffer()),view=new DataView(bytes.buffer);
    const u16=i=>view.getUint16(i,true),u32=i=>view.getUint32(i,true);
    let end=bytes.length-22;
    while(end>=0&&u32(end)!==0x06054b50)end--;
    if(end<0||u16(end+10)>3000)throw Error();
    let xml='';
    for(let i=0,pos=u32(end+16);i<u16(end+10);i++){
      if(u32(pos)!==0x02014b50)throw Error();
      const name=new TextDecoder().decode(bytes.slice(pos+46,pos+46+u16(pos+28)));
      if(name==='word/document.xml'){
        const h=u32(pos+42),start=h+30+u16(h+26)+u16(h+28),method=u16(pos+10);
        if(u32(h)!==0x04034b50||u16(pos+8)&1||![0,8].includes(method)||u32(pos+24)>8000000)throw Error();
        let stream=file.slice(start,start+u32(pos+20)).stream();
        if(method===8)stream=stream.pipeThrough(new DecompressionStream('deflate-raw'));
        const reader=stream.getReader(),decoder=new TextDecoder('utf-8',{fatal:true});
        let size=0;
        while(true){
          const {value,done}=await reader.read();if(done)break;
          if((size+=value.length)>8000000){await reader.cancel();throw Error()}
          xml+=decoder.decode(value,{stream:true});
        }
        xml+=decoder.decode();
        if(size!==u32(pos+24))throw Error();
        break;
      }
      pos+=46+u16(pos+28)+u16(pos+30)+u16(pos+32);
    }
    if(/<!DOCTYPE/i.test(xml)||xml.length>8000000)throw Error();
    const doc=new DOMParser().parseFromString(xml,'application/xml');
    if(doc.querySelector('parsererror'))throw Error();
    return [...doc.getElementsByTagNameNS('*','p')].map(p=>p.textContent).join('\n');
  }catch{throw Error('Check the document or paste its text.')}
}
