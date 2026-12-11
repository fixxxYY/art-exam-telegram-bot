# Telegram-бот для экзамена по истории искусства

1. Распакуй ZIP целиком.
2. Открой [@BotFather](https://t.me/BotFather) в Telegram. Отправь `/newbot`, задай имя и получи токен.
3. На Windows дважды щёлкни `run.cmd`. Вставь токен и нажми Enter. Символы при вводе скрыты. Нужен Python 3.10 или новее. Дополнительные библиотеки устанавливать не нужно.
4. Открой бота в Telegram и отправь `/start`.

Бот работает, пока открыто окно с программой и компьютер подключён к интернету. Для запуска через терминал введи `python bot.py`. На сервере задай токен через переменную окружения `BOT_TOKEN`.

## Как тренироваться

- `/start` открывает кнопку «Начать тренировку». Команда `/photo` сразу присылает фото.
- «Показать ответ» добавляет под фото название, эпоху и стиль. «Следующая карточка» присылает новое фото.
- Карточки идут в случайном порядке. В каждом чате изображения не повторяются, пока не закончится весь набор. После перезапуска порядок перемешивается снова.

## Материалы

В наборе 72 карточки. Из архива взяты подписи к изображениям и названия разделов. Десять изображений, которые лежали сразу в двух разделах, объединены. В режиме тренировки ответы скрыты до нажатия кнопки. Если для предмета привычнее назвать художественную традицию или технику, она указана в строке «Стиль».

В нескольких карточках пометки поясняют расхождения с подписями архива. Точная дата отдельных образцов народных промыслов неизвестна. Дата возникновения или развития промысла указана отдельно от даты вещи.

- На фото № 14 — Гудеа, правитель Лагаша. [Метрополитен-музей](https://www.metmuseum.org/art/collection/search/329072)
- Вместо иллюстрации застолья в файле о Королевской золотой чаше использована фотография чаши. Автор фото BabelStone, версия Soerfm, CC0 1.0. [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:British_Museum_Royal_Gold_Cup.jpg) · [Британский музей в Google Arts & Culture](https://artsandculture.google.com/asset/the-royal-gold-cup/zwF4sCRR9JXYHw?hl=en)
- Бронзовая статуя с мыса Артемисион может изображать Зевса или Посейдона. [Министерство культуры Греции](https://olympicgames.culture.gov.gr/en/mithologia/zevs/agalma.html)
- Сведения о происхождении и развитии промыслов. [Гжельский фарфоровый завод](https://farfor-gzhel.ru/lp/Istoriiapromysla/) · [Кировский ОДНТ](https://www.odntkirov.ru/deyatelnost/ne-mat-kult-nasled/elektronnyij-katalog/tradiczionnyie-texnologii-texniki/texnologii-tradiczionnyix-remesel/tradiczionnyie-texnologii-izgotovleniya-dyimkovskoj-glinyanoj-igrushki.html) · [Культура.РФ](https://www.culture.ru/objects/2872/tradicionnaya-tekhnologiya-khokhlomskoi-rospisi-po-derevu)
- Датировка реликвария Святой Фуа. [Туристическое бюро Конк-Марсийака](https://www.tourisme-conques.fr/en/en-conques/the-treasure)
- Материал и история копии Портлендской вазы. [Музей Виктории и Альберта](https://www.vam.ac.uk/articles/josiah-wedgwoods-portland-vase)

`cards.json` содержит ответы, а папка `photos` — изображения. Номер файла соответствует полю `id`. Команда `python bot.py --check` проверяет комплектность карточек без подключения к Telegram.
