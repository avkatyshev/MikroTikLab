'use strict';

// Russian source strings are the keys for labels shared by the markup and the app.
const messages = new Map([
  ['Состояние системы', ['System status', 'Sistēmas stāvoklis']],
  ['Проверяем компоненты стенда…', ['Checking lab components…', 'Pārbauda laboratorijas komponentus…']],
  ['Проверить снова', ['Check again', 'Pārbaudīt vēlreiz']],
  ['Скачать отчёт', ['Download report', 'Lejupielādēt pārskatu']],
  ['Компонент', ['Component', 'Komponents']],
  ['Состояние', ['Status', 'Stāvoklis']],
  ['Подробности', ['Details', 'Informācija']],
  ['Доступно', ['Available', 'Pieejams']],
  ['Требует внимания', ['Needs attention', 'Jāpārbauda']],
  ['Ошибка', ['Error', 'Kļūda']],
  ['Не настроено или выключено', ['Not configured or disabled', 'Nav konfigurēts vai ir izslēgts']],
  ['Нет локального образа', ['No local image', 'Nav lokālā attēla']],
  ['Диск', ['Disk', 'Disks']],
  ['Свободная память', ['Available memory', 'Pieejamā atmiņa']],
  ['Виртуальная сеть', ['Virtual network', 'Virtuālais tīkls']],
  ['Мониторинг устройств', ['Device monitoring', 'Ierīču uzraudzība']],
  ['Каталог MikroTik', ['MikroTik catalog', 'MikroTik katalogs']],
  ['Расхождение портов или соседей', ['Ports or neighbors disagree', 'Porti vai kaimiņi nesakrīt']],
  ['Имя соседа неоднозначно', ['Ambiguous neighbor name', 'Neviennozīmīgs kaimiņa nosaukums']],
  ['Подтверждено с двух сторон', ['Both ends agree', 'Apstiprināts abos galos']],
  ['Нет встречного подтверждения', ['Not confirmed by the other end', 'Otrā galā nav apstiprinājuma']],
  ['Предпросмотр', ['Preview', 'Priekšskatījums']],
  ['В работе', ['Running', 'Izpildē']],
  ['Завершено', ['Completed', 'Pabeigts']],
  ['Истёк срок', ['Expired', 'Termiņš beidzies']],
  ['Требует проверки', ['Needs review', 'Nepieciešama pārbaude']],
  ['Проверено', ['Verified', 'Pārbaudīts']],
  ['Применение', ['Applying', 'Lieto']],
  ['Применено', ['Applied', 'Lietots']],
  ['Откат', ['Rollback', 'Atsaukšana']],
  ['Отменено', ['Rolled back', 'Atsaukts']],
  ['План устарел', ['Plan is stale', 'Plāns ir novecojis']],
  ['Перезагрузка', ['Reboot', 'Pārstartēšana']],
  ['Обновление', ['Upgrade', 'Atjaunināšana']],
  ['Настройка', ['Configuration', 'Konfigurācija']],
  ['Подтверждено', ['Confirmed', 'Apstiprināts']],
  ['Остановка', ['Stopped', 'Apturēts']],
  ['Обслуживание', ['Maintenance', 'Apkope']],
  ['Физические устройства', ['Physical devices', 'Fiziskās ierīces']],
  ['IPv4 управления', ['Management IPv4', 'Pārvaldības IPv4']],
  ['Добавить в список', ['Add to list', 'Pievienot sarakstam']],
  ['Добавьте устройство из разрешённого списка.', ['Add a device from the allowed list.', 'Pievienojiet ierīci no atļauto ierīču saraksta.']],
  ['Коллектор SNMP недоступен', ['SNMP collector unavailable', 'SNMP kolektors nav pieejams']],
  ['Канал управления недоступен', ['Management link unavailable', 'Pārvaldības savienojums nav pieejams']],
  ['SNMPv3 не ответил', ['SNMPv3 did not respond', 'SNMPv3 neatbildēja']],
  ['Опрос SNMPv3: {0} · {1}', ['SNMPv3 polling: {0} · {1}', 'SNMPv3 aptauja: {0} · {1}']],
  ['Адрес не разрешён для коллектора SNMP', ['Address is not allowed for the SNMP collector', 'Adrese nav atļauta SNMP kolektoram']],
  ['Устройство отвечает по SNMPv3', ['Device responds over SNMPv3', 'Ierīce atbild, izmantojot SNMPv3']],
  ['Опрос ещё не выполнялся', ['Device has not been polled yet', 'Ierīce vēl nav aptaujāta']],
  ['Проверить SNMP', ['Check SNMP', 'Pārbaudīt SNMP']],
  ['Соседи LLDP', ['LLDP neighbors', 'LLDP kaimiņi']],
  ['Соседи MNDP', ['MNDP neighbors', 'MNDP kaimiņi']],
  ['Соседи MNDP не обнаружены.', ['No MNDP neighbors found.', 'MNDP kaimiņi nav atrasti.']],
  ['Для MNDP нужен профиль RouterOS HTTPS в политике коллектора.', ['MNDP requires a RouterOS HTTPS profile in the collector policy.', 'MNDP ir nepieciešams RouterOS HTTPS profils kolektora politikā.']],
  ['Сертификат RouterOS не совпадает с сохранённым отпечатком.', ['The RouterOS certificate does not match the saved fingerprint.', 'RouterOS sertifikāts neatbilst saglabātajam nospiedumam.']],
  ['RouterOS отклонил доступ к таблице MNDP.', ['RouterOS denied access to the MNDP table.', 'RouterOS liedza piekļuvi MNDP tabulai.']],
  ['Таблица MNDP через RouterOS HTTPS недоступна.', ['The MNDP table is unavailable over RouterOS HTTPS.', 'MNDP tabula nav pieejama, izmantojot RouterOS HTTPS.']],
  ['Соседи Ethernet', ['Ethernet neighbors', 'Ethernet kaimiņi']],
  ['Туннельные связи', ['Tunnel links', 'Tuneļu savienojumi']],
  ['Другие интерфейсы', ['Other interfaces', 'Citas saskarnes']],
  ['Адрес соседа', ['Neighbor address', 'Kaimiņa adrese']],
  ['Агент не предоставляет таблицы LLDP.', ['The agent does not expose LLDP tables.', 'Aģents nenodrošina LLDP tabulas.']],
  ['Соседи LLDP не обнаружены.', ['No LLDP neighbors found.', 'LLDP kaimiņi nav atrasti.']],
  ['Локальный порт', ['Local port', 'Lokālais ports']],
  ['Сосед', ['Neighbor', 'Kaimiņš']],
  ['Порт соседа', ['Neighbor port', 'Kaimiņa ports']],
  ['Порты не сопоставлены', ['Ports could not be matched', 'Porti nav sasaistīti']],
  ['Список соседей ограничен размером черновика.', ['The neighbor list is limited by the draft size.', 'Kaimiņu sarakstu ierobežo melnraksta apjoms.']],
  ['Предпросмотр черновика', ['Preview draft', 'Melnraksta priekšskatījums']],
  ['Предполагаемые связи требуют подтверждения. Отметьте нужные перед добавлением в топологию.', ['Suggested links require confirmation. Select the links to add to the topology.', 'Iespējamie savienojumi jāapstiprina. Atzīmējiet topoloģijai pievienojamos savienojumus.']],
  ['Опрос выполняется…', ['Polling…', 'Notiek aptauja…']],
  ['Удалить из списка', ['Remove from list', 'Noņemt no saraksta']],
  ['Последний ответ: {0}', ['Last response: {0}', 'Pēdējā atbilde: {0}']],
  ['Последняя проверка: {0}', ['Last check: {0}', 'Pēdējā pārbaude: {0}']],
  ['Административно', ['Administrative', 'Administratīvais']],
  ['Состояние линка', ['Link state', 'Saites stāvoklis']],
  ['Скорость, Мбит/с', ['Speed, Mbit/s', 'Ātrums, Mbit/s']],
  ['Линк поднят', ['Link up', 'Saite aktīva']],
  ['Линк опущен', ['Link down', 'Saite neaktīva']],
  ['Тестирование', ['Testing', 'Testēšana']],
  ['Ожидание', ['Dormant', 'Gaidstāve']],
  ['Порт отсутствует', ['Port not present', 'Ports nav pieejams']],
  ['Нижний уровень недоступен', ['Lower layer down', 'Zemākais slānis neaktīvs']],
  ['Агент не вернул Ethernet-порты.', ['The agent returned no Ethernet ports.', 'Aģents neatgrieza Ethernet portus.']],
  ['Дождитесь завершения текущего опроса SNMP', ['Wait for the current SNMP poll to finish', 'Sagaidiet pašreizējās SNMP aptaujas beigas']],
  ['Импорт черновика', ['Import draft', 'Importēt melnrakstu']],
  ['Импорт черновика топологии', ['Import a topology draft', 'Importēt topoloģijas melnrakstu']],
  ['Черновик топологии (.json)', ['Topology draft (.json)', 'Topoloģijas melnraksts (.json)']],
  ['Экспорты RouterOS (.rsc)', ['RouterOS exports (.rsc)', 'RouterOS eksporti (.rsc)']],
  ['Скачать пример JSON', ['Download JSON example', 'Lejupielādēt JSON piemēru']],
  ['JSON задаёт устройства, порты и связи. Для CHR поле rsc задаёт имя файла экспорта, например R1.rsc.', ['The JSON defines devices, ports and links. Use the rsc field on a CHR to name its export file, such as R1.rsc.', 'JSON norāda ierīces, portus un savienojumus. CHR laukā rsc norādiet eksporta faila nosaukumu, piemēram, R1.rsc.']],
  ['Добавить выбранное', ['Add selected', 'Pievienot atlasīto']],
  ['Проверить файлы', ['Check files', 'Pārbaudīt failus']],
  ['Обновить предпросмотр', ['Refresh preview', 'Atjaunot priekšskatījumu']],
  ['Адаптированный скрипт запуска', ['Adapted startup script', 'Pielāgots palaišanas skripts']],
  ['Исключённые строки', ['Excluded lines', 'Izlaistās rindas']],
  ['Строка {0} · аппаратная настройка', ['Line {0} · hardware setting', '{0}. rinda · aparatūras iestatījums']],
  ['Строка {0} · неподдерживаемая команда или параметр', ['Line {0} · unsupported command or option', '{0}. rinda · neatbalstīta komanda vai parametrs']],
  ['Нет переносимых команд', ['No supported commands', 'Nav atbalstītu komandu']],
  ['Неопределённая связь', ['Uncertain link', 'Nenoteikts savienojums']],
  ['Конфликт портов', ['Port conflict', 'Portu konflikts']],
  ['Недоступный порт или связь с тем же устройством', ['Unavailable port or link to the same device', 'Nepieejams ports vai savienojums ar to pašu ierīci']],
  ['Выбрано устройств: {0}, связей: {1}', ['Selected devices: {0}, links: {1}', 'Atlasītās ierīces: {0}, savienojumi: {1}']],
  ['Черновик добавлен в топологию.', ['Draft added to the topology.', 'Melnraksts pievienots topoloģijai.']],
  ['Превышен допустимый размер файлов черновика (2 МиБ на запрос, 128 КиБ на .rsc).', ['Draft files exceed the size limit (2 MiB per request, 128 KiB per .rsc).', 'Pārsniegts melnraksta failu lieluma limits (2 MiB pieprasījumam, 128 KiB .rsc failam).']],
  ['Некорректный JSON черновика', ['Invalid draft JSON', 'Nederīgs melnraksta JSON']],
  ['Выбраны файлы .rsc с одинаковыми именами', ['Selected .rsc files have duplicate names', 'Atlasīti .rsc faili ar vienādiem nosaukumiem']],
  ['Добавьте указанный файл .rsc', ['Add the specified .rsc file', 'Pievienojiet norādīto .rsc failu']],
  ['Сопоставьте все интерфейсы экспорта', ['Map all interfaces from the export', 'Kartējiet visas eksporta saskarnes']],
  ['Несколько интерфейсов экспорта сопоставлены с одним портом CHR', ['Several exported interfaces map to the same CHR port', 'Vairākas eksportētās saskarnes kartētas uz vienu CHR portu']],
  ['Связей в черновике нет', ['The draft has no links', 'Melnrakstā nav savienojumu']],
  ['Связи', ['Links', 'Savienojumi']],
  ['Устройство CHR', ['CHR device', 'CHR ierīce']],
  ['Правила', ['Rules', 'Kārtulas']],
  ['Скрыть', ['Hide', 'Paslēpt']],
  ['Откатить изменения', ['Roll back changes', 'Atsaukt izmaiņas']],
  ['Применить изменения', ['Apply changes', 'Piemērot izmaiņas']],
  ['Выберите CHR', ['Select a CHR', 'Atlasiet CHR']],
  ['Запустите CHR с RouterOS 7 и дождитесь доступности HTTP.', ['Start the RouterOS 7 CHR and wait for HTTP access.', 'Palaidiet RouterOS 7 CHR un sagaidiet HTTP piekļuvi.']],
  ['Читаю настройки RouterOS…', ['Reading RouterOS settings…', 'Notiek RouterOS iestatījumu nolasīšana…']],
  ['Назначение', ['Assignment', 'Piešķīrums']],
  ['Включить Manager', ['Enable Manager', 'Ieslēgt Manager']],
  ['Включить CAP Client', ['Enable CAP Client', 'Ieslēgt CAP Client']],
  ['Порты прослушивания', ['Listening ports', 'Klausīšanās porti']],
  ['IP-адреса менеджеров', ['Manager IP addresses', 'Pārvaldnieku IP adreses']],
  ['Порты обнаружения', ['Discovery ports', 'Atklāšanas porti']],
  ['Datapath для дополнительных SSID', ['Datapath for additional SSIDs', 'Datapath papildu SSID']],
  ['Типы аутентификации', ['Authentication types', 'Autentifikācijas tipi']],
  ['Защита кадров управления', ['Management frame protection', 'Pārvaldības kadru aizsardzība']],
  ['Диапазон', ['Band', 'Diapazons']],
  ['Частота, МГц', ['Frequency, MHz', 'Frekvence, MHz']],
  ['Ширина канала', ['Channel width', 'Kanāla platums']],
  ['Изоляция клиентов', ['Client isolation', 'Klientu izolācija']],
  ['Обработка трафика', ['Traffic processing', 'Datplūsmas apstrāde']],
  ['Основная конфигурация', ['Main configuration', 'Galvenā konfigurācija']],
  ['Дополнительные конфигурации', ['Additional configurations', 'Papildu konfigurācijas']],
  ['MAC радио', ['Radio MAC', 'Radio MAC']],
  ['Правило выключено', ['Rule disabled', 'Kārtula izslēgta']],
  ['Новый профиль', ['New profile', 'Jauns profils']],
  ['Новое правило', ['New rule', 'Jauna kārtula']],
  ['Добавить в план', ['Add to plan', 'Pievienot plānam']],
  ['План изменений', ['Change plan', 'Izmaiņu plāns']],
  ['Правки в плане: {0}', ['Planned changes: {0}', 'Izmaiņas plānā: {0}']],
  ['Уберите неприменённые правки из плана или примените их перед сменой CHR.', ['Clear or apply the pending changes before switching CHRs.', 'Pirms CHR maiņas izņemiet vai piemērojiet gaidošās izmaiņas.']],
  ['Закрыть окно и сбросить неприменённые правки?', ['Close the window and discard pending changes?', 'Aizvērt logu un atmest gaidošās izmaiņas?']],
  ['Откатить последнюю транзакцию на выбранном CHR?', ['Roll back the last transaction on this CHR?', 'Atsaukt pēdējo transakciju atlasītajā CHR?']],
  ['Для плана доступно не более восьми изменений.', ['A plan can contain up to eight changes.', 'Plānā var būt līdz astoņām izmaiņām.']],
  ['Запись уже есть в плане. Уберите её из плана перед другим действием.', ['This entry is already planned. Remove it from the plan before selecting another action.', 'Ieraksts jau ir plānā. Pirms citas darbības izņemiet to no plāna.']],
  ['Для указанного поля выберите значение.', ['Choose a value for this field.', 'Atlasiet šī lauka vērtību.']],
  ['Изменения применены.', ['Changes applied.', 'Izmaiņas piemērotas.']],
  ['Исходные значения восстановлены.', ['Original values restored.', 'Sākotnējās vērtības atjaunotas.']],
  ['Транзакция требует проверки.', ['The transaction needs review.', 'Transakcija jāpārbauda.']],
  ['План устарел. Повторите предпросмотр.', ['The plan is stale. Preview it again.', 'Plāns ir novecojis. Atkārtojiet priekšskatījumu.']],
  ['Подключённые точки', ['Connected access points', 'Pievienotie piekļuves punkti']],
  ['Открыть список', ['Open list', 'Atvērt sarakstu']],
  ['Регистрации Wi-Fi-клиентов', ['Wi-Fi client registrations', 'Wi-Fi klientu reģistrācijas']],
  ['В этом разделе пока нет записей.', ['There are no entries in this section.', 'Šajā sadaļā vēl nav ierakstu.']],
  ['Пароли Wi-Fi задаются в RouterOS.', ['Set Wi-Fi passphrases in RouterOS.', 'Iestatiet Wi-Fi paroles RouterOS.']],
  ['Встроенные записи и параметры вне поддерживаемых полей доступны для просмотра.', ['Built-in entries and settings outside supported fields are available to view.', 'Iebūvētie ieraksti un iestatījumi ārpus atbalstītajiem laukiem ir apskatāmi.']],
  ['Выше', ['Move up', 'Pārvietot augšup']],
  ['Ниже', ['Move down', 'Pārvietot lejup']],
  ['Убрать из плана', ['Remove from plan', 'Izņemt no plāna']],
  ['Позиция', ['Position', 'Pozīcija']],
  ['Точка', ['Access point', 'Piekļuves punkts']],
  ['Сигнал', ['Signal', 'Signāls']],
  ['Время подключения', ['Connected for', 'Savienojuma ilgums']],
  ["Вход в MikroTik Lab", ["Sign in to MikroTik Lab", "Pieteikties MikroTik Lab"]],
  ["Параметры", ["Settings", "Iestatījumi"]],
  ["Системные", ["System", "Sistēma"]],
  ["Вход в веб-панель", ["Web panel sign-in", "Pieteikšanās tīmekļa panelī"]],
  ["Требовать имя пользователя и пароль", ["Require a username and password", "Pieprasīt lietotājvārdu un paroli"]],
  ["В режиме без пароля панель доступна всем, кто может открыть её адрес.", ["Without a password, anyone who can reach the panel address can use it.", "Bez paroles panelis ir pieejams ikvienam, kas var atvērt tā adresi."]],
  ["Имя пользователя", ["Username", "Lietotājvārds"]],
  ["Пароль", ["Password", "Parole"]],
  ["Новый пароль", ["New password", "Jaunā parole"]],
  ["От 8 до 128 символов.", ["8 to 128 characters.", "No 8 līdz 128 rakstzīmēm."]],
  ["Повторите пароль", ["Repeat password", "Atkārtojiet paroli"]],
  ["Пароли не совпадают.", ["Passwords do not match.", "Paroles nesakrīt."]],
  ["Токены REST API", ["REST API tokens", "REST API marķieri"]],
  ["Для скриптов передавайте токен в заголовке", ["For scripts, send the token in the header", "Skriptos nosūtiet marķieri galvenē"]],
  ["Чтение и запись", ["Read and write", "Lasīšana un rakstīšana"]],
  ["Отозвать", ["Revoke", "Atsaukt"]],
  ["Токен выпущен", ["Token issued", "Marķieris izsniegts"]],
  ["Токен не выпущен", ["No token issued", "Marķieris nav izsniegts"]],
  ["Токен отозван", ["Token revoked", "Marķieris atsaukts"]],
  ["Скопируйте токен. Он показан один раз.", ["Copy the token. It is shown only once.", "Nokopējiet marķieri. Tas tiek parādīts tikai vienreiz."]],
  ["Продолжить? Прежний токен REST API перестанет действовать.", ["Continue? The previous REST API token will be revoked.", "Turpināt? Iepriekšējais REST API marķieris vairs nedarbosies."]],
  ["Параметры входа сохранены", ["Sign-in settings saved", "Pieteikšanās iestatījumi saglabāti"]],
  ["Укажите имя пользователя длиной от 1 до 64 символов", ["Enter a username with 1 to 64 characters", "Ievadiet lietotājvārdu no 1 līdz 64 rakstzīmēm"]],
  ["Пароль должен содержать от 8 до 128 символов", ["The password must contain 8 to 128 characters", "Parolē jābūt no 8 līdz 128 rakstzīmēm"]],
  ["Вход по паролю выключен", ["Password sign-in is off", "Pieteikšanās ar paroli ir izslēgta"]],
  ["Некорректные параметры входа", ["Invalid sign-in settings", "Nederīgi pieteikšanās iestatījumi"]],
  ["Некорректная операция с токеном REST API", ["Invalid REST API token operation", "Nederīga REST API marķiera darbība"]],
  ["Системные настройки доступны только из панели", ["System settings require a panel session", "Sistēmas iestatījumiem nepieciešama paneļa sesija"]],
  ["Войти", ["Sign in", "Pieteikties"]],
  ["Выйти", ["Sign out", "Izrakstīties"]],
  ["Требуется вход в панель", ["Sign-in is required", "Jāpiesakās panelī"]],
  ["Неверное имя пользователя или пароль", ["Invalid username or password", "Nepareizs lietotājvārds vai parole"]],
  ["Слишком много попыток входа. Повторите через минуту.", ["Too many sign-in attempts. Try again in a minute.", "Pārāk daudz pieteikšanās mēģinājumu. Mēģiniet vēlreiz pēc minūtes."]],
  ["Для доступа к панели используйте HTTPS или локальный SSH-туннель.", ["Use HTTPS or a local SSH tunnel to access the panel.", "Piekļūstiet panelim, izmantojot HTTPS vai lokālu SSH tuneli."]],
  ["Для операции требуется право записи", ["This operation requires write permission", "Darbībai nepieciešama rakstīšanas atļauja"]],
  ["Настройки доступа MCP доступны только из панели", ["MCP access settings require a panel session", "MCP piekļuves iestatījumiem nepieciešama paneļa sesija"]],
  ["Настроить NAT", ["Configure NAT", "Konfigurēt NAT"]],
  ["Настройки NAT", ["NAT settings", "NAT iestatījumi"]],
  ["Режим выхода", ["Access mode", "Piekļuves režīms"]],
  ["Только интернет", ["Internet only", "Tikai internets"]],
  ["Без ограничений", ["Unrestricted", "Bez ierobežojumiem"]],
  ["Исходящий интерфейс Debian", ["Debian outbound interface", "Debian izejošā saskarne"]],
  ["Автовыбор по маршруту при подключении", ["Select by route on connection", "Atlasīt pēc maršruta savienojuma brīdī"]],
  ["Загрузка исходящих интерфейсов…", ["Loading outbound interfaces…", "Notiek izejošo saskarņu ielāde…"]],
  ["Список интерфейсов недоступен. Можно использовать автовыбор.", ["Unable to load the interface list. You can use automatic selection.", "Saskarņu saraksts nav pieejams. Var izmantot automātisko atlasi."]],
  ["Сохранение переподключает это облако NAT.", ["Saving reconnects this NAT cloud.", "Saglabāšana atkārtoti pievieno šo NAT mākoni."]],
  ["Исходящий интерфейс NAT недоступен", ["The NAT outbound interface is unavailable", "NAT izejošā saskarne nav pieejama"]],
  ["Не удалось получить список интерфейсов NAT", ["Could not list NAT interfaces", "Neizdevās iegūt NAT saskarņu sarakstu"]],
  ["Некорректные параметры NAT", ["Invalid NAT settings", "Nederīgi NAT parametri"]],
  ["Для NAT требуется pasta из пакета passt", ["NAT requires pasta from the passt package", "NAT nepieciešama pasta no pakotnes passt"]],
  ["Изоляция NAT ожидает таблицу маршрутов", ["NAT isolation is waiting for the routing table", "NAT izolācija gaida maršrutēšanas tabulu"]],
  ["Не удалось следить за маршрутами для изоляции NAT", ["Could not monitor routes for NAT isolation", "Neizdevās pārraudzīt NAT izolācijas maršrutus"]],
  ["Новый проект", ["New project", "Jauns projekts"]],
  ["Очистить текущий проект?", ["Clear the current project?", "Notīrīt pašreizējo projektu?"]],
  ["Текущий проект", ["Current project", "Pašreizējais projekts"]],
  ["Текущий проект «{0}»", ["Current project: “{0}”", "Pašreizējais projekts “{0}”"]],
  ["Устройства, кабели и роли", ["Devices, cables and roles", "Ierīces, kabeļi un lomas"]],
  ["Диски CHR", ["CHR disks", "CHR diski"]],
  ["Диски ПК", ["PC disks", "Datoru diski"]],
  ["Скрипты запуска и журналы", ["Startup scripts and logs", "Palaišanas skripti un žurnāli"]],
  ["Захваты пакетов", ["Packet captures", "Pakešu tvērumi"]],
  ["Копии отдельных CHR", ["Individual CHR backups", "Atsevišķu CHR rezerves kopijas"]],
  ["Сохранить конфигурацию текущего проекта перед очисткой", ["Save the current project configuration before clearing", "Pirms tīrīšanas saglabāt pašreizējā projekta konfigurāciju"]],
  ["Сохранённые конфигурации и образы RouterOS останутся в каталогах.", ["Saved configurations and RouterOS images will stay in their catalogs.", "Saglabātās konfigurācijas un RouterOS attēli paliks katalogos."]],
  ["Очистить", ["Clear", "Notīrīt"]],
  ["Сохранить конфигурацию", ["Save configuration", "Saglabāt konfigurāciju"]],
  ["Папка в хранилище", ["Storage folder", "Krātuves mape"]],
  ["Проверяем текущий проект…", ["Checking the current project…", "Pārbauda pašreizējo projektu…"]],
  ["Очищаем текущий проект…", ["Clearing the current project…", "Notīra pašreizējo projektu…"]],
  ["Все CHR и ПК остановлены", ["All CHRs and PCs are stopped", "Visas CHR ierīces un datori ir apturēti"]],
  ["Остановите все CHR и ПК перед очисткой проекта", ["Stop all CHRs and PCs before clearing the project", "Pirms projekta tīrīšanas apturiet visas CHR ierīces un datorus"]],
  ["Подтвердите очистку текущего проекта", ["Confirm clearing the current project", "Apstipriniet pašreizējā projekta tīrīšanu"]],
  ["Текущий проект изменился. Проверьте данные и подтвердите очистку снова.", ["The current project changed. Review the details and confirm again.", "Pašreizējais projekts ir mainījies. Pārbaudiet datus un apstipriniet tīrīšanu vēlreiz."]],
  ["Конфигурация «{0}» сохранена.", ["Configuration “{0}” saved.", "Konfigurācija “{0}” saglabāta."]],
  ["{0} Б", ["{0} B", "{0} B"]],
  ["{0} КиБ", ["{0} KiB", "{0} KiB"]],
  ["{0} ГиБ", ["{0} GiB", "{0} GiB"]],
  ["{0} ТиБ", ["{0} TiB", "{0} TiB"]],
  ["Ресурсы сервера", ["Server resources", "Servera resursi"]],
  ["Источник — Linux сервера стенда. В VMware это гостевая ВМ.", ["Source — Linux lab server. In VMware this is the guest VM.", "Avots — laboratorijas Linux serveris. VMware vidē tā ir viesa VM."]],
  ["Запуск CHR по очереди", ["Ordered CHR startup", "CHR palaišana secībā"]],
  ["Имена CHR через запятую в порядке запуска", ["CHR names separated by commas in startup order", "CHR nosaukumi palaišanas secībā, atdalīti ar komatiem"]],
  ["Пауза, с", ["Pause, s", "Pauze, s"]],
  ["Минимум доступной RAM, МиБ", ["Minimum available RAM, MiB", "Minimālā pieejamā RAM, MiB"]],
  ["Запустить по очереди", ["Start in order", "Palaist secībā"]],
  ["Продолжить очередь", ["Resume queue", "Turpināt rindu"]],
  ["Параметры кабеля", ["Cable settings", "Kabeļa parametri"]],
  ["Задержка, мс", ["Delay, ms", "Aizkave, ms"]],
  ["Джиттер, мс", ["Jitter, ms", "Džiters, ms"]],
  ["Потери, %", ["Loss, %", "Zudumi, %"]],
  ["Сбросить параметры кабеля", ["Reset cable settings", "Atiestatīt kabeļa parametrus"]],
  ["Проверка пути VLAN", ["VLAN path check", "VLAN ceļa pārbaude"]],
  ["Списки топологии", ["Topology lists", "Topoloģijas saraksti"]],
  ["Площадки", ["Sites", "Vietas"]],
  ["Площадка", ["Site", "Vieta"]],
  ["Общая схема", ["Overview", "Kopskats"]],
  ["Добавить площадку", ["Add site", "Pievienot vietu"]],
  ["Создать площадку из выделения…", ["Create a site from selection…", "Izveidot vietu no atlases…"]],
  ["Новая площадка", ["New site", "Jauna vieta"]],
  ["Название площадки", ["Site name", "Vietas nosaukums"]],
  ["Родительская площадка", ["Parent site", "Vecākvieta"]],
  ["Добавить вложенную площадку", ["Add a nested site", "Pievienot apakšvietu"]],
  ["Выберите существующую родительскую площадку без циклов", ["Choose an existing parent outside this site's subtree", "Izvēlieties esošu vecākvietu ārpus šīs vietas apakškoka"]],
  ["Площадка с таким названием уже есть на этом уровне", ["A site with that name already exists at this level", "Šajā līmenī jau ir vieta ar šādu nosaukumu"]],
  ["Внешний переход больше не связан с площадкой", ["The external endpoint is no longer connected to this site", "Ārējais galapunkts vairs nav savienots ar šo vietu"]],
  ["Площадка «{0}» будет удалена. Устройства и вложенные площадки перейдут в «{1}». Кабели сохранятся.", ["Site “{0}” will be deleted. Devices and nested sites will move to “{1}”. Links will be kept.", "Vieta “{0}” tiks dzēsta. Ierīces un apakšvietas pāries uz “{1}”. Savienojumi tiks saglabāti."]],
  ["Устройства площадки", ["Site devices", "Vietas ierīces"]],
  ["Нет площадок", ["No sites", "Nav vietu"]],
  ["Вне площадок", ["Outside sites", "Ārpus vietām"]],
  ["Внешние связи", ["External links", "Ārējie savienojumi"]],
  ["Внешний переход", ["External endpoint", "Ārējais galapunkts"]],
  ["Открыть подкарту", ["Open submap", "Atvērt apakškarti"]],
  ["Свернуть площадку", ["Collapse site", "Sakļaut vietu"]],
  ["Развернуть площадку", ["Expand site", "Izvērst vietu"]],
  ["Редактировать площадку", ["Edit site", "Rediģēt vietu"]],
  ["Удалить площадку", ["Delete site", "Dzēst vietu"]],
  ["Удалить площадку?", ["Delete site?", "Dzēst vietu?"]],
  ["Площадка «{0}» будет удалена. Устройства и кабели сохранены на общей схеме.", ["The site “{0}” will be deleted. Its devices and links will remain on the overview.", "Vieta “{0}” tiks dzēsta. Tās ierīces un savienojumi paliks kopskatā."]],
  ["Экспорт SVG", ["Export SVG", "Eksportēt SVG"]],
  ["Экспорт текущей схемы в SVG", ["Export the current map as SVG", "Eksportēt pašreizējo karti SVG formātā"]],
  ["Сначала снимите назначение устройства с другой площадки", ["Remove the device from its current site first", "Vispirms noņemiet ierīci no pašreizējās vietas"]],
  ["Легенда", ["Legend", "Apzīmējumi"]],
  ["Сверка с CHR", ["Compare with CHR", "Salīdzināt ar CHR"]],
  ["Сверка схемы с CHR", ["Compare topology with CHR", "Salīdzināt topoloģiju ar CHR"]],
  ["Устройства CHR (до 4)", ["CHR devices (up to 4)", "CHR ierīces (līdz 4)"]],
  ["Сверяются VLAN и статические IPv4/IPv6 на портах данных. Результат импорта сохраняется в описании схемы.", ["Compares VLANs and static IPv4/IPv6 addresses on data ports. Imported values are saved in the topology.", "Salīdzina VLAN un statiskās IPv4/IPv6 adreses datu portos. Importētās vērtības saglabā topoloģijā."]],
  ["В проекте", ["In project", "Projektā"]],
  ["На CHR", ["On CHR", "CHR ierīcē"]],
  ["Устройство и порт", ["Device and port", "Ierīce un ports"]],
  ["Результат сверки", ["Comparison result", "Salīdzinājuma rezultāts"]],
  ["Данные", ["Data", "Dati"]],
  ["Импорт", ["Import", "Imports"]],
  ["Не задано", ["Not specified", "Nav norādīts"]],
  ["Данные недоступны", ["Data unavailable", "Dati nav pieejami"]],
  ["Совпадает", ["Matches", "Sakrīt"]],
  ["Отличается", ["Differs", "Atšķiras"]],
  ["Выберите от одного до четырёх CHR", ["Select one to four CHR devices", "Izvēlieties no vienas līdz četrām CHR ierīcēm"]],
  ["Предпросмотр импорта", ["Preview import", "Importa priekšskatījums"]],
  ["Импортировать в схему", ["Import into topology", "Importēt topoloģijā"]],
  ["Будут сохранены только показанные строки.", ["Only the displayed rows will be saved.", "Tiks saglabātas tikai parādītās rindas."]],
  ["Нет VLAN или статических адресов для сверки.", ["No VLANs or static addresses to compare.", "Nav salīdzināmu VLAN vai statisko adrešu."]],
  ["Записей в схеме обновлено: {0}", ["Topology entries updated: {0}", "Atjauninātie topoloģijas ieraksti: {0}"]],
  ["Порты не найдены по MAC: {0}", ["Ports not found by MAC: {0}", "Pēc MAC neatrastie porti: {0}"]],
  ["Фильтрация VLAN выключена на мосту портов: {0}", ["VLAN filtering is disabled on the bridge for ports: {0}", "VLAN filtrēšana tiltā ir izslēgta portiem: {0}"]],
  ["Схема или состояние CHR изменились. Повторите сверку.", ["The topology or CHR state changed. Run the comparison again.", "Topoloģija vai CHR stāvoklis ir mainījies. Atkārtojiet salīdzināšanu."]],
  ["Данные изменились после предпросмотра. Повторите сверку.", ["The data changed after the preview. Run the comparison again.", "Dati ir mainījušies pēc priekšskatījuma. Atkārtojiet salīdzināšanu."]],
  ["Выберите изменения для импорта в схему", ["Select changes to import into the topology", "Atlasiet topoloģijā importējamās izmaiņas"]],
  ["Показать путь на схеме", ["Show path on topology", "Rādīt ceļu topoloģijā"]],
  ["Убрать подсветку пути", ["Clear path highlight", "Noņemt ceļa izcēlumu"]],
  ["Начало пути", ["Path source", "Ceļa sākums"]],
  ["Конец пути", ["Path destination", "Ceļa beigas"]],
  ["Схема", ["Topology", "Topoloģija"]],
  ["Разрыв пути: {0}", ["Path break: {0}", "Ceļa pārtraukums: {0}"]],
  ["Путь на схеме отсутствует", ["No path on the topology", "Topoloģijā nav ceļa"]],
  ["Часть пути не подтверждена наблюдениями", ["Observations do not confirm the entire path", "Novērojumi neapstiprina visu ceļu"]],
  ["Настройки выбранного пути согласованы", ["Settings are consistent along the selected path", "Atlasītā ceļa iestatījumi ir saskaņoti"]],
  ["Схема изменилась во время проверки", ["The topology changed during the check", "Pārbaudes laikā topoloģija mainījās"]],
  ["VLAN отсутствует или порт неактивен", ["VLAN missing or port inactive", "VLAN nav pieejams vai ports nav aktīvs"]],
  ["Несовпадение тегирования", ["Tagging mismatch", "Marķējuma neatbilstība"]],
  ["Несовпадение PVID", ["PVID mismatch", "PVID neatbilstība"]],
  ["Порты на разных мостах", ["Ports are on different bridges", "Porti ir dažādos tiltos"]],
  ["Тегированный", ["Tagged", "Marķēts"]],
  ["Нетегированный", ["Untagged", "Nemarķēts"]],
  ["Не подтверждено", ["Unconfirmed", "Nav apstiprināts"]],
  ["Команды со строки {0} не выполнялись.", ["Commands from line {0} were not run.", "Komandas no {0}. rindas netika izpildītas."]],
  ["RAM: {0} доступно из {1} · CPU: {2}", ["RAM: {0} available of {1} · CPU: {2}", "RAM: pieejami {0} no {1} · CPU: {2}"]],
  ["{0} · выделено: {1} · RSS: {2}", ["{0} · assigned: {1} · RSS: {2}", "{0} · piešķirts: {1} · RSS: {2}"]],
  ["Укажите имена CHR из текущей топологии", ["Enter CHR names from the current topology", "Norādiet pašreizējās topoloģijas CHR nosaukumus"]],
  ["Запущено: {0} · Осталось: {1}", ["Started: {0} · Remaining: {1}", "Palaists: {0} · Atlicis: {1}"]],
  ["Очередь приостановлена: {0}. Доступно {1} МиБ, требуется {2} МиБ.", ["Queue paused at {0}. {1} MiB available, {2} MiB required.", "Rinda apturēta pie {0}. Pieejami {1} MiB, nepieciešami {2} MiB."]],
  ["Очередь приостановлена на {0}. Проверьте состояние устройства.", ["Queue paused at {0}. Check the device state.", "Rinda apturēta pie {0}. Pārbaudiet ierīces stāvokli."]],
  ["Каталог RouterOS", ["RouterOS Catalog","RouterOS katalogs"]],
  ["Конфигурации", ["Configurations","Konfigurācijas"]],
  ["Остановить все", ["Stop all","Apturēt visus"]],
  ["Запустить все", ["Start all","Palaist visus"]],
  ["Устройства", ["Devices","Ierīces"]],
  ["Топология", ["Topology","Topoloģija"]],
  ["Редактировать название топологии", ["Edit topology name","Rediģēt topoloģijas nosaukumu"]],
  ["Лабораторный стенд RouterOS", ["RouterOS Lab","RouterOS laboratorija"]],
  ["Название топологии", ["Topology name","Topoloģijas nosaukums"]],
  ["Сохранить название", ["Save name","Saglabāt nosaukumu"]],
  ["Сохранить", ["Save","Saglabāt"]],
  ["Отменить редактирование названия", ["Cancel renaming","Atcelt pārdēvēšanu"]],
  ["Отмена", ["Cancel","Atcelt"]],
  ["Устройство", ["Device","Ierīce"]],
  ["Рабочая область топологии", ["Topology workspace","Topoloģijas darba laukums"]],
  ["Список устройств", ["Device list","Ierīču saraksts"]],
  ["Панель свойств", ["Properties panel","Rekvizītu panelis"]],
  ["Свернуть список устройств", ["Hide device list","Paslēpt ierīču sarakstu"]],
  ["Показать список устройств", ["Show device list","Rādīt ierīču sarakstu"]],
  ["Свернуть панель свойств", ["Hide properties panel","Paslēpt rekvizītu paneli"]],
  ["Показать панель свойств", ["Show properties panel","Rādīt rekvizītu paneli"]],
  ["Свободные порты ({0})", ["Free ports ({0})","Brīvie porti ({0})"]],
  ["Свободные порты", ["Free ports","Brīvie porti"]],
  ["Показать свободные порты", ["Show free ports","Rādīt brīvos portus"]],
  ["Скрыть свободные порты", ["Hide free ports","Paslēpt brīvos portus"]],
  ["Расстановка выделенных…", ["Arrange selected devices…","Izkārtot atlasītās ierīces…"]],
  ["Расстановка группы", ["Group layout","Grupas izkārtojums"]],
  ["Устройств в группе: {0}", ["Devices in group: {0}","Ierīces grupā: {0}"]],
  ["Применить", ["Apply","Lietot"]],
  ["Правило расстановки", ["Layout rule","Izkārtojuma noteikums"]],
  ["Выровнять", ["Align","Izlīdzināt"]],
  ["Сетка", ["Grid","Režģis"]],
  ["От узла", ["From a node","No mezgla"]],
  ["По полосам", ["By lanes","Pa joslām"]],
  ["В один ряд", ["In one row","Vienā rindā"]],
  ["В один столбец", ["In one column","Vienā kolonnā"]],
  ["Равные интервалы", ["Equal spacing","Vienādas atstarpes"]],
  ["Интервал, px", ["Gap, px","Atstarpe, px"]],
  ["Столбцы", ["Columns","Kolonnas"]],
  ["Начальный узел", ["Anchor node","Sākuma mezgls"]],
  ["Направление", ["Direction","Virziens"]],
  ["Сверху вниз", ["Top to bottom","No augšas uz leju"]],
  ["Снизу вверх", ["Bottom to top","No apakšas uz augšu"]],
  ["Слева направо", ["Left to right","No kreisās uz labo"]],
  ["Справа налево", ["Right to left","No labās uz kreiso"]],
  ["Внутри рамки", ["Inside a frame","Rāmja iekšpusē"]],
  ["Рамка расстановки", ["Layout frame","Izkārtojuma rāmis"]],
  ["Ширина", ["Width","Platums"]],
  ["Высота", ["Height","Augstums"]],
  ["Названия полос", ["Lane names","Joslu nosaukumi"]],
  ["Провайдеры", ["Providers","Pakalpojumu sniedzēji"]],
  ["Агрегация", ["Aggregation","Agregācija"]],
  ["Доступ", ["Access","Piekļuve"]],
  ["Клиенты", ["Clients","Klienti"]],
  ["Предпросмотр на схеме", ["Preview on the topology","Priekšskatījums topoloģijā"]],
  ["Вне цепочки начального узла", ["Outside the anchor's connected component","Ārpus sākuma mezgla savienotās grupas"]],
  ["Уровень определяется числом кабелей от начального узла в пределах выделения.", ["Each level is the number of cable hops from the anchor within the selection.","Līmeni nosaka kabeļu posmu skaits no sākuma mezgla atlasē."]],
  ["Расстановка выходит за рамку. Увеличьте её или измените настройки.", ["The layout extends beyond the frame. Resize it or change the settings.","Izkārtojums pārsniedz rāmi. Palieliniet rāmi vai mainiet iestatījumus."]],
  ["Расстановка выходит за границы схемы.", ["The layout extends beyond the topology bounds.","Izkārtojums pārsniedz topoloģijas robežas."]],
  ["Некоторые карточки перекрывают соседние устройства.", ["Some cards overlap neighboring devices.","Dažas kartītes pārklāj blakus esošās ierīces."]],
  ["Схема изменилась. Откройте предпросмотр заново.", ["The topology changed. Open the preview again.","Topoloģija ir mainījusies. Atveriet priekšskatījumu vēlreiz."]],
  ["Связи интерфейсов", ["Interface connections","Saskarņu savienojumi"]],
  ["Соедините два порта перетаскиванием или нажмите на них по очереди.", ["Drag between two ports or click them in sequence.","Velciet no viena porta uz otru vai noklikšķiniet uz tiem pēc kārtas."]],
  ["Масштаб схемы", ["Topology zoom","Topoloģijas mērogs"]],
  ["Уменьшить", ["Zoom out","Tālināt"]],
  ["Увеличить", ["Zoom in","Tuvināt"]],
  ["Показать всю схему", ["Fit topology","Rādīt visu topoloģiju"]],
  ["Сведения об устройстве", ["Device details","Ierīces informācija"]],
  ["Свойства", ["Properties","Rekvizīti"]],
  ["Палитра устройств", ["Device palette","Ierīču palete"]],
  ["Закрыть палитру", ["Close palette","Aizvērt paleti"]],
  ["Закрыть", ["Close","Aizvērt"]],
  ["Добавить MikroTik CHR", ["Add MikroTik CHR","Pievienot MikroTik CHR"]],
  ["Добавить коммутатор", ["Add a switch","Pievienot komutatoru"]],
  ["Коммутатор", ["Switch","Komutators"]],
  ["Добавить облако NAT", ["Add a NAT cloud","Pievienot NAT mākoni"]],
  ["Облако NAT", ["NAT cloud","NAT mākonis"]],
  ["Добавить тестовый ПК", ["Add a test PC","Pievienot testa datoru"]],
  ["Тестовый ПК", ["Test PC","Testa dators"]],
  ["Добавить Linux-ПК", ["Add a Linux PC","Pievienot Linux datoru"]],
  ["Linux-ПК", ["Linux PC","Linux dators"]],
  ["Нажмите на устройство или перетащите его на схему.", ["Click a device or drag it onto the topology.","Noklikšķiniet uz ierīces vai velciet to uz topoloģiju."]],
  ["Действия устройства", ["Device actions","Ierīces darbības"]],
  ["0 из 0", ["0 of 0","0 no 0"]],
  ["запущено", ["running","darbojas"]],
  ["Соединений: 0", ["Links: 0","Savienojumi: 0"]],
  ["Кабель включён", ["Cable enabled","Kabelis ieslēgts"]],
  ["Кабель отключён", ["Cable disabled","Kabelis atslēgts"]],
  ["Кабель включён, линк не поднят", ["Cable enabled, link down","Kabelis ieslēgts, savienojums neaktīvs"]],
  ["Отключить кабель", ["Disable cable","Atslēgt kabeli"]],
  ["Включить кабель", ["Enable cable","Ieslēgt kabeli"]],
  ["Захват PCAP", ["PCAP capture","PCAP tveršana"]],
  ["Начать захват", ["Start capture","Sākt tveršanu"]],
  ["Продолжить захват", ["Resume capture","Turpināt tveršanu"]],
  ["Остановить захват", ["Stop capture","Apturēt tveršanu"]],
  ["Скачать PCAP", ["Download PCAP","Lejupielādēt PCAP"]],
  ["Очистить захват", ["Clear capture","Notīrīt tveršanu"]],
  ["Кадров: {0}", ["Frames: {0}","Kadri: {0}"]],
  ["Захват остановлен по лимиту. Скачайте или очистите его.", ["Capture stopped at the storage limit. Download or clear it.","Sasniegts tveršanas limits. Lejupielādējiet vai notīriet tveršanu."]],
  ["Укажите состояние кабеля", ["Specify the cable state","Norādiet kabeļa stāvokli"]],
  ["Некорректное действие захвата", ["Invalid capture action","Nederīga tveršanas darbība"]],
  ["Сначала остановите захват", ["Stop the capture first","Vispirms apturiet tveršanu"]],
  ["Лимит хранения PCAP исчерпан. Очистите записанный захват.", ["PCAP storage limit reached. Clear a saved capture.","Sasniegts PCAP krātuves limits. Notīriet saglabātu tveršanu."]],
  ["На кабеле нет захвата PCAP", ["No PCAP capture for this cable","Šim kabelim nav PCAP tveršanas"]],
  ["RAM, МиБ", ["RAM, MiB","RAM, MiB"]],
  ["Ресурсы CHR", ["CHR resources","CHR resursi"]],
  ["Настроить RAM и vCPU", ["Configure RAM and vCPUs","Iestatīt RAM un vCPU"]],
  ["{0} МиБ RAM · {1} vCPU", ["{0} MiB RAM · {1} vCPU","{0} MiB RAM · {1} vCPU"]],
  ["Выберите 256, 512, 1024, 2048 или 4096 МиБ RAM", ["Select 256, 512, 1024, 2048, or 4096 MiB of RAM","Atlasiet 256, 512, 1024, 2048 vai 4096 MiB RAM"]],
  ["Выберите 1, 2 или 4 vCPU", ["Select 1, 2, or 4 vCPUs","Atlasiet 1, 2 vai 4 vCPU"]],
  ["Настройка RAM и vCPU доступна только для CHR", ["RAM and vCPU settings are available for CHR only","RAM un vCPU iestatījumi ir pieejami tikai CHR"]],
  ["Остановите CHR перед изменением RAM и vCPU", ["Stop the CHR before changing its RAM or vCPU allocation","Apturiet CHR pirms RAM vai vCPU iestatījumu maiņas"]],
  ["Соединение с сервером…", ["Connecting to the server…","Savienojas ar serveri…"]],
  ["Версия стенда", ["Lab version","Laboratorijas versija"]],
  ["Добавить устройство", ["Add device","Pievienot ierīci"]],
  ["Тип устройства", ["Device type","Ierīces veids"]],
  ["Имя устройства", ["Device name","Ierīces nosaukums"]],
  ["Комментарий", ["Comment","Komentārs"]],
  ["Количество портов", ["Number of ports","Portu skaits"]],
  ["Версия RouterOS", ["RouterOS version","RouterOS versija"]],
  ["Каталог версий", ["Version catalog","Versiju katalogs"]],
  ["Добавить", ["Add","Pievienot"]],
  ["Каталог RouterOS CHR", ["RouterOS CHR Catalog","RouterOS CHR katalogs"]],
  ["Образы в стенде и версии, доступные на сайте MikroTik", ["Local images and versions available from MikroTik","Lokālie disku attēli un MikroTik vietnē pieejamās versijas"]],
  ["Список версий", ["Version list","Versiju saraksts"]],
  ["Поиск по версии", ["Search by version","Meklēt pēc versijas"]],
  ["Канал выпуска", ["Release channel","Izlaiduma kanāls"]],
  ["Все каналы", ["All channels","Visi kanāli"]],
  ["Статус образа", ["Image status","Diska attēla statuss"]],
  ["Все статусы", ["All statuses","Visi statusi"]],
  ["В стенде", ["Local","Lokāls"]],
  ["С сайта MikroTik", ["From MikroTik","No MikroTik vietnes"]],
  ["Обновить список", ["Refresh list","Atjaunināt sarakstu"]],
  ["Выбрать доступные образы в списке", ["Select available images in the list","Atlasīt sarakstā pieejamos disku attēlus"]],
  ["Версия", ["Version","Versija"]],
  ["Канал", ["Channel","Kanāls"]],
  ["Дата релиза", ["Release date","Izlaiduma datums"]],
  ["Карточка версии", ["Version details","Versijas informācija"]],
  ["Разделы карточки", ["Version details tabs","Versijas informācijas cilnes"]],
  ["Сведения", ["Details","Informācija"]],
  ["Очередь загрузок", ["Download queue","Lejupielāžu rinda"]],
  ["Выбрано 0 образов", ["Images selected: 0","Atlasīti disku attēli: 0"]],
  ["Снять выбор", ["Clear selection","Notīrīt atlasi"]],
  ["Скачать выбранные", ["Download selected","Lejupielādēt atlasītos"]],
  ["Конфигурации стенда", ["Lab configurations","Laboratorijas konfigurācijas"]],
  ["Адаптировать экспорт .rsc", ["Adapt .rsc export","Pielāgot .rsc eksportu"]],
  ["Адаптация экспорта .rsc", [".rsc export adaptation",".rsc eksporta pielāgošana"]],
  ["Шаги мастера", ["Wizard steps","Vedņa soļi"]],
  ["Файл и CHR", ["File and CHR","Fails un CHR"]],
  ["Порты и совместимость", ["Ports and compatibility","Porti un saderība"]],
  ["Целевой CHR", ["Target CHR","Mērķa CHR"]],
  ["Файл .rsc", [".rsc file",".rsc fails"]],
  ["Стартовый шаблон", ["Startup template","Palaišanas veidne"]],
  ["Пустой", ["Empty","Tukša"]],
  ["Базовый L3", ["Basic L3","Pamata L3"]],
  ["Программный мост", ["Software bridge","Programmatūras tilts"]],
  ["Выбрать на схеме", ["Pick on topology","Atlasīt topoloģijā"]],
  ["Выберите CHR на схеме", ["Select a CHR on the topology","Atlasiet CHR topoloģijā"]],
  ["Сопоставление интерфейсов", ["Interface mapping","Saskarņu kartēšana"]],
  ["Совместимость", ["Compatibility","Saderība"]],
  ["Исключить аппаратные параметры", ["Exclude hardware-specific settings","Izslēgt aparatūras parametrus"]],
  ["Без сопоставления", ["Unmapped","Nav kartēta"]],
  ["Оставить как есть", ["Keep as is","Atstāt kā ir"]],
  ["Интерфейсы для сопоставления не найдены.", ["No interfaces to map were found.","Kartējamas saskarnes nav atrastas."]],
  ["Замечаний по аппаратным параметрам нет.", ["No hardware-specific settings found.","Aparatūras parametri nav atrasti."]],
  ["Строка {0} · {1} · исключено", ["Line {0} · {1} · excluded","{0}. rinda · {1} · izslēgta"]],
  ["Строка {0} · {1} · требуется проверка", ["Line {0} · {1} · review required","{0}. rinda · {1} · jāpārbauda"]],
  ["Строка {0} · сохранено имя порта CHR вместо {1}", ["Line {0} · kept the CHR port name in place of {1}","{0}. rinda · saglabāts CHR porta nosaukums {1} vietā"]],
  ["Строка {0} · проверьте интерфейсы во вложенном скрипте", ["Line {0} · review interface references in the nested script","{0}. rinda · pārbaudiet saskarņu atsauces ligzdotajā skriptā"]],
  ["Сопоставьте интерфейсы или оставьте их имена без изменений.", ["Map the interfaces or keep their names as is.","Kartējiet saskarnes vai saglabājiet to nosaukumus."]],
  ["Предпросмотр", ["Preview","Priekšskatījums"]],
  ["Редактор с диффом", ["Diff editor","Atšķirību redaktors"]],
  ["Сравнение экспорта", ["Export comparison","Eksporta salīdzinājums"]],
  ["Исходник", ["Original","Sākotnējais fails"]],
  ["После адаптации", ["Adapted","Pēc pielāgošanas"]],
  ["Редактировать результат", ["Edit result","Rediģēt rezultātu"]],
  ["Обновить сравнение", ["Update comparison","Atjaunināt salīdzinājumu"]],
  ["Назад", ["Back","Atpakaļ"]],
  ["Далее", ["Next","Tālāk"]],
  ["Скачать .rsc", ["Download .rsc","Lejupielādēt .rsc"]],
  ["Сохранить как скрипт запуска", ["Save as startup script","Saglabāt kā palaišanas skriptu"]],
  ["Скрипт сохранён. Он выполнится при следующем запуске {0}.", ["Script saved. It will run next time {0} starts.","Skripts saglabāts. Tas tiks izpildīts nākamajā {0} palaišanas reizē."]],
  ["Заменить текущий скрипт запуска {0}?", ["Replace the current startup script on {0}?","Aizstāt pašreizējo {0} palaišanas skriptu?"]],
  ["{0} · частей импорта: {1}", ["{0} · import parts: {1}","{0} · importa daļas: {1}"]],
  ["Сохраняем скрипт запуска…", ["Saving startup script…","Saglabā palaišanas skriptu…"]],
  ["Проверяем экспорт…", ["Checking export…","Pārbauda eksportu…"]],
  ["Выберите файл .rsc до 128 КиБ в кодировке UTF-8.", ["Choose a UTF-8 .rsc file up to 128 KiB.","Izvēlieties UTF-8 .rsc failu līdz 128 KiB."]],
  ["Скачать архив", ["Download archive","Lejupielādēt arhīvu"]],
  ["Загрузить из файла", ["Load from file","Ielādēt no faila"]],
  ["ZIP-архив конфигурации", ["Configuration ZIP archive","Konfigurācijas ZIP arhīvs"]],
  ["Локальное хранилище", ["Local storage","Lokālā krātuve"]],
  ["Папка", ["Folder","Mape"]],
  ["Название новой папки", ["New folder name","Jaunās mapes nosaukums"]],
  ["Название папки", ["Folder name","Mapes nosaukums"]],
  ["Создать", ["Create","Izveidot"]],
  ["Сохранить стенд в выбранную папку", ["Save the lab to the selected folder","Saglabāt laboratoriju atlasītajā mapē"]],
  ["Название конфигурации", ["Configuration name","Konfigurācijas nosaukums"]],
  ["Выбранная конфигурация", ["Selected configuration","Atlasītā konfigurācija"]],
  ["Выберите конфигурацию", ["Select a configuration","Atlasiet konfigurāciju"]],
  ["Состав устройств", ["Included devices","Iekļautās ierīces"]],
  ["Здесь появится схема сохранённого стенда.", ["The saved topology will appear here.","Šeit tiks rādīta saglabātā topoloģija."]],
  ["Масштаб предпросмотра", ["Preview zoom","Priekšskatījuma mērogs"]],
  ["Уменьшить схему", ["Zoom out the preview","Tālināt priekšskatījumu"]],
  ["Показать схему целиком", ["Fit the preview","Rādīt visu priekšskatījumu"]],
  ["Увеличить схему", ["Zoom in on the preview","Tuvināt priekšskatījumu"]],
  ["Для сохранения или загрузки остановите CHR и ПК.", ["Stop all CHRs and PCs before saving or loading.","Pirms saglabāšanas vai ielādes apturiet visas CHR ierīces un datorus."]],
  ["Удалить папку", ["Delete folder","Dzēst mapi"]],
  ["Переместить конфигурацию в папку", ["Move configuration to a folder","Pārvietot konfigurāciju uz mapi"]],
  ["Удалить", ["Delete","Dzēst"]],
  ["Загрузить", ["Load","Ielādēt"]],
  ["Удалить устройство?", ["Delete device?","Vai dzēst ierīci?"]],
  ["Имя на схеме", ["Name on the topology","Nosaukums topoloģijā"]],
  ["Интерфейсы", ["Interfaces","Saskarnes"]],
  ["Подключённые порты можно удалить после отключения кабеля.", ["Disconnect a cable before removing its port.","Pirms porta noņemšanas atvienojiet kabeli."]],
  ["Команды RouterOS (.rsc)", ["RouterOS commands (.rsc)","RouterOS komandas (.rsc)"]],
  ["Режим применения", ["Run mode","Izpildes režīms"]],
  ["Выберите режим запуска скрипта", ["Select a startup script mode","Izvēlieties palaišanas skripta režīmu"]],
  ["Режим запуска уже изменён. Откройте редактор заново.", ["The startup mode has changed. Reopen the editor.","Palaišanas režīms jau ir mainīts. Atveriet redaktoru no jauna."]],
  ["При каждом запуске", ["On every start","Katrā palaišanas reizē"]],
  ["Однократно для текущего скрипта и диска", ["Once for the current script and disk","Vienreiz pašreizējam skriptam un diskam"]],
  ["В однократном режиме скрипт повторится после ошибки, изменения скрипта или замены диска.", ["In once mode, the script runs again after an error, a script change, or disk replacement.","Vienreizējā režīmā skripts tiek palaists atkārtoti pēc kļūdas, skripta izmaiņām vai diska nomaiņas."]],
  ["Скрипт выполнен, но результат не удалось сохранить. При следующем запуске он повторится.", ["The script ran, but its result could not be saved. It will run again on the next start.","Skripts tika izpildīts, bet rezultātu neizdevās saglabāt. Nākamajā palaišanas reizē skripts tiks izpildīts atkārtoti."]],
  ["Сеть тестового ПК", ["Test PC network","Testa datora tīkls"]],
  ["Настройка IPv4", ["IPv4 configuration","IPv4 konfigurācija"]],
  ["Получать по DHCP", ["Use DHCP","Izmantot DHCP"]],
  ["Задать вручную", ["Set manually","Iestatīt manuāli"]],
  ["IPv4 и префикс", ["IPv4 address and prefix","IPv4 adrese un prefikss"]],
  ["Шлюз", ["Gateway","Vārteja"]],
  ["Команда", ["Command","Komanda"]],
  ["Выполнить", ["Run","Izpildīt"]],
  ["Язык интерфейса", ["Interface language","Saskarnes valoda"]],
  ["Остановлен", ["Stopped","Apturēts"]],
  ["Запускается", ["Starting","Tiek palaists"]],
  ["В очереди", ["Queued","Rindā"]],
  ["Работает", ["Running","Darbojas"]],
  ["Останавливается", ["Stopping","Tiek apturēts"]],
  ["Ошибка запуска", ["Startup failed","Palaišanas kļūda"]],
  ["Порт управления выделяется отдельно.", ["A dedicated management port is assigned separately.","Pārvaldībai tiek piešķirts atsevišķs ports."]],
  ["Коммутаторы", ["Switches","Komutatori"]],
  ["Соединяет подключённые порты в один сегмент Ethernet.", ["Connects attached ports into a single Ethernet segment.","Apvieno pievienotos portus vienā Ethernet segmentā."]],
  ["Облака NAT", ["NAT clouds","NAT mākoņi"]],
  ["Подключите один интерфейс или коммутатор. Адрес выдаётся по DHCP.", ["Connect one interface or switch. DHCP assigns the address.","Pievienojiet vienu saskarni vai komutatoru. Adresi piešķir DHCP."]],
  ["Тестовые ПК", ["Test PCs","Testa datori"]],
  ["Один Ethernet-порт. Поддерживаются DHCP и статический IPv4.", ["One Ethernet port with DHCP or static IPv4.","Viens Ethernet ports ar DHCP vai statisku IPv4 adresi."]],
  ["Debian 13 с одним Ethernet-портом и постоянным диском. При первом запуске скачивается образ.", ["Debian 13 with one Ethernet port and persistent storage. The image is downloaded on first start.","Debian 13 ar vienu Ethernet portu un pastāvīgu disku. Pirmajā palaišanas reizē tiek lejupielādēts diska attēls."]],
  ["Сервер подключён", ["Server connected","Savienojums ar serveri izveidots"]],
  ["Связь с сервером потеряна", ["Server connection lost","Zudis savienojums ar serveri"]],
  ["{0} из {1}", ["{0} of {1}","{0} no {1}"]],
  ["Соединений: {0}", ["Links: {0}","Savienojumi: {0}"]],
  ["Свободный порт", ["Free port","Brīvs ports"]],
  ["{0} → выберите второй порт. Esc — отмена.", ["{0} → select the second port. Esc cancels.","{0} → atlasiet otro portu. Esc atceļ darbību."]],
  ["Выделено устройств: {0}. Перетащите любое из них.", ["Devices selected: {0}. Drag any one to move them together.","Atlasītas ierīces: {0}. Velciet jebkuru no tām, lai pārvietotu visas kopā."]],
  ["Выделяйте устройства рамкой или Ctrl+кликом. Для кабеля выберите два порта.", ["Drag a selection box or Ctrl-click to select devices. Select two ports to connect them.","Atlasiet ierīces ar rāmi vai Ctrl un klikšķi. Lai tās savienotu, atlasiet divus portus."]],
  ["Выберите устройство или кабель на схеме.", ["Select a device or cable on the topology.","Atlasiet topoloģijā ierīci vai kabeli."]],
  ["Соединение", ["Connection","Savienojums"]],
  ["Удалить кабель", ["Delete cable","Dzēst kabeli"]],
  ["Свободен", ["Free","Brīvs"]],
  ["Запустить", ["Start","Palaist"]],
  ["Остановить", ["Stop","Apturēt"]],
  ["Настройки интерфейса доступны в Debian.", ["Configure the interface in Debian.","Saskarni var konfigurēt sistēmā Debian."]],
  ["Настроить IPv4", ["Configure IPv4","Konfigurēt IPv4"]],
  ["Терминал", ["Terminal","Terminālis"]],
  ["Сеть", ["Network","Tīkls"]],
  ["Удалить устройство", ["Delete device","Dzēst ierīci"]],
  ["IPv4 по DHCP", ["IPv4 via DHCP","IPv4 no DHCP"]],
  ["Доступен", ["Available","Pieejams"]],
  ["Доступ через NAT", ["Access via NAT","Piekļuve, izmantojot NAT"]],
  ["Подсеть DHCP", ["DHCP subnet","DHCP apakštīkls"]],
  ["Настроить порты", ["Configure ports","Konfigurēt portus"]],
  ["Образ RouterOS", ["RouterOS image","RouterOS diska attēls"]],
  ["Скрыть пароль", ["Hide password","Paslēpt paroli"]],
  ["Показать пароль", ["Show password","Rādīt paroli"]],
  ["Копировать", ["Copy","Kopēt"]],
  ["WebFig и WinBox доступны после запуска.", ["Start the device to use WebFig and WinBox.","Palaidiet ierīci, lai izmantotu WebFig un WinBox."]],
  ["Консоль QEMU", ["QEMU console","QEMU konsole"]],
  ["Доступ к устройству", ["Device access","Piekļuve ierīcei"]],
  ["Пакеты", ["Packages","Pakotnes"]],
  ["Пакеты RouterOS", ["RouterOS packages","RouterOS pakotnes"]],
  ["{0} · Пакеты RouterOS", ["{0} · RouterOS packages","{0} · RouterOS pakotnes"]],
  ["Загрузка списка пакетов…", ["Loading package list…","Ielādē pakotņu sarakstu…"]],
  ["В этой версии нет доступных пакетов x86.", ["This release has no available x86 packages.","Šajā laidienā nav pieejamu x86 pakotņu."]],
  ["Скачайте пакеты этой версии в каталоге RouterOS.", ["Download packages for this release in the RouterOS catalog.","Lejupielādējiet šīs versijas pakotnes RouterOS katalogā."]],
  ["Скачать пакеты ({0})", ["Download packages ({0})","Lejupielādēt pakotnes ({0})"]],
  ["Скачан", ["Downloaded","Lejupielādēta"]],
  ["Установлен на CHR", ["Installed on CHR","Instalēta CHR"]],
  ["Удалить скачанный пакет", ["Delete downloaded package","Dzēst lejupielādēto pakotni"]],
  ["Удалить скачанный файл {0}?", ["Delete the downloaded {0} file?","Dzēst lejupielādēto failu {0}?"]],
  ["Удалить образ и пакеты", ["Delete image and packages","Dzēst attēlu un pakotnes"]],
  ["Удалить образ RouterOS {0} и все скачанные пакеты этой версии?", ["Delete the RouterOS {0} image and all downloaded packages for this release?","Dzēst RouterOS {0} attēlu un visas šīs versijas lejupielādētās pakotnes?"]],
  ["Этот образ используется CHR в текущей топологии", ["A CHR in the current topology uses this image","Šo attēlu izmanto CHR pašreizējā topoloģijā"]],
  ["Этот образ используется сохранённым диском CHR", ["A saved CHR disk uses this image","Šo attēlu izmanto saglabāts CHR disks"]],
  ["Сначала выберите другую версию по умолчанию", ["Choose another default release first","Vispirms izvēlieties citu noklusējuma versiju"]],
  ["Открыть в каталоге", ["Open in catalog","Atvērt katalogā"]],
  ["Установить…", ["Install…","Instalēt…"]],
  ["Установить пакеты {0} на {1} и перезагрузить CHR?", ["Install packages {0} on {1} and restart CHR?","Instalēt pakotnes {0} ierīcē {1} un pārstartēt CHR?"]],
  ["Пакеты ожидают установки", ["Packages are waiting to be installed","Pakotnes gaida instalēšanu"]],
  ["Загрузка пакетов целевой версии…", ["Downloading packages for the target version…","Lejupielādē mērķa versijas pakotnes…"]],
  ["Установленная RouterOS", ["Installed RouterOS","Instalētā RouterOS"]],
  ["Не определена", ["Unknown", "Nav noteikta"]],
  ["Передача пакетов на CHR…", ["Transferring packages to CHR…","Pārsūta pakotnes uz CHR…"]],
  ["CHR перезагружается и устанавливает пакеты…", ["CHR is restarting and installing packages…","CHR pārstartējas un instalē pakotnes…"]],
  ["Установка подтверждена RouterOS.", ["RouterOS confirmed the installation.","RouterOS apstiprināja instalēšanu."]],
  ["Запустите CHR и дождитесь доступности SSH", ["Start CHR and wait for SSH","Palaidiet CHR un gaidiet SSH"]],
  ["Не удалось получить список пакетов x86 с сайта MikroTik", ["Could not retrieve x86 packages from MikroTik","Neizdevās iegūt x86 pakotnes no MikroTik"]],
  ["Выбрать пакет {0}", ["Select package {0}","Atlasīt pakotni {0}"]],
  ["Сбор данных для выполнения требований CALEA (США)", ["Data collection for US CALEA compliance","Datu vākšana ASV CALEA prasību izpildei"]],
  ["Централизованный мониторинг устройств RouterOS", ["Central monitoring of RouterOS devices","Centralizēta RouterOS ierīču pārraudzība"]],
  ["Запуск Linux-контейнеров в RouterOS", ["Run Linux containers in RouterOS","Linux konteineru darbināšana RouterOS vidē"]],
  ["Сервер The Dude для мониторинга сети", ["The Dude server for network monitoring","The Dude serveris tīkla pārraudzībai"]],
  ["Поддержка GPS-приёмников", ["Support for GPS receivers","GPS uztvērēju atbalsts"]],
  ["Интеграция IoT, включая MQTT", ["IoT integration, including MQTT","IoT integrācija, tostarp MQTT"]],
  ["Установка RouterOS на другие устройства по сети", ["Install RouterOS on other devices over the network","RouterOS instalēšana citās ierīcēs tīklā"]],
  ["Управление потоками через контроллер OpenFlow", ["Traffic flow control via an OpenFlow controller","Plūsmu vadība ar OpenFlow kontrolieri"]],
  ["Дисковые массивы и сетевые хранилища", ["Disk arrays and network storage","Disku masīvi un tīkla krātuves"]],
  ["Удалённая настройка устройства через TR-069", ["Remote device configuration via TR-069","Ierīces attālināta konfigurēšana ar TR-069"]],
  ["Мониторинг и управление ИБП APC", ["Monitor and manage APC UPS units","APC UPS pārraudzība un pārvaldība"]],
  ["RADIUS-сервер для управления доступом пользователей", ["RADIUS server for user access management","RADIUS serveris lietotāju piekļuves pārvaldībai"]],
  ["Драйверы Wi-Fi до 802.11ac и связи на 60 ГГц", ["Wireless drivers for Wi-Fi up to 802.11ac and 60 GHz links","Bezvadu draiveri Wi-Fi līdz 802.11ac un 60 GHz savienojumiem"]],
  ["Подключение к виртуальным сетям ZeroTier", ["Connect to ZeroTier virtual networks","Savienojums ar ZeroTier virtuālajiem tīkliem"]],
  ["Описание пакета отсутствует", ["Package description unavailable","Pakotnes apraksts nav pieejams"]],
  ["Добавить из файла…", ["Add from file…","Pievienot no faila…"]],
  ["Добавить образ из файла", ["Add image from file","Pievienot attēlu no faila"]],
  ["Файл .img или .zip", [".img or .zip file",".img vai .zip fails"]],
  ["SHA-256 файла (необязательно)", ["File SHA-256 (optional)","Faila SHA-256 (neobligāti)"]],
  ["Укажите SHA-256 исходного файла для сверки. SHA-256 распакованного диска появится в карточке версии.",
    ["Enter the source file SHA-256 to verify it. The disk SHA-256 appears in the release details.","Norādiet sākotnējā faila SHA-256 pārbaudei. Diska SHA-256 tiks rādīta versijas kartītē."]],
  ["Передаём и проверяем файл…", ["Uploading and verifying the file…","Augšupielādē un pārbauda failu…"]],
  ["Добавить образ", ["Add image","Pievienot attēlu"]],
  ["Локальный файл", ["Local file","Vietējais fails"]],
  ["Размер диска", ["Disk size","Diska lielums"]],
  ["SHA-256 диска", ["Disk SHA-256","Diska SHA-256"]],
  ["Приостанавливается", ["Pausing","Apturēšana"]],
  ["Приостановлена", ["Paused","Apturēta"]],
  ["Приостановить", ["Pause","Apturēt"]],
  ["Продолжить загрузку", ["Resume download","Turpināt lejupielādi"]],
  ["Отменить загрузку", ["Cancel download","Atcelt lejupielādi"]],
  ["Отменить загрузку RouterOS {0} и удалить частичный файл?", ["Cancel the RouterOS {0} download and remove the partial file?","Atcelt RouterOS {0} lejupielādi un dzēst nepilno failu?"]],
  ["Отменяем загрузку…", ["Canceling download…","Atceļ lejupielādi…"]],
  ["Приостанавливаем загрузку…", ["Pausing download…","Aptur lejupielādi…"]],
  ["Заменить образ…", ["Replace image…","Aizstāt attēlu…"]],
  ["Заменить образ", ["Replace image","Aizstāt attēlu"]],
  ["Заменить образ CHR", ["Replace CHR image","Aizstāt CHR attēlu"]],
  ["Новая версия RouterOS", ["New RouterOS version","Jaunā RouterOS versija"]],
  ["{0} · текущая версия RouterOS {1}", ["{0} · current RouterOS version {1}","{0} · pašreizējā RouterOS versija {1}"]],
  ["При следующем запуске CHR создаст новый диск. Прежний диск и настройки RouterOS сохранятся в резервной копии. Порты, кабели и скрипт запуска сохранятся.",
    ["At the next start, the CHR will use a new disk. Its previous disk and RouterOS settings will be backed up. Ports, links, and the startup script are kept.",
      "Nākamajā palaišanas reizē CHR izmantos jaunu disku. Iepriekšējais disks un RouterOS iestatījumi tiks dublēti. Porti, savienojumi un palaišanas skripts tiks saglabāti."]],
  ["Подтверждаю создание нового диска", ["Confirm creation of a new disk","Apstiprinu jauna diska izveidi"]],
  ["Скачайте другой образ в каталоге RouterOS.", ["Download another image from the RouterOS catalog.","Lejupielādējiet citu attēlu RouterOS katalogā."]],
  ["Сохраняем прежний диск и меняем образ…", ["Backing up the previous disk and replacing the image…","Dublē iepriekšējo disku un aizstāj attēlu…"]],
  ["Образ заменён. Резервная копия сохранена в {0}", ["Image replaced. Backup saved in {0}","Attēls aizstāts. Dublējums saglabāts mapē {0}"]],
  ["Образ заменён.", ["Image replaced.","Attēls aizstāts."]],
  ["Остановите CHR перед заменой образа", ["Stop CHR before replacing its image","Pirms attēla aizstāšanas apturiet CHR"]],
  ["SHA-256 загруженного файла не совпадает с указанным", ["The uploaded file does not match the entered SHA-256","Augšupielādētais fails neatbilst norādītajai SHA-256"]],
  ["Образ этой версии уже есть в стенде или загружается", ["This version is already in the lab or downloading","Šī versija jau ir laboratorijā vai tiek lejupielādēta"]],
  ["Укажите версию RouterOS и файл .img или .zip", ["Enter a RouterOS version and choose an .img or .zip file","Norādiet RouterOS versiju un izvēlieties .img vai .zip failu"]],
  ["SSH-диагностика и API панели доступны для RouterOS 7.", ["The panel's SSH diagnostics and API access are available on RouterOS 7.","Paneļa SSH diagnostika un API piekļuve ir pieejama RouterOS 7."]],
  ["Удаляем пакет…", ["Deleting package…","Dzēš pakotni…"]],
  ["Удаляем образ и пакеты…", ["Deleting image and packages…","Dzēš attēlu un pakotnes…"]],
  ["Закройте консоль QEMU перед установкой пакетов", ["Close the QEMU console before installing packages","Pirms pakotņu instalēšanas aizveriet QEMU konsoli"]],
  ["Не удалось прочитать список установленных пакетов CHR", ["Could not read the installed CHR packages","Neizdevās nolasīt instalētās CHR pakotnes"]],
  ["RouterOS не подтвердил установку всех выбранных пакетов", ["RouterOS did not confirm all selected packages were installed","RouterOS neapstiprināja visu atlasīto pakotņu instalēšanu"]],
  ["Версия запущенного CHR отличается от версии выбранных пакетов", ["The running CHR version differs from the selected package version","Darbojošās CHR versija atšķiras no atlasīto pakotņu versijas"]],
  ["RouterOS не подтвердил готовность к перезагрузке", ["RouterOS did not confirm the restart prompt","RouterOS neapstiprināja pārstartēšanas uzvedni"]],
  ["Не удалось дождаться перезапуска CHR", ["CHR did not restart in time","CHR nepārstartējās paredzētajā laikā"]],
  ["Дождитесь окончания установки пакетов", ["Wait for package installation to finish","Uzgaidiet, līdz pakotņu instalēšana beidzas"]],
  ["SSH-диагностика", ["SSH diagnostics","SSH diagnostika"]],
  ["SSH ещё не отвечает", ["SSH is not responding yet","SSH vēl neatbild"]],
  ["{0} · SSH-диагностика", ["{0} · SSH diagnostics","{0} · SSH diagnostika"]],
  ["API (без TLS)", ["API (no TLS)","API (bez TLS)"]],
  ["Адрес {0}", ["{0} address","{0} adrese"]],
  ["Копировать адрес {0}", ["Copy {0} address","Kopēt {0} adresi"]],
  ["Начальный пароль", ["Initial password","Sākotnējā parole"]],
  ["Копировать пароль", ["Copy password","Kopēt paroli"]],
  ["Пароль скопирован", ["Password copied","Parole nokopēta"]],
  ["Скопируйте выделенный пароль с помощью Ctrl+C", ["Press Ctrl+C to copy the selected password","Nospiediet Ctrl+C, lai kopētu atlasīto paroli"]],
  ["Сведения о системе", ["System information","Sistēmas informācija"]],
  ["IP-адреса", ["IP addresses","IP adreses"]],
  ["Таблица маршрутов", ["Routing table","Maršrutēšanas tabula"]],
  ["Соседи OSPF", ["OSPF neighbors","OSPF kaimiņi"]],
  ["Сеансы BGP", ["BGP sessions","BGP sesijas"]],
  ["Соседи LDP", ["LDP neighbors","LDP kaimiņi"]],
  ["Вывод диагностики", ["Diagnostic output","Diagnostikas izvade"]],
  ["Скопировать вывод", ["Copy output","Kopēt izvadi"]],
  ["Адрес скопирован", ["Address copied","Adrese nokopēta"]],
  ["Вывод скопирован", ["Output copied","Izvade nokopēta"]],
  ["Скопируйте выделенный вывод с помощью Ctrl+C", ["Press Ctrl+C to copy the selected output","Nospiediet Ctrl+C, lai kopētu atlasīto izvadi"]],
  ["Выполняется команда…", ["Running the command…","Komanda tiek izpildīta…"]],
  ["Команда выполнена. Данных для вывода нет.", ["The command completed with no output.","Komanda pabeigta bez izvades."]],
  ["Команда завершилась с кодом {0}.", ["The command exited with code {0}.","Komanda beidzās ar kodu {0}."]],
  ["Вывод сокращён до 64 КиБ.", ["Output is limited to 64 KiB.","Izvade ierobežota līdz 64 KiB."]],
  ["Выберите команду диагностики из списка", ["Select a diagnostic command from the list","Atlasiet diagnostikas komandu sarakstā"]],
  ["SSH-диагностика доступна только для CHR", ["SSH diagnostics is available only for CHR","SSH diagnostika ir pieejama tikai CHR"]],
  ["SSH-диагностика доступна после запуска CHR и подготовки SSH", ["SSH diagnostics is available once CHR and SSH are ready","SSH diagnostika ir pieejama pēc CHR un SSH palaišanas"]],
  ["На этом CHR уже выполняется диагностика", ["Diagnostics is already running on this CHR","Šajā CHR jau notiek diagnostika"]],
  ["Слишком много запросов диагностики. Повторите попытку.", ["Too many diagnostic requests. Try again.","Pārāk daudz diagnostikas pieprasījumu. Mēģiniet vēlreiz."]],
  ["Превышено время ожидания ответа SSH", ["The SSH request timed out","Pārsniegts SSH atbildes gaidīšanas laiks"]],
  ["Сеанс SSH прерван при остановке CHR", ["The SSH session ended when CHR stopped","SSH sesija tika pārtraukta, apturot CHR"]],
  ["Для SSH-диагностики нужен клиент OpenSSH и ключ панели.", ["SSH diagnostics requires the OpenSSH client and a panel key.","SSH diagnostikai nepieciešams OpenSSH klients un paneļa atslēga."]],
  ["Настройка SSH и RouterOS API на CHR", ["Configuring SSH and RouterOS API on CHR","SSH un RouterOS API konfigurēšana CHR"]],
  ["Не удалось настроить SSH и RouterOS API. Проверьте консоль CHR.", ["Could not configure SSH and RouterOS API. Check the CHR console.","Neizdevās konfigurēt SSH un RouterOS API. Pārbaudiet CHR konsoli."]],
  ["Не удалось открыть TCP-порты SSH и RouterOS API.", ["Could not open the SSH and RouterOS API TCP ports.","Neizdevās atvērt SSH un RouterOS API TCP portus."]],
  ["Скрипт запуска", ["Startup script","Palaišanas skripts"]],
  ["Логин: {0} · начальный пароль", ["Username: {0} · initial password","Lietotājvārds: {0} · sākotnējā parole"]],
  ["Этот порт уже подключён.", ["This port is already connected.","Šis ports jau ir savienots."]],
  ["Выберите порт другого устройства.", ["Select a port on a different device.","Atlasiet citas ierīces portu."]],
  ["Запустить выделенные ({0})", ["Start selected ({0})","Palaist atlasītās ierīces ({0})"]],
  ["Остановить выделенные ({0})", ["Stop selected ({0})","Apturēt atlasītās ierīces ({0})"]],
  ["Удалить выделенные ({0})", ["Delete selected ({0})","Dzēst atlasītās ierīces ({0})"]],
  ["Редактировать", ["Edit","Rediģēt"]],
  ["Копировать адрес WinBox", ["Copy WinBox address","Kopēt WinBox adresi"]],
  ["Выделенные устройства ({0})", ["Selected devices ({0})","Atlasītās ierīces ({0})"]],
  ["Действия устройства {0}", ["Actions for {0}","Ierīces {0} darbības"]],
  ["Адрес WinBox скопирован", ["WinBox address copied","WinBox adrese nokopēta"]],
  ["Скопируйте выделенный адрес с помощью Ctrl+C", ["Press Ctrl+C to copy the selected address","Nospiediet Ctrl+C, lai kopētu atlasīto adresi"]],
  ["Файлы дисков останутся в каталоге стенда.", ["Disk files will remain in the lab directory.","Disku faili paliks laboratorijas direktorijā."]],
  ["Удалить выделенные устройства?", ["Delete selected devices?","Vai dzēst atlasītās ierīces?"]],
  ["Со схемы будут удалены устройства {0} и их кабели.{1}", ["Devices {0} and their cables will be removed from the topology.{1}","Ierīces {0} un to kabeļi tiks noņemti no topoloģijas.{1}"]],
  ["{0} и его кабели исчезнут со схемы.{1}", ["{0} and its cables will be removed from the topology.{1}","Ierīce {0} un tās kabeļi tiks noņemti no topoloģijas.{1}"]],
  ["Переименовать {0}", ["Rename {0}","Pārdēvēt {0}"]],
  ["Переименовать (F2)", ["Rename (F2)","Pārdēvēt (F2)"]],
  ["Папка пуста.", ["The folder is empty.","Mape ir tukša."]],
  ["Удалить можно только пустую папку.", ["Only empty folders can be deleted.","Var dzēst tikai tukšu mapi."]],
  ["· Устройств: {0} · Соединений: {1}", ["· Devices: {0} · Links: {1}","· Ierīces: {0} · Savienojumi: {1}"]],
  ["· Размер архива: {0}", ["· Archive size: {0}", "· Arhīva lielums: {0}"]],
  ["Точка возврата перед загрузкой «{0}». Текущий проект: {1} устройств, {2} соединений{3}. Введите имя копии или оставьте поле пустым для загрузки без копии.", ["Checkpoint before loading “{0}”. Current project: {1} devices, {2} links{3}. Enter a checkpoint name or leave blank to load without a copy.", "Atjaunošanas punkts pirms “{0}” ielādes. Pašreizējais projekts: {1} ierīces, {2} savienojumi{3}. Ievadiet kopijas nosaukumu vai atstājiet lauku tukšu."]],
  ["Перед загрузкой · {0}", ["Before loading · {0}", "Pirms ielādes · {0}"]],
  ["Стенд загружен. Точка возврата «{0}» сохранена ({1}).", ["Lab loaded. Checkpoint “{0}” saved ({1}).", "Laboratorija ielādēta. Atjaunošanas punkts “{0}” saglabāts ({1})."]],
  ["оценка недоступна", ["estimate unavailable", "aplēse nav pieejama"]],
  ["Оценка до ZIP-сжатия. Размер готового архива зависит от сжатия.", ["Estimate before ZIP compression. The final archive size depends on compression.", "Aplēse pirms ZIP saspiešanas. Arhīva lielums ir atkarīgs no saspiešanas."]],
  ["В этой конфигурации нет устройств.", ["This configuration has no devices.","Šajā konfigurācijā nav ierīču."]],
  ["Предпросмотр схемы недоступен.", ["Topology preview unavailable.","Topoloģijas priekšskatījums nav pieejams."]],
  ["Схема топологии сохранённого стенда", ["Saved lab topology","Saglabātās laboratorijas topoloģija"]],
  ["{0} · Ethernet-портов: {1}", ["{0} · Ethernet ports: {1}","{0} · Ethernet porti: {1}"]],
  ["Переместить в…", ["Move to…","Pārvietot uz…"]],
  ["Стенд загружен.", ["Lab loaded.","Laboratorija ielādēta."]],
  ["Загружаем список…", ["Loading list…","Ielādē sarakstu…"]],
  ["Создаём папку…", ["Creating folder…","Veido mapi…"]],
  ["Папка создана.", ["Folder created.","Mape izveidota."]],
  ["Загрузить «{0}» и заменить текущий стенд?", ["Load “{0}” and replace the current lab?","Vai ielādēt “{0}” un aizstāt pašreizējo laboratoriju?"]],
  ["Проверяем архив и загружаем стенд…", ["Checking the archive and loading the lab…","Pārbauda arhīvu un ielādē laboratoriju…"]],
  ["Сохраняем конфигурацию…", ["Saving configuration…","Saglabā konfigurāciju…"]],
  ["Для скачивания или загрузки из архива остановите CHR и ПК. При сохранении в каталог панель предложит временно остановить работающие устройства.", ["Stop CHRs and PCs before downloading or restoring an archive. Saving to the catalog offers to stop running devices temporarily.","Pirms arhīva lejupielādes vai atjaunošanas apturiet CHR un datorus. Saglabājot katalogā, varēsiet īslaicīgi apturēt palaistās ierīces."]],
  ["Сохранение с остановкой устройств", ["Save with device shutdown","Saglabāšana ar ierīču apturēšanu"]],
  ["Панель остановит перечисленные устройства для записи архива, затем запустит их снова.", ["The panel will stop the listed devices to write the archive, then start them again.","Panelis apturēs sarakstā norādītās ierīces, lai ierakstītu arhīvu, un pēc tam tās atkal palaidīs."]],
  ["Остановить и сохранить", ["Stop and save","Apturēt un saglabāt"]],
  ["Проверяем работающие устройства…", ["Checking running devices…","Pārbauda palaistās ierīces…"]],
  ["Останавливаем устройства…", ["Stopping devices…","Aptur ierīces…"]],
  ["Возвращаем устройства в работу…", ["Restarting devices…","Atkal palaiž ierīces…"]],
  ["Состав или состояние стенда изменились. Проверьте список устройств заново.", ["The lab topology or device state changed. Review the device list again.","Laboratorijas shēma vai ierīču stāvoklis ir mainījies. Pārskatiet ierīču sarakstu."]],
  ["Дождитесь окончания запуска, остановки или обслуживания устройств.", ["Wait for devices to finish starting, stopping, or undergoing maintenance.","Uzgaidiet, līdz ierīču palaišana, apturēšana vai apkope ir pabeigta."]],
  ["Архив не записан: не удалось остановить все устройства из списка.", ["The archive was not written because some listed devices could not be stopped.","Arhīvs netika ierakstīts, jo dažas sarakstā norādītās ierīces neizdevās apturēt."]],
  ["Устройство не остановилось вовремя.", ["The device did not stop in time.","Ierīce netika apturēta laikā."]],
  ["Устройство не запустилось вовремя.", ["The device did not start in time.","Ierīce netika palaista laikā."]],
  ["Снова работает", ["Running again","Atkal darbojas"]],
  ["Запуск с предупреждением", ["Started with a warning","Palaista ar brīdinājumu"]],
  ["Не запустилось", ["Failed to start","Neizdevās palaist"]],
  ["Не остановилось", ["Failed to stop","Neizdevās apturēt"]],
  ["Пуск пропущен", ["Restart skipped","Palaišana izlaista"]],
  ["Сохраняем конфигурацию… Диски: {0} из {1}", ["Saving configuration… Disks: {0} of {1}", "Saglabā konfigurāciju… Diski: {0} no {1}"]],
  ["Уточняем результат сохранения…", ["Checking the save result…", "Pārbauda saglabāšanas rezultātu…"]],
  ["Не удалось проверить результат. Повторите сохранение с тем же именем и папкой.", ["Could not check the result. Retry with the same name and folder.", "Neizdevās pārbaudīt rezultātu. Mēģiniet vēlreiz ar to pašu nosaukumu un mapi."]],
  ["Не удалось подтвердить сохранение скрипта. Повторите сохранение в этом окне.", ["Could not confirm the script save. Retry in this dialog.", "Neizdevās apstiprināt skripta saglabāšanu. Mēģiniet vēlreiz šajā logā."]],
  ["Скрипт запуска уже изменён. Откройте редактор заново.", ["The startup script has changed. Reopen the editor.", "Palaišanas skripts jau ir mainīts. Atveriet redaktoru no jauna."]],
  ["Недостаточно места для сохранения скрипта запуска", ["Not enough disk space to save the startup script", "Nepietiek vietas palaišanas skripta saglabāšanai"]],
  ["Не удалось записать скрипт запуска. Проверьте диск и права на каталог проекта.", ["Could not write the startup script. Check the disk and project directory permissions.", "Neizdevās ierakstīt palaišanas skriptu. Pārbaudiet disku un projekta mapes piekļuves tiesības."]],
  ["Дождитесь окончания сохранения конфигурации", ["Wait for the configuration save to finish", "Uzgaidiet, līdz konfigurācija ir saglabāta"]],
  ["Диски проекта изменились во время архивации. Сохраните конфигурацию заново.", ["Project disks changed during archiving. Save the configuration again.", "Projekta diski arhivēšanas laikā mainījās. Saglabājiet konfigurāciju vēlreiz."]],
  ["Папка сохранения изменилась. Выберите папку заново.", ["The destination folder changed. Select a folder again.", "Mērķa mape ir mainījusies. Atlasiet mapi vēlreiz."]],
  ["Недостаточно места для сохранения конфигурации", ["Not enough disk space to save the configuration", "Nepietiek vietas konfigurācijas saglabāšanai"]],
  ["Нет доступа на запись архива конфигурации", ["Cannot write the configuration archive", "Nav tiesību rakstīt konfigurācijas arhīvu"]],
  ["истекло время копирования диска", ["disk copy timed out", "beidzās diska kopēšanas laiks"]],
  ["не удалось скопировать диск для архива", ["could not copy the disk into the archive", "neizdevās nokopēt disku arhīvam"]],
  ["Конфигурация сохранена в каталоге.", ["Configuration saved to the catalog.","Konfigurācija saglabāta katalogā."]],
  ["Читаем схему конфигурации…", ["Loading the saved topology…","Ielādē saglabāto topoloģiju…"]],
  ["Сохранить имя", ["Save name","Saglabāt nosaukumu"]],
  ["Отменить переименование", ["Cancel renaming","Atcelt pārdēvēšanu"]],
  ["Новое название папки", ["New folder name","Jaunais mapes nosaukums"]],
  ["Новое название конфигурации", ["New configuration name","Jaunais konfigurācijas nosaukums"]],
  ["Переименовываем…", ["Renaming…","Pārdēvē…"]],
  ["Название изменено.", ["Name updated.","Nosaukums atjaunināts."]],
  ["Перемещаем конфигурацию…", ["Moving configuration…","Pārvieto konfigurāciju…"]],
  ["Конфигурация перемещена.", ["Configuration moved.","Konfigurācija pārvietota."]],
  ["Удаляем папку…", ["Deleting folder…","Dzēš mapi…"]],
  ["Папка удалена.", ["Folder deleted.","Mape izdzēsta."]],
  ["Удалить «{0}» из каталога?", ["Delete “{0}” from the catalog?","Vai dzēst “{0}” no kataloga?"]],
  ["Удаляем конфигурацию…", ["Deleting configuration…","Dzēš konfigurāciju…"]],
  ["Конфигурация удалена.", ["Configuration deleted.","Konfigurācija izdzēsta."]],
  ["Скачивается", ["Downloading","Lejupielādē"]],
  ["Сбой", ["Failed","Kļūda"]],
  ["{0} МБ", ["{0} MB","{0} MB"]],
  ["{0} КБ", ["{0} KB","{0} KB"]],
  ["{0} · по умолчанию", ["{0} · default","{0} · noklusējums"]],
  ["{0} · загрузка при первом запуске", ["{0} · downloads on first start","{0} · lejupielādē pirmajā palaišanas reizē"]],
  ["Выберите версию в таблице.", ["Select a version in the table.","Atlasiet tabulā versiju."]],
  ["По умолчанию", ["Default","Noklusējums"]],
  ["Размер ZIP", ["ZIP size","ZIP lielums"]],
  ["Сделать по умолчанию", ["Set as default","Iestatīt kā noklusējumu"]],
  ["Выбрать для CHR", ["Select for CHR","Atlasīt CHR ierīcei"]],
  ["Файл образа CHR", ["CHR image file","CHR diska attēla fails"]],
  ["Формат", ["Format","Formāts"]],
  ["Источник", ["Source","Avots"]],
  ["Сайт MikroTik", ["MikroTik website","MikroTik vietne"]],
  ["Оригинал MikroTik", ["MikroTik original","MikroTik oriģināls"]],
  ["Перевести", ["Translate","Tulkot"]],
  ["Показать оригинал", ["Show original","Rādīt oriģinālu"]],
  ["Переводим…", ["Translating…","Tulko…"]],
  ["Выберите русский или латышский язык перевода", ["Select Russian or Latvian for the translation","Atlasiet tulkošanai krievu vai latviešu valodu"]],
  ["Перевод занят. Попробуйте ещё раз.", ["Translation service is busy. Try again.","Tulkošanas pakalpojums ir aizņemts. Mēģiniet vēlreiz."]],
  ["Google временно ограничил перевод. Попробуйте позже.", ["Google temporarily limited translation. Try again later.","Google īslaicīgi ierobežoja tulkošanu. Mēģiniet vēlāk."]],
  ["Не удалось перевести changelog через Google", ["Could not translate the changelog with Google","Neizdevās tulkot izmaiņu žurnālu ar Google"]],
  ["Повторить", ["Retry","Mēģināt vēlreiz"]],
  ["Загрузка changelog…", ["Loading changelog…","Ielādē izmaiņu žurnālu…"]],
  ["Выбрать RouterOS {0}", ["Select RouterOS {0}","Atlasīt RouterOS {0}"]],
  ["Версии не найдены.", ["No versions found.","Versijas nav atrastas."]],
  ["Список обновлён {0}", ["List updated {0}","Saraksts atjaunināts {0}"]],
  ["Обновите список версий с сайта MikroTik.", ["Refresh the version list from MikroTik.","Atjauniniet versiju sarakstu no MikroTik vietnes."]],
  ["Выбрано образов: {0}", ["Images selected: {0}","Atlasīti disku attēli: {0}"]],
  ["Скачать выбранные ({0})", ["Download selected ({0})","Lejupielādēt atlasītos ({0})"]],
  ["из {0}", ["of {0}","no {0}"]],
  ["Образ {0}", ["Image {0}","Diska attēls {0}"]],
  ["Загрузка не завершена", ["Download did not complete","Lejupielāde nav pabeigta"]],
  ["Обновление списка MikroTik…", ["Refreshing the MikroTik list…","Atjaunina MikroTik sarakstu…"]],
  ["Добавление в очередь…", ["Adding to the queue…","Pievieno rindai…"]],
  ["Сохранение версии по умолчанию…", ["Saving the default version…","Saglabā noklusējuma versiju…"]],
  ["Повтор загрузки…", ["Retrying download…","Atkārto lejupielādi…"]],
  ["Редактировать устройство", ["Edit device","Rediģēt ierīci"]],
  ["Порты", ["Ports","Porti"]],
  ["Подключён", ["Connected","Savienots"]],
  ["{0} · Настройки IPv4", ["{0} · IPv4 settings","{0} · IPv4 iestatījumi"]],
  ["{0} · Терминал", ["{0} · Terminal","{0} · Terminālis"]],
  ["Команды: ip, dhcp, ping, traceroute, port, curl, help.", ["Commands: ip, dhcp, ping, traceroute, port, curl, help.","Komandas: ip, dhcp, ping, traceroute, port, curl, help."]],
  ["Консоль доступна после запуска устройства.", ["Start the device to open its console.","Palaidiet ierīci, lai atvērtu tās konsoli."]],
  ["Терминал Linux", ["Linux terminal","Linux terminālis"]],
  ["Подключение…", ["Connecting…","Izveido savienojumu…"]],
  ["Подключено к последовательному порту", ["Connected to the serial port","Izveidots savienojums ar seriālo portu"]],
  ["Последовательный порт отключён", ["Serial port disconnected","Seriālais ports atvienots"]],
  ["Клиент", ["Customer","Klients"]],
  ["Ядро", ["Core","Kodols"]],
  ["Введите название конфигурации длиной до 80 символов", ["Enter a configuration name of up to 80 characters","Ievadiet konfigurācijas nosaukumu līdz 80 rakstzīmēm"]],
  ["Слишком большой файл с данными архива", ["An archive data file is too large","Arhīva datu fails ir pārāk liels"]],
  ["Архив не совместим с этой версией стенда", ["This archive is incompatible with this lab version","Arhīvs nav saderīgs ar šo laboratorijas versiju"]],
  ["В архиве отсутствует корректная дата сохранения", ["The archive has no valid save date","Arhīvā nav derīga saglabāšanas datuma"]],
  ["{0}: не найден диск или маркер готовности CHR", ["{0}: CHR disk or readiness marker missing","{0}: trūkst CHR diska vai gatavības marķiera"]],
  ["Конфигурация превышает допустимый размер архива {0} ГиБ", ["The configuration exceeds the {0} GiB archive limit","Konfigurācija pārsniedz arhīva ierobežojumu — {0} GiB"]],
  ["Некорректный диск {0} в архиве", ["Invalid {0} disk in the archive","Arhīvā ir nederīgs {0} disks"]],
  ["В архиве нужен автономный диск {0} без внешних зависимостей", ["The archive requires a standalone {0} disk","Arhīvā ir nepieciešams patstāvīgs {0} disks bez ārējām atkarībām"]],
  ["Архив содержит недопустимые или слишком большие записи", ["The archive contains invalid or oversized entries","Arhīvā ir nederīgi vai pārāk lieli ieraksti"]],
  ["Для Linux-ПК нужен архив стенда версии 3", ["Linux PCs require a version 3 lab archive","Linux datoriem ir nepieciešams 3. versijas laboratorijas arhīvs"]],
  ["Архив содержит неизвестные файлы или устройства", ["The archive contains unknown files or devices","Arhīvā ir nezināmi faili vai ierīces"]],
  ["Размер диска {0} превышает допустимый", ["The {0} disk exceeds the size limit","{0} disks pārsniedz lieluma ierobežojumu"]],
  ["Некорректный маркер готовности CHR", ["Invalid CHR readiness marker","Nederīgs CHR gatavības marķieris"]],
  ["Некорректные данные портов CHR", ["Invalid CHR port data","Nederīgi CHR portu dati"]],
  ["В архиве не хватает файлов состояния CHR", ["The archive is missing CHR state files","Arhīvā trūkst CHR stāvokļa failu"]],
  ["Не удалось прочитать или проверить архив стенда", ["Could not read or validate the lab archive","Neizdevās nolasīt vai pārbaudīt laboratorijas arhīvu"]],
  ["Ответ MikroTik превышает допустимый размер", ["The MikroTik response exceeds the size limit","MikroTik atbilde pārsniedz lieluma ierobežojumu"]],
  ["Выберите версию RouterOS CHR", ["Select a RouterOS CHR version","Atlasiet RouterOS CHR versiju"]],
  ["Сначала скачайте образ этой версии RouterOS", ["Download the image for this RouterOS version first","Vispirms lejupielādējiet šīs RouterOS versijas diska attēlu"]],
  ["Пустой список версий", ["The version list is empty","Versiju saraksts ir tukšs"]],
  ["Не удалось получить список RouterOS CHR с сайта MikroTik", ["Could not retrieve the RouterOS CHR list from MikroTik","Neizdevās iegūt RouterOS CHR sarakstu no MikroTik"]],
  ["Некорректная версия RouterOS", ["Invalid RouterOS version","Nederīga RouterOS versija"]],
  ["Версия отсутствует в каталоге", ["The version is missing from the catalog","Versijas nav katalogā"]],
  ["В журнале отсутствует раздел выбранной версии", ["The changelog has no entry for the selected version","Izmaiņu žurnālā nav ieraksta par atlasīto versiju"]],
  ["Не удалось загрузить changelog RouterOS {0}", ["Could not load the RouterOS {0} changelog","Neizdevās ielādēt RouterOS {0} izmaiņu žurnālu"]],
  ["Выберите версии RouterOS для скачивания", ["Select RouterOS versions to download","Atlasiet lejupielādējamās RouterOS versijas"]],
  ["Версия отсутствует в каталоге. Обновите список MikroTik.", ["The version is missing from the catalog. Refresh the MikroTik list.","Versijas nav katalogā. Atjauniniet MikroTik sarakstu."]],
  ["MikroTik вернул некорректную контрольную сумму ZIP", ["MikroTik returned an invalid ZIP checksum","MikroTik atgrieza nederīgu ZIP kontrolsummu"]],
  ["Размер ZIP превышает допустимый", ["The ZIP file exceeds the size limit","ZIP fails pārsniedz lieluma ierobežojumu"]],
  ["Загрузка прервана", ["Download interrupted","Lejupielāde pārtraukta"]],
  ["SHA-256 скачанного ZIP не совпадает с опубликованным MikroTik", ["The downloaded ZIP does not match the SHA-256 published by MikroTik","Lejupielādētā ZIP SHA-256 neatbilst MikroTik publicētajai kontrolsummai"]],
  ["Некорректный размер диска CHR", ["Invalid CHR disk size","Nederīgs CHR diska lielums"]],
  ["SHA-256 распакованного диска не совпадает с базовым образом", ["The extracted disk SHA-256 does not match the base image","Izpakotā diska SHA-256 neatbilst pamata attēlam"]],
  ["Сайт MikroTik ответил HTTP {0}", ["MikroTik returned HTTP {0}","MikroTik vietne atgrieza HTTP {0}"]],
  ["Не удалось скачать или распаковать образ MikroTik", ["Could not download or extract the MikroTik image","Neizdevās lejupielādēt vai izpakot MikroTik diska attēlu"]],
  ["{0}: CHR не обнаружил {1} Ethernet-интерфейсов", ["{0}: CHR did not detect all {1} Ethernet interfaces","{0}: CHR neatrada visas {1} Ethernet saskarnes"]],
  ["не удалось загрузить весь файл {0} в RouterOS", ["could not upload the entire {0} file to RouterOS","neizdevās augšupielādēt visu failu {0} sistēmā RouterOS"]],
  ["RouterOS вернул ошибку при импорте .rsc", ["RouterOS returned an error while importing the .rsc file","RouterOS ziņoja par kļūdu .rsc faila importēšanas laikā"]],
  ["ошибка импорта {0}: {1}", ["error importing {0}: {1}","kļūda, importējot {0}: {1}"]],
  ["Не удалось запустить сетевой интерфейс ПК. Проверьте журнал run/.", ["Could not start the PC network interface. Check the log in run/.","Neizdevās palaist datora tīkla saskarni. Pārbaudiet žurnālu mapē run/."]],
  ["Дождитесь завершения команды на этом ПК.", ["Wait for the command on this PC to finish.","Uzgaidiet, līdz komanda šajā datorā tiek izpildīta."]],
  ["Терминал ПК отключён.", ["The PC terminal is disconnected.","Datora terminālis ir atvienots."]],
  ["Сервер DHCP отклонил запрос адреса.", ["The DHCP server rejected the address request.","DHCP serveris noraidīja adreses pieprasījumu."]],
  ["DHCP не ответил. Проверьте кабель и наличие DHCP-сервера.", ["No DHCP response. Check the cable and DHCP server.","Nav DHCP atbildes. Pārbaudiet kabeli un DHCP serveri."]],
  ["Сервер DHCP не указал свой адрес.", ["The DHCP server did not provide its address.","DHCP serveris nenorādīja savu adresi."]],
  ["IPv4 по DHCP: {0}", ["IPv4 via DHCP: {0}","IPv4 no DHCP: {0}"]],
  ["eth0: IPv4 не назначен", ["eth0: No IPv4 address assigned","eth0: IPv4 adrese nav piešķirta"]],
  ["Выберите режим DHCP в настройках ПК.", ["Select DHCP mode in the PC settings.","Datora iestatījumos atlasiet DHCP režīmu."]],
  ["Используйте {0} HOST", ["Use {0} HOST","Izmantojiet {0} HOST"]],
  ["Используйте {0} HOST PORT", ["Use {0} HOST PORT","Izmantojiet {0} HOST PORT"]],
  ["Укажите TCP-порт от 1 до 65535.", ["Enter a TCP port from 1 to 65535.","Norādiet TCP portu no 1 līdz 65535."]],
  ["TCP {0}:{1} — соединение установлено.", ["TCP {0}:{1} — connected.","TCP {0}:{1} — savienojums izveidots."]],
  ["Используйте curl http(s)://HOST/ПУТЬ", ["Use curl http(s)://HOST/PATH","Izmantojiet curl http(s)://HOST/CEĻŠ"]],
  ["Укажите HTTP/HTTPS URL без учётных данных.", ["Enter an HTTP/HTTPS URL without credentials.","Norādiet HTTP/HTTPS URL bez akreditācijas datiem."]],
  ["Неизвестная команда. Введите help.", ["Unknown command. Enter help.","Nezināma komanda. Ievadiet help."]],
  ["Код завершения: {0}", ["Exit code: {0}","Izejas kods: {0}"]],
  ["Ошибка: {0}", ["Error: {0}","Kļūda: {0}"]],
  ["ip                  показать IPv4-адрес и маршруты", ["ip                  show the IPv4 address and routes","ip                  rādīt IPv4 adresi un maršrutus"]],
  ["dhcp                запросить адрес заново в режиме DHCP", ["dhcp                request a new address in DHCP mode","dhcp                atkārtoti pieprasīt adresi DHCP režīmā"]],
  ["ping HOST           отправить четыре ICMP-запроса", ["ping HOST           send four ICMP echo requests","ping HOST           nosūtīt četrus ICMP atbalss pieprasījumus"]],
  ["traceroute HOST     показать маршрут (IPv4)", ["traceroute HOST     show the IPv4 route","traceroute HOST     rādīt IPv4 maršrutu"]],
  ["port HOST PORT      проверить один TCP-порт", ["port HOST PORT      test a single TCP port","port HOST PORT      pārbaudīt vienu TCP portu"]],
  ["curl URL            показать заголовки и содержимое HTTP/HTTPS (до 32 КиБ)", ["curl URL            show HTTP/HTTPS headers and body (up to 32 KiB)","curl URL            rādīt HTTP/HTTPS galvenes un saturu (līdz 32 KiB)"]],
  ["help                показать команды", ["help                show available commands","help                rādīt pieejamās komandas"]],
  ["Скрипт должен быть текстом RouterOS", ["The script must be RouterOS text","Skriptam jābūt RouterOS tekstam"]],
  ["Скрипт должен занимать до 4096 байт текста", ["The script must be at most 4096 bytes","Skripts nedrīkst pārsniegt 4096 baitus"]],
  ["Комментарий должен быть текстом", ["The comment must be text","Komentāram jābūt tekstam"]],
  ["Введите комментарий длиной до {0} символов", ["Enter a comment of up to {0} characters","Ievadiet komentāru līdz {0} rakstzīmēm"]],
  ["Введите название топологии длиной от 1 до {0} символов в одну строку", ["Enter a single-line topology name of 1–{0} characters","Vienā rindā ievadiet topoloģijas nosaukumu no 1 līdz {0} rakstzīmēm"]],
  ["Выберите DHCP или статический IPv4.", ["Select DHCP or static IPv4.","Atlasiet DHCP vai statisku IPv4."]],
  ["Укажите IPv4 в формате адрес/префикс, шлюз из этой подсети и IPv4 DNS.", ["Enter an IPv4 address/prefix, a gateway in that subnet, and an IPv4 DNS server.","Norādiet IPv4 adresi/prefiksu, vārteju šajā apakštīklā un IPv4 DNS serveri."]],
  ["В архиве отсутствует схема", ["The archive has no topology","Arhīvā nav topoloģijas"]],
  ["Некорректная схема стенда", ["Invalid lab topology","Nederīga laboratorijas topoloģija"]],
  ["Некорректное устройство в архиве", ["Invalid device in the archive","Arhīvā ir nederīga ierīce"]],
  ["Некорректный тип, имя или номер устройства в архиве", ["Invalid device type, name, or number in the archive","Arhīvā ir nederīgs ierīces veids, nosaukums vai numurs"]],
  ["Некорректные порты в архиве", ["Invalid ports in the archive","Arhīvā ir nederīgi porti"]],
  ["Некорректные порты или координаты устройства в архиве", ["Invalid device ports or coordinates in the archive","Arhīvā ir nederīgi ierīces porti vai koordinātas"]],
  ["В архиве отсутствует порт управления CHR", ["The archive is missing a CHR management port","Arhīvā trūkst CHR pārvaldības porta"]],
  ["В архиве указана некорректная версия RouterOS CHR", ["The archive specifies an invalid RouterOS CHR version","Arhīvā norādīta nederīga RouterOS CHR versija"]],
  ["Архив ссылается на отсутствующий шаблон RouterOS", ["The archive references a missing RouterOS template","Arhīvs atsaucas uz trūkstošu RouterOS veidni"]],
  ["Некорректная роль устройства в архиве", ["Invalid device role in the archive","Arhīvā ir nederīga ierīces loma"]],
  ["Некорректный кабель в архиве", ["Invalid cable in the archive","Arhīvā ir nederīgs kabelis"]],
  ["Некорректный номер кабеля в архиве", ["Invalid cable number in the archive","Arhīvā ir nederīgs kabeļa numurs"]],
  ["В архиве указан некорректный конец кабеля", ["The archive specifies an invalid cable endpoint","Arhīvā norādīts nederīgs kabeļa gals"]],
  ["В архиве кабель занимает несуществующий или занятый порт", ["A cable in the archive uses a missing or occupied port","Arhīvā kabelis izmanto neesošu vai aizņemtu portu"]],
  ["В архиве кабель соединяет порты одного устройства", ["A cable in the archive connects ports on the same device","Arhīvā kabelis savieno vienas ierīces portus"]],
  ["Процесс устройства завершился. Проверьте журнал в run/.", ["The device process exited. Check the log in run/.","Ierīces process tika pabeigts. Pārbaudiet žurnālu mapē run/."]],
  ["Устройство не найдено", ["Device not found","Ierīce nav atrasta"]],
  ["Укажите выделенные устройства", ["Specify the selected devices","Norādiet atlasītās ierīces"]],
  ["Остановите все CHR и ПК перед сохранением или загрузкой стенда", ["Stop all CHRs and PCs before saving or loading the lab","Pirms laboratorijas saglabāšanas vai ielādes apturiet visas CHR ierīces un datorus"]],
  ["Выберите папку каталога", ["Select a catalog folder","Atlasiet kataloga mapi"]],
  ["Допустимо не более восьми уровней папок", ["Up to eight folder levels are allowed","Atļauti ne vairāk kā astoņi mapju līmeņi"]],
  ["Некорректное имя папки", ["Invalid folder name","Nederīgs mapes nosaukums"]],
  ["Папка не найдена", ["Folder not found","Mape nav atrasta"]],
  ["Имя папки должно содержать до 60 букв, цифр, пробелов, точек или дефисов", ["Use up to 60 letters, digits, spaces, periods, or hyphens in the folder name","Mapes nosaukumā izmantojiet līdz 60 burtiem, cipariem, atstarpēm, punktiem vai defisēm"]],
  ["Папка с таким именем уже есть", ["A folder with this name already exists","Mape ar šādu nosaukumu jau pastāv"]],
  ["Корень каталога переименовать нельзя", ["The catalog root cannot be renamed","Kataloga sakni nevar pārdēvēt"]],
  ["Корень каталога удалить нельзя", ["The catalog root cannot be deleted","Kataloga sakni nevar dzēst"]],
  ["Можно удалить только пустую папку", ["Only empty folders can be deleted","Var dzēst tikai tukšu mapi"]],
  ["Конфигурация не найдена", ["Configuration not found","Konfigurācija nav atrasta"]],
  ["Не удалось прочитать названия конфигураций", ["Could not read the configuration names","Neizdevās nolasīt konfigurāciju nosaukumus"]],
  ["Не удалось прочитать схему сохранённой конфигурации", ["Could not read the saved configuration topology","Neizdevās nolasīt saglabātās konfigurācijas topoloģiju"]],
  ["В выбранной папке уже есть этот архив", ["The selected folder already contains this archive","Atlasītajā mapē jau ir šis arhīvs"]],
  ["Предыдущая загрузка ещё не завершена", ["The previous load is still in progress","Iepriekšējā ielāde vēl nav pabeigta"]],
  ["Координаты вне рабочей области", ["Coordinates are outside the workspace","Koordinātas ir ārpus darba laukuma"]],
  ["Имя должно содержать от 1 до 21 латинского символа, цифры, дефис или подчёркивание", ["Use 1–21 Latin letters, digits, hyphens, or underscores in the name","Nosaukumā izmantojiet 1–21 latīņu burtu, ciparu, defisi vai pasvītrojumu"]],
  ["Устройство с таким именем уже есть", ["A device with this name already exists","Ierīce ar šādu nosaukumu jau pastāv"]],
  ["Выберите тип устройства", ["Select a device type","Atlasiet ierīces veidu"]],
  ["Выберите от 1 до {0} портов", ["Select 1–{0} ports","Atlasiet 1–{0} portus"]],
  ["У этого устройства один Ethernet-порт", ["This device has one Ethernet port","Šai ierīcei ir viens Ethernet ports"]],
  ["Достигнут предел размера этого стенда", ["The lab has reached its size limit","Sasniegts laboratorijas lieluma ierobežojums"]],
  ["Сначала скачайте образ RouterOS {0} в каталоге", ["Download the RouterOS {0} image from the catalog first","Vispirms lejupielādējiet RouterOS {0} diska attēlu no kataloga"]],
  ["Выберите устройства для перемещения", ["Select devices to move","Atlasiet pārvietojamās ierīces"]],
  ["Некорректный номер устройства", ["Invalid device number","Nederīgs ierīces numurs"]],
  ["Устройство указано несколько раз", ["A device was specified more than once","Ierīce norādīta vairākas reizes"]],
  ["Остановите роутер перед изменением портов", ["Stop the router before changing its ports","Pirms portu maiņas apturiet maršrutētāju"]],
  ["Выберите от 1 до {0} разных портов ether1–ether{1}", ["Select 1–{0} distinct ports from ether1–ether{1}","Atlasiet 1–{0} dažādus portus no ether1–ether{1}"]],
  ["Сначала отключите кабель от удаляемого порта", ["Disconnect the cable before removing the port","Pirms porta noņemšanas atvienojiet kabeli"]],
  ["Скрипт запуска доступен только для CHR", ["Startup scripts are available only for CHR devices","Palaišanas skripti ir pieejami tikai CHR ierīcēm"]],
  ["Настройки IPv4 доступны только для тестового ПК", ["IPv4 settings are available only for test PCs","IPv4 iestatījumi ir pieejami tikai testa datoriem"]],
  ["Остановите ПК перед изменением настроек IPv4", ["Stop the PC before changing IPv4 settings","Pirms IPv4 iestatījumu maiņas apturiet datoru"]],
  ["Сначала остановите устройства перед удалением", ["Stop the devices before deleting them","Pirms dzēšanas apturiet ierīces"]],
  ["Выберите порт устройства", ["Select a device port","Atlasiet ierīces portu"]],
  ["У этого устройства нет такого порта", ["This device has no such port","Šai ierīcei nav šāda porta"]],
  ["Соединение уже удалено", ["The connection has already been deleted","Savienojums jau ir izdzēsts"]],
  ["Выберите порты на двух разных устройствах", ["Select ports on two different devices","Atlasiet portus divās dažādās ierīcēs"]],
  ["Порт уже подключён. Сначала удалите существующий кабель.", ["This port is already connected. Remove the existing cable first.","Ports jau ir savienots. Vispirms atvienojiet esošo kabeli."]],
  ["Не удалось запустить выход через NAT", ["Could not start NAT access","Neizdevās palaist NAT piekļuvi"]],
  ["Процесс QEMU завершился. Проверьте журнал в run/.", ["The QEMU process exited. Check the log in run/.","QEMU process tika pabeigts. Pārbaudiet žurnālu mapē run/."]],
  ["Запустите устройство", ["Start the device","Palaidiet ierīci"]],
  ["Начальная настройка RouterOS не завершена", ["RouterOS initialization has not finished","RouterOS sākotnējā konfigurēšana nav pabeigta"]],
  ["У этого устройства нет последовательной консоли QEMU", ["This device has no QEMU serial console","Šai ierīcei nav QEMU seriālās konsoles"]],
  ["Консоль доступна после запуска устройства", ["Start the device to open its console","Palaidiet ierīci, lai atvērtu tās konsoli"]],
  ["Консоль уже открыта. Закройте её в другой вкладке.", ["The console is already open. Close it in the other tab.","Konsole jau ir atvērta. Aizveriet to otrā cilnē."]],
  ["Последовательный порт QEMU пока недоступен", ["The QEMU serial port is not available yet","QEMU seriālais ports vēl nav pieejams"]],
  ["Сеанс консоли завершён", ["The console session ended","Konsoles sesija ir beigusies"]],
  ["Некорректный ввод консоли", ["Invalid console input","Nederīga konsoles ievade"]],
  ["Введите одну команду длиной до 1024 символов", ["Enter one command of up to 1024 characters","Ievadiet vienu komandu līdz 1024 rakstzīmēm"]],
  ["Терминал сетевой диагностики доступен только на ПК", ["The network diagnostics terminal is available only on test PCs","Tīkla diagnostikas terminālis ir pieejams tikai testa datoros"]],
  ["Сначала запустите ПК", ["Start the PC first","Vispirms palaidiet datoru"]],
  ["WebFig не отвечает по {0}. Консоль доступна.", ["WebFig is not responding over {0}. The console is available.","WebFig neatbild, izmantojot {0}. Konsole ir pieejama."]],
  ["Указанный образ отличается от официального CHR 7.25.2", ["The supplied image differs from the official CHR 7.25.2 image","Norādītais attēls atšķiras no oficiālā CHR 7.25.2 attēla"]],
  ["Путь к образу CHR не должен содержать запятую", ["The CHR image path cannot contain a comma","CHR diska attēla ceļā nedrīkst būt komats"]],
  ["Выберите запуск или остановку выделенных устройств", ["Choose whether to start or stop the selected devices","Izvēlieties palaist vai apturēt atlasītās ierīces"]],
  ["Настройка сетевого интерфейса ПК", ["Configuring the PC network interface","Konfigurē datora tīkla saskarni"]],
  ["Подготовка Linux-ПК отменена", ["Linux PC preparation was cancelled","Linux datora sagatavošana atcelta"]],
  ["Скачивание образа Debian 13", ["Downloading the Debian 13 image","Lejupielādē Debian 13 diska attēlu"]],
  ["На сайте Debian отсутствует контрольная сумма образа", ["The Debian website has no checksum for the image","Debian vietnē nav diska attēla kontrolsummas"]],
  ["Объём образа Debian превышает допустимый", ["The Debian image exceeds the size limit","Debian diska attēls pārsniedz lieluma ierobežojumu"]],
  ["Скачивание образа Debian 13 · {0}", ["Downloading the Debian 13 image · {0}","Lejupielādē Debian 13 diska attēlu · {0}"]],
  ["{0} МиБ", ["{0} MiB","{0} MiB"]],
  ["{0} МиБ из {1} МиБ", ["{0} MiB of {1} MiB","{0} MiB no {1} MiB"]],
  ["Скачивание образа Debian прервано", ["Debian image download interrupted","Debian diska attēla lejupielāde pārtraukta"]],
  ["SHA-512 образа не совпадает с опубликованной Debian", ["The image SHA-512 does not match the Debian checksum","Attēla SHA-512 neatbilst Debian kontrolsummai"]],
  ["Подготовка диска Linux-ПК", ["Preparing the Linux PC disk","Sagatavo Linux datora disku"]],
  ["Создание диска Linux-ПК", ["Creating the Linux PC disk","Izveido Linux datora disku"]],
  ["Загрузка Debian", ["Booting Debian","Palaiž Debian"]],
  ["последовательного порта QEMU", ["the QEMU serial port","QEMU seriālo portu"]],
  ["Подготовка диска CHR", ["Preparing the CHR disk","Sagatavo CHR disku"]],
  ["Файл диска уже настроенного CHR отсутствует", ["The configured CHR disk file is missing","Trūkst konfigurētās CHR ierīces diska faila"]],
  ["В run/ найден диск {0} без маркера готовности", ["Disk {0} in run/ has no readiness marker","Diskam {0} mapē run/ nav gatavības marķiera"]],
  ["Загрузка RouterOS", ["Booting RouterOS","Palaiž RouterOS"]],
  ["Настройка портов и служб RouterOS", ["Configuring RouterOS ports and services","Konfigurē RouterOS portus un pakalpojumus"]],
  ["CHR не обнаружил порты: {0}", ["CHR did not detect ports: {0}","CHR neatrada portus: {0}"]],
  ["Выполнение скрипта запуска", ["Running the startup script","Izpilda palaišanas skriptu"]],
  ["Скрипт запуска не выполнен: {0}", ["Startup script failed: {0}","Palaišanas skripts netika izpildīts: {0}"]],
  ["Процесс QEMU завершился с кодом {0}", ["The QEMU process exited with code {0}","QEMU process tika pabeigts ar kodu {0}"]],
  ["Не удалось открыть TCP-порты управления: {0}", ["Could not open the management TCP ports: {0}","Neizdevās atvērt pārvaldības TCP portus: {0}"]],
  ["Базовый диск CHR не соответствует версии RouterOS {0}", ["The CHR base disk does not match RouterOS {0}","CHR pamata disks neatbilst RouterOS versijai {0}"]],
  ["QEMU завершился с кодом {0}", ["QEMU exited with code {0}","QEMU tika pabeigts ar kodu {0}"]],
  ["Не удалось дождаться {0}", ["Timed out waiting for {0}","Beidzās gaidīšanas laiks, gaidot {0}"]],
  ["Ожидается application/json", ["Expected application/json","Nepieciešams application/json"]],
  ["Запрос с другого сайта отклонён", ["Cross-site request rejected","Pieprasījums no citas vietnes noraidīts"]],
  ["Некорректный JSON", ["Invalid JSON","Nederīgs JSON"]],
  ["Выберите ZIP-архив конфигурации", ["Select a configuration ZIP archive","Atlasiet konfigurācijas ZIP arhīvu"]],
  ["Некорректный размер архива, максимум {0} ГиБ", ["Invalid archive size. Maximum: {0} GiB","Nederīgs arhīva lielums. Maksimums: {0} GiB"]],
  ["Загрузка архива прервана", ["Archive upload interrupted","Arhīva augšupielāde pārtraukta"]],
  ["Операция не найдена", ["Operation not found","Darbība nav atrasta"]],
  ["Страница не найдена", ["Page not found","Lapa nav atrasta"]],
  ["Операцию не удалось завершить. Проверьте диск и журнал панели.", ["The operation could not be completed. Check the disk and the panel log.","Darbību neizdevās pabeigt. Pārbaudiet disku un paneļa žurnālu."]],
  ["Сводка стенда", ["Lab summary", "Laboratorijas pārskats"]],
  ["Работают: {0}", ["Running: {0}", "Darbojas: {0}"]],
  ["Остановлены: {0}", ["Stopped: {0}", "Apturētas: {0}"]],
  ["В другом состоянии: {0}", ["Other states: {0}", "Citi stāvokļi: {0}"]],
  ["Устройств: {0}", ["Devices: {0}", "Ierīces: {0}"]],
  ["Запустить остановленные ({0})", ["Start stopped devices ({0})", "Palaist apturētās ierīces ({0})"]],
  ["Остановить запущенные ({0})", ["Stop running devices ({0})", "Apturēt darbojošās ierīces ({0})"]],
  ["Роли устройств", ["Device roles", "Ierīču lomas"]],
  ["Роли", ["Roles", "Lomas"]],
  ["Закрыть роли", ["Close roles", "Aizvērt lomas"]],
  ["Цвет и название", ["Color and name", "Krāsa un nosaukums"]],
  ["Удалить роль", ["Delete role", "Dzēst lomu"]],
  ["Удалить роль?", ["Delete the role?", "Dzēst lomu?"]],
  ["Роль будет снята со следующих устройств.", ["The role will be removed from these devices.", "Šīm ierīcēm loma tiks noņemta."]],
  ["Устройства, с которых будет снята роль", ["Devices that will lose this role", "Ierīces, kurām loma tiks noņemta"]],
  ["Роль не назначена устройствам.", ["This role is not assigned to any devices.", "Loma nav piešķirta nevienai ierīcei."]],
  ["Роль или список устройств изменились. Проверьте их перед удалением.", ["The role or device list has changed. Check them before deleting.", "Loma vai ierīču saraksts ir mainījies. Pārbaudiet tos pirms dzēšanas."]],
  ["Роль «{0}» удалена.", ["Role “{0}” deleted.", "Loma «{0}» ir dzēsta."]],
  ["Палитра цветов", ["Color palette", "Krāsu palete"]],
  ["Насыщенность и яркость", ["Saturation and brightness", "Piesātinājums un spilgtums"]],
  ["Тон", ["Hue", "Krāsas tonis"]],
  ["Выберите цвет щелчком или стрелками и Enter.", ["Click a color or use the arrow keys and press Enter.", "Izvēlieties krāsu ar klikšķi vai bulttaustiņiem un nospiediet Enter."]],
  ["Назначить на схеме", ["Assign on the map", "Piešķirt shēmā"]],
  ["Нажмите на устройства на схеме. Повторное нажатие снимает отметку.", ["Click devices on the map. Click again to unmark a device.", "Noklikšķiniet uz ierīcēm shēmā. Noklikšķiniet vēlreiz, lai noņemtu atzīmi."]],
  ["К применению: {0}", ["Pending changes: {0}", "Piemērojamās izmaiņas: {0}"]],
  ["Обновлены роли устройств: {0}", ["Device roles updated: {0}", "Atjauninātas ierīču lomas: {0}"]],
  ["Свойства топологии", ["Topology properties", "Topoloģijas rekvizīti"]],
  ["Роли и цвета", ["Roles and colors", "Lomas un krāsas"]],
  ["Роль", ["Role", "Loma"]],
  ["Без роли", ["No role", "Bez lomas"]],
  ["Выберите роль", ["Select a role", "Atlasiet lomu"]],
  ["Название роли", ["Role name", "Lomas nosaukums"]],
  ["Цвет роли", ["Role color", "Lomas krāsa"]],
  ["Назначить роль", ["Assign role", "Piešķirt lomu"]],
  ["Назначить", ["Assign", "Piešķirt"]],
  ["Назначить выделенным ({0})", ["Assign to selected devices ({0})", "Piešķirt atlasītajām ierīcēm ({0})"]],
  ["Добавить роль", ["Add role", "Pievienot lomu"]],
  ["Выбрать цвет роли", ["Choose a role color", "Izvēlēties lomas krāsu"]],
  ["Роль не найдена", ["Role not found", "Loma nav atrasta"]],
  ["Некорректная роль топологии", ["Invalid topology role", "Nederīga topoloģijas loma"]],
  ["Введите название роли длиной от 1 до 48 символов в одну строку", ["Enter a role name of 1–48 characters on one line", "Ievadiet lomas nosaukumu vienā rindā ar 1–48 rakstzīmēm"]],
  ["Роль с таким названием уже есть", ["A role with this name already exists", "Loma ar šādu nosaukumu jau pastāv"]],
  ["Введите цвет роли в формате #RRGGBB", ["Enter a role color in #RRGGBB format", "Ievadiet lomas krāsu formātā #RRGGBB"]],
  ["PE · граница сети", ["PE · provider edge", "PE · operatora tīkla mala"]],
  ["CE · клиент", ["CE · customer edge", "CE · klienta tīkla mala"]],
  ["Сервис MCP", ["MCP service", "MCP pakalpojums"]],
  ["Токен и права", ["Token and permissions", "Marķieris un atļaujas"]],
  ["Топология и запуск", ["Topology and power", "Topoloģija un ierīču palaišana"]],
  ["Настройка и обслуживание CHR", ["CHR configuration and maintenance", "CHR konfigurēšana un uzturēšana"]],
  ["Архивы стенда", ["Lab archives", "Laboratorijas arhīvi"]],
  ["Журнал проверок", ["Connection check log", "Savienojumu pārbaužu žurnāls"]],
  ["К топологии", ["Back to topology", "Atpakaļ uz topoloģiju"]],
  ["Подключения клиентов к лабораторному стенду", ["Client connections to the lab", "Klientu savienojumi ar laboratoriju"]],
  ["Встроенный MCP включён", ["Enable built-in MCP", "Iespējot iebūvēto MCP"]],
  ["Встроенный сервер", ["Built-in server", "Iebūvētais serveris"]],
  ["Самопроверка", ["Self-check", "Pašpārbaude"]],
  ["Клиент MCP", ["MCP client", "MCP klients"]],
  ["Запрошена {0}, согласована {1}", ["Requested {0}, negotiated {1}", "Pieprasīta {0}, saskaņota {1}"]],
  ["Заголовок MCP {0}", ["MCP header {0}", "MCP galvene {0}"]],
  ["Заголовок MCP не совпадает с версией сеанса SSE.", ["The MCP header does not match the SSE session version.", "MCP galvene neatbilst SSE sesijas versijai."]],
  ["Документация REST API", ["REST API documentation", "REST API dokumentācija"]],
  ["Профиль оборудования", ["Equipment profile", "Iekārtas profils"]],
  ["Универсальный CHR", ["Generic CHR", "Universāls CHR"]],
  ["Маршрутизатор", ["Router", "Maršrutētājs"]],
  ["Точка доступа", ["Access point", "Piekļuves punkts"]],
  ["В CHR используются виртуальные Ethernet-порты. Число портов, RAM и vCPU можно изменить.", ["CHR uses virtual Ethernet ports. You can change the port count, RAM and vCPUs.", "CHR izmanto virtuālos Ethernet portus. Var mainīt portu skaitu, RAM un vCPU."]],
  ["Физическая модель · {0}", ["Physical model · {0}", "Fiziskais modelis · {0}"]],
  ["{0} для управления", ["{0} for management", "{0} pārvaldībai"]],
  ["Маршрутизаторы", ["Routers", "Maršrutētāji"]],
  ["Точки доступа", ["Access points", "Piekļuves punkti"]],
  ["Выберите профиль оборудования MikroTik для CHR", ["Select a MikroTik equipment profile for CHR", "Atlasiet MikroTik iekārtas profilu CHR ierīcei"]],
  ["MCP-клиент", ["MCP client", "MCP klients"]],
  ["HTTP + SSE для старых клиентов", ["HTTP + SSE for legacy clients", "HTTP + SSE vecākiem klientiem"]],
  ["Адрес HTTP + SSE", ["HTTP + SSE URL", "HTTP + SSE adrese"]],
  ["Проверить встроенный сервер", ["Check built-in server", "Pārbaudīt iebūvēto serveri"]],
  ["Копировать токен", ["Copy token", "Kopēt marķieri"]],
  ["Токен скопирован", ["Token copied", "Marķieris nokopēts"]],
  ["Скопируйте выделенный токен с помощью Ctrl+C", ["Copy the selected token with Ctrl+C", "Kopējiet atlasīto marķieri ar Ctrl+C"]],
  ["Выпустить токен", ["Issue token", "Izsniegt marķieri"]],
  ["Обновить токен", ["Rotate token", "Atjaunot marķieri"]],
  ["Токен выпущен.", ["A token has been issued.", "Marķieris ir izsniegts."]],
  ["Токен ещё не выпущен.", ["A token has not been issued yet.", "Marķieris vēl nav izsniegts."]],
  ["Обновить токен MCP? Прежний токен перестанет действовать.", ["Rotate the MCP token? The previous token will be revoked.", "Atjaunot MCP marķieri? Iepriekšējais marķieris vairs nedarbosies."]],
  ["Новый Bearer-токен", ["New bearer token", "Jaunais Bearer marķieris"]],
  ["Скопируйте токен сейчас. Повторно его посмотреть нельзя.", ["Copy the token now. It is shown only once.", "Nokopējiet marķieri tagad. Tas tiek parādīts tikai vienreiz."]],
  ["Скрыть токен", ["Hide token", "Paslēpt marķieri"]],
  ["Чтение топологии и диагностика RouterOS", ["Read the topology and diagnose RouterOS", "Topoloģijas lasīšana un RouterOS diagnostika"]],
  ["Запуск и остановка устройств", ["Start and stop devices", "Palaist un apturēt ierīces"]],
  ["Включение и отключение кабелей", ["Enable and disable links", "Iespējot un atspējot kabeļus"]],
  ["Изменение настроек RouterOS", ["Edit RouterOS settings", "Rediģēt RouterOS iestatījumus"]],
  ["Создание и удаление устройств и кабелей", ["Create and delete devices and cables", "Izveidot un dzēst ierīces un kabeļus"]],
  ["Загрузка скриптов запуска CHR", ["Upload CHR startup scripts", "Augšupielādēt CHR palaišanas skriptus"]],
  ["Обновление RouterOS, пакеты и перезапуск CHR", ["RouterOS upgrades, packages and CHR reboot", "RouterOS atjauninājumi, pakotnes un CHR pārstartēšana"]],
  ["Обслуживание RouterOS", ["RouterOS maintenance", "RouterOS uzturēšana"]],
  ["Сохранение и восстановление архивов стенда", ["Save and restore lab archives", "Saglabāt un atjaunot laboratorijas arhīvus"]],
  ["CHR на стенде", ["CHR devices in the lab", "CHR ierīces laboratorijā"]],
  ["В топологии пока нет CHR.", ["There are no CHRs in the topology yet.", "Topoloģijā vēl nav CHR."]],
  ["Состояние", ["Status", "Statuss"]],
  ["Инструменты MCP", ["MCP tools", "MCP rīki"]],
  ["Подключение", ["Connection", "Savienojums"]],
  ["Подключение и права", ["Connection and permissions", "Savienojums un atļaujas"]],
  ["Поиск по команде или описанию", ["Search commands or descriptions", "Meklēt pēc komandas vai apraksta"]],
  ["Группа инструментов", ["Tool group", "Rīku grupa"]],
  ["Все инструменты", ["All tools", "Visi rīki"]],
  ["Стенд", ["Lab", "Laboratorija"]],
  ["Диагностика CHR", ["CHR diagnostics", "CHR diagnostika"]],
  ["Диагностика клиента", ["Client diagnostics", "Klienta diagnostika"]],
  ["Проверить с этого компьютера", ["Check from this computer", "Pārbaudīt no šī datora"]],
  ["Измерить", ["Measure", "Mērīt"]],
  ["Прервать", ["Cancel measurement", "Pārtraukt mērījumu"]],
  ["История замеров", ["Measurement history", "Mērījumu vēsture"]],
  ["В этом браузере хранятся 30 последних замеров. Выберите два для сравнения.", ["This browser keeps the latest 30 measurements. Select two to compare.", "Šī pārlūkprogramma saglabā pēdējos 30 mērījumus. Atlasiet divus salīdzināšanai."]],
  ["Замеров пока нет.", ["No measurements yet.", "Mērījumu vēl nav."]],
  ["Ответы", ["Responses", "Atbildes"]],
  ["Цель", ["Target", "Mērķis"]],
  ["Сравнить", ["Compare", "Salīdzināt"]],
  ["Медиана", ["Median", "Mediāna"]],
  ["Мин. – макс.", ["Min. – max.", "Min. – maks."]],
  ["{0} мс", ["{0} ms", "{0} ms"]],
  ["Сравнение замеров", ["Compare measurements", "Mērījumu salīdzināšana"]],
  ["Веб-панель", ["Web panel", "Tīmekļa panelis"]],
  ["Замер из браузера, до {0} секунд на каждый из {1} запросов.", ["Measured from the browser, up to {0} seconds for each of {1} requests.", "Mērījums pārlūkā, līdz {0} sekundēm katram no {1} pieprasījumiem."]],
  ["Для WebFig считается получение HTTP-ответа. HTTPS требует доверенного сертификата.", ["The WebFig check measures receipt of an HTTP response. HTTPS requires a trusted certificate.", "WebFig pārbaude mēra HTTP atbildes saņemšanu. HTTPS vajadzīgs uzticams sertifikāts."]],
  ["Запрос {0} из {1}…", ["Request {0} of {1}…", "Pieprasījums {0} no {1}…"]],
  ["Замер прерван.", ["Measurement canceled.", "Mērījums pārtraukts."]],
  ["Браузер не получил ответ", ["The browser did not receive a response", "Pārlūks nesaņēma atbildi"]],
  ["Истёк тайм-аут", ["Timed out", "Iestājās noildze"]],
  ["Ошибка ответа панели", ["Invalid panel response", "Nederīga paneļa atbilde"]],
  ["Сравнить замер {0}", ["Compare measurement {0}", "Salīdzināt mērījumu {0}"]],
  ["Ответы {0} из {1} · медиана {2}", ["Responses {0} of {1} · median {2}", "Atbildes {0} no {1} · mediāna {2}"]],
  ["Изменение медианы {0} мс · изменение доли ответов {1} п. п.", ["Median change {0} ms · response rate change {1} pp", "Mediānas izmaiņas {0} ms · atbilžu īpatsvara izmaiņas {1} pp"]],
  ["Изменение доли ответов {0} п. п. · для разницы задержек нужны ответы в обоих замерах.", ["Response rate change {0} pp · latency comparison requires responses in both measurements.", "Atbilžu īpatsvara izmaiņas {0} pp · aiztures salīdzināšanai vajadzīgas atbildes abos mērījumos."]],
  ["Выбраны разные цели. Для расчёта разницы выберите замеры одной цели.", ["Different targets selected. Select measurements of the same target to calculate a difference.", "Atlasīti dažādi mērķi. Lai aprēķinātu starpību, atlasiet viena mērķa mērījumus."]],
  ["История доступна до закрытия страницы.", ["History is available until the page closes.", "Vēsture ir pieejama līdz lapas aizvēršanai."]],
  ["Настройки RouterOS", ["RouterOS settings", "RouterOS iestatījumi"]],
  ["Транзакции", ["Transactions", "Transakcijas"]],
  ["Архивы", ["Archives", "Arhīvi"]],
  ["Журналы", ["Logs", "Žurnāli"]],
  ["Чтение", ["Read", "Lasīšana"]],
  ["Действие", ["Action", "Darbība"]],
  ["Инструменты не найдены.", ["No matching tools.", "Nav atrasts neviens rīks."]],
  ["Предыдущая страница", ["Previous page", "Iepriekšējā lapa"]],
  ["Следующая страница", ["Next page", "Nākamā lapa"]],
  ["Управление кабелями и захватом пакетов", ["Manage links and packet captures", "Pārvaldīt kabeļus un pakešu tveršanu"]],
  ["Проверок пока нет.", ["No connection checks yet.", "Savienojums vēl nav pārbaudīts."]],
  ["Время", ["Time", "Laiks"]],
  ["Сервер", ["Server", "Serveris"]],
  ["Результат", ["Result", "Rezultāts"]],
  ["Копировать адрес", ["Copy address", "Kopēt adresi"]],
  ["Выключен", ["Off", "Izslēgts"]],
  ["Включён", ["On", "Ieslēgts"]],
  ["Проверка пройдена", ["Check passed", "Pārbaude veiksmīga"]],
  ["Проверяем подключение…", ["Checking the connection…", "Pārbauda savienojumu…"]],
  ["Инструментов: {0}", ["Tools: {0}", "Rīki: {0}"]],
  ["Инструмент lab_topology доступен.", ["The lab_topology tool is available.", "Rīks lab_topology ir pieejams."]],
  ["Инструмента lab_topology нет в списке.", ["The tool list does not include lab_topology.", "Rīku sarakstā nav lab_topology."]],
  ["Сначала включите встроенный MCP.", ["Enable the built-in MCP first.", "Vispirms iespējojiet iebūvēto MCP."]],
  ["Неверные настройки MCP.", ["Invalid MCP settings.", "Nederīgi MCP iestatījumi."]],
  ["Ответ MCP: HTTP {0}", ["MCP response: HTTP {0}", "MCP atbilde: HTTP {0}"]],
  ["Сервер не вернул ответ MCP в формате JSON или SSE.", ["The server returned neither a JSON nor an SSE MCP response.", "Serveris neatgrieza MCP atbildi JSON vai SSE formātā."]],
  ["Сервер отклонил запрос MCP или вернул неверный ответ.", ["The server rejected the MCP request or returned an invalid response.", "Serveris noraidīja MCP pieprasījumu vai atgrieza nederīgu atbildi."]],
  ["Сервер использует неподдерживаемую версию протокола MCP.", ["The server uses an unsupported MCP protocol version.", "Serveris izmanto neatbalstītu MCP protokola versiju."]],
  ["Требуется действующий Bearer-токен MCP.", ["A valid MCP bearer token is required.", "Nepieciešams derīgs MCP Bearer marķieris."]],
  ["Ошибка соединения с MCP. Проверьте адрес и состояние сервера.", ["MCP connection failed. Check the URL and server status.", "Neizdevās izveidot MCP savienojumu. Pārbaudiet adresi un servera stāvokli."]],
]);

const languages = ['ru', 'en', 'lv'];
const languagePreference = 'mikrotik-lab.language';
const uiLanguage = (() => {
  const requested = new URLSearchParams(location.search).get('lang');
  if (languages.includes(requested)) return requested;
  try {
    const saved = localStorage.getItem(languagePreference);
    if (languages.includes(saved)) return saved;
  } catch {
    // The URL still supports language selection when storage is disabled.
  }
  return 'ru';
})();

function setInterfaceLanguage(language) {
  if (language === uiLanguage || !languages.includes(language)) return;
  const url = new URL(location.href);
  try {
    localStorage.setItem(languagePreference, language);
    url.searchParams.delete('lang');
  } catch {
    url.searchParams.set('lang', language);
  }
  if (url.href === location.href) location.reload();
  else location.replace(url.href);
}

function t(message, ...values) {
  const translation = messages.get(message);
  const template = (uiLanguage === 'en' ? translation?.[0] :
    uiLanguage === 'lv' ? translation?.[1] : null) ?? message;
  return values.length ? template.replace(/\{(\d+)\}/g, (field, index) => values[index] ?? field) : template;
}

function localizeStaticPage() {
  document.documentElement.lang = uiLanguage;
  if (uiLanguage === 'ru') return;
  // Translate the initial markup before the app inserts any user data.
  const textNodes = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (textNodes.nextNode()) {
    const node = textNodes.currentNode;
    if (node.parentElement.closest('script, style, [translate="no"]')) continue;
    const label = node.data.trim();
    if (messages.has(label)) node.data = node.data.replace(label, () => t(label));
  }
  const attributes = ['aria-label', 'title', 'placeholder'];
  for (const element of document.body.querySelectorAll(attributes.map(name => '[' + name + ']').join(','))) {
    for (const name of attributes) {
      const label = element.getAttribute(name);
      if (messages.has(label)) element.setAttribute(name, t(label));
    }
  }
}

const escapePattern = (text) => text.replace(/[.*+?^\$\{\}()|[\]\\]/g, '\\$&');
const diagnosticPatterns = uiLanguage === 'ru' ? [] : [...messages.keys()]
  .filter(key => /\{\d+\}/.test(key))
  .map(key => {
    const slots = [];
    const pattern = key.split(/(\{\d+\})/).map(part => {
      const field = /^\{(\d+)\}$/.exec(part);
      if (!field) return escapePattern(part);
      slots.push(Number(field[1]));
      return '(.+?)';
    }).join('');
    return { key, slots, pattern: new RegExp('^' + pattern + '$', 's') };
  });

function localizeDiagnostic(message) {
  if (uiLanguage === 'ru' || !message) return message;
  if (messages.has(message)) return t(message);
  const colon = message.indexOf(': ');
  if (colon > 0) {
    const prefix = message.slice(0, colon);
    if (messages.has(prefix)) return t(prefix) + ': ' + localizeDiagnostic(message.slice(colon + 2));
  }
  for (const { key, slots, pattern } of diagnosticPatterns) {
    const match = pattern.exec(message);
    if (!match) continue;
    const values = [];
    slots.forEach((slot, index) => { values[slot] = localizeDiagnostic(match[index + 1]); });
    return t(key, ...values);
  }
  return message;
}

localizeStaticPage();

const languageMenu = document.querySelector('#interface-language');
const languageToggle = languageMenu.querySelector('summary');
for (const button of languageMenu.querySelectorAll('[data-language]')) {
  button.setAttribute('aria-pressed', String(button.dataset.language === uiLanguage));
  button.addEventListener('click', () => {
    languageMenu.open = false;
    languageToggle.focus();
    setInterfaceLanguage(button.dataset.language);
  });
}
languageMenu.addEventListener('keydown', (event) => {
  if (event.key !== 'Escape' || !languageMenu.open) return;
  event.stopPropagation();
  languageMenu.open = false;
  languageToggle.focus();
});
document.addEventListener('pointerdown', (event) => {
  if (!languageMenu.contains(event.target)) languageMenu.open = false;
});

const $ = (selector) => document.querySelector(selector);
const icon = (name) => `<svg aria-hidden="true"><use href="#i-${name}"></use></svg>`;
const labels = {
  stopped: t('Остановлен'),
  starting: t('Запускается'),
  queued: t('В очереди'),
  running: t('Работает'),
  stopping: t('Останавливается'),
  error: t('Ошибка запуска'),
};
const kinds = {
  router: { label: 'MikroTik CHR', group: 'MikroTik CHR', prefix: 'CHR', ports: 3, note: t('Порт управления выделяется отдельно.') },
  switch: { label: t('Коммутатор'), group: t('Коммутаторы'), prefix: 'SW', ports: 8, note: t('Соединяет подключённые порты в один сегмент Ethernet.') },
  nat: { label: t('Облако NAT'), group: t('Облака NAT'), prefix: 'NAT', ports: 1, note: t('Подключите один интерфейс или коммутатор. Адрес выдаётся по DHCP.') },
  pc: { label: t('Тестовый ПК'), group: t('Тестовые ПК'), prefix: 'PC', ports: 1, note: t('Один Ethernet-порт. Поддерживаются DHCP и статический IPv4.') },
  linux: { label: t('Linux-ПК'), group: t('Linux-ПК'), prefix: 'Linux', ports: 1, note: t('Debian 13 с одним Ethernet-портом и постоянным диском. При первом запуске скачивается образ.') },
  physical: { label: t('Физическое устройство'), group: t('Физические устройства'), prefix: 'EXT', ports: 1,
    note: t('Подключите устройство к виртуальному коммутатору. IP управления и реквизиты задаются в его свойствах.') },
};
const portLimits = { router: 54, switch: 8, nat: 1, pc: 1, linux: 1, physical: 1 };
const kindOf = (node) => node.kind || 'router';
const chrProfileOf = (node) => lab.chrProfiles?.[node.chr_profile];
const chrProfileLabel = (profile) => {
  const categories = { generic: 'Универсальный CHR', router: 'Маршрутизатор', switch: 'Коммутатор', ap: 'Точка доступа' };
  return [t(categories[profile.category]), profile.model].filter(Boolean).join(' · ');
};
function chrProfileHardware(profile) {
  const parts = (profile.physical_ports ?? []).map(([count, label]) => `${count} × ${label}`);
  if (profile.physical_management) parts.push(t('{0} для управления', profile.physical_management));
  if (profile.wifi) parts.push(profile.wifi);
  if (profile.cellular) parts.push(profile.cellular);
  return parts.length ? t('Физическая модель · {0}', parts.join(' · ')) : '';
}
const legacyRoleIds = new Map([['PE', 'pe'], ['Ядро', 'core'], ['P', 'core'], ['Клиент', 'ce'], ['CE', 'ce']]);
const standardRoleNames = { pe: 'PE · граница сети', core: 'Ядро', ce: 'CE · клиент' };
const roleLabel = (role) => standardRoleNames[role.id] === role.name ? t(role.name) : role.name;
const roleById = (id, roles = lab.roles) => roles.find((role) => role.id === id);
function roleOf(node, roles = lab.roles) {
  if (node.role === '') return null;
  const legacyCommentRole = kindOf(node) === 'router' ? legacyRoleIds.get(node.comment?.trim()) : undefined;
  return roleById(legacyRoleIds.get(node.role) ?? node.role, roles)
    ?? roleById(legacyCommentRole, roles);
}
function displayComment(node, roles = lab.roles) {
  if (node.comment?.trim()) return node.comment;
  const role = roleOf(node, roles);
  return role ? roleLabel(role) : t(node.role ?? '');
}
const subtitleOf = (node, roles = lab.roles) => [kinds[kindOf(node)].label, displayComment(node, roles)].filter(Boolean).join(' · ');
const escapeText = (text) => text.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
const escapeAttribute = (text) => escapeText(text).replaceAll('"', '&quot;');
const validRoleColor = (color) => /^#[0-9a-f]{6}$/i.test(color);
const roleAccent = (role, position = '') => role
  ? `data-accent-role="${role.id}" style="${position}--role-color:${role.color}"` : position ? `style="${position}"` : '';
const rolePresets = ['#087b6d', '#345d9b', '#6b4795', '#9e541d', '#a33a4b', '#546d80'];
function fillRoleSelect(select, preferred = '', prompt = false) {
  select.replaceChildren(new Option(t('Без роли'), ''), ...lab.roles.map((role) => new Option(roleLabel(role), role.id)));
  if (prompt) {
    const placeholder = new Option(t('Выберите роль'), '-');
    placeholder.disabled = true;
    select.prepend(placeholder);
  }
  select.value = roleById(preferred) ? preferred : prompt ? '-' : '';
}
const viewport = $('#viewport');
const world = $('#world');
const devices = $('#devices');
const cables = $('#cable-edges');
const draft = $('#draft-edge');
const selectionBox = $('#selection-box');
const status = $('#server-status');
const inventoryList = $('#inventory-list');
const equipmentPicker = $('#equipment-picker');
const equipmentPickerHandle = $('#equipment-picker-handle');
const addNodeButton = $('#add-node');
const nodeMenu = $('#node-menu');
const collapsedGroups = new Set();
const portViewPreference = 'mikrotik-lab.port-view';
const savedPortView = (() => {
  try {
    return JSON.parse(localStorage.getItem(portViewPreference));
  } catch {
    return null;
  }
})();
const collapsedPorts = new Set(Array.isArray(savedPortView?.collapsedPorts)
  ? savedPortView.collapsedPorts.filter((id) => Number.isSafeInteger(id) && id > 0) : []);
const freePortsButton = $('#toggle-free-ports');
const arrangementBox = $('#arrangement-box');
const arrangementGuides = $('#arrangement-guides');
const topologyTitle = $('#topology-title');
const defaultTopologyTitle = 'Лабораторный стенд RouterOS';
const editTopologyTitle = $('#edit-topology-title');
const topologyTitleForm = $('#topology-title-form');
const topologyTitleInput = $('#topology-title-input');
const topologyTitleError = $('#topology-title-error');

let lab = { nodes: [], links: [], roles: [], sites: [] };
let siteTab = false;
let activeSiteId = null;
let mapProjection;
const sites = () => lab.sites ?? [];
const siteById = (id) => sites().find(site => site.id === id);
function siteLineage(id) {
  const ancestry = [];
  const seen = new Set();
  for (let site = siteById(id); site && !seen.has(site.id); site = siteById(site.parent)) {
    seen.add(site.id);
    ancestry.push(site);
  }
  return ancestry;
}
const withinSite = (id, parent) => !parent || siteLineage(id).some(site => site.id === parent);
const siteLabel = (id) => siteLineage(id).reverse().map(site => site.name).join(' › ');
let nodesById = new Map();
let linksByPort = new Map();
let groupArrangement = null;
let roleDraft = null;
let roleChoice = null;
let roleMapAssignment = null;
let selected = null;
let nodeSelection = new Set();
let armed = null;
let showFreePorts = savedPortView?.showFreePorts === true;
let gesture = null;
let canvasMovePending = false;
let paletteDrag = null;
let palettePosition = null;
let paletteMove = null;
let scale = 1;
let autoFit = true;
let hasLoaded = false;
let nodePlacement = null;
let writes = 0;
let version = 0;
let notificationTimer;
let shownCredentials = null;
let lastCardClick = null;
let terminalSession = null;
let closingConsole = Promise.resolve();
let menuAnchor = null;

const nodeById = (id) => nodesById.get(id);
const samePort = (a, b) => a && b && a[0] === b[0] && a[1] === b[1];
const portKey = ([id, port]) => `${id}/${port}`;
const linkAt = (endpoint) => linksByPort.get(portKey(endpoint));
const farPort = (link, endpoint) => samePort(link.a, endpoint) ? link.b : link.a;
const portLabel = (endpoint) => `${nodeById(endpoint[0]).name} · ether${endpoint[1]}`;
const selectionIs = (type, id) => selected?.type === type && selected.id === id;
const linkUp = (link) => link.enabled !== false && [link.a, link.b].every(([id]) => nodeById(id)?.status === 'running');
const linkStatus = (link) => t(link.enabled === false ? 'Кабель отключён'
  : linkUp(link) ? 'Кабель включён' : 'Кабель включён, линк не поднят');
const hasPowerControls = (node) => ['router', 'pc', 'linux'].includes(kindOf(node));
const groupPowerTargets = (nodes, action) => nodes.filter((node) =>
  hasPowerControls(node) && node.status === (action === 'start' ? 'stopped' : 'running'));
const pendingGroupPower = new Set();
const canStartNode = (node) => ['stopped', 'error'].includes(node.status);
const canStopNode = (node) => ['running', 'starting', 'queued'].includes(node.status);
const canDeleteNode = (node) => !hasPowerControls(node) || canStartNode(node);
const startable = () => lab.nodes.filter(hasPowerControls);
let panelSessionRevision = 0;
let panelSessionChanging = false;

async function api(path, method = 'GET', body = null, timeout = 8000) {
  if (!path.startsWith('/api/auth/')) await panelBootstrap;
  const sessionRevision = panelSessionRevision;
  const options = { method, cache: 'no-store' };
  if (timeout) options.signal = AbortSignal.timeout(timeout);
  if (method !== 'GET') {
    options.headers = { 'Content-Type': 'application/json' };
    options.body = JSON.stringify(body ?? {});
  }
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) {
    if (response.status === 401 && !path.startsWith('/api/auth/')) {
      if (!panelSessionChanging && sessionRevision === panelSessionRevision) {
        if (hasLoaded) location.reload();
        else showPanelLogin();
      }
    } else if (path === '/api/lab' && response.status === 403
        && data.error === 'Для доступа к панели используйте HTTPS или локальный SSH-туннель.') {
      showPanelLogin(localizeDiagnostic(data.error));
    }
    throw Object.assign(new Error(localizeDiagnostic(data.error) || `HTTP ${response.status}`), { status: response.status });
  }
  return data;
}

const panelLogin = $('#panel-login');
const panelLoginForm = $('#panel-login-form');
const panelLoginUsername = $('#panel-login-username');
const panelLoginPassword = $('#panel-login-password');
const panelLoginError = $('#panel-login-error');
const panelLoginSubmit = panelLoginForm.querySelector('button');
const panelLogout = $('#panel-logout');
let panelPasswordRequired = false;
const panelBootstrap = api('/api/auth/start', 'POST', {}, 3000)
  .then(({ enabled }) => { panelPasswordRequired = enabled; }, () => {});

function showPanelLogin(transportError = '') {
  if (panelLogin.open) return;
  panelLoginError.textContent = transportError;
  panelLoginError.hidden = !transportError;
  panelLoginUsername.disabled = panelLoginPassword.disabled = panelLoginSubmit.disabled = Boolean(transportError);
  panelLogin.showModal();
}

panelLogin.addEventListener('cancel', (event) => event.preventDefault());
panelLoginForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  panelLoginSubmit.disabled = true;
  panelLoginError.hidden = true;
  try {
    await api('/api/auth/login', 'POST', {
      username: panelLoginUsername.value.trim(), password: panelLoginPassword.value
    });
    panelPasswordRequired = true;
    apply(await api('/api/lab'));
    panelLogin.close();
    status.textContent = t('Сервер подключён');
    if (servicesDialog.open && refreshMcpStatus) void refreshMcpStatus();
  } catch (error) {
    panelLoginError.textContent = error.message;
    panelLoginError.hidden = false;
    panelLoginPassword.focus();
  } finally {
    panelLoginPassword.value = '';
    panelLoginSubmit.disabled = false;
  }
});
panelLogout.addEventListener('click', async () => {
  try {
    await api('/api/auth/logout', 'POST');
    location.reload();
  } catch (error) {
    notify(error.message);
  }
});

function initSectionNavigation(dialog) {
  const buttons = dialog.querySelectorAll('.section-navigation button[aria-controls]');
  for (const button of buttons) {
    button.addEventListener('click', () => {
      for (const item of buttons) {
        const current = item === button;
        if (current) item.setAttribute('aria-current', 'page');
        else item.removeAttribute('aria-current');
        document.getElementById(item.getAttribute('aria-controls')).hidden = !current;
      }
    });
  }
}

const systemSettings = $('#system-settings');
initSectionNavigation(systemSettings);
const systemAccount = $('#system-account');
const systemEnabled = $('#system-account-enabled');
const systemFields = $('#system-account-fields');
const systemUsername = $('#system-account-username');
const systemPassword = $('#system-account-password');
const systemPasswordConfirm = $('#system-account-confirm');
const systemPasswordMismatch = $('#system-password-mismatch');
const systemSave = $('#system-account-save');
const systemStatus = $('#system-settings-status');
const systemRest = $('#system-rest');
const systemToken = $('#system-rest-token');
const systemClose = systemSettings.querySelector('form[method="dialog"] button');
let systemAccess = null;
let systemLoad = 0;
let systemSaving = false;

function showSystemStatus(message = '', error = false) {
  systemStatus.textContent = t(message);
  systemStatus.hidden = !message;
  systemStatus.classList.toggle('form-error', error);
}

function renderSystemSettings() {
  systemEnabled.disabled = !systemAccess || systemSaving;
  systemFields.hidden = !systemEnabled.checked;
  systemFields.disabled = !systemEnabled.checked || systemEnabled.disabled;
  const mismatch = systemEnabled.checked && Boolean(systemPasswordConfirm.value)
    && systemPassword.value !== systemPasswordConfirm.value;
  systemPasswordMismatch.hidden = !mismatch;
  systemPasswordConfirm.setCustomValidity(mismatch ? t('Пароли не совпадают.') : '');
  if (mismatch) systemPasswordConfirm.setAttribute('aria-invalid', 'true');
  else systemPasswordConfirm.removeAttribute('aria-invalid');
  systemSave.disabled = systemEnabled.disabled || (systemEnabled.checked
    ? !systemUsername.value.trim() || [...systemPassword.value].length < systemPassword.minLength
      || !systemPassword.validity.valid || systemPassword.value !== systemPasswordConfirm.value
    : !systemAccess.enabled);
  for (const row of systemRest.querySelectorAll('[data-rest-scope]')) {
    const issued = systemAccess?.keys[row.dataset.restScope];
    const [issue, revoke] = row.querySelectorAll('[data-rest-action]');
    row.querySelector('[data-rest-status]').textContent = systemAccess
      ? t(issued ? 'Токен выпущен' : 'Токен не выпущен') : '';
    issue.textContent = t(issued ? 'Обновить токен' : 'Выпустить токен');
    issue.disabled = !systemAccess || systemSaving;
    revoke.hidden = !issued;
    revoke.disabled = systemSaving;
  }
  systemClose.disabled = systemSaving;
}

function clearSystemToken() {
  systemToken.value = '';
  $('#system-rest-secret').hidden = true;
}

const physicalApi = '/api/system/physical-monitor';
const physicalForm = $('#physical-add');
const physicalDetails = $('#physical-details');
const physicalDeviceList = $('#physical-devices');
const physicalStatus = $('#physical-feedback');
let physicalData = null;
let physicalSelection = '';
let physicalBusy = false;
let physicalRequest = 0;
const physicalNeighborReports = { lldp: new Map(), mndp: new Map() };
let physicalNeighborMode = 'lldp';

const physicalResultText = {
  ok: 'Устройство отвечает по SNMPv3', 'no-response': 'SNMPv3 не ответил',
  'channel-unavailable': 'Канал управления недоступен', 'collector-unavailable': 'Коллектор SNMP недоступен',
  'target-denied': 'Адрес не разрешён для коллектора SNMP',
  'lldp-unavailable': 'Агент не предоставляет таблицы LLDP.',
  'mndp-not-configured': 'Для MNDP нужен профиль RouterOS HTTPS в политике коллектора.',
  'mndp-certificate': 'Сертификат RouterOS не совпадает с сохранённым отпечатком.',
  'mndp-access-denied': 'RouterOS отклонил доступ к таблице MNDP.',
  'mndp-unavailable': 'Таблица MNDP через RouterOS HTTPS недоступна.',
};
const snmpLinkStates = {
  1: 'Линк поднят', 2: 'Линк опущен', 3: 'Тестирование', 5: 'Ожидание',
  6: 'Порт отсутствует', 7: 'Нижний уровень недоступен',
};
const snmpAdminStates = { 1: 'Включено', 2: 'Выключено', 3: 'Тестирование' };

let readinessRequest = 0;
let readinessReport;
const readinessSave = $('#readiness-save');

async function checkReadiness() {
  const request = ++readinessRequest;
  const message = $('#readiness-status');
  const rows = $('#readiness-rows');
  const labels = { ok: 'Доступно', warning: 'Требует внимания', error: 'Ошибка',
    disabled: 'Не настроено или выключено', missing: 'Нет локального образа' };
  readinessSave.disabled = true;
  rows.replaceChildren();
  message.textContent = t('Проверяем компоненты стенда…');
  try {
    const report = await api('/api/system/readiness');
    if (request !== readinessRequest) return;
    readinessReport = report;
    for (const check of report.checks) {
      const row = rows.insertRow();
      row.insertCell().textContent = t(check.component);
      row.insertCell().textContent = t(labels[check.status]);
      row.insertCell().textContent = check.detail || '—';
    }
    message.textContent = new Date(report.checkedAt).toLocaleString(uiLanguage);
    readinessSave.disabled = false;
  } catch (error) {
    if (request === readinessRequest) message.textContent = error.message;
  }
}

$('#readiness-check').addEventListener('click', checkReadiness);
readinessSave.addEventListener('click', () => {
  const blob = new Blob([JSON.stringify(readinessReport, null, 2)], { type: 'application/json' });
  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob);
  link.download = 'mikrotik-lab-readiness.json';
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
});

function showPhysicalSection(id) {
  readinessRequest++;
  for (const tab of systemSettings.querySelectorAll('.section-nav-button')) {
    const active = tab.getAttribute('aria-controls') === id;
    if (active) tab.setAttribute('aria-current', 'page');
    else tab.removeAttribute('aria-current');
    document.getElementById(tab.getAttribute('aria-controls')).hidden = !active;
  }
}

function physicalPorts(result) {
  if (!result?.ports) return '';
  if (!result.ports.length) return '<p class="form-note">' + t('Агент не вернул Ethernet-порты.') + '</p>';
  const rows = result.ports.map(port => '<tr><td>' + escapeText(port.name) + '</td><td>'
    + t(snmpAdminStates[port.admin] || 'Неизвестно') + '</td><td>'
    + t(snmpLinkStates[port.oper] || 'Неизвестно') + '</td><td>' + (port.speed || '—') + '</td></tr>');
  const headers = ['Порт', 'Административно', 'Состояние линка', 'Скорость, Мбит/с'];
  return '<div class="physical-ports"><table><thead><tr>'
    + headers.map(label => '<th scope="col">' + t(label) + '</th>').join('')
    + '</tr></thead><tbody>' + rows.join('') + '</tbody></table></div>';
}

function physicalNeighborTable(neighbors, { addresses = false, candidates = false } = {}) {
  const headers = ['Локальный порт', 'Сосед', 'Порт соседа'];
  if (addresses) headers.push('Адрес соседа');
  const rows = neighbors.map(({localPort, name, remotePort, address, candidate}) =>
    '<tr><td>' + escapeText(localPort || '—') + '</td><td>' + escapeText(name || '—') + '</td><td>'
    + escapeText(remotePort || '—') + (candidates && !candidate ? '<small>' + t('Порты не сопоставлены') + '</small>' : '')
    + '</td>' + (addresses ? '<td>' + escapeText(address || '—') + '</td>' : '') + '</tr>');
  return '<div class="physical-ports"><table><thead><tr>'
    + headers.map(label => '<th scope="col">' + t(label) + '</th>').join('')
    + '</tr></thead><tbody>' + rows.join('') + '</tbody></table></div>';
}

function compareNeighborReports(source, protocol, address) {
  const reports = [];
  for (const [kind, observations] of Object.entries(physicalNeighborReports)) {
    for (const [ip, report] of observations) {
      if (report.status === 'ok' && physicalData.devices.some(device => device.address === ip)) {
        reports.push({ kind, ip, report });
      }
    }
  }
  const stamp = (kind, report) => kind.toUpperCase() + ' · ' + new Date(report.checkedAt).toLocaleString(uiLanguage);
  const notes = new Map();
  for (const row of source.neighbors.filter(item => item.candidate)) {
    const matches = reports.filter(item => item.ip !== address && item.report.sourceName === row.name);
    const peers = new Set(matches.map(item => item.ip));
    const observations = [stamp(protocol, source)];
    let reverse = false;
    let conflict = false;
    for (const { kind, ip, report } of reports) {
      const same = ip === address;
      if (same && kind === protocol) continue;
      if (!same && (peers.size !== 1 || !peers.has(ip))) continue;
      for (const other of report.neighbors) {
        const local = same ? row.localPort : row.remotePort;
        const remote = same ? row.remotePort : row.localPort;
        const expected = same ? row.name : source.sourceName;
        if (other.localPort !== local && !(other.name === expected && other.remotePort === remote)) continue;
        const agrees = other.name === expected && other.localPort === local && other.remotePort === remote;
        if (!agrees) conflict = true;
        if (!same && agrees) reverse = true;
        observations.push(stamp(kind, report) + ' · ' + report.sourceName + ' ' + other.localPort
          + ' → ' + other.name + ' ' + other.remotePort);
      }
    }
    const status = conflict ? 'Расхождение портов или соседей' : peers.size > 1 ? 'Имя соседа неоднозначно'
      : reverse ? 'Подтверждено с двух сторон' : 'Нет встречного подтверждения';
    notes.set([row.localPort, row.draftPeer, row.remotePort].join('/'), [t(status), ...observations].join(' · '));
  }
  return notes;
}

function physicalNeighbors(result, protocol) {
  if (!result) return '';
  const mndp = protocol === 'mndp';
  const heading = '<h5>' + t(mndp ? 'Соседи MNDP' : 'Соседи LLDP') + '</h5>';
  if (result.status !== 'ok') return '<section class="physical-lldp">' + heading + '<p class="form-note">' + t(
    physicalResultText[result.status] || 'Коллектор SNMP недоступен') + '</p></section>';
  const groups = mndp ? [
    ['ethernet', 'Соседи Ethernet', result.neighbors], ['tunnels', 'Туннельные связи', result.tunnels],
    ['other', 'Другие интерфейсы', result.other],
  ] : [['ethernet', '', result.neighbors]];
  const tables = groups.filter(([, , rows]) => rows.length).map(([kind, label, rows]) =>
    '<section class="physical-neighbor-group" data-neighbor-group="' + kind + '">'
    + (label ? '<h6>' + t(label) + '</h6>' : '')
    + physicalNeighborTable(rows, { addresses: mndp, candidates: kind === 'ethernet' }) + '</section>').join('');
  const empty = '<p class="form-note">' + t(mndp ? 'Соседи MNDP не обнаружены.' : 'Соседи LLDP не обнаружены.') + '</p>';
  const limit = result.truncated ? '<p class="form-note">' + t('Список соседей ограничен размером черновика.') + '</p>' : '';
  return '<section class="physical-lldp">' + heading + (tables || empty) + limit
    + '<button class="button light" type="button" data-physical-action="draft"'
    + (physicalBusy ? ' disabled' : '') + '>' + t('Предпросмотр черновика') + '</button></section>';
}

function renderPhysicalDevices() {
  const collector = physicalData?.collector;
  const configured = collector?.status === 'ok';
  $('#physical-channel').textContent = configured ? t('Опрос SNMPv3: {0} · {1}', collector.interface, collector.source)
    : t('Коллектор SNMP недоступен');
  const addresses = physicalForm.elements.address;
  const previous = addresses.value;
  addresses.replaceChildren(...(collector?.allowed ?? []).map(address => new Option(address, address)));
  if (collector?.allowed?.includes(previous)) addresses.value = previous;
  for (const control of physicalForm.elements) control.disabled = !configured || physicalBusy;
  const devices = physicalData?.devices ?? [];
  if (!devices.some(device => device.address === physicalSelection)) physicalSelection = devices[0]?.address ?? '';
  physicalDeviceList.replaceChildren(...devices.map(device => {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'section-nav-button physical-device';
    if (device.address === physicalSelection) button.setAttribute('aria-current', 'true');
    const address = document.createElement('small');
    address.textContent = device.address;
    button.append(device.name, address);
    button.disabled = physicalBusy;
    button.addEventListener('click', () => {
      physicalSelection = device.address;
      renderPhysicalDevices();
    });
    return button;
  }));
  const device = devices.find(item => item.address === physicalSelection);
  if (!device) {
    physicalDetails.textContent = t('Добавьте устройство из разрешённого списка.');
    return;
  }
  const result = device.result;
  const resultLabel = result ? (physicalResultText[result.status] || 'Коллектор SNMP недоступен') : 'Опрос ещё не выполнялся';
  const stamp = value => new Date(value).toLocaleString(uiLanguage);
  const checked = result?.checkedAt ? t('Последняя проверка: {0}', stamp(result.checkedAt)) : '';
  const last = result?.lastSuccess && result.status !== 'ok' ? t('Последний ответ: {0}', stamp(result.lastSuccess)) : '';
  const canPoll = !physicalBusy && configured && collector.allowed.includes(device.address);
  physicalDetails.innerHTML = '<header class="physical-detail-head"><div><h4>' + escapeText(device.name) + '</h4><small>'
    + escapeText(device.address) + '</small></div><div class="physical-detail-actions">'
    + '<button class="button light" type="button" data-physical-action="poll"' + (canPoll ? '' : ' disabled') + '>'
    + t('Проверить SNMP') + '</button>'
    + '<button class="button light" type="button" data-physical-action="lldp"' + (canPoll ? '' : ' disabled') + '>'
    + t('Соседи LLDP') + '</button>'
    + '<button class="button light" type="button" data-physical-action="mndp"' + (canPoll ? '' : ' disabled') + '>'
    + t('Соседи MNDP') + '</button>'
    + '<button class="button light" type="button" data-physical-action="delete"' + (physicalBusy ? ' disabled' : '') + '>'
    + t('Удалить из списка') + '</button></div></header><p>' + t(resultLabel) + '</p><p class="form-note">'
    + escapeText([checked, last].filter(Boolean).join(' · ')) + '</p>'
    + (physicalBusy ? '<p class="form-note" role="status">' + t('Опрос выполняется…') + '</p>' : '')
    + physicalPorts(result) + physicalNeighbors(physicalNeighborReports[physicalNeighborMode].get(device.address), physicalNeighborMode);
}

async function physicalOperation(method, data) {
  if (physicalBusy) return;
  const request = ++physicalRequest;
  physicalBusy = true;
  physicalStatus.hidden = true;
  renderPhysicalDevices();
  try {
    if (method) {
      const result = await api(physicalApi, method, data, 28000);
      if (request !== physicalRequest) return;
      if (data.action === 'lldp' || data.action === 'mndp') {
        physicalNeighborMode = data.action;
        physicalNeighborReports[data.action].set(data.address, result);
      }
      if (method === 'DELETE') {
        for (const reports of Object.values(physicalNeighborReports)) reports.delete(data.address);
      }
      if (data.action === 'save') {
        physicalSelection = data.address;
        physicalForm.elements.name.value = '';
      }
    }
    const inventory = await api(physicalApi);
    if (request === physicalRequest) physicalData = inventory;
  } catch (error) {
    if (request !== physicalRequest) return;
    physicalStatus.textContent = error.message;
    physicalStatus.hidden = false;
  } finally {
    if (request === physicalRequest) {
      physicalBusy = false;
      renderPhysicalDevices();
    }
  }
}

systemSettings.querySelector('.section-navigation').addEventListener('click', ({ target }) => {
  const button = target.closest('.section-nav-button');
  if (!button) return;
  const section = button.getAttribute('aria-controls');
  showPhysicalSection(section);
  if (section === 'settings-readiness') void checkReadiness();
  if (section === 'settings-physical') void physicalOperation();
});
physicalForm.addEventListener('submit', event => {
  event.preventDefault();
  const { address, name } = physicalForm.elements;
  void physicalOperation('POST', { action: 'save', address: address.value, name: name.value });
});
physicalDetails.addEventListener('click', ({ target }) => {
  const action = target.closest('[data-physical-action]')?.dataset.physicalAction;
  if (action === 'draft') {
    const result = physicalNeighborReports[physicalNeighborMode].get(physicalSelection);
    if (result?.manifest) openTopologyImport(result.manifest,
      compareNeighborReports(result, physicalNeighborMode, physicalSelection));
    return;
  }
  if (action) void physicalOperation(action === 'delete' ? 'DELETE' : 'POST', { action, address: physicalSelection });
});

$('#open-system-settings').addEventListener('click', async () => {
  const load = ++systemLoad;
  systemAccess = null;
  systemAccount.reset();
  showPhysicalSection('settings-system');
  showSystemStatus();
  renderSystemSettings();
  systemSettings.showModal();
  try {
    const data = await api('/api/system/access');
    if (systemLoad !== load || !systemSettings.open) return;
    systemAccess = data;
    systemEnabled.checked = data.enabled;
    systemUsername.value = data.username;
    renderSystemSettings();
  } catch (error) {
    if (systemLoad === load && systemSettings.open) showSystemStatus(error.message, true);
  }
});
systemSettings.addEventListener('close', () => {
  readinessRequest++;
  physicalRequest++;
  physicalBusy = false;
  systemAccount.reset();
  clearSystemToken();
});
systemSettings.addEventListener('cancel', (event) => {
  if (systemSaving) event.preventDefault();
});
systemAccount.addEventListener('input', renderSystemSettings);
systemAccount.addEventListener('submit', async (event) => {
  event.preventDefault();
  if (systemSave.disabled) return;
  systemSaving = true;
  panelSessionChanging = true;
  const body = { enabled: systemEnabled.checked };
  if (body.enabled) {
    body.username = systemUsername.value.trim();
    body.password = systemPassword.value;
  }
  showSystemStatus();
  renderSystemSettings();
  try {
    systemAccess = await api('/api/system/access', 'PATCH', body);
    panelPasswordRequired = systemAccess.enabled;
    panelLogout.hidden = !panelPasswordRequired;
    systemUsername.value = systemAccess.username;
    systemPassword.value = '';
    systemPasswordConfirm.value = '';
    showSystemStatus('Параметры входа сохранены');
  } catch (error) {
    showSystemStatus(error.message, true);
  } finally {
    panelSessionRevision += 1;
    panelSessionChanging = false;
    systemSaving = false;
    renderSystemSettings();
  }
});
systemRest.addEventListener('click', async (event) => {
  const button = event.target.closest('[data-rest-action]');
  if (!button || button.disabled) return;
  const { restScope: scope } = button.closest('[data-rest-scope]').dataset;
  const { restAction: action } = button.dataset;
  if (systemAccess.keys[scope] && !window.confirm(t('Продолжить? Прежний токен REST API перестанет действовать.'))) return;
  systemSaving = true;
  clearSystemToken();
  showSystemStatus();
  renderSystemSettings();
  try {
    const { token, keys } = await api('/api/system/rest-key', 'POST', { scope, action });
    systemAccess.keys = keys;
    if (token) {
      systemToken.value = token;
      $('#system-rest-secret').hidden = false;
      systemToken.focus();
      systemToken.select();
    } else showSystemStatus('Токен отозван');
  } catch (error) {
    showSystemStatus(error.message, true);
  } finally {
    systemSaving = false;
    renderSystemSettings();
  }
});
$('#system-rest-copy').addEventListener('click', () =>
  copyTextField(systemToken, 'Токен скопирован', 'Скопируйте выделенный токен с помощью Ctrl+C'));

function savePortView() {
  try {
    localStorage.setItem(portViewPreference, JSON.stringify({ showFreePorts, collapsedPorts: [...collapsedPorts] }));
  } catch {
    // Keep the current view usable when browser storage is unavailable.
  }
}

function apply(snapshot) {
  const { captures, ...topology } = snapshot;
  const { captures: previousCaptures, ...previousTopology } = lab;
  const changed = !hasLoaded || JSON.stringify(topology) !== JSON.stringify(previousTopology);
  if (vlanHighlight.size && JSON.stringify(lab.links) !== JSON.stringify(snapshot.links)) clearVlanHighlight();
  const switched = hasLoaded && lab.projectInstance !== snapshot.projectInstance;
  lab = snapshot;
  if (switched) {
    version++;
    physicalRequest++;
    physicalBusy = false;
    physicalData = null;
    if (topologyImport.open) topologyImport.close();
    for (const reports of Object.values(physicalNeighborReports)) reports.clear();
    if (systemSettings.open) {
      renderPhysicalDevices();
      if (!$('#settings-physical').hidden) void physicalOperation();
      if (!$('#settings-readiness').hidden) void checkReadiness();
    }
    if (servicesDialog.open && refreshMcpStatus) void refreshMcpStatus();
  }
  if (changed) {
    nodesById = new Map(lab.nodes.map((node) => [node.id, node]));
    linksByPort = new Map(lab.links.flatMap((link) => [[portKey(link.a), link], [portKey(link.b), link]]));
    const collapsedCount = collapsedPorts.size;
    for (const id of collapsedPorts) if (!nodeById(id)) collapsedPorts.delete(id);
    if (collapsedPorts.size !== collapsedCount) savePortView();
  }
  if (!hasLoaded) {
    hasLoaded = true;
    panelLogout.hidden = !panelPasswordRequired;
    if (lab.nodes.length) {
      const { id } = lab.nodes[0];
      selected = { type: 'node', id };
      nodeSelection.add(id);
    }
  }
  if (changed) render();
  else if (selected?.type === 'link' && JSON.stringify(captures?.[selected.id]) !== JSON.stringify(previousCaptures?.[selected.id])) {
    renderLinkCapture(selected.id);
  }
}

async function poll() {
  const pendingVersion = version;
  if (!writes) {
    try {
      const snapshot = await api('/api/lab');
      status.textContent = t('Сервер подключён');
      if (pendingVersion === version && !gesture) apply(snapshot);
    } catch (error) {
      status.textContent = panelLogin.open ? t('Требуется вход в панель') : t('Связь с сервером потеряна');
    }
  }
  window.setTimeout(poll, 1200);
}

async function change(path, method = 'POST', data = {}, report = true) {
  version += 1;
  writes += 1;
  try {
    const snapshot = await api(path, method, data);
    if (writes === 1) apply(snapshot);
    return snapshot;
  } catch (error) {
    if (report) notify(error.message);
    throw error;
  } finally {
    writes -= 1;
  }
}

function responseUncertain(error) {
  return error instanceof TypeError || error instanceof SyntaxError || ['AbortError', 'TimeoutError'].includes(error.name);
}

async function saveStartupScript(id, script, revision, mode, expectedMode) {
  const settings = { script, scriptRevision: revision };
  if (mode !== undefined) Object.assign(settings, { scriptMode: mode, expectedScriptMode: expectedMode });
  try {
    await change(`/api/nodes/${id}/settings`, 'PATCH', settings, false);
  } catch (error) {
    if (!responseUncertain(error)) throw error;
    const saved = await api(`/api/nodes/${id}/startup-script`).catch(() => null);
    const normalized = script.replace(/^\uFEFF/, '').replace(/\r\n?/g, '\n');
    if (saved?.script === normalized && (mode === undefined || saved.mode === mode)) return;
    if (saved && (saved.revision !== revision || (mode !== undefined && saved.mode !== expectedMode))) {
      throw new Error(t('Скрипт запуска уже изменён. Откройте редактор заново.'));
    }
    throw new Error(t('Не удалось подтвердить сохранение скрипта. Повторите сохранение в этом окне.'));
  }
}

function closeTopologyTitleEditor(restoreFocus = false) {
  topologyTitleForm.hidden = true;
  topologyTitleError.hidden = true;
  editTopologyTitle.hidden = false;
  if (restoreFocus) editTopologyTitle.focus();
}

editTopologyTitle.addEventListener('click', () => {
  topologyTitleInput.value = topologyTitle.textContent;
  topologyTitleError.hidden = true;
  editTopologyTitle.hidden = true;
  topologyTitleForm.hidden = false;
  topologyTitleInput.focus();
  topologyTitleInput.select();
});

$('#cancel-topology-title').addEventListener('click', () => closeTopologyTitleEditor(true));
topologyTitleForm.addEventListener('keydown', (event) => {
  if (event.key === 'Escape' && !topologyTitleInput.readOnly) {
    event.preventDefault();
    event.stopPropagation();
    closeTopologyTitleEditor(true);
  }
});
topologyTitleForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  if (topologyTitleInput.readOnly) return;
  const buttons = topologyTitleForm.querySelectorAll('button');
  topologyTitleInput.readOnly = true;
  buttons.forEach((button) => { button.disabled = true; });
  topologyTitleError.hidden = true;
  try {
    await change('/api/lab/title', 'PATCH', { title: topologyTitleInput.value }, false);
    if (!topologyTitleForm.hidden) closeTopologyTitleEditor(true);
  } catch (error) {
    if (!topologyTitleForm.hidden) {
      topologyTitleError.textContent = error.message;
      topologyTitleError.hidden = false;
      topologyTitleInput.focus();
    }
  } finally {
    topologyTitleInput.readOnly = false;
    buttons.forEach((button) => { button.disabled = false; });
  }
});

function notify(message) {
  const notification = $('#notification');
  notification.textContent = message;
  notification.hidden = false;
  window.clearTimeout(notificationTimer);
  notificationTimer = window.setTimeout(() => { notification.hidden = true; }, 5000);
}

function select(type, id) {
  groupArrangement = null;
  nodeSelection = new Set(type === 'node' ? [id] : []);
  selected = { type, id };
  shownCredentials = null;
  render();
}

function selectNodes(ids, preferred) {
  groupArrangement = null;
  nodeSelection = new Set(ids);
  const primary = nodeSelection.has(preferred) ? preferred : [...nodeSelection].at(-1);
  selected = primary === undefined ? null : { type: 'node', id: primary };
  shownCredentials = null;
  render();
}

function toggleSelectedNode(id) {
  const ids = new Set(nodeSelection);
  if (!ids.delete(id)) ids.add(id);
  selectNodes(ids, id);
}

function render() {
  topologyTitle.textContent = !lab.title || lab.title === defaultTopologyTitle ? t(defaultTopologyTitle) : lab.title;
  editTopologyTitle.disabled = !hasLoaded;
  for (const id of nodeSelection) {
    if (!nodeById(id)) nodeSelection.delete(id);
  }
  if (activeSiteId && !siteById(activeSiteId)) activeSiteId = null;
  if (selected?.type === 'site' && !siteById(selected.id)) selected = null;
  if (groupArrangement && arrangementSignature() !== groupArrangement.signature) {
    groupArrangement = null;
    notify(t('Схема изменилась. Откройте предпросмотр заново.'));
  }
  if (selected?.type === 'node' && !nodeSelection.has(selected.id)) {
    const id = [...nodeSelection].at(-1);
    selected = id === undefined ? null : { type: 'node', id };
  }
  if (selected?.type === 'link' && !lab.links.some((link) => link.id === selected.id)) selected = null;
  if (armed && (!nodeById(armed[0]) || linkAt(armed))) armed = null;
  const devices = startable();
  const running = devices.filter((node) => node.status === 'running').length;
  $('#node-count').textContent = lab.nodes.length;
  $('#running-count').textContent = t('{0} из {1}', running, devices.length);
  $('#link-count').textContent = t('Соединений: {0}', lab.links.length);
  $('#start-all').disabled = !devices.some(canStartNode);
  $('#stop-all').disabled = !devices.some(canStopNode);
  $('#configurations').disabled = false;
  $('#new-project').disabled = false;
  addNodeButton.disabled = !hasLoaded;
  $('#chr-comparison').disabled = !lab.nodes.some(node => kindOf(node) === 'router');
  roleWorkspaceButton.disabled = !hasLoaded;
  renderConfigurationControls();
  renderNewProjectControls();
  renderInventory();
  renderRoleWorkspace();
  renderRoleDeletion();
  renderCanvas();
  renderDetails();
  renderNodeMenu();
  if ($('#services-dialog').open) renderMcpFleet();
}

function renderInventory() {
  renderSiteInventory();
  const active = document.activeElement;
  const focus = inventoryList.contains(active) ? active.dataset : {};
  const powerable = startable();
  const running = lab.nodes.filter((node) => node.status === 'running').length;
  const stopped = powerable.filter((node) => node.status === 'stopped').length;
  const transitions = lab.nodes.length - running - stopped;
  $('#inventory-summary').hidden = !hasLoaded;
  $('#inventory-summary-content').innerHTML = `
    <p><i class="status-dot running"></i>${t('Работают: {0}', running)}</p>
    <p><i class="status-dot stopped"></i>${t('Остановлены: {0}', stopped)}</p>
    ${transitions ? `<p>${t('В другом состоянии: {0}', transitions)}</p>` : ''}
    <p class="inventory-summary-totals">${t('Устройств: {0}', lab.nodes.length)} · ${t('Соединений: {0}', lab.links.length)}</p>`;
  inventoryList.innerHTML = Object.entries(kinds).map(([kind, type]) => {
    const nodes = lab.nodes.filter((node) => kindOf(node) === kind);
    if (!nodes.length) return '';
    const expanded = !collapsedGroups.has(kind);
    const powerControls = hasPowerControls(nodes[0]);
    const controls = powerControls ? ['start', 'stop'].map((action) => {
      const count = groupPowerTargets(nodes, action).length;
      const label = t(action === 'start' ? 'Запустить остановленные ({0})' : 'Остановить запущенные ({0})', count);
      return `<button type="button" class="group-power" data-power-kind="${kind}" data-power-action="${action}"
        aria-label="${type.group} · ${label}" title="${label}" ${!count || pendingGroupPower.has(kind) ? 'disabled' : ''}>
        ${icon(action === 'start' ? 'play' : 'stop')}</button>`;
    }).join('') : '';
    return `<li class="device-group">
      <div class="device-group-heading">
      <button type="button" class="device-group-toggle" data-group="${kind}" aria-expanded="${expanded}" aria-controls="group-${kind}" title="${type.group}">
        ${icon('chevron')}<span>${type.group}</span><small class="count">${nodes.length}</small>
      </button>
      ${controls}</div>
      ${powerControls && expanded ? `<p class="device-group-status">${t('Работают: {0}', groupPowerTargets(nodes, 'stop').length)} ·
        ${t('Остановлены: {0}', groupPowerTargets(nodes, 'start').length)}</p>` : ''}
      <ul class="device-group-items" id="group-${kind}" ${expanded ? '' : 'hidden'}>
        ${nodes.map((node) => `<li><button type="button" data-node="${node.id}" aria-haspopup="menu" aria-pressed="${nodeSelection.has(node.id)}">
          <span class="node-icon ${kind}" ${roleAccent(roleOf(node))}>${icon(kind)}</span>
          <span class="label"><strong>${node.name}</strong>${displayComment(node) ? `<small class="device-comment">${escapeText(displayComment(node))}</small>` : ''}</span>
          <i class="status-dot ${node.status}" title="${labels[node.status]}"></i>
        </button></li>`).join('')}
      </ul>
    </li>`;
  }).join('');
  if (focus.group) inventoryList.querySelector(`[data-group="${focus.group}"]`)?.focus({ preventScroll: true });
  if (focus.node) inventoryList.querySelector(`[data-node="${focus.node}"]`)?.focus({ preventScroll: true });
  if (focus.powerKind) inventoryList.querySelector(`[data-power-kind="${focus.powerKind}"][data-power-action="${focus.powerAction}"]:enabled`)?.focus({ preventScroll: true });
}

function renderSiteInventory() {
  const list = $('#site-inventory-list');
  const focused = document.activeElement;
  const focusSelector = ['openSite', 'foldSite', 'siteNode'].find(key => list.contains(focused) && focused.dataset[key]);
  const memberList = (members) => `<ul class="site-members-list">${members.map(node =>
    `<li><button type="button" data-site-node="${node.id}" aria-pressed="${nodeSelection.has(node.id)}"><i class="status-dot ${node.status}"></i>${escapeText(node.name)}</button></li>`).join('')}</ul>`;
  const activePath = new Set(siteLineage(activeSiteId).map(site => site.id));
  function branches(parent) {
    return sites().filter(site => (site.parent ?? null) === parent).map(site => {
      const members = lab.nodes.filter(node => node.site === site.id);
      const count = lab.nodes.filter(node => withinSite(node.site, site.id)).length;
      const expanded = !site.collapsed || activePath.has(site.id);
      const toggle = t(site.collapsed ? 'Развернуть площадку' : 'Свернуть площадку');
      return `<li><div class="site-inventory-row" data-active="${activeSiteId === site.id}">
        <button type="button" class="site-list-fold" data-fold-site="${site.id}" aria-expanded="${expanded}"
          aria-label="${escapeAttribute(`${toggle} ${site.name}`)}" title="${escapeAttribute(toggle)}">${icon('chevron')}</button>
        <button type="button" class="site-list-name" data-open-site="${site.id}" title="${escapeAttribute(siteLabel(site.id))}"
          aria-label="${escapeAttribute(`${t('Открыть подкарту')} ${site.name}`)}">${escapeText(site.name)}</button>
        <small class="count">${count}</small></div>${expanded ? `<ul class="site-branches">${branches(site.id)}</ul>${memberList(members)}` : ''}</li>`;
    }).join('');
  }
  const markup = branches(null);
  const unassigned = lab.nodes.filter(node => !node.site);
  const next = `${markup || `<li class="inspect-empty">${t('Нет площадок')}</li>`}
    ${unassigned.length ? `<li class="site-inventory-unassigned"><strong>${t('Вне площадок')}</strong>${memberList(unassigned)}</li>` : ''}`;
  if (list.dataset.markup !== next) {
    list.dataset.markup = next;
    list.innerHTML = next;
    if (focusSelector) [...list.querySelectorAll('button')].find(button => button.dataset[focusSelector] === focused.dataset[focusSelector])?.focus({ preventScroll: true });
  }
  inventoryList.hidden = siteTab;
  $('#site-inventory').hidden = !siteTab;
  $('#inventory-devices-tab').setAttribute('aria-pressed', String(!siteTab));
  $('#inventory-sites-tab').setAttribute('aria-pressed', String(siteTab));
  $('#site-add').disabled = !hasLoaded;
  $('#site-overview').setAttribute('aria-pressed', String(!activeSiteId));
  const active = siteById(activeSiteId);
  $('#site-breadcrumb').hidden = !active;
  $('#site-breadcrumb-name').textContent = active?.name ?? '';
  $('#site-breadcrumb-path').innerHTML = siteLineage(activeSiteId).slice(1).reverse().map(site =>
    `<button type="button" class="button light" data-site-breadcrumb="${site.id}">${escapeText(site.name)}</button><span aria-hidden="true">›</span>`).join('');
  $('#export-site-map').disabled = !hasLoaded;
}

function openSiteMap(identifier, nodeId) {
  activeSiteId = siteById(identifier)?.id ?? null;
  groupArrangement = null;
  armed = null;
  autoFit = true;
  viewport.scrollTo(0, 0);
  if (nodeId) select('node', nodeId);
  else if (activeSiteId) select('site', activeSiteId);
  else selectNodes([]);
}

function revealNodeOnMap(id) {
  const node = nodeById(id);
  if (!node) return;
  if (!mapProjection.nodes.some(entry => entry.id === id)) openSiteMap(node.site, id);
  else select('node', id);
  devices.querySelector(`[data-card="${id}"]`)?.scrollIntoView({ block: 'nearest', inline: 'nearest' });
}

function foldSite(id) {
  const site = siteById(id);
  if (!site) return;
  if (withinSite(activeSiteId, id)) openSiteMap(site.parent);
  select('site', id);
  void change(`/api/lab/sites/${id}`, 'PATCH', { collapsed: !site.collapsed }).catch(() => {});
}

const siteDialog = $('#site-dialog');
const siteDeleteDialog = $('#site-delete-dialog');

function renderSiteMemberOptions(selectedIds) {
  const parent = $('#site-parent').value;
  const id = siteDialog.dataset.site;
  $('#site-members').innerHTML = lab.nodes.map(node => {
    const other = node.site && node.site !== id && node.site !== parent;
    const checked = selectedIds.includes(node.id) && !other;
    return `<label><input type="checkbox" value="${node.id}" ${checked ? 'checked' : ''} ${other ? 'disabled' : ''}>${escapeText(node.name)}
      ${node.site && node.site !== id ? `<small>${escapeText(siteLabel(node.site))}</small>` : ''}</label>`;
  }).join('');
}

const checkedSiteMembers = () => [...$('#site-members').querySelectorAll('input:checked')].map(input => Number(input.value));

function editSite(id, selectedIds = [], parentId = activeSiteId) {
  const site = siteById(id);
  siteDialog.dataset.site = site?.id ?? '';
  $('#site-dialog-title').textContent = t(site ? 'Редактировать площадку' : 'Новая площадка');
  $('#site-name').value = site?.name ?? '';
  $('#site-error').hidden = true;
  const parent = $('#site-parent');
  parent.innerHTML = `<option value="">${t('Общая схема')}</option>${sites().filter(candidate => !id || !withinSite(candidate.id, id)).map(candidate =>
    `<option value="${candidate.id}">${escapeText(siteLabel(candidate.id))}</option>`).join('')}`;
  parent.value = (site ? site.parent : parentId) ?? '';
  renderSiteMemberOptions(site ? lab.nodes.filter(node => node.site === id).map(node => node.id) : selectedIds);
  siteDialog.showModal();
  $('#site-name').focus();
}

$('#inventory-devices-tab').addEventListener('click', () => { siteTab = false; renderSiteInventory(); });
$('#inventory-sites-tab').addEventListener('click', () => { siteTab = true; renderSiteInventory(); });
$('#site-overview').addEventListener('click', () => openSiteMap(null));
$('#site-breadcrumb-back').addEventListener('click', () => openSiteMap(null));
$('#site-breadcrumb-path').addEventListener('click', event => {
  const button = event.target.closest('[data-site-breadcrumb]');
  if (button) openSiteMap(button.dataset.siteBreadcrumb);
});
$('#site-add').addEventListener('click', () => editSite(null, [...nodeSelection]));
$('#site-inventory-list').addEventListener('click', event => {
  const button = event.target.closest('button');
  if (!button) return;
  if (button.dataset.openSite) openSiteMap(button.dataset.openSite);
  if (button.dataset.foldSite) foldSite(button.dataset.foldSite);
  if (button.dataset.siteNode) revealNodeOnMap(Number(button.dataset.siteNode));
});

$('#site-cancel').addEventListener('click', () => siteDialog.close());
$('#site-parent').addEventListener('change', () => renderSiteMemberOptions(checkedSiteMembers()));
$('#site-form').addEventListener('submit', async event => {
  event.preventDefault();
  const id = siteDialog.dataset.site;
  const name = $('#site-name').value.trim();
  const ids = checkedSiteMembers();
  const parent = $('#site-parent').value || null;
  const save = $('#site-save');
  save.disabled = true;
  try {
    const known = new Set(sites().map(site => site.id));
    const snapshot = await change(id ? `/api/lab/sites/${id}` : '/api/lab/sites', id ? 'PATCH' : 'POST', { name, parent, ids }, false);
    const site = id ? siteById(id) : snapshot.sites.find(entry => !known.has(entry.id));
    siteDialog.close();
    siteTab = true;
    if (site) select('site', site.id);
  } catch (error) {
    $('#site-error').textContent = error.message;
    $('#site-error').hidden = false;
  } finally {
    save.disabled = false;
  }
});

$('#site-delete-cancel').addEventListener('click', () => siteDeleteDialog.close());
$('#site-delete-confirm').addEventListener('click', async event => {
  const button = event.currentTarget;
  button.disabled = true;
  try {
    await change(`/api/lab/sites/${siteDeleteDialog.dataset.site}`, 'DELETE');
    siteDeleteDialog.close();
  } catch {
    // The change handler displays the server message.
  } finally {
    button.disabled = false;
  }
});

function dimensions() {
  const locations = (mapProjection?.nodes ?? lab.nodes).map((node) => cardBounds(node, mapPosition(node).x, mapPosition(node).y));
  const groups = [...(mapProjection?.proxies ?? []), ...(mapProjection?.frames ?? [])];
  const frame = groupArrangement?.framed ? groupArrangement.frame : null;
  return {
    width: Math.max(activeSiteId ? 690 : 1126, (frame?.right ?? 0) + (mapProjection?.offset.x ?? 0), ...locations.map(box => box.right + 36), ...groups.map(box => box.x + box.width + 32)),
    height: Math.max(activeSiteId ? 495 : 755, (frame?.bottom ?? 0) + (mapProjection?.offset.y ?? 0), ...locations.map(box => box.bottom + 29), ...groups.map(box => box.y + box.height + 32)),
  };
}

function sizeWorld() {
  const { width, height } = dimensions();
  if (autoFit && !groupArrangement) scale = clamp(Math.min((viewport.clientWidth - 8) / width, (viewport.clientHeight - 8) / height), .01, 1);
  world.style.width = `${width}px`;
  world.style.height = `${height}px`;
  world.style.zoom = scale;
  world.style.marginInline = width * scale < viewport.clientWidth ? 'auto' : '0';
  $('#zoom-level').textContent = `${Math.round(scale * 100)}%`;
}

function displayPosition(node) {
  if (gesture?.kind === 'move') return gesture.positions.get(node.id) || node;
  return groupArrangement?.preview.get(node.id) || node;
}

function mapPosition(node) {
  const position = displayPosition(node);
  const { x, y } = mapProjection?.offset ?? { x: 0, y: 0 };
  return { x: position.x + x, y: position.y + y };
}

function visiblePorts(node) {
  if (showFreePorts && !collapsedPorts.has(node.id)) return node.ports;
  return node.ports.filter((port) => linkAt([node.id, port]) || samePort(armed, [node.id, port]));
}

function projectTopology() {
  const active = siteById(activeSiteId);
  const endpoints = new Map();
  const proxies = [];
  const scope = lab.nodes.filter(node => withinSite(node.site, activeSiteId));
  const inside = new Set(scope.map(node => node.id));
  const localSites = sites().filter(site => site !== active && withinSite(site.id, activeSiteId));
  const offset = active ? { x: 42 - active.viewOrigin.x, y: 58 - active.viewOrigin.y } : { x: 0, y: 0 };
  const folded = new Map();
  const dragging = gesture?.kind === 'map-proxy' && gesture.siteView === activeSiteId ? gesture : null;

  function proxy(entry, ids) {
    const card = { ...entry, key: entry.remote ? `remote:${entry.remote}` : `site:${entry.site}`, width: 204, height: 66, ports: [] };
    proxies.push(card);
    ids.forEach(id => endpoints.set(id, card));
    return card;
  }

  function collectFolded(parent) {
    for (const site of localSites.filter(entry => (entry.parent ?? null) === parent)) {
      if (!site.collapsed) {
        collectFolded(site.id);
        continue;
      }
      const members = scope.filter(node => withinSite(node.site, site.id));
      const card = proxy({ x: site.position.x + offset.x, y: site.position.y + offset.y,
        name: site.name, site: site.id, count: members.length }, members.map(node => node.id));
      folded.set(site.id, card);
    }
  }
  collectFolded(activeSiteId);
  const nodes = scope.filter(node => !endpoints.has(node.id));
  function attach(end, peer, link) {
    let card = endpoints.get(end[0]);
    if (active && !inside.has(end[0]) && !card) {
      const node = nodeById(end[0]);
      card = proxy({ x: active.portalColumn, y: 0, name: node.name,
        remote: node.id, site: node.site }, [node.id]);
    }
    if (card) card.ports.push({ endpoint: end, peer, link });
  }
  const links = lab.links.filter(link => {
    if (active && !inside.has(link.a[0]) && !inside.has(link.b[0])) return false;
    const first = endpoints.get(link.a[0]);
    if (first && first === endpoints.get(link.b[0])) return false;
    attach(link.a, link.b, link);
    attach(link.b, link.a, link);
    return true;
  });
  let remoteY = 58;
  for (const card of proxies) {
    card.height = 63 + 23 * card.ports.length;
    if (card.remote) {
      const position = active.portals?.[card.remote];
      card.x = position?.x ?? card.x;
      card.y = position?.y ?? Math.min(maxCoordinate, remoteY);
      remoteY += card.height + 21;
    }
    if (dragging?.key === card.key && dragging.position) Object.assign(card, dragging.position);
  }
  const frameBounds = (card) => ({ left: card.x, top: card.y, right: card.x + card.width, bottom: card.y + card.height });
  function renderBranch(parent) {
    const frames = [], boxes = [];
    for (const site of localSites.filter(entry => (entry.parent ?? null) === parent)) {
      const card = folded.get(site.id);
      if (card) {
        boxes.push(frameBounds(card));
        continue;
      }
      const child = renderBranch(site.id);
      const direct = nodes.filter(node => node.site === site.id).map(node => {
        const point = displayPosition(node);
        return cardBounds(node, point.x + offset.x, point.y + offset.y);
      });
      const content = [...direct, ...child.boxes];
      const anchor = { x: site.position.x + offset.x, y: site.position.y + offset.y };
      const bounds = content.length ? groupBounds(content) : frameBounds({ ...anchor, width: 151, height: 32 });
      const x = Math.max(0, bounds.left - 13), y = Math.max(0, bounds.top - 36);
      const frame = { x, y, width: bounds.right - x + 13, height: bounds.bottom - y + 13, site };
      frames.push(frame, ...child.frames);
      boxes.push(frameBounds(frame));
    }
    return { frames, boxes };
  }
  const { frames } = renderBranch(activeSiteId);
  return { nodes, links, proxies, frames, endpoints, offset };
}

function renderMapSites() {
  $('#map-site-frames').innerHTML = mapProjection.frames.map(({ x, y, width, height, site }) =>
    `<section class="map-site-frame" style="left:${x}px;top:${y}px;width:${width}px;height:${height}px">
      <button type="button" class="site-frame-title" data-map-site="${site.id}">${escapeText(site.name)}</button>
      <button type="button" class="site-frame-fold" data-fold-site="${site.id}" aria-label="${t('Свернуть площадку')}" title="${t('Свернуть площадку')}">${icon('chevron')}</button>
    </section>`).join('');
  $('#map-site-cards').innerHTML = mapProjection.proxies.map(card => {
    const label = card.remote ? `${t('Внешний переход')} · ${siteLabel(card.site) || t('Общая схема')}` : t('Устройств: {0}', card.count);
    return `<article data-map-proxy="${card.key}" class="map-site-card${selected?.type === 'site' && selected.id === card.site ? ' active' : ''}" style="left:${card.x}px;top:${card.y}px;width:${card.width}px;height:${card.height}px">
      <header><button type="button" class="map-site-name" ${card.remote ? `data-map-remote="${card.remote}"` : `data-map-site="${card.site}"`} title="${escapeAttribute(card.name)}">${escapeText(card.name)}</button>
      ${card.remote ? '' : `<button type="button" class="site-frame-fold" data-fold-site="${card.site}" aria-label="${t('Развернуть площадку')}" title="${t('Развернуть площадку')}">${icon('chevron')}</button>`}
      <small title="${escapeAttribute(label)}">${escapeText(label)}</small></header>
      ${card.ports.map(({ endpoint, peer, link }) => `<button type="button" class="map-site-port ${link.enabled === false ? 'disabled-link' : ''}" data-side="${portSide(endpoint, peer)}"
        data-link="${link.id}" title="${escapeAttribute(`${portLabel(endpoint)} ↔ ${portLabel(peer)} · ${linkStatus(link)}`)}">${escapeText(portLabel(endpoint))}</button>`).join('')}
    </article>`;
  }).join('');
}

$('#export-site-map').addEventListener('click', () => {
  if (!mapProjection) return;
  const { nodes, links, proxies, frames } = mapProjection;
  const boxes = [...nodes.map(node => cardBounds(node, mapPosition(node).x, mapPosition(node).y)),
    ...[...proxies, ...frames].map(({ x, y, width, height }) => ({ left: x, top: y, right: x + width, bottom: y + height }))];
  const bounds = boxes.length ? groupBounds(boxes) : { left: 0, top: 0, right: 480, bottom: 60 };
  const left = bounds.left - 112, top = bounds.top - 112;
  const title = [topologyTitle.textContent, siteLabel(activeSiteId)].filter(Boolean).join(' · ');
  const measure = document.createElement('canvas').getContext('2d');
  measure.font = 'bold 22px system-ui, sans-serif';
  const width = Math.max(810, bounds.right - left + 112, Math.ceil(measure.measureText(title).width) + 70);
  const height = bounds.bottom - top + 90;
  const text = (x, y, value, style = '') => `<text x="${x}" y="${y}" ${style}>${escapeText(String(value))}</text>`;
  const rect = (x, y, w, h, style) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="7" ${style}/>`;
  const short = (label, max) => Array.from(label).length > max ? Array.from(label).slice(0, max - 1).join('') + '…' : label;
  const edge = (link) => link.enabled === false ? '#b65736' : linkUp(link) ? '#197e73' : '#728c9d';
  const frameSvg = frames.map(({ x, y, width, height, site }) => `${rect(x, y, width, height, 'fill="#eef7f5" stroke="#80aba6" stroke-dasharray="6 4"')}${text(x + 10, y + 22, short(site.name, 32), 'font-weight="bold"')}`).join('');
  const linkSvg = links.map(link => `<path d="${curve(anchor(link.a, link.b), anchor(link.b, link.a))}" fill="none"
    stroke="${edge(link)}" stroke-width="2.5" ${link.enabled === false ? 'stroke-dasharray="8 5"' : ''}><title>${escapeText(`${portLabel(link.a)} ↔ ${portLabel(link.b)} · ${linkStatus(link)}`)}</title></path>`).join('');
  const nodeSvg = nodes.map(node => {
    const { x, y } = mapPosition(node);
    const { bottom } = cardBounds(node, x, y);
    return `<g><title>${escapeText(node.name)}</title>${rect(x, y, 132, bottom - y, 'fill="#fff" stroke="#9ab0be"')}
      ${rect(x + 6, y + 6, 6, 25, `fill="${roleOf(node)?.color ?? '#9ab0be'}"`)}${text(x + 20, y + 24, short(node.name, 16), 'font-weight="bold"')}
      ${visiblePorts(node).map(port => {
        const end = [node.id, port], link = linkAt(end);
        const point = anchor(end, link ? farPort(link, end) : null);
        return `<circle cx="${point.x}" cy="${point.y}" r="3" fill="${link ? edge(link) : '#a9bdcb'}"/>
          ${text(point.x - point.direction * 8, point.y + 3, `ether${port}`, `font-size="10" text-anchor="${point.direction === 1 ? 'end' : 'start'}"`)}`;
      }).join('')}</g>`;
  }).join('');
  const proxySvg = proxies.map(card => `<g><title>${escapeText(card.name)}</title>
    ${rect(card.x, card.y, card.width, card.height, 'fill="#fff" stroke="#39847a" stroke-width="2"')}
    ${text(card.x + 12, card.y + 22, short(card.name, 24), 'font-weight="bold"')}
    ${text(card.x + 12, card.y + 41, card.remote ? t('Внешний переход') : t('Устройств: {0}', card.count), 'font-size="11" fill="#536b7d"')}
    ${card.ports.map(({ endpoint, peer, link }) => {
      const { x, y, direction } = anchor(endpoint, peer);
      return `<circle cx="${x}" cy="${y}" r="4" fill="${edge(link)}"/>${text(x - direction * 10, y + 4, portLabel(endpoint), `font-size="11" text-anchor="${direction === 1 ? 'end' : 'start'}"`)}`;
    }).join('')}</g>`).join('');
  const roleIds = new Set(nodes.map(node => roleOf(node)?.id).filter(Boolean));
  const roles = lab.roles.filter(role => roleIds.has(role.id));
  const legendTop = height - 31;
  const columns = Math.max(1, Math.floor((width - 72) / 170));
  const roleLegend = roles.map((role, index) => {
    const x = 26 + (index % columns) * 170;
    const y = legendTop + 29 + Math.floor(index / columns) * 21;
    return `<g><title>${escapeText(roleLabel(role))}</title>${rect(x, y - 10, 10, 10, `fill="${role.color}"`)}${text(x + 16, y, short(roleLabel(role), 20), 'font-size="11"')}</g>`;
  }).join('');
  const totalHeight = height + Math.ceil(roles.length / columns) * 21 + 10;
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${totalHeight}" viewBox="0 0 ${width} ${totalHeight}" role="img">
    <title>${escapeText(title)}</title><rect width="100%" height="100%" fill="#fff"/>
    <g font-family="system-ui, sans-serif" font-size="13" fill="#142a3d">${text(26, 34, title, 'font-size="22" font-weight="bold"')}
    <g transform="translate(${-left} ${-top})">${frameSvg}${linkSvg}${nodeSvg}${proxySvg}</g>
    ${text(26, legendTop, t('Легенда'), 'font-weight="bold"')}
    <path d="M 120 ${legendTop - 4} h 24" stroke="#197e73" stroke-width="3"/>${text(150, legendTop, t('Кабель включён'))}
    <path d="M 325 ${legendTop - 4} h 24" stroke="#728c9d" stroke-width="3"/>${text(355, legendTop, t('Кабель включён, линк не поднят'))}
    <path d="M 590 ${legendTop - 4} h 24" stroke="#b65736" stroke-width="3" stroke-dasharray="7 4"/>${text(620, legendTop, t('Кабель отключён'))}${roleLegend}</g></svg>`;
  const url = URL.createObjectURL(new Blob([svg], { type: 'image/svg+xml;charset=utf-8' }));
  const download = document.createElement('a');
  download.href = url;
  download.download = `${title.replace(/[\\/:*?"<>|]/g, '-').slice(0, 100) || 'mikrotik-lab'}.svg`;
  download.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});

function portSide(endpoint, peer) {
  if (!peer) return 'right';
  const a = mapProjection?.endpoints.get(endpoint[0]) ?? mapPosition(nodeById(endpoint[0]));
  const b = mapProjection?.endpoints.get(peer[0]) ?? mapPosition(nodeById(peer[0]));
  return b.x < a.x - 26 ? 'left' : 'right';
}

function anchor(endpoint, peer) {
  const proxy = mapProjection?.endpoints.get(endpoint[0]);
  const side = portSide(endpoint, peer);
  if (proxy) {
    return { x: proxy.x + (side === 'right' ? proxy.width : 0), y: proxy.y + 69 + proxy.ports.findIndex(entry => samePort(entry.endpoint, endpoint)) * 23,
      direction: side === 'right' ? 1 : -1 };
  }
  const location = mapPosition(nodeById(endpoint[0]));
  return { x: location.x + (side === 'right' ? 132 : 0), y: location.y + 60 + visiblePorts(nodeById(endpoint[0])).indexOf(endpoint[1]) * 23,
    direction: side === 'right' ? 1 : -1 };
}

function curve(a, b) {
  const offset = Math.min(110, Math.max(11, Math.abs(b.x - a.x) * .45, Math.abs(b.y - a.y) * .19));
  return `M ${a.x} ${a.y} C ${a.x + a.direction * offset} ${a.y}, ${b.x + b.direction * offset} ${b.y}, ${b.x} ${b.y}`;
}

function renderCables() {
  const isRelated = (link) => nodeSelection.has(link.a[0]) || nodeSelection.has(link.b[0]);
  const highlight = lab.links.some(isRelated);
  cables.innerHTML = (mapProjection?.links ?? lab.links).map((link) => {
    const path = curve(anchor(link.a, link.b), anchor(link.b, link.a));
    const emphasis = highlight ? (isRelated(link) ? 'related' : 'unfocused') : '';
    return `<path class="cable" data-link="${link.id}" d="${path}" tabindex="0" role="button"
             aria-label="${portLabel(link.a)} — ${portLabel(link.b)}, ${linkStatus(link)}"></path>
      <path class="cable-visible ${emphasis} ${selectionIs('link', link.id) ? 'selected' : ''} ${linkUp(link) ? 'running' : ''} ${link.enabled === false ? 'disabled-link' : ''} ${[link.a, link.b].some(([id]) => nodeById(id)?.kind === 'physical') ? 'physical-link' : ''} ${vlanHighlight.get(link.id) ?? ''}"
            d="${path}" aria-hidden="true"></path>`;
  }).join('');
}

function renderCanvas() {
  mapProjection = projectTopology();
  sizeWorld();
  const assignedRoles = new Set(mapProjection.nodes.map((node) => roleOf(node)?.id));
  const roles = lab.roles.filter(({ id }) => assignedRoles.has(id));
  const legend = $('#role-legend');
  legend.hidden = !roles.length;
  const legendMarkup = roles.map((role) => `<button type="button" data-edit-role="${role.id}" ${roleAccent(role)}
    aria-pressed="${roleDraft?.id === role.id}">${escapeText(roleLabel(role))}${icon('edit')}</button>`).join('');
  if (legend.dataset.markup !== legendMarkup) {
    legend.dataset.markup = legendMarkup;
    legend.innerHTML = legendMarkup;
  }
  devices.innerHTML = mapProjection.nodes.map((node) => {
    const position = mapPosition(node);
    const draft = groupArrangement?.preview.has(node.id);
    const pinned = draft && groupArrangement.mode === 'node' && groupArrangement.anchor === node.id;
    const pendingRole = roleMapAssignment?.ids.has(node.id);
    const role = pendingRole ? roleById(roleMapAssignment.role) : roleOf(node);
    const pressed = roleMapAssignment ? Boolean(pendingRole) : nodeSelection.has(node.id);
    const ports = visiblePorts(node).map((port) => {
      const endpoint = [node.id, port];
      const link = linkAt(endpoint);
      const peer = link && farPort(link, endpoint);
      return `<button class="port ${link ? 'wired' : ''} ${link && linkUp(link) ? 'live' : ''} ${samePort(armed, endpoint) ? 'armed' : ''}"
                     data-id="${node.id}" data-port="${port}" data-side="${portSide(endpoint, peer)}"
                     aria-label="${portLabel(endpoint)}" title="${peer ? portLabel(peer) : t('Свободный порт')}">ether${port}</button>`;
    }).join('');
    const free = node.ports.filter((port) => !linkAt([node.id, port])).length;
    const expanded = !collapsedPorts.has(node.id);
    const toggle = showFreePorts && free ? `<button type="button" class="free-ports-toggle" data-free-ports="${node.id}"
      aria-expanded="${expanded}" aria-controls="card-ports-${node.id}">${expanded ? t('Скрыть свободные порты') : t('Свободные порты ({0})', free)}</button>` : '';
    return `<article class="card ${nodeSelection.has(node.id) ? 'selected' : ''} ${draft ? 'arrangement-draft' : ''} ${pinned ? 'arrangement-anchor' : ''} ${pendingRole ? 'role-map-pending' : ''}"
                    data-card="${node.id}" ${roleAccent(role, `top:${position.y}px;left:${position.x}px;`)}>
      <button class="card-head" data-id="${node.id}" aria-label="${escapeAttribute([node.name, labels[node.status], role && roleLabel(role)].filter(Boolean).join(', '))}" aria-haspopup="${roleMapAssignment ? 'false' : 'menu'}" aria-pressed="${pressed}">
        <span class="node-icon ${kindOf(node)}">${icon(kindOf(node))}</span><span class="title">${node.name}</span>
        <i class="status-dot ${node.status}" title="${labels[node.status]}"></i>
      </button>
      <div class="card-ports"><div id="card-ports-${node.id}">${ports}</div>${toggle}</div>
    </article>`;
  }).join('');
  renderMapSites();
  renderCables();
  renderArrangementBox();
  hint();
}

function setPanelVisible(id, visible) {
  const panel = document.getElementById(id);
  const toggle = $(`.panel-toggle[data-panel="${id}"]`);
  panel.hidden = !visible;
  panel.closest('.workspace').classList.toggle(`hide-${id}`, !visible);
  toggle.setAttribute('aria-expanded', String(visible));
  const titles = {
    inventory: visible ? 'Свернуть список устройств' : 'Показать список устройств',
    inspector: visible ? 'Свернуть панель свойств' : 'Показать панель свойств',
  };
  toggle.title = t(titles[id]);
  sizeWorld();
}

for (const toggle of document.querySelectorAll('.panel-toggle')) {
  toggle.addEventListener('click', () => {
    const id = toggle.dataset.panel;
    setPanelVisible(id, document.getElementById(id).hidden);
  });
}

function arrangementSignature() {
  const nodes = lab.nodes.map(({ id, name, x, y, ports }) => [id, name, x, y, ports]);
  return JSON.stringify([nodes, lab.links.map(({ id, a, b }) => [id, a, b])]);
}

function cardBounds(node, x = node.x, y = node.y) {
  const ports = visiblePorts(node);
  const hasFreePorts = showFreePorts && node.ports.some((port) => !linkAt([node.id, port]));
  return { left: x, top: y, right: x + 132, bottom: y + 53 + 23 * ports.length + (hasFreePorts ? 24 : 0) };
}

function groupBounds(boxes) {
  return {
    left: Math.min(...boxes.map((box) => box.left)),
    top: Math.min(...boxes.map((box) => box.top)),
    right: Math.max(...boxes.map((box) => box.right)),
    bottom: Math.max(...boxes.map((box) => box.bottom)),
  };
}

const arrangementRules = [['align', 'Выровнять'], ['grid', 'Сетка'], ['node', 'От узла'], ['lanes', 'По полосам']];
const arrangementDirections = [['down', 'Сверху вниз'], ['up', 'Снизу вверх'],
  ['right', 'Слева направо'], ['left', 'Справа налево']];
const arrangementLaneNames = ['Провайдеры', 'Ядро', 'Агрегация', 'Доступ', 'Клиенты'];
const arrangementFrameInset = 12;

function defaultArrangementLane(node) {
  const assignedRole = roleOf(node)?.id;
  const role = [node.role, node.comment, node.name].join(' ');
  if (kindOf(node) === 'nat' || /wan|isp|internet|провайдер/i.test(role)) return 0;
  if (assignedRole === 'core' || /ядро|core/i.test(role)) return 1;
  if (/агрег|\bagg/i.test(role)) return 2;
  if (assignedRole === 'ce' || /клиент|customer|\bce\d/i.test(role) || ['pc', 'linux'].includes(kindOf(node))) return 4;
  return 3;
}

function packArrangement(rows, direction, gap, { center = false, preserveSpacing = false } = {}) {
  const vertical = direction === 'up' || direction === 'down';
  const reverse = direction === 'up' || direction === 'left';
  const axis = vertical ? 'x' : 'y';
  const packed = rows.map((row) => {
    let cross = 0;
    const origin = row[0][axis];
    const cards = row.map((node) => {
      const { right: width, bottom: height } = cardBounds(node, 0, 0);
      if (preserveSpacing) cross = Math.max(cross, node[axis] - origin);
      const card = { id: node.id, cross, size: vertical ? height : width };
      cross += (vertical ? width : height) + gap;
      return card;
    });
    return { cards, breadth: cross - gap, depth: Math.max(...cards.map((card) => card.size)) };
  });
  const breadth = Math.max(...packed.map((row) => row.breadth));
  let main = 0;
  return packed.flatMap((row) => {
    const offset = center ? (breadth - row.breadth) / 2 : 0;
    const positions = row.cards.map((card) => {
      const along = reverse ? -main - card.size : main;
      const across = card.cross + offset;
      return { id: card.id, x: vertical ? across : along, y: vertical ? along : across };
    });
    main += row.depth + gap;
    return positions;
  });
}

function arrangementLevels(nodes, links, anchor) {
  const neighbors = new Map(nodes.map((node) => [node.id, new Set()]));
  for (const { a: [first], b: [second] } of links) {
    neighbors.get(first).add(second);
    neighbors.get(second).add(first);
  }
  const remaining = new Set(neighbors.keys());
  const levels = [];
  remaining.delete(anchor);
  let level = [anchor];
  while (level.length) {
    const ids = new Set(level);
    levels.push(nodes.filter((node) => ids.has(node.id)));
    level = level.flatMap((id) => [...neighbors.get(id)].filter((neighbor) => remaining.delete(neighbor)));
  }
  return { levels, separate: nodes.filter((node) => remaining.has(node.id)) };
}

function arrangementBounds(positions) {
  return groupBounds(positions.map(({ id, x, y }) => cardBounds(nodeById(id), x, y)));
}

function arrangementLayout(draft) {
  const vertical = ['up', 'down'].includes(draft.direction);
  const orderByX = draft.mode === 'align' ? draft.alignment === 'row' : draft.mode !== 'grid' && vertical;
  const nodes = [...draft.nodes].sort((a, b) => orderByX ? a.x - b.x || a.y - b.y || a.id - b.id
    : a.y - b.y || a.x - b.x || a.id - b.id);
  if (draft.mode === 'align') {
    return { positions: packArrangement([nodes], draft.alignment === 'column' ? 'right' : 'down', draft.equal ? draft.gap : 12,
      { preserveSpacing: !draft.equal }), bands: [] };
  }
  if (draft.mode === 'grid') {
    const rows = [];
    for (let start = 0; start < nodes.length; start += draft.columns) rows.push(nodes.slice(start, start + draft.columns));
    return { positions: packArrangement(rows, 'down', draft.gap), bands: [] };
  }
  if (draft.mode === 'lanes') {
    const bands = draft.laneNames.map((name, index) => ({ name, nodes: nodes.filter((node) => draft.lanes.get(node.id) === index) }))
      .filter((band) => band.nodes.length);
    return { positions: packArrangement(bands.map((band) => band.nodes), draft.direction, draft.gap), bands };
  }
  const { levels, separate } = arrangementLevels(nodes, draft.links, draft.anchor);
  const positions = packArrangement(levels, draft.direction, draft.gap, { center: true });
  const bands = [];
  if (separate.length) {
    // Keep devices without a path to the anchor in their own band alongside the graph.
    const outside = packArrangement(separate.map((node) => [node]), vertical ? 'down' : 'right', draft.gap);
    const bounds = arrangementBounds(positions);
    const offset = Math.max(32, draft.gap);
    for (const position of outside) {
      position.x += vertical ? bounds.right + offset : bounds.left;
      position.y += vertical ? bounds.top : bounds.bottom + offset;
    }
    positions.push(...outside);
    bands.push({ name: t('Вне цепочки начального узла'), nodes: separate });
  }
  return { positions, bands };
}

function makeArrangementFrame({ left, top, right, bottom }) {
  const limit = maxCoordinate + 512;
  const width = clamp(Math.round(right - left), 160, limit);
  const height = clamp(Math.round(bottom - top), 100, limit);
  left = clamp(Math.round(left), 0, Math.min(maxCoordinate, limit - width));
  top = clamp(Math.round(top), 0, Math.min(maxCoordinate, limit - height));
  return { left, top, right: left + width, bottom: top + height };
}

function updateGroupArrangement() {
  const draft = groupArrangement;
  const { positions, bands } = arrangementLayout(draft);
  const bounds = arrangementBounds(positions);
  const target = draft.framed ? draft.frame : draft.origin;
  let dx = Math.round((target.left + target.right - bounds.left - bounds.right) / 2);
  let dy = Math.round((target.top + target.bottom - bounds.top - bounds.bottom) / 2);
  if (draft.mode === 'node') {
    const fixed = nodeById(draft.anchor);
    const relative = positions.find(({ id }) => id === fixed.id);
    dx = fixed.x - relative.x;
    dy = fixed.y - relative.y;
  } else {
    dx = clamp(dx, -bounds.left, maxCoordinate - Math.max(...positions.map(({ x }) => x)));
    dy = clamp(dy, -bounds.top, maxCoordinate - Math.max(...positions.map(({ y }) => y)));
  }
  draft.positions = positions.map(({ id, x, y }) => ({ id, x: Math.round(x + dx), y: Math.round(y + dy) }));
  draft.preview = new Map(draft.positions.map((position) => [position.id, position]));
  draft.bands = bands.map(({ name, nodes }) => ({ name, ...arrangementBounds(nodes.map(({ id }) => draft.preview.get(id))) }));
  const result = arrangementBounds(draft.positions);
  const within = (inner, outer, inset = 0) => inner.left >= outer.left + inset && inner.right <= outer.right - inset
    && inner.top >= outer.top + inset && inner.bottom <= outer.bottom - inset;
  const outsideCanvas = draft.positions.some(({ x, y }) => x < 0 || y < 0 || x > maxCoordinate || y > maxCoordinate);
  draft.outsideFrame = draft.framed && !within(result, draft.frame, arrangementFrameInset);
  draft.blocked = outsideCanvas || draft.outsideFrame;
  const occupied = draft.stationary.map((node) => cardBounds(node));
  const overlap = draft.positions.some(({ id, x, y }) => {
    const box = cardBounds(nodeById(id), x, y);
    return occupied.some((other) => box.right > other.left && box.left < other.right
      && box.bottom > other.top && box.top < other.bottom);
  });
  draft.feedback = outsideCanvas ? 'Расстановка выходит за границы схемы.'
    : draft.outsideFrame ? 'Расстановка выходит за рамку. Увеличьте её или измените настройки.'
      : overlap ? 'Некоторые карточки перекрывают соседние устройства.' : '';
  renderCanvas();
  renderArrangementFeedback();
}

function openGroupArrangement() {
  if (nodeSelection.size < 2 || canvasMovePending || gesture || groupArrangement) return;
  const nodes = lab.nodes.filter((node) => nodeSelection.has(node.id));
  const stationary = lab.nodes.filter((node) => !nodeSelection.has(node.id));
  const links = lab.links.filter(({ a, b }) => nodeSelection.has(a[0]) && nodeSelection.has(b[0]));
  const origin = groupBounds(nodes.map((node) => cardBounds(node)));
  groupArrangement = { nodes, stationary, links, origin, mode: 'align', alignment: 'row', equal: true,
    gap: 36, columns: Math.ceil(Math.sqrt(nodes.length)), anchor: nodeSelection.has(selected?.id) ? selected.id : nodes[0].id,
    direction: 'down', framed: false, frame: null, preview: new Map(), bands: [], signature: arrangementSignature() };
  groupArrangement.laneNames = arrangementLaneNames.map((name) => t(name));
  groupArrangement.lanes = new Map(nodes.map((node) => [node.id, defaultArrangementLane(node)]));
  setPanelVisible('inspector', true);
  updateGroupArrangement();
  renderDetails();
  $('[data-arrangement="mode"]').focus({ preventScroll: true });
}

function renderArrangementBox() {
  const draft = groupArrangement;
  arrangementBox.hidden = !draft?.framed;
  arrangementGuides.hidden = !draft?.bands.length;
  arrangementGuides.replaceChildren();
  const place = (element, { left, top, right, bottom }) => Object.assign(element.style, {
    left: `${left + mapProjection.offset.x}px`, top: `${top + mapProjection.offset.y}px`, width: `${right - left}px`, height: `${bottom - top}px`,
  });
  if (draft?.framed) {
    place(arrangementBox, draft.frame);
    arrangementBox.classList.toggle('invalid', draft.outsideFrame);
    arrangementBox.style.setProperty('--frame-grip-top', `${-Math.min(28, draft.frame.top)}px`);
    arrangementBox.querySelector('.arrangement-grip').textContent = t('Рамка расстановки');
  }
  for (const { name, left, top, right, bottom } of draft?.bands || []) {
    const band = document.createElement('div');
    band.className = 'arrangement-lane';
    const label = document.createElement('span');
    label.textContent = name;
    band.append(label);
    place(band, { left: Math.max(0, left - 7), top: Math.max(0, top - 7), right: right + 7, bottom: bottom + 7 });
    arrangementGuides.append(band);
  }
}

function closeGroupArrangement() {
  groupArrangement = null;
  renderCanvas();
  renderDetails();
  devices.querySelector(`.card-head[data-id="${selected?.id}"]`)?.focus({ preventScroll: true });
}

function arrangementSelect(field, label, options, value) {
  return `<label><span>${escapeText(label)}</span><select data-arrangement="${field}">${options.map(([key, title]) =>
    `<option value="${key}" ${key === value ? 'selected' : ''}>${escapeText(title)}</option>`).join('')}</select></label>`;
}

function arrangementNumber(field, label, value, min, max) {
  return `<label>${t(label)}<input type="number" data-arrangement="${field}" min="${min}" max="${max}" value="${value}"></label>`;
}

function arrangementCheckbox(field, label, checked) {
  return `<label class="arrangement-check"><input type="checkbox" data-arrangement="${field}" ${checked ? 'checked' : ''}>${t(label)}</label>`;
}

function renderArrangementFields() {
  const draft = groupArrangement;
  const gap = arrangementNumber('gap', 'Интервал, px', draft.gap, 12, 400);
  const directions = arrangementSelect('direction', t('Направление'),
    arrangementDirections.map(([key, label]) => [key, t(label)]), draft.direction);
  const fields = {
    align: () => arrangementSelect('alignment', t('Направление'),
      [['row', t('В один ряд')], ['column', t('В один столбец')]], draft.alignment)
      + arrangementCheckbox('equal', 'Равные интервалы', draft.equal) + (draft.equal ? gap : ''),
    grid: () => `<div class="arrangement-fields">${arrangementNumber('columns', 'Столбцы', draft.columns, 1, draft.nodes.length)}${gap}</div>`,
    node: () => arrangementSelect('anchor', t('Начальный узел'), draft.nodes.map(({ id, name }) => [id, name]), draft.anchor)
      + directions + gap + `<p>${t('Уровень определяется числом кабелей от начального узла в пределах выделения.')}</p>`,
    lanes: () => directions + gap + `<div class="arrangement-lanes">${draft.nodes.map(({ id, name }) =>
      arrangementSelect(`lane-${id}`, name, draft.laneNames.map((title, index) => [index, title]), draft.lanes.get(id))).join('')}</div>
      <details class="arrangement-names"><summary>${t('Названия полос')}</summary>${arrangementLaneNames.map((name, index) =>
        `<label>${t(name)}<input data-arrangement="lane-name-${index}" maxlength="40"></label>`).join('')}</details>`,
  };
  const container = $('#arrangement-rule-fields');
  container.innerHTML = fields[draft.mode]();
  container.querySelectorAll('[data-arrangement^="lane-name-"]').forEach((input, index) => { input.value = draft.laneNames[index]; });
}

function renderArrangementFrameFields() {
  const draft = groupArrangement;
  const root = $('#arrangement-frame-fields');
  root.hidden = !draft.framed;
  root.innerHTML = '';
  if (!draft.framed) return;
  const { left, top, right, bottom } = draft.frame;
  root.innerHTML = arrangementNumber('left', 'X', left, 0, maxCoordinate)
    + arrangementNumber('top', 'Y', top, 0, maxCoordinate)
    + arrangementNumber('width', 'Ширина', right - left, 160, maxCoordinate + 512)
    + arrangementNumber('height', 'Высота', bottom - top, 100, maxCoordinate + 512);
}

function renderArrangementFeedback() {
  const root = $('.arrangement-details');
  if (!root) return;
  const { blocked, feedback } = groupArrangement;
  const status = root.querySelector('[role="status"]');
  status.hidden = !feedback;
  status.classList.toggle('failure', blocked);
  status.textContent = feedback ? t(feedback) : '';
  root.querySelector('[data-action="apply-arrangement"]').disabled = blocked;
}

function renderGroupArrangement(root) {
  if (root.querySelector('.arrangement-details')) return;
  const draft = groupArrangement;
  root.innerHTML = `<section class="arrangement-details" aria-label="${t('Расстановка группы')}">
    <p>${t('Устройств в группе: {0}', draft.nodes.length)} · ${t('Предпросмотр на схеме')}</p>
    <div class="arrangement-settings">
      ${arrangementSelect('mode', t('Правило расстановки'), arrangementRules.map(([key, label]) => [key, t(label)]), draft.mode)}
      <div id="arrangement-rule-fields"></div>
      ${arrangementCheckbox('framed', 'Внутри рамки', draft.framed)}
      <div class="arrangement-fields" id="arrangement-frame-fields"></div>
      <p role="status" hidden></p>
    </div>
    <div class="arrangement-actions">
      <button type="button" class="button light" data-action="cancel-arrangement">${t('Отмена')}</button>
      <button type="button" class="button confirm" data-action="apply-arrangement">${t('Применить')}</button>
    </div>
  </section>`;
  renderArrangementFields();
  renderArrangementFrameFields();
  renderArrangementFeedback();
}

$('#details').addEventListener('change', (event) => {
  const draft = groupArrangement;
  const input = event.target;
  const field = input.dataset.arrangement;
  if (!draft || !field) return;
  const value = input.type === 'checkbox' ? input.checked : input.type === 'number'
    ? Math.round(clamp(input.valueAsNumber || 0, Number(input.min), Number(input.max))) : input.value;
  if (input.type === 'number') input.value = value;
  if (field === 'framed') {
    draft.framed = value;
    if (value && !draft.frame) {
      const { left, top, right, bottom } = arrangementBounds(draft.positions);
      draft.frame = makeArrangementFrame({ left: left - 24, top: top - 28, right: right + 24, bottom: bottom + 28 });
    }
    renderArrangementFrameFields();
  } else if (['left', 'top', 'width', 'height'].includes(field)) {
    const { left, top, right, bottom } = draft.frame;
    const next = { left, top, width: right - left, height: bottom - top, [field]: value };
    draft.frame = makeArrangementFrame({ ...next, right: next.left + next.width, bottom: next.top + next.height });
    syncArrangementFrameFields();
  } else if (field.startsWith('lane-name-')) {
    const index = Number(field.slice(10));
    input.value = value.trim() || t(arrangementLaneNames[index]);
    draft.laneNames[index] = input.value;
    for (const option of document.querySelectorAll(`.arrangement-lanes option[value="${index}"]`)) option.textContent = input.value;
  } else if (field.startsWith('lane-')) {
    draft.lanes.set(Number(field.slice(5)), Number(value));
  } else {
    draft[field] = field === 'anchor' ? Number(value) : value;
    if (field === 'mode' || field === 'equal') {
      renderArrangementFields();
      if (field === 'equal') $('[data-arrangement="equal"]').focus({ preventScroll: true });
    }
  }
  updateGroupArrangement();
});

function syncArrangementFrameFields() {
  const { left, top, right, bottom } = groupArrangement.frame;
  const values = { left, top, width: right - left, height: bottom - top };
  for (const [field, value] of Object.entries(values)) $(`[data-arrangement="${field}"]`).value = value;
}

let arrangementFrameDrag = null;
arrangementBox.addEventListener('pointerdown', (event) => {
  const handle = event.target.closest('[data-frame-handle]');
  if (event.button !== 0 || !handle || !groupArrangement?.framed) return;
  event.preventDefault();
  event.stopPropagation();
  arrangementBox.setPointerCapture(event.pointerId);
  arrangementFrameDrag = { draft: groupArrangement, frame: groupArrangement.frame, pointerId: event.pointerId,
    handle: handle.dataset.frameHandle, x: event.clientX, y: event.clientY };
});

arrangementBox.addEventListener('pointermove', (event) => {
  const drag = arrangementFrameDrag;
  if (!drag || drag.pointerId !== event.pointerId || drag.draft !== groupArrangement || !drag.draft.framed) return;
  const dx = (event.clientX - drag.x) / scale;
  const dy = (event.clientY - drag.y) / scale;
  const { handle } = drag;
  const { left, top, right, bottom } = drag.frame;
  const limit = maxCoordinate + 512;
  const next = handle === 'move' ? { left: left + dx, top: top + dy, right: right + dx, bottom: bottom + dy } : {
    left: handle.includes('w') ? clamp(left + dx, 0, right - 160) : left,
    top: handle.includes('n') ? clamp(top + dy, 0, bottom - 100) : top,
    right: handle.includes('e') ? clamp(right + dx, left + 160, limit) : right,
    bottom: handle.includes('s') ? clamp(bottom + dy, top + 100, limit) : bottom,
  };
  drag.draft.frame = makeArrangementFrame(next);
  syncArrangementFrameFields();
  updateGroupArrangement();
});

arrangementBox.addEventListener('lostpointercapture', () => { arrangementFrameDrag = null; });

async function applyGroupArrangement() {
  const draft = groupArrangement;
  if (!draft || draft.blocked || canvasMovePending) return;
  if (draft.signature !== arrangementSignature()) {
    closeGroupArrangement();
    notify(t('Схема изменилась. Откройте предпросмотр заново.'));
    return;
  }
  const positions = draft.positions.flatMap((position) => {
    const { x, y } = nodeById(position.id);
    return x === position.x && y === position.y ? [] : [{ ...position, from: { x, y } }];
  });
  closeGroupArrangement();
  if (!positions.length) return;
  canvasMovePending = true;
  try {
    await change('/api/nodes/positions', 'PATCH', { positions });
    devices.querySelector(`[data-card="${selected?.id}"]`)?.scrollIntoView({ block: 'nearest', inline: 'nearest' });
  } catch {
    // The change handler already displays the server error.
  } finally {
    canvasMovePending = false;
  }
}

function hint() {
  $('#canvas-hint').textContent = groupArrangement ? t('Предпросмотр на схеме') : armed
    ? t('{0} → выберите второй порт. Esc — отмена.', portLabel(armed))
    : nodeSelection.size > 1
      ? t('Выделено устройств: {0}. Перетащите любое из них.', nodeSelection.size)
      : t('Выделяйте устройства рамкой или Ctrl+кликом. Для кабеля выберите два порта.');
}

const routerAccessLabels = { ssh: 'SSH', api: 'API (без TLS)', apiSsl: 'API-SSL' };

function copyableAccessField(key, label, action = 'copy-management') {
  const isPassword = key === 'password';
  const fieldLabel = isPassword ? t('Начальный пароль') : t('Адрес {0}', label);
  const copyLabel = isPassword ? t('Копировать пароль') : t('Копировать адрес {0}', label);
  return `<div class="access-item">
    <label for="access-${key}">${escapeText(label)}</label>
    <div class="access-field">
      <input id="access-${key}" aria-label="${fieldLabel}" readonly spellcheck="false" autocomplete="off">
      <button type="button" class="button light copy-icon" data-action="${action}"
              aria-label="${copyLabel}" title="${copyLabel}">${icon('copy')}</button>
    </div>
  </div>`;
}

function renderDetails() {
  const root = $('#details');
  const node = selected?.type === 'node' && nodeById(selected.id);
  const link = selected?.type === 'link' && lab.links.find((entry) => entry.id === selected.id);
  $('#inspector > h2').textContent = t(groupArrangement ? 'Расстановка группы' : 'Свойства');
  if (groupArrangement) {
    renderGroupArrangement(root);
    return;
  }
  const site = selected?.type === 'site' && siteById(selected.id);
  if (site) {
    const members = lab.nodes.filter(node => withinSite(node.site, site.id));
    const ids = new Set(members.map(node => node.id));
    const external = lab.links.filter(link => ids.has(link.a[0]) !== ids.has(link.b[0]));
    root.innerHTML = `<div class="details-banner"><span class="detail-icon">${icon('network')}</span><div><h3>${escapeText(site.name)}</h3>
      <p>${t('Площадка')} · ${t('Устройств: {0}', members.length)}</p></div></div>
      <div class="site-detail-actions">${activeSiteId !== site.id ? `<button type="button" class="button primary" data-action="open-site">${t('Открыть подкарту')}</button>` : ''}
      <button type="button" class="button light" data-action="edit-site">${t('Редактировать площадку')}</button>
      <button type="button" class="button light" data-action="add-child-site">${t('Добавить вложенную площадку')}</button>
      <button type="button" class="button light" data-action="fold-site">${t(site.collapsed ? 'Развернуть площадку' : 'Свернуть площадку')}</button></div>
      ${external.length ? `<div class="detail-section"><h4>${t('Внешние связи')}</h4><ul class="site-links-list">${external.map(link =>
        `<li><button type="button" class="button light" data-inspect-link="${link.id}">${escapeText(portLabel(ids.has(link.a[0]) ? link.a : link.b))}
          <span>↔ ${escapeText(portLabel(ids.has(link.a[0]) ? link.b : link.a))}</span><small>${escapeText(linkStatus(link))}</small></button></li>`).join('')}</ul></div>` : ''}
      <div class="detail-section"><button type="button" class="button destructive" data-action="delete-site">${t('Удалить площадку')}</button></div>`;
    return;
  }
  if (!node && !link) {
    root.innerHTML = `<p class="inspect-empty">${t('Выберите устройство или кабель на схеме.')}</p>`;
    return;
  }
  if (link) {
    root.innerHTML = `<div class="details-banner"><span class="detail-icon">${icon('link')}</span>
      <div><h3>${t('Соединение')}</h3><p>${linkStatus(link)}</p></div></div>
      <ul class="port-list"><li>${portLabel(link.a)}</li><li>${portLabel(link.b)}</li></ul>
      <div class="detail-section">
        <button class="button ${link.enabled === false ? 'primary' : 'light'}" data-action="link-state">
          ${icon(link.enabled === false ? 'play' : 'stop')}${t(link.enabled === false ? 'Включить кабель' : 'Отключить кабель')}
        </button>
        <button class="button light" data-action="link-profile">${t('Параметры кабеля')}</button>
        <button class="button light" data-action="vlan-path">${t('Проверка пути VLAN')}</button>
      </div>
      <div class="detail-section" id="link-capture">
        <h4>${t('Захват PCAP')}</h4>
        <p data-capture-count></p>
        <p data-capture-limit hidden>${t('Захват остановлен по лимиту. Скачайте или очистите его.')}</p>
        <div class="capture-actions">
          <button class="button light" data-action="capture-toggle"></button>
          <a class="button light" href="/api/links/${link.id}/capture" download>${icon('download')}${t('Скачать PCAP')}</a>
          <button class="button light" data-action="capture-clear">${t('Очистить захват')}</button>
        </div>
      </div>
      <div class="detail-section"><button class="button delete-action" data-action="unlink">${icon('trash')}${t('Удалить кабель')}</button></div>`;
    renderLinkCapture(link.id);
    return;
  }
  const canStart = canStartNode(node);
  const running = node.status === 'running';
  const ports = node.ports.map((port) => {
    const endpoint = [node.id, port];
    const cable = linkAt(endpoint);
    return `<li><code>ether${port}</code>${cable
      ? `<a href="#cable-${cable.id}" data-inspect-link="${cable.id}">${portLabel(farPort(cable, endpoint))}</a>`
      : `<span>${t('Свободен')}</span>`}</li>`;
  });
  const kind = kindOf(node);
  if (kind === 'pc' || kind === 'linux') {
    const linux = kind === 'linux';
    root.innerHTML = `<div class="details-banner"><span class="detail-icon ${kind}" ${roleAccent(roleOf(node))}>${icon(kind)}</span>
      <div><h3>${node.name}</h3><p class="device-comment">${escapeText(subtitleOf(node))}</p></div></div>
      <div class="details-status"><i class="status-dot ${node.status}"></i>${labels[node.status]}</div>
      <p class="startup-phase" hidden></p>
      <button class="button details-action ${canStart ? 'confirm' : 'light'}" data-action="${canStart ? 'start' : 'stop'}"
        ${node.status === 'stopping' ? 'disabled' : ''}>${icon(canStart ? 'play' : 'stop')}${canStart ? t('Запустить') : t('Остановить')}</button>
      <button class="button light details-action" data-action="${linux ? 'console' : 'pc-terminal'}" ${running ? '' : 'disabled'}>${icon('terminal')}${t('Терминал')}</button>
      <div class="detail-section"><h4>${t('Сеть')}</h4><ul class="port-list">${ports.join('')}</ul>
        ${linux ? `<p>${t('Настройки интерфейса доступны в Debian.')}</p>` : `<p class="pc-address"></p>
        <button class="button light details-action" data-action="pc-network" ${canStart ? '' : 'disabled'}>${t('Настроить IPv4')}</button>`}</div>
      <div class="detail-section"><button class="button delete-action" data-action="delete" ${canStart ? '' : 'disabled'}>${icon('trash')}${t('Удалить устройство')}</button></div>`;
    const phase = root.querySelector('.startup-phase');
    phase.hidden = !node.phase && !node.error;
    phase.textContent = localizeDiagnostic(node.phase || node.error || '');
    phase.classList.toggle('failure', !!node.error);
    if (!linux) root.querySelector('.pc-address').textContent = node.network?.mode === 'static' ? node.network.address : t('IPv4 по DHCP');
    return;
  }
  if (kind !== 'router') {
    root.innerHTML = `<div class="details-banner"><span class="detail-icon ${kind}" ${roleAccent(roleOf(node))}>${icon(kind)}</span>
      <div><h3>${node.name}</h3><p class="device-comment">${escapeText(subtitleOf(node))}</p></div></div>
      <div class="details-status"><i class="status-dot ${node.status}"></i>${kind === 'physical' ? t('Внешнее устройство') : running ? t('Доступен') : labels[node.status]}</div>
      ${kind === 'nat' ? `<div class="detail-section"><h4>${t('Доступ через NAT')}</h4>
        <p>${t(node.nat?.mode === 'unrestricted' ? 'Без ограничений' : 'Только интернет')}</p>
        <ul class="port-list"><li>${t('Исходящий интерфейс Debian')} <code>${escapeText(node.natInterface || node.nat?.interface || '—')}</code></li>
        <li>${t('Подсеть DHCP')} <code>${node.subnet}</code></li><li>${t('Шлюз')} <code>${node.gateway}</code></li></ul>
        <button class="button light details-action" data-action="nat">${t('Настроить NAT')}</button></div>` : ''}
      <div class="detail-section"><h4>${t('Интерфейсы')}</h4><ul class="port-list">${ports.join('')}</ul>
      ${kind === 'switch' ? `<button class="button light details-action" data-action="ports">${t('Настроить порты')}</button>` : ''}</div>
      ${['switch', 'physical'].includes(kind) ? `<div class="detail-section">
        <h4>${t(kind === 'switch' ? 'Аплинк к физической сети' : 'IP управления')}</h4>
        <p><code>${escapeText((kind === 'switch' ? node.uplink : node.address) || '—')}</code></p>
        <button class="button light details-action" data-action="external">${t('Параметры')}</button></div>` : ''}
      <div class="detail-section"><button class="button delete-action" data-action="delete">${icon('trash')}${t('Удалить устройство')}</button></div>`;
    if (node.error) {
      const error = document.createElement('p');
      error.className = 'failure';
      error.textContent = localizeDiagnostic(node.error);
      root.querySelector('.details-status').after(error);
    }
    return;
  }
  const webfig = running ? ['http', 'https'].map((protocol) => {
    if (!node.ready.includes(protocol)) return `<button class="button light" disabled>${protocol.toUpperCase()}</button>`;
    const url = new URL(location.href);
    url.protocol = protocol + ':';
    url.port = node[protocol];
    url.pathname = '/';
    url.search = '';
    url.hash = '';
    return `<a class="button light" href="${url.origin}/" target="_blank" rel="noopener noreferrer">${protocol.toUpperCase()}${icon('external')}</a>`;
  }).join('') : '';
  const accelerator = ['KVM', 'TCG'].includes(node.acceleration) ? ` · ${node.acceleration}` : '';
  const profile = chrProfileOf(node);
  const credentials = shownCredentials?.id === node.id ? shownCredentials : null;
  const remoteAccess = node.remoteManagement ? Object.entries(routerAccessLabels).map(([protocol, label]) =>
    copyableAccessField(protocol, t(label))).join('') + `<button class="button light details-action" data-action="diagnostics"
      ${node.ready.includes('ssh') ? '' : `disabled title="${t('SSH ещё не отвечает')}"`}>
      ${icon('terminal')}${t('SSH-диагностика')}</button>` : '';
  root.innerHTML = `<div class="details-banner">
    <span class="detail-icon" ${roleAccent(roleOf(node))}>${icon('router')}</span>
    <div><h3>${node.name}</h3><p class="device-comment">${escapeText(subtitleOf(node))}</p></div>
    </div>
    ${profile ? `<p class="form-note" data-chr-profile>${escapeText(chrProfileLabel(profile))}
      ${profile.physical_ports ? `<br>${escapeText(chrProfileHardware(profile))}` : ''}</p>` : ''}
    <div class="details-status"><i class="status-dot ${node.status}"></i>${labels[node.status]}</div>
    ${node.routeros_version ? `<p class="form-note" data-chr-version="image">${t('Образ RouterOS')} <code>${escapeText(node.routeros_version)}</code>
      <button class="button light" data-action="image" ${canStart ? '' : 'disabled'}>${t('Заменить образ…')}</button></p>` : ''}
    <p class="form-note" data-chr-version="installed">${t('Установленная RouterOS')} ${node.installed_routeros_version
      ? `<code>${escapeText(node.installed_routeros_version)}</code>` : `<span>${t('Не определена')}</span>`}</p>
    ${node.phase ? '<p class="startup-phase"></p>' : ''}
    <button class="button details-action ${canStart ? 'confirm' : 'light'}" data-action="${canStart ? 'start' : 'stop'}"
            ${node.status === 'stopping' ? 'disabled' : ''}>${icon(canStart ? 'play' : 'stop')}${canStart ? t('Запустить') : t('Остановить')}</button>
    <button class="button light details-action console-button" data-action="console" ${node.console ? '' : 'disabled'}>
      ${icon('terminal')}${t('Консоль QEMU')}
    </button>
    <div class="detail-section">
      <h4>${t('Ресурсы CHR')}</h4>
      <p>${t('{0} МиБ RAM · {1} vCPU', node.memory_mib ?? 256, node.vcpus ?? 1)}${accelerator}</p>
      <button class="button light details-action" data-action="resources" ${canStart ? '' : 'disabled'}>${t('Настроить RAM и vCPU')}</button>
    </div>
    <div class="detail-section">
      <h4>${t('Доступ к устройству')}</h4>
      ${running ? `<div class="web-actions">${webfig}</div>
        <button class="password-button" data-action="credentials">${credentials ? t('Скрыть пароль') : t('Показать пароль')}</button>
        ${credentials ? copyableAccessField('password', t('Логин: {0} · начальный пароль', credentials.username), 'copy-password') : ''}
        ${copyableAccessField('winbox', 'WinBox', 'copy-winbox')}${remoteAccess}` : `<p>${t('WebFig и WinBox доступны после запуска.')}</p>`}
      ${node.managementError ? '<p class="management-message"></p>' : ''}
      ${node.remoteManagementError ? '<p class="remote-management-message"></p>' : ''}
    </div>
    <div class="detail-section"><h4>${t('Интерфейсы')}</h4><ul class="port-list">${ports.join('')}</ul>
      <button class="button light details-action" data-action="ports" ${canStart ? '' : 'disabled'}>${t('Настроить порты')}</button>
    </div>
    <div class="detail-section">
      <button class="button light details-action" data-action="script">${t('Скрипт запуска')}</button>
      <button class="button light details-action device-packages-button" data-action="rsc">${t('Адаптировать экспорт .rsc')}</button>
      ${node.routeros_version?.startsWith('6.') ? '' : `<button class="button light details-action device-packages-button" data-action="packages">${icon('archive')}${t('Пакеты RouterOS')}</button>`}
      ${node.scriptError ? '<p class="script-message"></p>' : ''}
    </div>
    <div class="detail-section">
      <button class="button delete-action" data-action="delete" ${canStart ? '' : 'disabled'}>${icon('trash')}${t('Удалить устройство')}</button>
    </div>`;
  if (running) {
    for (const [protocol, port] of Object.entries({ winbox: node.winbox, ...node.remoteManagement })) {
      const field = root.querySelector(`#access-${protocol}`);
      if (field) field.value = `${location.hostname}:${port}`;
    }
    if (credentials) root.querySelector('#access-password').value = credentials.password;
  }
  if (node.phase) root.querySelector('.startup-phase').textContent = localizeDiagnostic(node.phase);
  if (node.managementError) root.querySelector('.management-message').textContent = localizeDiagnostic(node.managementError);
  if (node.remoteManagementError) root.querySelector('.remote-management-message').textContent = t(node.remoteManagementError);
  if (node.scriptError) root.querySelector('.script-message').textContent = [localizeDiagnostic(node.scriptError),
    node.scriptReport?.remainingFromLine ? t('Команды со строки {0} не выполнялись.', node.scriptReport.remainingFromLine) : '']
    .filter(Boolean).join(' ');
  if (node.status === 'error') {
    const error = document.createElement('pre');
    error.className = 'failure';
    error.textContent = localizeDiagnostic(node.error);
    root.querySelector('.details-action').after(error);
  }
}

function selectedRoleTargets() {
  const targets = [...nodeSelection].map(nodeById).filter(Boolean);
  return targets.length > 1 ? targets : [];
}

const roleWorkspace = $('#role-workspace');
const roleWorkspaceButton = $('#topology-roles');
const roleWorkspaceList = $('#role-workspace-list');
const roleWorkspaceHandle = $('#role-workspace-handle');
const roleWorkspaceEdit = $('#role-workspace-edit');
const roleWorkspaceDelete = $('#role-workspace-delete');
const roleWorkspacePick = $('#role-workspace-pick');
const roleMapReview = $('#role-map-review');
const roleMapApply = $('#role-map-apply');
const roleMapCancel = $('#role-map-cancel');
const roleEditorDialog = $('#role-editor-dialog');
const roleEditor = $('#role-editor');
const roleNameInput = $('#role-name-input');
const roleHexInput = $('#role-hex-input');
const roleEditorError = $('#role-editor-error');
const rolePalette = $('#role-palette');
const rolePaletteToggle = $('#role-palette-toggle');
const roleColorPlane = $('#role-color-plane');
const roleHue = $('#role-hue');
const roleDeleteDialog = $('#role-delete-dialog');
const roleDeleteConfirm = $('#role-delete-confirm');
const roleDeleteCancel = $('#role-delete-cancel');
const roleDeleteError = $('#role-delete-error');
let roleWorkspaceMove = null;
let rolePalettePoint;
let rolePaletteHover = null;
let roleDeletion = null;

$('#role-presets').innerHTML = rolePresets.map((color) => `<button type="button" class="role-swatch"
  data-role-preset="${color}" aria-label="${color}" title="${color}" style="--role-color:${color}"></button>`).join('');

function renderRoleWorkspace() {
  if (roleWorkspace.hidden) return;
  if (roleChoice === null || roleChoice && !roleById(roleChoice)) roleChoice = lab.roles[0]?.id ?? '';
  const session = roleMapAssignment;
  roleWorkspaceList.hidden = Boolean(session);
  $('#role-workspace-actions').hidden = Boolean(session);
  roleMapReview.hidden = !session;
  $('#role-workspace-close').disabled = Boolean(session?.busy);
  if (!session) {
    const devicesByRole = new Map([['', []], ...lab.roles.map((role) => [role.id, []])]);
    for (const node of lab.nodes) devicesByRole.get(roleOf(node)?.id ?? '').push(node.name);
    const markup = [...lab.roles, null].map((role) => {
      const id = role?.id ?? '';
      const names = devicesByRole.get(id);
      return `<button type="button" class="role-option" data-role-choice="${id}" ${roleAccent(role)}>
        <span class="role-option-color" aria-hidden="true"></span>
        <span class="role-option-text"><strong>${escapeText(role ? roleLabel(role) : t('Без роли'))}</strong>
          ${names.length ? `<span>${escapeText(names.join(', '))}</span>` : ''}</span>
        <span class="count" title="${t('Устройств: {0}', names.length)}">${names.length}</span>
      </button>`;
    }).join('');
    if (roleWorkspaceList.dataset.markup !== markup) {
      const focused = roleWorkspaceList.contains(document.activeElement) ? document.activeElement.dataset.roleChoice : undefined;
      roleWorkspaceList.innerHTML = markup;
      roleWorkspaceList.dataset.markup = markup;
      if (focused !== undefined) roleWorkspaceList.querySelector(`[data-role-choice="${focused}"]`)?.focus({ preventScroll: true });
    }
    for (const option of roleWorkspaceList.querySelectorAll('[data-role-choice]')) {
      option.setAttribute('aria-pressed', String(roleChoice === option.dataset.roleChoice));
    }
    roleWorkspaceEdit.disabled = roleChoice === '';
    roleWorkspaceDelete.disabled = roleChoice === '';
    roleWorkspacePick.disabled = !lab.nodes.some((node) => (roleOf(node)?.id ?? '') !== roleChoice);
    return;
  }
  const names = [...session.ids].map((id) => nodeById(id)?.name).filter(Boolean);
  const target = $('#role-map-target');
  const role = roleById(session.role);
  target.textContent = role ? roleLabel(role) : t('Без роли');
  target.style.setProperty('--role-color', role?.color ?? '#8797a4');
  $('#role-map-count').textContent = t('К применению: {0}', names.length);
  $('#role-map-devices').textContent = names.join(', ');
  const error = $('#role-map-error');
  error.textContent = session.error;
  error.hidden = !session.error;
  roleMapApply.disabled = !names.length || !role && Boolean(session.role) || session.busy;
  roleMapCancel.disabled = session.busy;
}

function openRoleWorkspace() {
  roleWorkspace.hidden = false;
  roleWorkspaceButton.setAttribute('aria-expanded', 'true');
  renderRoleWorkspace();
}

function finishRoleMapAssignment() {
  roleMapAssignment = null;
  viewport.classList.remove('role-map-choosing');
  renderRoleWorkspace();
  renderCanvas();
}

function closeRoleWorkspace(restoreFocus = true) {
  if (roleMapAssignment?.busy) return;
  roleWorkspace.hidden = true;
  roleWorkspaceButton.setAttribute('aria-expanded', 'false');
  if (roleMapAssignment) finishRoleMapAssignment();
  if (restoreFocus) roleWorkspaceButton.focus();
}

function toggleRoleTarget(card) {
  const session = roleMapAssignment;
  if (session.busy) return;
  const id = Number(card.dataset.card);
  const node = nodeById(id);
  if (!node) return;
  if (!session.ids.delete(id) && (roleOf(node)?.id ?? '') !== session.role) session.ids.add(id);
  session.error = '';
  renderRoleWorkspace();
  renderCanvas();
  devices.querySelector(`[data-card="${id}"] .card-head`)?.focus({ preventScroll: true });
}

roleWorkspaceButton.addEventListener('click', () => {
  if (rscPicking) return;
  if (roleWorkspace.hidden) {
    openRoleWorkspace();
    roleWorkspaceList.querySelector('[aria-pressed=true]')?.focus();
  } else closeRoleWorkspace();
});
$('#role-workspace-close').addEventListener('click', () => closeRoleWorkspace());
roleWorkspaceList.addEventListener('click', (event) => {
  const choice = event.target.closest('[data-role-choice]');
  if (!choice) return;
  roleChoice = choice.dataset.roleChoice;
  renderRoleWorkspace();
});
roleWorkspaceList.addEventListener('dblclick', (event) => {
  const choice = event.target.closest('[data-role-choice]');
  const role = roleById(choice?.dataset.roleChoice);
  if (role) openRoleEditor(role, choice);
});

function renderRoleDeletion() {
  if (!roleDeletion || roleDeletion.busy) return;
  const { id } = roleDeletion;
  const role = roleById(id);
  const targets = lab.nodes.filter((node) => roleOf(node)?.id === id);
  roleDeletion.role = role;
  roleDeletion.targets = targets.map(({ id, name }) => ({ id, name }));
  const name = $('#role-delete-name');
  name.textContent = role ? roleLabel(role) : '';
  name.hidden = !role;
  if (role) name.style.setProperty('--role-color', role.color);
  const note = $('#role-delete-note');
  note.textContent = t(!role ? 'Роль не найдена' : targets.length ? 'Роль будет снята со следующих устройств.' : 'Роль не назначена устройствам.');
  const list = $('#role-delete-devices');
  list.hidden = !targets.length;
  const markup = targets.map((node) => `<li>${escapeText(node.name)} <span>· ${escapeText(kinds[kindOf(node)].label)}</span></li>`).join('');
  if (list.innerHTML !== markup) list.innerHTML = markup;
  roleDeleteConfirm.disabled = !role;
}

roleWorkspaceDelete.addEventListener('click', () => {
  if (!roleById(roleChoice) || roleMapAssignment || rscPicking || roleDeleteDialog.open) return;
  roleDeletion = { id: roleChoice, busy: false };
  roleDeleteError.hidden = true;
  renderRoleDeletion();
  roleDeleteDialog.showModal();
});
roleDeleteCancel.addEventListener('click', () => roleDeleteDialog.close());
roleDeleteDialog.addEventListener('cancel', (event) => {
  if (roleDeletion?.busy) event.preventDefault();
});
roleDeleteDialog.addEventListener('close', () => {
  roleDeletion = null;
  if (!roleWorkspaceDelete.disabled) roleWorkspaceDelete.focus();
  else roleWorkspaceList.querySelector('[aria-pressed=true]')?.focus();
});
$('#role-delete-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const session = roleDeletion;
  if (!session?.role || session.busy) return;
  session.busy = true;
  roleDeleteConfirm.disabled = true;
  roleDeleteCancel.disabled = true;
  roleDeleteError.hidden = true;
  try {
    await change(`/api/lab/roles/${session.id}`, 'DELETE', {
      expectedRole: session.role, expectedDevices: session.targets,
    }, false);
    roleDeleteDialog.close();
    notify(t('Роль «{0}» удалена.', roleLabel(session.role)));
  } catch (error) {
    roleDeleteError.textContent = error.message;
    roleDeleteError.hidden = false;
  } finally {
    session.busy = false;
    roleDeleteCancel.disabled = false;
    if (roleDeleteDialog.open) renderRoleDeletion();
  }
});

roleWorkspacePick.addEventListener('click', () => {
  if (rscPicking) return;
  if (gesture) cancelCanvasGesture();
  groupArrangement = null;
  armed = null;
  lastCardClick = null;
  closeNodeMenu();
  roleMapAssignment = { role: roleChoice, ids: new Set(), busy: false, error: '' };
  viewport.classList.add('role-map-choosing');
  render();
  roleMapCancel.focus();
});
roleMapCancel.addEventListener('click', () => {
  finishRoleMapAssignment();
  roleWorkspacePick.focus();
});
roleMapApply.addEventListener('click', async () => {
  const session = roleMapAssignment;
  if (!session || roleMapApply.disabled) return;
  const ids = [...session.ids].filter((id) => nodeById(id));
  session.busy = true;
  session.error = '';
  renderRoleWorkspace();
  try {
    await change('/api/nodes/role', 'PATCH', { ids, role: session.role }, false);
    finishRoleMapAssignment();
    roleWorkspaceList.querySelector('[aria-pressed=true]')?.focus();
    notify(t('Обновлены роли устройств: {0}', ids.length));
  } catch (error) {
    session.busy = false;
    session.error = error.message;
    renderRoleWorkspace();
  }
});

roleWorkspaceHandle.addEventListener('pointerdown', (event) => {
  if (event.button !== 0 || roleWorkspaceMove || event.target.closest('button')) return;
  event.preventDefault();
  const { left, top } = roleWorkspace.getBoundingClientRect();
  roleWorkspaceMove = { id: event.pointerId, x: event.clientX - left, y: event.clientY - top };
  roleWorkspaceHandle.setPointerCapture(event.pointerId);
  roleWorkspaceHandle.classList.add('moving');
});
roleWorkspaceHandle.addEventListener('pointermove', (event) => {
  if (roleWorkspaceMove?.id !== event.pointerId) return;
  const map = roleWorkspace.offsetParent.getBoundingClientRect();
  const x = clamp(event.clientX - roleWorkspaceMove.x - map.left, 0, Math.max(0, map.width - roleWorkspace.offsetWidth));
  const y = clamp(event.clientY - roleWorkspaceMove.y - map.top, 0, Math.max(0, map.height - roleWorkspace.offsetHeight));
  roleWorkspace.style.setProperty('--role-workspace-x', `${100 * x / map.width}%`);
  roleWorkspace.style.setProperty('--role-workspace-y', `${100 * y / map.height}%`);
});
roleWorkspaceHandle.addEventListener('lostpointercapture', () => {
  roleWorkspaceMove = null;
  roleWorkspaceHandle.classList.remove('moving');
});

function syncRolePreview() {
  const color = roleHexInput.value;
  const preview = $('#role-editor-preview');
  preview.textContent = roleNameInput.value.trim() || t('Название роли');
  if (validRoleColor(color)) preview.style.setProperty('--role-color', color);
  for (const preset of $('#role-presets').children) {
    preset.setAttribute('aria-pressed', String(preset.dataset.rolePreset === color.toLowerCase()));
  }
}

function roleColorToHsv(color) {
  const [red, green, blue] = color.slice(1).match(/../g).map((channel) => Number.parseInt(channel, 16) / 255);
  const value = Math.max(red, green, blue);
  const chroma = value - Math.min(red, green, blue);
  let sector = 0;
  if (chroma) {
    if (value === red) sector = (green - blue) / chroma;
    else if (value === green) sector = 2 + (blue - red) / chroma;
    else sector = 4 + (red - green) / chroma;
  }
  return { hue: (60 * sector + 360) % 360, saturation: value ? chroma / value : 0, value };
}

function roleColorToHex({ hue, saturation, value }) {
  const channels = [5, 3, 1].map((offset) => {
    const sector = (offset + hue / 60) % 6;
    const intensity = value * (1 - saturation * clamp(Math.min(sector, 4 - sector), 0, 1));
    return Math.round(255 * intensity).toString(16).padStart(2, '0');
  });
  return '#' + channels.join('');
}

function renderRolePalette(point) {
  const color = roleColorToHex(point);
  roleColorPlane.style.setProperty('--role-hue', point.hue);
  const cursor = $('#role-color-cursor');
  cursor.style.left = `${100 * point.saturation}%`;
  cursor.style.top = `${100 * (1 - point.value)}%`;
  $('#role-palette-hex').value = color;
  $('#role-editor-preview').style.setProperty('--role-color', color);
}

function resetRolePalettePoint() {
  const color = validRoleColor(roleHexInput.value) ? roleHexInput.value : '#087b6d';
  rolePalettePoint = roleColorToHsv(color);
  rolePaletteHover = null;
  roleHue.value = rolePalettePoint.hue;
  renderRolePalette(rolePalettePoint);
}

function setRolePaletteOpen(open) {
  rolePalette.hidden = !open;
  rolePaletteToggle.setAttribute('aria-expanded', String(open));
  if (open) resetRolePalettePoint();
  else syncRolePreview();
}

function palettePointAt(pointer) {
  const rect = roleColorPlane.getBoundingClientRect();
  return { hue: rolePalettePoint.hue, saturation: clamp((pointer.clientX - rect.left) / rect.width, 0, 1),
    value: clamp(1 - (pointer.clientY - rect.top) / rect.height, 0, 1) };
}

function chooseRolePaletteColor(point) {
  roleHexInput.value = roleColorToHex(point);
  setRolePaletteOpen(false);
  rolePaletteToggle.focus();
}

rolePaletteToggle.addEventListener('click', () => setRolePaletteOpen(rolePalette.hidden));
roleHue.addEventListener('input', () => {
  rolePalettePoint.hue = Number(roleHue.value);
  renderRolePalette(rolePalettePoint);
});
roleColorPlane.addEventListener('pointermove', (event) => {
  if (roleDraft?.busy) return;
  rolePaletteHover = palettePointAt(event);
  renderRolePalette(rolePaletteHover);
});
roleColorPlane.addEventListener('pointerleave', () => {
  rolePaletteHover = null;
  if (rolePalette.hidden) return;
  renderRolePalette(rolePalettePoint);
});
roleColorPlane.addEventListener('click', (event) => {
  if (!roleDraft?.busy) chooseRolePaletteColor(rolePaletteHover ?? palettePointAt(event));
});
roleColorPlane.addEventListener('keydown', (event) => {
  if (roleDraft?.busy) return;
  const directions = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] };
  if (event.key === 'Enter' || event.key === ' ') {
    event.preventDefault();
    chooseRolePaletteColor(rolePalettePoint);
  } else if (Object.hasOwn(directions, event.key)) {
    event.preventDefault();
    const [horizontal, vertical] = directions[event.key];
    const step = event.shiftKey ? .1 : .02;
    rolePalettePoint.saturation = clamp(rolePalettePoint.saturation + horizontal * step, 0, 1);
    rolePalettePoint.value = clamp(rolePalettePoint.value + vertical * step, 0, 1);
    renderRolePalette(rolePalettePoint);
  }
});

function openRoleEditor(role, opener) {
  if (roleEditorDialog.open || roleMapAssignment || rscPicking) return;
  roleDraft = { original: role, busy: false, opener };
  $('#role-editor-title').textContent = t(role ? 'Цвет и название' : 'Добавить роль');
  roleNameInput.value = role ? roleLabel(role) : '';
  roleHexInput.value = role?.color ?? rolePresets[lab.roles.length % rolePresets.length];
  roleEditorError.hidden = true;
  setRolePaletteOpen(false);
  roleEditorDialog.showModal();
  roleNameInput.select();
}

$('#role-workspace-add').addEventListener('click', (event) => openRoleEditor(null, event.currentTarget));
roleWorkspaceEdit.addEventListener('click', () => openRoleEditor(roleById(roleChoice), roleWorkspaceEdit));
$('#role-legend').addEventListener('click', (event) => {
  const edit = event.target.closest('[data-edit-role]');
  if (!edit || roleMapAssignment || rscPicking) return;
  roleChoice = edit.dataset.editRole;
  openRoleWorkspace();
  openRoleEditor(roleById(roleChoice), roleWorkspaceEdit);
});

roleEditor.addEventListener('input', (event) => {
  if (event.target !== roleNameInput && event.target !== roleHexInput) return;
  syncRolePreview();
  if (event.target === roleHexInput && !rolePalette.hidden && validRoleColor(roleHexInput.value)) resetRolePalettePoint();
});
$('#role-presets').addEventListener('click', (event) => {
  const preset = event.target.closest('[data-role-preset]');
  if (!preset) return;
  roleHexInput.value = preset.dataset.rolePreset;
  setRolePaletteOpen(false);
});
function cancelRolePalette() {
  setRolePaletteOpen(false);
  rolePaletteToggle.focus();
}

$('#role-editor-cancel').addEventListener('click', () => {
  if (roleDraft?.busy) return;
  if (rolePalette.hidden) roleEditorDialog.close();
  else cancelRolePalette();
});
roleEditorDialog.addEventListener('cancel', (event) => {
  if (roleDraft?.busy) event.preventDefault();
  else if (!rolePalette.hidden) {
    event.preventDefault();
    cancelRolePalette();
  }
});
roleEditorDialog.addEventListener('close', () => {
  roleDraft?.opener.focus();
  roleDraft = null;
});
roleEditor.addEventListener('submit', async (event) => {
  event.preventDefault();
  if (!roleDraft || roleDraft.busy) return;
  const draft = roleDraft;
  const oldRole = draft.original;
  const name = oldRole && roleNameInput.value === roleLabel(oldRole) ? oldRole.name : roleNameInput.value;
  const color = roleHexInput.value;
  draft.busy = true;
  roleEditorError.hidden = true;
  for (const control of roleEditor.elements) control.disabled = true;
  try {
    const previousIds = new Set(lab.roles.map(({ id }) => id));
    const snapshot = await change(oldRole ? `/api/lab/roles/${oldRole.id}` : '/api/lab/roles',
      oldRole ? 'PATCH' : 'POST', { name, color }, false);
    roleChoice = oldRole?.id ?? snapshot.roles.find(({ id }) => !previousIds.has(id))?.id ?? null;
    renderRoleWorkspace();
    roleEditorDialog.close();
  } catch (error) {
    roleEditorError.textContent = error.message;
    roleEditorError.hidden = false;
  } finally {
    draft.busy = false;
    for (const control of roleEditor.elements) control.disabled = false;
  }
});

const roleAssignment = $('#role-assignment');
const roleAssignmentSelect = $('#role-assignment-select');
const roleAssignmentSubmit = $('#role-assignment-submit');
const roleAssignmentCancel = $('#role-assignment-cancel');
let roleAssignmentIds = [];

function openRoleAssignment(preferred) {
  const targets = selectedRoleTargets();
  if (!targets.length || roleAssignment.open) return;
  roleAssignmentIds = targets.map((node) => node.id);
  $('#role-assignment-devices').textContent = targets.map((node) => node.name).join(', ');
  $('#role-assignment-error').hidden = true;
  fillRoleSelect(roleAssignmentSelect, preferred, !preferred);
  roleAssignmentSubmit.disabled = roleAssignmentSelect.value === '-';
  roleAssignment.showModal();
  roleAssignmentSelect.focus();
}

roleAssignmentSelect.addEventListener('change', () => { roleAssignmentSubmit.disabled = roleAssignmentSelect.value === '-'; });
roleAssignmentCancel.addEventListener('click', () => roleAssignment.close());
roleAssignment.addEventListener('cancel', (event) => {
  if (roleAssignmentSelect.disabled) event.preventDefault();
});
$('#role-assignment-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  if (roleAssignmentSubmit.disabled) return;
  const error = $('#role-assignment-error');
  error.hidden = true;
  roleAssignmentSubmit.disabled = true;
  roleAssignmentSelect.disabled = true;
  roleAssignmentCancel.disabled = true;
  try {
    await change('/api/nodes/role', 'PATCH', { ids: roleAssignmentIds, role: roleAssignmentSelect.value }, false);
    roleAssignment.close();
  } catch (failure) {
    error.textContent = failure.message;
    error.hidden = false;
  } finally {
    roleAssignmentSelect.disabled = false;
    roleAssignmentSubmit.disabled = false;
    roleAssignmentCancel.disabled = false;
  }
});

function canvasPoint(clientX, clientY) {
  const rect = world.getBoundingClientRect();
  return { x: (clientX - rect.left) / scale, y: (clientY - rect.top) / scale };
}

const maxCoordinate = 16384;
const clamp = (value, min, max) => Math.max(min, Math.min(max, value));
const coordinate = (value) => Math.round(clamp(value, 0, maxCoordinate));

function endpointOf(element) {
  const port = element?.closest('.port');
  return port ? [+port.dataset.id, +port.dataset.port] : null;
}

function connect(port) {
  if (!port) return;
  const existing = linkAt(port);
  if (existing && !armed) {
    select('link', existing.id);
    return;
  }
  if (existing) {
    notify(t('Этот порт уже подключён.'));
    return;
  }
  if (!armed || samePort(armed, port)) {
    armed = armed ? null : port;
    renderCanvas();
    const target = devices.querySelector(`.port[data-id="${port[0]}"][data-port="${port[1]}"]`);
    target?.focus({ preventScroll: true });
    return;
  }
  if (armed[0] === port[0]) {
    notify(t('Выберите порт другого устройства.'));
    return;
  }
  const a = armed;
  armed = null;
  renderCanvas();
  void change('/api/links', 'POST', { a, b: port }).then((snapshot) => {
    const link = snapshot.links.find((entry) => samePort(entry.a, a) && samePort(entry.b, port));
    if (link) select('link', link.id);
  }).catch(() => {});
}

viewport.addEventListener('pointerdown', (event) => {
  if (rscPicking || roleMapAssignment) return;
  if (event.target.closest('[data-free-ports], #map-site-frames button, .map-site-card [data-fold-site], .map-site-port')) return;
  if (event.button !== 0 || gesture || canvasMovePending) return;
  if (groupArrangement) return;
  const port = endpointOf(event.target);
  const card = event.target.closest('.card');
  const pointer = { pointerId: event.pointerId, startX: event.clientX, startY: event.clientY, moved: false };
  const proxyHeader = event.target.closest('.map-site-card header');
  if (proxyHeader) {
    const key = proxyHeader.closest('[data-map-proxy]').dataset.mapProxy;
    const proxy = mapProjection.proxies.find(entry => entry.key === key);
    if (!proxy) return;
    const points = proxy.remote ? [proxy] : [...lab.nodes.filter(node => withinSite(node.site, proxy.site)),
      ...sites().filter(site => withinSite(site.id, proxy.site)).map(site => site.position)];
    const limits = Object.fromEntries(['x', 'y'].map(axis => {
      const positions = points.map(point => point[axis]);
      const minimum = Math.min(...positions);
      return [axis, [Math.max(-proxy[axis], -minimum, proxy.remote ? -minimum : -minimum - mapProjection.offset[axis]),
        maxCoordinate - Math.max(...positions)]];
    }));
    gesture = { ...pointer, kind: 'map-proxy', key, site: proxy.site, remote: proxy.remote, siteView: activeSiteId,
      origin: { x: proxy.x, y: proxy.y }, start: canvasPoint(event.clientX, event.clientY),
      bounds: limits };
  } else if (port) {
    gesture = { ...pointer, kind: 'cable', port, hasCable: Boolean(linkAt(port)) };
  } else if (card) {
    const id = Number(card.dataset.card);
    if (event.ctrlKey || event.metaKey) {
      lastCardClick = null;
      toggleSelectedNode(id);
      return;
    }
    if (!nodeSelection.has(id)) select('node', id);
    else if (!selectionIs('node', id)) selectNodes(nodeSelection, id);
    const origins = mapProjection.nodes.filter(node => nodeSelection.has(node.id));
    gesture = { ...pointer, kind: 'move', id, origins, positions: new Map(),
      start: canvasPoint(event.clientX, event.clientY) };
  } else if (!event.target.closest('[data-link]') && event.pointerType !== 'touch') {
    const initial = event.ctrlKey || event.metaKey ? new Set(nodeSelection) : new Set();
    gesture = { ...pointer, kind: 'marquee', initial, selection: initial,
      start: canvasPoint(event.clientX, event.clientY) };
  } else {
    return;
  }
  viewport.setPointerCapture(event.pointerId);
});

function previewNodeMove(drag, point) {
  const xs = drag.origins.map((node) => node.x);
  const ys = drag.origins.map((node) => node.y);
  const dx = clamp(Math.round(point.x - drag.start.x), Math.max(0, -mapProjection.offset.x) - Math.min(...xs), maxCoordinate - Math.max(...xs));
  const dy = clamp(Math.round(point.y - drag.start.y), Math.max(0, -mapProjection.offset.y) - Math.min(...ys), maxCoordinate - Math.max(...ys));
  for (const node of drag.origins) {
    const position = { id: node.id, x: node.x + dx, y: node.y + dy };
    drag.positions.set(node.id, position);
    const card = devices.querySelector(`[data-card="${node.id}"]`);
    if (!card) continue;
    card.style.left = `${position.x + mapProjection.offset.x}px`;
    card.style.top = `${position.y + mapProjection.offset.y}px`;
    card.classList.add('moving');
  }
  refreshMapConnections();
}

function refreshMapConnections() {
  mapProjection = projectTopology();
  for (const button of devices.querySelectorAll('.port.wired')) {
    const end = endpointOf(button);
    button.dataset.side = portSide(end, farPort(linkAt(end), end));
  }
  renderMapSites();
  renderCables();
}

function previewMarquee(drag, point) {
  const width = world.offsetWidth, height = world.offsetHeight;
  const left = clamp(Math.min(drag.start.x, point.x), 0, width);
  const right = clamp(Math.max(drag.start.x, point.x), 0, width);
  const top = clamp(Math.min(drag.start.y, point.y), 0, height);
  const bottom = clamp(Math.max(drag.start.y, point.y), 0, height);
  selectionBox.style.left = `${left}px`;
  selectionBox.style.top = `${top}px`;
  selectionBox.style.width = `${right - left}px`;
  selectionBox.style.height = `${bottom - top}px`;
  selectionBox.hidden = false;
  const selection = new Set(drag.initial);
  for (const card of devices.children) {
    const node = nodeById(Number(card.dataset.card));
    const position = mapPosition(node);
    if (position.x < right && position.x + card.offsetWidth > left &&
        position.y < bottom && position.y + card.offsetHeight > top) {
      selection.add(node.id);
    }
    card.classList.toggle('selected', selection.has(node.id));
  }
  drag.selection = selection;
}

viewport.addEventListener('pointermove', (event) => {
  if (!gesture || event.pointerId !== gesture.pointerId) return;
  const dx = event.clientX - gesture.startX;
  const dy = event.clientY - gesture.startY;
  if (!gesture.moved && Math.abs(dx) + Math.abs(dy) < 5) return;
  gesture.moved = true;
  const point = canvasPoint(event.clientX, event.clientY);
  if (gesture.kind === 'map-proxy') {
    gesture.position = Object.fromEntries(['x', 'y'].map(axis => [axis, gesture.origin[axis] +
      clamp(Math.round(point[axis] - gesture.start[axis]), ...gesture.bounds[axis])]));
    refreshMapConnections();
  } else if (gesture.kind === 'move') {
    previewNodeMove(gesture, point);
  } else if (gesture.kind === 'marquee') {
    previewMarquee(gesture, point);
  } else if (!gesture.hasCable) {
    const from = anchor(gesture.port);
    point.direction = point.x > from.x ? -1 : 1;
    draft.setAttribute('d', curve(from, point));
    draft.removeAttribute('hidden');
  }
});

viewport.addEventListener('pointerup', (event) => {
  if (!gesture || event.pointerId !== gesture.pointerId) return;
  const complete = gesture;
  gesture = null;
  selectionBox.hidden = true;
  draft.setAttribute('hidden', '');
  if (complete.kind === 'map-proxy') {
    if (!complete.moved) {
      if (complete.remote) revealNodeOnMap(complete.remote);
      else openSiteMap(complete.site);
      return;
    }
    canvasMovePending = true;
    const path = complete.remote ? `/api/lab/sites/${complete.siteView}/portals/${complete.remote}` : `/api/lab/sites/${complete.site}/position`;
    const data = complete.remote ? complete.position
      : { x: complete.position.x - complete.origin.x, y: complete.position.y - complete.origin.y };
    void change(path, 'PATCH', data).catch(() => {}).finally(() => {
      canvasMovePending = false;
      renderCanvas();
    });
    return;
  }
  if (complete.kind === 'marquee') {
    lastCardClick = null;
    armed = null;
    selectNodes(complete.selection, selected?.id);
    return;
  }
  if (complete.kind === 'move') {
    if (complete.moved) {
      lastCardClick = null;
      const positions = [...complete.positions.values()];
      canvasMovePending = true;
      void change('/api/nodes/positions', 'PATCH', { positions }).catch(() => {}).finally(() => {
        canvasMovePending = false;
        renderCanvas();
      });
    } else {
      if (nodeSelection.size > 1) select('node', complete.id);
      const now = performance.now();
      if (lastCardClick?.id === complete.id && now - lastCardClick.time < 450) {
        lastCardClick = null;
        void openConsole(complete.id);
      } else {
        lastCardClick = { id: complete.id, time: now };
      }
    }
    return;
  }
  if (!complete.moved) {
    connect(complete.port);
  } else if (!complete.hasCable) {
    const target = endpointOf(document.elementFromPoint(event.clientX, event.clientY));
    if (target && !samePort(complete.port, target)) {
      armed = complete.port;
      connect(target);
      renderCanvas();
    }
  }
});

function cancelCanvasGesture() {
  const { pointerId } = gesture;
  gesture = null;
  if (viewport.hasPointerCapture(pointerId)) viewport.releasePointerCapture(pointerId);
  selectionBox.hidden = true;
  draft.setAttribute('hidden', '');
  renderCanvas();
}

viewport.addEventListener('pointercancel', (event) => {
  if (gesture?.pointerId === event.pointerId) cancelCanvasGesture();
});

function renderLinkCapture(id) {
  const root = $('#link-capture');
  if (!root) return;
  const capture = lab.captures?.[id];
  const toggle = root.querySelector('[data-action="capture-toggle"]');
  toggle.textContent = t(capture?.recording ? 'Остановить захват' : capture ? 'Продолжить захват' : 'Начать захват');
  toggle.disabled = Boolean(capture?.limited);
  root.querySelector('[data-capture-count]').textContent = t('Кадров: {0}', capture?.frames ?? 0);
  root.querySelector('[data-capture-limit]').hidden = !capture?.limited;
  root.querySelector('a').hidden = !capture;
  root.querySelector('[data-action="capture-clear"]').disabled = !capture || capture.recording;
}

viewport.addEventListener('click', (event) => {
  if (roleMapAssignment) {
    const card = event.target.closest('.card');
    if (card) toggleRoleTarget(card);
    return;
  }
  if (groupArrangement) return;
  const site = event.target.closest('[data-map-site]');
  if (site) { openSiteMap(site.dataset.mapSite); return; }
  const fold = event.target.closest('[data-fold-site]');
  if (fold) { foldSite(fold.dataset.foldSite); return; }
  const remote = event.target.closest('[data-map-remote]');
  if (remote) { revealNodeOnMap(Number(remote.dataset.mapRemote)); return; }
  const portToggle = event.target.closest('[data-free-ports]');
  if (portToggle) {
    const id = Number(portToggle.dataset.freePorts);
    if (!collapsedPorts.delete(id)) collapsedPorts.add(id);
    savePortView();
    renderCanvas();
    devices.querySelector(`[data-free-ports="${id}"]`)?.focus({ preventScroll: true });
    return;
  }
  const cable = event.target.closest('[data-link]');
  if (cable) select('link', cable.dataset.link);
  if (event.detail === 0) {
    const port = endpointOf(event.target);
    const head = event.target.closest('.card-head');
    if (port) connect(port);
    else if (head) {
      const id = Number(head.dataset.id);
      if (event.ctrlKey || event.metaKey) toggleSelectedNode(id);
      else select('node', id);
    }
  }
});

viewport.addEventListener('keydown', (event) => {
  if (groupArrangement || roleMapAssignment) return;
  const cable = event.target.closest('[data-link]');
  if (cable && ['Enter', ' '].includes(event.key)) {
    event.preventDefault();
    select('link', cable.dataset.link);
  }
});

function bindNodeMenu(root, key) {
  function open(event, fromKeyboard) {
    const target = event.target.closest(`[data-${key}]`);
    if (!target || gesture) return;
    event.preventDefault();
    if (root === viewport && roleMapAssignment) return;
    const anchor = fromKeyboard ? target.getBoundingClientRect() : null;
    const x = anchor ? anchor.left + 12 : event.clientX;
    const y = anchor ? Math.min(anchor.top + 26, anchor.bottom) : event.clientY;
    openNodeMenu(Number(target.dataset[key]), x, y, root);
  }
  root.addEventListener('contextmenu', (event) => open(event, false));
  root.addEventListener('keydown', (event) => {
    if (event.key === 'ContextMenu' || (event.shiftKey && event.key === 'F10')) open(event, true);
  });
}

bindNodeMenu(viewport, 'card');
bindNodeMenu(inventoryList, 'node');

function openNodeMenu(id, x, y, root) {
  if (!nodeById(id)) return;
  armed = null;
  lastCardClick = null;
  menuAnchor = { id, x, y, root };
  if (nodeSelection.has(id)) selectNodes(nodeSelection, id);
  else select('node', id);
}

function closeNodeMenu(restoreFocus = false) {
  if (!menuAnchor) return;
  const { id, root } = menuAnchor;
  menuAnchor = null;
  nodeMenu.hidePopover();
  if (restoreFocus) {
    const selector = root === inventoryList ? `[data-node="${id}"]` : `.card-head[data-id="${id}"]`;
    root.querySelector(selector)?.focus({ preventScroll: true });
  }
}

function groupNodeActions(nodes) {
  const stoppedCount = groupPowerTargets(nodes, 'start').length;
  const runningCount = groupPowerTargets(nodes, 'stop').length;
  return [
    ['start-selected', t('Запустить выделенные ({0})', stoppedCount), 'play', stoppedCount > 0],
    ['stop-selected', t('Остановить выделенные ({0})', runningCount), 'stop', runningCount > 0],
    ['assign-role', t('Назначить роль'), 'edit', true],
    ['arrange-selected', t('Расстановка выделенных…'), 'layout', !canvasMovePending],
    ['new-site', t('Создать площадку из выделения…'), 'network', nodes.some(node => !node.site || node.site === activeSiteId)],
    ['delete-selected', t('Удалить выделенные ({0})', nodes.length), 'trash', nodes.every(canDeleteNode)],
  ];
}

function singleNodeActions(node) {
  const kind = kindOf(node);
  const canStart = canStartNode(node);
  const running = node.status === 'running';
  return [
    ...(hasPowerControls(node) ? [
      ['start', t('Запустить'), 'play', canStart],
      ['stop', t('Остановить'), 'stop', canStopNode(node)],
    ] : []),
    ['name', t('Редактировать'), 'edit', true],
    ...(kind === 'router' ? [
      ['console', t('Консоль QEMU'), 'terminal', node.console],
      ['copy-winbox', t('Копировать адрес WinBox'), 'link', running],
      ['ports', t('Настроить порты'), 'network', canStart],
      ['resources', t('Настроить RAM и vCPU'), 'edit', canStart],
      ['script', t('Скрипт запуска'), 'edit', true],
    ] : []),
    ...(kind === 'switch' ? [['ports', t('Настроить порты'), 'network', true]] : []),
    ...(['switch', 'physical'].includes(kind) ? [['external', t('Параметры'), 'network', true]] : []),
    ...(kind === 'nat' ? [['nat', t('Настройки NAT'), 'network', true]] : []),
    ...(kind === 'pc' ? [
      ['pc-terminal', t('Терминал'), 'terminal', running],
      ['pc-network', t('Настроить IPv4'), 'network', canStart],
    ] : []),
    ...(kind === 'linux' ? [['console', t('Терминал'), 'terminal', node.console]] : []),
    ['delete', t('Удалить'), 'trash', canDeleteNode(node)],
  ];
}

function renderNodeMenu() {
  if (!menuAnchor) return;
  const node = nodeById(menuAnchor.id);
  if (!node) {
    closeNodeMenu();
    return;
  }
  const currentAction = nodeMenu.contains(document.activeElement) ? document.activeElement.dataset.action : null;
  const group = nodeSelection.size > 1;
  const nodes = lab.nodes.filter((device) => nodeSelection.has(device.id));
  const actions = group ? groupNodeActions(nodes) : singleNodeActions(node);
  const title = group ? t('Выделенные устройства ({0})', nodes.length) : node.name;
  nodeMenu.setAttribute('aria-label', group ? title : t('Действия устройства {0}', title));
  nodeMenu.innerHTML = `<div class="node-menu-title" aria-hidden="true">${title}</div>
    ${actions.map(([action, label, symbol, enabled]) => `<button type="button" role="menuitem" tabindex="-1"
      data-action="${action}" ${enabled ? '' : 'disabled'}>${icon(symbol)}${label}</button>`).join('')}`;
  if (!nodeMenu.matches(':popover-open')) nodeMenu.showPopover();
  const left = Math.max(8, Math.min(menuAnchor.x, document.documentElement.clientWidth - nodeMenu.offsetWidth - 8));
  const top = Math.max(8, Math.min(menuAnchor.y, document.documentElement.clientHeight - nodeMenu.offsetHeight - 8));
  nodeMenu.style.left = `${left}px`;
  nodeMenu.style.top = `${top}px`;
  const button = currentAction && nodeMenu.querySelector(`[data-action="${currentAction}"]:enabled`);
  (button || nodeMenu.querySelector('button:enabled'))?.focus({ preventScroll: true });
}

nodeMenu.addEventListener('click', (event) => {
  const button = event.target.closest('button:enabled');
  if (!button || !menuAnchor) return;
  const { id } = menuAnchor;
  const { action } = button.dataset;
  closeNodeMenu(true);
  if (action === 'arrange-selected') {
    openGroupArrangement();
    return;
  }
  if (action === 'new-site') { editSite(null, [...nodeSelection]); return; }
  if (action === 'assign-role') {
    openRoleAssignment();
    return;
  }
  if (action === 'start-selected' || action === 'stop-selected') {
    void change('/api/nodes/power', 'POST', { ids: [...nodeSelection], action: action.split('-')[0] }).catch(() => {});
    return;
  }
  if (action === 'delete-selected') {
    openRemoveDevices(lab.nodes.filter((node) => nodeSelection.has(node.id)));
    return;
  }
  void performDeviceAction(id, action);
});

nodeMenu.addEventListener('keydown', (event) => {
  const { key } = event;
  if (key === 'Escape' || key === 'Tab') {
    if (key === 'Escape') {
      event.preventDefault();
      event.stopPropagation();
    }
    closeNodeMenu(true);
    return;
  }
  if (!['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(key)) return;
  event.preventDefault();
  const buttons = [...nodeMenu.querySelectorAll('button:enabled')];
  const index = buttons.indexOf(document.activeElement);
  const delta = key === 'ArrowDown' ? 1 : -1;
  const next = key === 'Home' ? 0 : key === 'End' ? buttons.length - 1
    : (index + delta + buttons.length) % buttons.length;
  buttons[next]?.focus();
});

document.addEventListener('pointerdown', (event) => {
  if (!nodeMenu.contains(event.target)) closeNodeMenu();
});
document.addEventListener('scroll', (event) => {
  if (event.target !== nodeMenu) closeNodeMenu();
}, true);
window.addEventListener('resize', () => closeNodeMenu());

document.addEventListener('keydown', (event) => {
  if (event.defaultPrevented || event.key !== 'Escape') return;
  if (!roleWorkspace.hidden && !document.querySelector('dialog[open]')) {
    if (roleMapAssignment) {
      if (!roleMapAssignment.busy) roleMapCancel.click();
      return;
    }
    if (roleWorkspace.contains(event.target) || event.target === roleWorkspaceButton) {
      closeRoleWorkspace();
      return;
    }
  }
  if (groupArrangement && !document.querySelector('dialog[open]')) closeGroupArrangement();
  if (gesture) cancelCanvasGesture();
  if (armed) {
    armed = null;
    renderCanvas();
  }
});

inventoryList.addEventListener('click', async (event) => {
  const power = event.target.closest('[data-power-kind]:enabled');
  if (power) {
    const { powerKind: kind, powerAction: action } = power.dataset;
    const ids = groupPowerTargets(lab.nodes.filter((node) => kindOf(node) === kind), action).map((node) => node.id);
    if (!ids.length || pendingGroupPower.has(kind)) return;
    pendingGroupPower.add(kind);
    renderInventory();
    try {
      await change('/api/nodes/power', 'POST', { ids, action });
    } catch {
      // change() displays the error.
    } finally {
      pendingGroupPower.delete(kind);
      renderInventory();
    }
    return;
  }
  const group = event.target.closest('[data-group]');
  if (group) {
    const { group: kind } = group.dataset;
    if (!collapsedGroups.delete(kind)) collapsedGroups.add(kind);
    renderInventory();
    return;
  }
  const button = event.target.closest('[data-node]');
  if (button) {
    const id = Number(button.dataset.node);
    if (event.ctrlKey || event.metaKey) toggleSelectedNode(id);
    else {
      revealNodeOnMap(id);
    }
  }
});

$('#details').addEventListener('click', (event) => {
  const portLink = event.target.closest('[data-inspect-link]');
  if (portLink) {
    event.preventDefault();
    select('link', portLink.dataset.inspectLink);
    return;
  }
  const button = event.target.closest('[data-action]');
  if (!button || !selected) return;
  if (groupArrangement) {
    if (button.dataset.action === 'cancel-arrangement') closeGroupArrangement();
    if (button.dataset.action === 'apply-arrangement') void applyGroupArrangement();
    return;
  }
  if (selected.type === 'link') {
    void performLinkAction(selected.id, button.dataset.action, button);
    return;
  }
  if (selected.type === 'site') {
    const id = selected.id;
    if (button.dataset.action === 'open-site') openSiteMap(id);
    if (button.dataset.action === 'edit-site') editSite(id);
    if (button.dataset.action === 'add-child-site') editSite(null, [], id);
    if (button.dataset.action === 'fold-site') foldSite(id);
    if (button.dataset.action === 'delete-site') {
      siteDeleteDialog.dataset.site = id;
      const site = siteById(id);
      $('#site-delete-summary').textContent = t('Площадка «{0}» будет удалена. Устройства и вложенные площадки перейдут в «{1}». Кабели сохранятся.',
        site.name, siteLabel(site.parent) || t('Общая схема'));
      siteDeleteDialog.showModal();
    }
    return;
  }
  void performDeviceAction(selected.id, button.dataset.action, button);
});

async function performLinkAction(id, action, trigger) {
  const link = lab.links.find((entry) => entry.id === id);
  if (!link || trigger.disabled) return;
  const path = `/api/links/${id}`;
  if (action === 'link-profile') {
    cableDialog.dataset.link = id;
    $('#cable-delay').value = link.profile?.delayMs ?? 0;
    $('#cable-jitter').value = link.profile?.jitterMs ?? 0;
    $('#cable-loss').value = link.profile?.lossPercent ?? 0;
    $('#cable-profile-error').hidden = true;
    cableDialog.showModal();
    return;
  }
  if (action === 'vlan-path') {
    for (const [field, slot] of [['source', link.a[0]], ['destination', link.b[0]]]) {
      const select = $(`#vlan-path-${field}`);
      select.replaceChildren(...lab.nodes.map(node => new Option(node.name, node.id)));
      select.value = slot;
    }
    $('#vlan-path-status').textContent = '';
    $('#vlan-path-result').replaceChildren();
    lastVlanPath = [];
    $('#show-vlan-path').hidden = true;
    vlanPathDialog.showModal();
    return;
  }
  trigger.disabled = true;
  try {
    if (action === 'unlink') await change(path, 'DELETE');
    else if (action === 'link-state') await change(path, 'PATCH', { enabled: link.enabled === false });
    else if (['capture-toggle', 'capture-clear'].includes(action)) {
      const captureAction = action === 'capture-clear' ? 'clear' : lab.captures?.[id]?.recording ? 'stop' : 'start';
      await change(`${path}/capture`, 'POST', { action: captureAction });
    }
  } catch {
    // The change handler already displays the server error.
  } finally {
    if (selectionIs('link', id)) {
      if (trigger.isConnected) trigger.disabled = false;
      renderLinkCapture(id);
    }
  }
}

const cableDialog = $('#cable-settings');
const chrComparisonDialog = $('#chr-comparison-dialog');
const chrComparisonDevices = $('#chr-comparison-device-list');
const chrComparisonStatus = $('#chr-comparison-status');
const chrComparisonRun = $('#chr-comparison-run');
const chrComparisonPreview = $('#chr-comparison-preview');
const chrComparisonApply = $('#chr-comparison-apply');
const chrComparisonPath = '/api/lab/chr-comparison';
let chrComparison = null;
let chrComparisonBusy = false;
let chrComparisonSelected = new Set();
let chrComparisonReview = false;

const chrComparisonStates = { unspecified: 'Не задано', unavailable: 'Данные недоступны', match: 'Совпадает', different: 'Отличается' };
const checkedChrIds = () => [...chrComparisonDevices.querySelectorAll('input:checked')].map(input => Number(input.value));

function renderChrComparison() {
  const rows = chrComparison?.rows.filter(row => !chrComparisonReview || chrComparisonSelected.has(row.key)) ?? [];
  const result = $('#chr-comparison-result');
  result.hidden = !rows.length;
  $('#chr-comparison-devices').disabled = chrComparisonBusy || chrComparisonReview;
  $('#chr-comparison-devices').hidden = chrComparisonReview;
  chrComparisonRun.hidden = chrComparisonPreview.hidden = chrComparisonReview;
  chrComparisonApply.hidden = $('#chr-comparison-back').hidden = !chrComparisonReview;
  chrComparisonRun.disabled = chrComparisonBusy || checkedChrIds().length === 0;
  chrComparisonApply.disabled = $('#chr-comparison-back').disabled = $('#chr-comparison-close').disabled = chrComparisonBusy;
  chrComparisonPreview.disabled = chrComparisonBusy || !chrComparisonSelected.size;
  $('#chr-comparison-select-column').hidden = chrComparisonReview;

  const markup = (row, value, isBefore) => {
    if (value === null) return t(isBefore ? 'Не задано' : 'Данные недоступны');
    if (row.category === 'addresses') return value.map(({ address, vlan }) =>
      `<div>${escapeText(address)}${vlan ? ` · VLAN ${vlan}` : ''}</div>`).join('') || '—';
    return ['tagged', 'untagged'].filter(mode => value[mode]).map(mode =>
      `<div>${t(mode === 'tagged' ? 'Тегированный' : 'Нетегированный')} ${escapeText(value[mode])}</div>`).join('') || '—';
  };
  $('#chr-comparison-rows').innerHTML = rows.map(row => {
    const port = `${row.name} · ether${row.port}`;
    const category = t(row.category === 'vlans' ? 'VLAN' : 'IP-адреса');
    const canImport = row.status === 'different' || row.status === 'unspecified';
    return `<tr data-status="${row.status}">${chrComparisonReview ? '' : `<td>${canImport ?
      `<input type="checkbox" value="${escapeAttribute(row.key)}" aria-label="${escapeAttribute(`${port} · ${category}`)}" ${chrComparisonSelected.has(row.key) ? 'checked' : ''}>` : ''}</td>`}
      <td>${escapeText(port)}${row.interface && row.interface !== `ether${row.port}` ? `<div class="form-note">${escapeText(row.interface)}</div>` : ''}</td>
      <td>${category}</td><td>${markup(row, row.before, true)}</td><td>${markup(row, row.after, false)}</td>
      <td>${t(chrComparisonStates[row.status])}</td></tr>`;
  }).join('');
}

function showChrComparisonStatus() {
  const issues = chrComparison.devices.flatMap(device => {
    if (!device.available) return [`${device.name} — ${t('Данные недоступны')}`];
    return [device.unmappedPorts.length && t('Порты не найдены по MAC: {0}', device.unmappedPorts.join(', ')),
      device.unfilteredPorts?.length && t('Фильтрация VLAN выключена на мосту портов: {0}', device.unfilteredPorts.join(', '))]
      .filter(Boolean).map(message => `${device.name} — ${message}`);
  });
  chrComparisonStatus.textContent = issues.join(' · ') || (chrComparison.rows.length ? '' : t('Нет VLAN или статических адресов для сверки.'));
}

$('#chr-comparison').addEventListener('click', () => {
  const routers = lab.nodes.filter(node => kindOf(node) === 'router');
  const selectedIds = routers.filter(node => nodeSelection.has(node.id)).slice(0, 4).map(node => node.id);
  chrComparisonDevices.innerHTML = routers.map(node => `<label><input type="checkbox" value="${node.id}"
    ${selectedIds.includes(node.id) ? 'checked' : ''}>${escapeText(node.name)}</label>`).join('');
  chrComparison = null;
  chrComparisonSelected.clear();
  chrComparisonReview = false;
  chrComparisonStatus.textContent = '';
  renderChrComparison();
  chrComparisonDialog.showModal();
});

chrComparisonDevices.addEventListener('change', event => {
  if (checkedChrIds().length > 4) {
    event.target.checked = false;
    chrComparisonStatus.textContent = t('Выберите от одного до четырёх CHR');
    return;
  }
  chrComparisonStatus.textContent = '';
  chrComparison = null;
  chrComparisonSelected.clear();
  renderChrComparison();
});

$('#chr-comparison-rows').addEventListener('change', event => {
  if (event.target.checked) chrComparisonSelected.add(event.target.value);
  else chrComparisonSelected.delete(event.target.value);
  chrComparisonPreview.disabled = !chrComparisonSelected.size;
});

async function checkChrComparison(message) {
  chrComparison = null;
  chrComparisonSelected.clear();
  chrComparisonBusy = true;
  chrComparisonStatus.textContent = t('Проверяем…');
  renderChrComparison();
  try {
    chrComparison = await api(chrComparisonPath, 'POST', { ids: checkedChrIds() }, 60000);
    showChrComparisonStatus();
    if (message) chrComparisonStatus.textContent = [message, chrComparisonStatus.textContent].filter(Boolean).join(' · ');
  } catch (error) {
    chrComparisonStatus.textContent = [message, error.message].filter(Boolean).join(' · ');
  } finally {
    chrComparisonBusy = false;
    renderChrComparison();
  }
}

chrComparisonRun.addEventListener('click', () => void checkChrComparison());
chrComparisonPreview.addEventListener('click', () => {
  chrComparisonReview = true;
  chrComparisonStatus.textContent = t('Будут сохранены только показанные строки.');
  renderChrComparison();
});
$('#chr-comparison-back').addEventListener('click', () => {
  chrComparisonReview = false;
  showChrComparisonStatus();
  renderChrComparison();
});
$('#chr-comparison-close').addEventListener('click', () => chrComparisonDialog.close());
chrComparisonDialog.addEventListener('cancel', event => { if (chrComparisonBusy) event.preventDefault(); });
chrComparisonApply.addEventListener('click', async () => {
  chrComparisonBusy = true;
  renderChrComparison();
  try {
    const response = await api(chrComparisonPath, 'PATCH', { ids: checkedChrIds(), revision: chrComparison.revision,
      changes: [...chrComparisonSelected] }, 60000);
    chrComparisonReview = false;
    void poll();
    await checkChrComparison(t('Записей в схеме обновлено: {0}', response.imported));
  } catch (error) {
    chrComparisonStatus.textContent = error.message;
    if (error.status === 409) {
      chrComparisonReview = false;
      chrComparison = null;
      chrComparisonSelected.clear();
    }
  } finally {
    chrComparisonBusy = false;
    renderChrComparison();
  }
});

const vlanPathDialog = $('#vlan-path-dialog');
let lastVlanPath = [];
const vlanHighlight = new Map();
function clearVlanHighlight() {
  vlanHighlight.clear();
  $('#clear-vlan-path').hidden = true;
}
$('#clear-vlan-path').addEventListener('click', () => { clearVlanHighlight(); renderCables(); });
$('#show-vlan-path').addEventListener('click', () => {
  clearVlanHighlight();
  for (const hop of lastVlanPath) vlanHighlight.set(hop.link, hop.issue ? 'vlan-break' : 'vlan-hop');
  $('#clear-vlan-path').hidden = !vlanHighlight.size;
  vlanPathDialog.close();
  renderCables();
});
$('#cancel-cable-settings').addEventListener('click', () => cableDialog.close());
$('#close-vlan-path').addEventListener('click', () => vlanPathDialog.close());

async function saveCableProfile(reset) {
  const save = $('#save-cable-profile');
  const clear = $('#reset-cable-profile');
  save.disabled = clear.disabled = true;
  const profile = { delayMs: reset ? 0 : $('#cable-delay').valueAsNumber,
    jitterMs: reset ? 0 : $('#cable-jitter').valueAsNumber, lossPercent: reset ? 0 : $('#cable-loss').valueAsNumber };
  try {
    await change(`/api/links/${cableDialog.dataset.link}`, 'PATCH', { profile }, false);
    cableDialog.close();
  } catch (error) {
    $('#cable-profile-error').textContent = error.message;
    $('#cable-profile-error').hidden = false;
  } finally {
    save.disabled = clear.disabled = false;
  }
}
$('#cable-profile-form').addEventListener('submit', event => { event.preventDefault(); void saveCableProfile(false); });
$('#reset-cable-profile').addEventListener('click', () => void saveCableProfile(true));

const vlanIssues = { disabled_cable: 'Отключённый кабель', missing_membership: 'VLAN отсутствует или порт неактивен',
  tag_mismatch: 'Несовпадение тегирования', pvid_mismatch: 'Несовпадение PVID', different_bridges: 'Порты на разных мостах' };
$('#vlan-path-form').addEventListener('submit', async event => {
  event.preventDefault();
  const button = $('#check-vlan-path');
  const status = $('#vlan-path-status');
  button.disabled = true;
  status.textContent = t('Проверяем…');
  $('#vlan-path-result').replaceChildren();
  $('#show-vlan-path').hidden = true;
  lastVlanPath = [];
  try {
    const data = await api('/api/lab/vlan-path', 'POST', { source: +$('#vlan-path-source').value,
      destination: +$('#vlan-path-destination').value, vlan: $('#vlan-path-id').valueAsNumber }, 60000);
    const labels = { no_path: 'Путь на схеме отсутствует', unconfirmed: 'Часть пути не подтверждена наблюдениями',
      consistent: 'Настройки выбранного пути согласованы', stale: 'Схема изменилась во время проверки' };
    status.textContent = data.status === 'break' ? t('Разрыв пути: {0}', t(vlanIssues[data.firstIssue.reason])) : t(labels[data.status]);
    if (data.status !== 'stale') {
      lastVlanPath = data.hops;
      $('#show-vlan-path').hidden = !lastVlanPath.length;
    }
    for (const hop of data.hops) {
      const step = document.createElement('li');
      for (const side of [hop.a, hop.b]) {
        const label = document.createElement('div');
        const mode = side.status === 'tagged' ? t('Тегированный') : side.status === 'untagged' ? t('Нетегированный')
          : side.status === 'not_member' || side.status === 'inactive' ? t(vlanIssues.missing_membership) : t('Не подтверждено');
        const allowed = side.allowed ? ` · 802.1Q ${side.allowed.tagged.join(', ') || '—'} / ${side.allowed.untagged.join(', ') || '—'}` : '';
        label.textContent = `${side.device} · ether${side.port} · ${side.source === 'routeros' ? 'RouterOS' : t('Схема')} · ${mode}`
          + (side.portSettings ? ` · PVID ${side.portSettings.pvid}` : '') + allowed;
        step.append(label);
      }
      if (hop.issue) {
        const issue = document.createElement('div');
        issue.className = 'form-error';
        issue.textContent = t(vlanIssues[hop.issue]);
        step.append(issue);
      }
      $('#vlan-path-result').append(step);
    }
  } catch (error) {
    status.textContent = error.message;
  } finally {
    button.disabled = false;
  }
});

async function performDeviceAction(id, action, trigger) {
  const node = nodeById(id);
  if (!node) return;
  if (action === 'console') {
    void openConsole(id);
    return;
  }
  if (action === 'pc-terminal') {
    openPcTerminal(id);
    return;
  }
  if (action === 'packages') {
    void openDevicePackages(node);
    return;
  }
  if (action === 'image') {
    void openChrImageChange(node);
    return;
  }
  if (action === 'rsc') {
    openRscWizard(node.id);
    return;
  }
  if (action === 'diagnostics' && node.remoteManagement) {
    openRouterDiagnostics(node);
    return;
  }
  if (action === 'copy-management' || action === 'copy-password') {
    const field = trigger.closest('.access-field').querySelector('input');
    const isPassword = action === 'copy-password';
    await copyTextField(field, isPassword ? 'Пароль скопирован' : 'Адрес скопирован',
      isPassword ? 'Скопируйте выделенный пароль с помощью Ctrl+C' : 'Скопируйте выделенный адрес с помощью Ctrl+C');
    return;
  }
  if (action === 'pc-network') {
    openPcNetwork(id);
    return;
  }
  if (action === 'external') {
    void openExternalSettings(node);
    return;
  }
  if (['name', 'ports', 'script', 'resources', 'nat'].includes(action)) {
    openSettings(id, action);
    return;
  }
  if (action === 'copy-winbox') {
    const field = $('#access-winbox');
    if (field) await copyTextField(field, 'Адрес WinBox скопирован', 'Скопируйте выделенный адрес с помощью Ctrl+C');
    return;
  }
  if (action === 'delete') {
    openRemoveDevices([node]);
    return;
  }
  if (action === 'credentials') {
    try {
      const restoreFocus = trigger === document.activeElement;
      if (shownCredentials?.id === id) shownCredentials = null;
      else {
        const credentials = await api(`/api/nodes/${id}/credentials`, 'POST');
        if (!selectionIs('node', id) || nodeById(id)?.status !== 'running') return;
        shownCredentials = { id, ...credentials };
      }
      renderDetails();
      if (restoreFocus) $('#details [data-action="credentials"]')?.focus({ preventScroll: true });
    } catch (error) {
      notify(error.message);
    }
    return;
  }
  if (trigger) trigger.disabled = true;
  try {
    await change(`/api/nodes/${id}/${action}`);
  } catch (error) {
    renderDetails();
  }
}

const externalDialog = $('#external-node');
const externalForm = $('#external-node-form');
const externalNav = $('#external-node-nav');
const externalSections = $('#external-node-sections');
const externalMessage = $('#external-node-feedback');
const externalSave = $('#external-node-save');
const uplinkLabels = {off: 'Аплинк выключен', connected: 'Аплинк подключён',
  unavailable: 'Интерфейс аплинка недоступен', conflict: 'В сегменте уже есть аплинк'};
let externalEditor;

function externalSection(id) {
  for (const button of externalNav.querySelectorAll('button')) {
    const active = button.dataset.section === id;
    button.toggleAttribute('data-current', active);
    if (active) button.setAttribute('aria-current', 'page');
    else button.removeAttribute('aria-current');
    document.getElementById(button.getAttribute('aria-controls')).hidden = !active;
  }
}

function externalProtocolSection(protocol, info) {
  const snmp = protocol === 'snmp';
  const user = info?.[snmp ? 'user' : 'username'] || '';
  const password = (key, label) => `<label>${t(label)}<input name="${key}" type="password"
    autocomplete="new-password" maxlength="255" placeholder="${info ? t('Оставьте пустым, чтобы сохранить пароль') : ''}"></label>`;
  return `<fieldset class="external-profile">
    <legend><label class="inline-check"><input type="checkbox" name="${protocol}Enabled" ${info ? 'checked' : ''}>
      ${t(snmp ? 'Использовать SNMPv3' : 'Использовать MNDP через HTTPS')}</label></legend>
    <label>${t('Имя пользователя')}<input name="${protocol}User" maxlength="32" value="${escapeAttribute(user)}" autocomplete="off"></label>
    ${snmp ? password('auth', 'Пароль аутентификации') + password('priv', 'Пароль шифрования')
      : password('mndpPassword', 'Пароль') + `<label>${t('Отпечаток сертификата SHA-256')}
        <input name="fingerprint" maxlength="64" spellcheck="false" value="${escapeAttribute(info?.certificate_sha256 || '')}"></label>`}
    <p class="form-note">${t(snmp ? 'authPriv · SHA-256 / AES · только чтение'
      : 'Таблица соседей RouterOS читается через HTTPS с проверкой отпечатка сертификата.')}</p>
    </fieldset>
    <button class="button light" type="button" data-external-probe="${snmp ? 'poll' : 'mndp'}">
      ${t(snmp ? 'Проверить SNMPv3' : 'Проверить MNDP')}</button>
    <div data-external-result="${protocol}" class="external-probe-result" role="status"></div>`;
}

async function openExternalSettings(node) {
  const physical = kindOf(node) === 'physical';
  const editor = { path: `/api/nodes/${node.id}/external`, physical, busy: false, info: null };
  externalEditor = editor;
  $('#external-node-title').textContent = node.name + ' · ' + t('Параметры');
  $('#external-node-subtitle').textContent = kinds[kindOf(node)].label;
  externalNav.replaceChildren();
  externalSections.replaceChildren();
  externalMessage.textContent = t('Загрузка…');
  externalSave.disabled = true;
  if (!externalDialog.open) externalDialog.showModal();
  try {
    const info = await api(editor.path);
    if (externalEditor !== editor || !externalDialog.open) return;
    editor.info = info;
    let sections;
    if (physical) {
      const peerChoices = lab.nodes.filter(item => kindOf(item) === 'switch').flatMap(item =>
        item.ports.map(port => {
          const current = info.peer?.[0] === item.id && info.peer?.[1] === port;
          if (!current && linkAt([item.id, port])) return '';
          return `<option value="${item.id}:${port}" ${current ? 'selected' : ''}>
            ${escapeText(item.name)} · ether${port}</option>`;
        })).join('');
      sections = [
        ['connection', 'Подключение', `<label>${t('IPv4 управления')}
          <input name="address" maxlength="15" spellcheck="false" value="${escapeAttribute(info.address)}"></label>
          <label>${t('Виртуальный коммутатор и порт')}<select name="peer">
          <option value="">${t('Без подключения')}</option>${peerChoices}</select></label>
          <p class="form-note">${t('Пунктир на схеме обозначает подключение к внешнему сегменту через аплинк коммутатора.')}</p>`],
        ['snmp', 'SNMPv3', externalProtocolSection('snmp', info.snmp)],
        ['mndp', 'MNDP', externalProtocolSection('mndp', info.mndp)],
      ];
    } else {
      const options = Object.entries(info.interfaces).map(([name, bridge]) =>
        `<option value="${escapeAttribute(name)}" ${name === info.uplink ? 'selected' : ''}>${escapeText(name)} · ${escapeText(bridge)}</option>`).join('');
      const unavailable = info.uplink && !(info.uplink in info.interfaces) ?
        `<option selected disabled>${escapeText(info.uplink)} · ${t('Недоступен')}</option>` : '';
      sections = [
        ['switch', 'Коммутатор', `<ul class="port-list">${node.ports.map(port => {
          const cable = linkAt([node.id, port]);
          return `<li><code>ether${port}</code><span>${cable ? portLabel(farPort(cable, [node.id, port])) : t('Свободен')}</span></li>`;
        }).join('')}</ul><button class="button light" type="button" id="external-switch-ports">${t('Настроить порты')}</button>`],
        ['uplink', 'Аплинк', `<label>${t('Интерфейс Debian')}<select name="uplink">
          <option value="">${t('Без аплинка')}</option>${options}${unavailable}</select></label>
          <p class="form-note">${t('Доступны выделенные интерфейсы labup, подготовленные для внешних сегментов.')}</p>
          <p class="form-note" data-uplink-report>${t(uplinkLabels[info.status])}</p>
          ${options ? '' : `<p class="form-note">${t('На сервере пока нет подготовленных аплинков.')}</p>`}`],
      ];
    }
    externalNav.innerHTML = sections.map(([id, label]) => `<button class="section-nav-button" type="button"
      data-section="${id}" aria-controls="external-section-${id}">${t(label)}</button>`).join('');
    externalSections.innerHTML = sections.map(([id, label, content]) => `<section class="external-node-section"
      id="external-section-${id}" hidden><h3>${t(label)}</h3>${content}</section>`).join('');
    externalSection(physical ? 'connection' : 'uplink');
    externalMessage.textContent = '';
    externalSave.disabled = false;
    $('#external-switch-ports')?.addEventListener('click', () => {
      externalDialog.close();
      openSettings(node.id, 'ports');
    });
  } catch (error) {
    if (externalEditor === editor) externalMessage.textContent = error.message;
  }
}

externalDialog.addEventListener('close', () => {
  if (externalDialog.open) return;
  externalEditor = undefined;
  externalSections.replaceChildren();
});

externalNav.addEventListener('click', event => {
  const button = event.target.closest('[data-section]');
  if (button) externalSection(button.dataset.section);
});

function externalPayload(editor) {
  const fields = externalForm.elements;
  if (!editor.physical) return {uplink: fields.uplink.value};
  const credentials = {};
  const value = key => fields[key].value;
  if (fields.snmpEnabled.checked) {
    credentials.snmp = {user: value('snmpUser').trim()};
    if (value('auth')) credentials.snmp.auth = value('auth');
    if (value('priv')) credentials.snmp.priv = value('priv');
  } else if (editor.info.snmp) credentials.snmp = null;
  if (fields.mndpEnabled.checked) {
    credentials.mndp = {username: value('mndpUser').trim(), certificate_sha256: value('fingerprint').trim()};
    if (value('mndpPassword')) credentials.mndp.password = value('mndpPassword');
  } else if (editor.info.mndp) credentials.mndp = null;
  return {address: value('address').trim(), peer: value('peer') ? value('peer').split(':').map(Number) : null, credentials};
}

externalForm.addEventListener('submit', async event => {
  event.preventDefault();
  const editor = externalEditor;
  if (!editor?.info || editor.busy) return;
  externalSave.disabled = editor.busy = true;
  try {
    editor.info = await api(editor.path, 'PATCH', externalPayload(editor));
    if (externalEditor !== editor) return;
    for (const secret of externalForm.querySelectorAll('[type="password"]')) {
      secret.value = '';
      const protocol = secret.name === 'mndpPassword' ? 'mndp' : 'snmp';
      secret.placeholder = editor.info[protocol] ? t('Оставьте пустым, чтобы сохранить пароль') : '';
    }
    const report = externalForm.querySelector('[data-uplink-report]');
    if (report) report.textContent = t(uplinkLabels[editor.info.status]);
    externalMessage.textContent = t('Параметры сохранены');
  } catch (error) {
    if (externalEditor === editor) externalMessage.textContent = error.message;
  } finally {
    if (externalEditor === editor) externalSave.disabled = editor.busy = false;
  }
});

externalForm.addEventListener('click', async event => {
  const button = event.target.closest('[data-external-probe]');
  const editor = externalEditor;
  if (!button || !editor?.info || editor.busy) return;
  const action = button.dataset.externalProbe;
  const snmp = action === 'poll';
  const result = externalSections.querySelector(`[data-external-result="${snmp ? 'snmp' : 'mndp'}"]`);
  button.disabled = true;
  externalSave.disabled = editor.busy = true;
  result.textContent = t('Проверка сохранённых параметров…');
  try {
    const response = await api(editor.path, 'POST', {action}, 28000);
    if (externalEditor !== editor) return;
    if (snmp) {
      result.textContent = t(physicalResultText[response.status] || 'Коллектор SNMP недоступен');
      result.insertAdjacentHTML('beforeend', physicalPorts(response));
    } else {
      result.innerHTML = physicalNeighbors(response, 'mndp');
      result.querySelector('[data-physical-action="draft"]')?.remove();
    }
  } catch (error) {
    if (externalEditor === editor) result.textContent = error.message;
  } finally {
    button.disabled = false;
    if (externalEditor === editor) externalSave.disabled = editor.busy = false;
  }
});

const removeDeviceDialog = $('#remove-device');
let devicesToRemove = [];

function openRemoveDevices(nodes) {
  const group = nodes.length > 1;
  const names = nodes.map((node) => node.name).join(', ');
  const diskNote = nodes.some((node) => ['router', 'linux'].includes(kindOf(node))) ? ' ' + t('Файлы дисков останутся в каталоге стенда.') : '';
  devicesToRemove = nodes.map((node) => node.id);
  removeDeviceDialog.querySelector('h2').textContent = group ? t('Удалить выделенные устройства?') : t('Удалить устройство?');
  $('#remove-message').textContent = group
    ? t('Со схемы будут удалены устройства {0} и их кабели.{1}', names, diskNote)
    : t('{0} и его кабели исчезнут со схемы.{1}', names, diskNote);
  removeDeviceDialog.returnValue = 'cancel';
  removeDeviceDialog.showModal();
}

removeDeviceDialog.addEventListener('close', () => {
  const ids = devicesToRemove;
  devicesToRemove = [];
  if (removeDeviceDialog.returnValue === 'remove') {
    void change('/api/nodes', 'DELETE', { ids }).catch(() => {});
  }
});

for (const action of ['start', 'stop']) {
  $(`#${action}-all`).addEventListener('click', () => { void change(`/api/lab/${action}`).catch(() => {}); });
}

const configurationDialog = $('#configuration-dialog');
const configurationList = $('#configuration-list');
const configurationDestination = $('#move-catalog-entry');
const configurationDate = new Intl.DateTimeFormat(uiLanguage, { dateStyle: 'medium', timeStyle: 'short' });
const configurationSaveDialog = $('#configuration-save-plan');
let configurationBusy = false;
let configurationEstimateActive;
let configurationEstimateRequest = 0;
const pendingConfigurationSaves = new Map();
let configurationItems = [];
let configurationFolders = [];
let emptyConfigurationFolders = new Set();
let configurationFolder = '';
let configurationSelection = null;
let configurationDetails = null;
let previewScale = 1;
let configurationDrag = null;
let configurationDropTarget = null;
let ignoreCatalogClick = false;
const expandedFolders = new Set(['']);

function renderConfigurationControls() {
  const active = startable().some((node) => !['stopped', 'error'].includes(node.status));
  if (configurationDialog.open && active !== configurationEstimateActive) {
    configurationEstimateActive = active;
    void refreshConfigurationEstimate(active);
  }
  const blocked = active || configurationBusy;
  $('#configuration-running').hidden = !active;
  $('#download-configuration').setAttribute('aria-disabled', String(blocked));
  $('#choose-configuration').disabled = blocked;
  $('#save-configuration').disabled = configurationBusy;
  $('#new-configuration-folder').disabled = configurationBusy;
  $('#new-folder-form button').disabled = configurationBusy;
  $('#load-catalog-entry').disabled = blocked || !configurationDetails;
  $('#delete-catalog-entry').disabled = configurationBusy || !configurationSelection;
  const folderButton = $('#delete-catalog-folder');
  folderButton.hidden = !configurationFolder || !!configurationSelection;
  folderButton.disabled = configurationBusy || !emptyConfigurationFolders.has(configurationFolder);
  $('#delete-catalog-entry').hidden = !folderButton.hidden;
  $('#load-catalog-entry').hidden = !folderButton.hidden;
  configurationDestination.disabled = configurationBusy || !configurationSelection;
  configurationList.querySelectorAll('button').forEach((button) => { button.disabled = configurationBusy; });
}

async function refreshConfigurationEstimate(active) {
  const request = ++configurationEstimateRequest;
  const label = $('#configuration-estimate');
  label.textContent = '';
  if (active) return;
  const estimate = await api('/api/configurations/estimate').catch(() => null);
  if (request !== configurationEstimateRequest || !configurationDialog.open) return;
  label.textContent = Number.isSafeInteger(estimate?.estimatedBytes)
    ? ` (≈ ${projectFileSize(estimate.estimatedBytes)})` : ` (${t('оценка недоступна')})`;
}

function configurationStatus(message, failed = false) {
  const element = $('#configuration-message');
  element.textContent = message;
  element.classList.toggle('form-error', failed);
  element.hidden = !message;
}

async function saveConfiguration(name, folder, progress, { stopPlan, onJob } = {}) {
  const key = JSON.stringify([name, folder]);
  const requestId = pendingConfigurationSaves.get(key) ?? Array.from(crypto.getRandomValues(new Uint8Array(12)),
    (byte) => byte.toString(16).padStart(2, '0')).join('');
  pendingConfigurationSaves.set(key, requestId);
  let created = false;
  let failures = 0;
  for (;;) {
    let job;
    try {
      job = created ? await api(`/api/configurations/jobs/${requestId}`)
        : await api('/api/configurations', 'POST', { name, folder, requestId, stopPlan });
      created = true;
      failures = 0;
    } catch (error) {
      if (created && error.status === 404) created = false;
      else if (!responseUncertain(error)) {
        pendingConfigurationSaves.delete(key);
        throw error;
      }
      if (++failures >= 5) throw new Error(t('Не удалось проверить результат. Повторите сохранение с тем же именем и папкой.'));
      progress(t('Уточняем результат сохранения…'));
    }
    if (job) onJob?.(job);
    if (job?.status === 'saved' || job?.status === 'failed') {
      pendingConfigurationSaves.delete(key);
      if (job.status === 'failed') throw new Error(localizeDiagnostic(job.error));
      return job.entry;
    }
    if (job) {
      const phase = { stopping: 'Останавливаем устройства…', restarting: 'Возвращаем устройства в работу…' }[job.phase];
      progress(phase ? t(phase) : job.disksTotal > 0
        ? t('Сохраняем конфигурацию… Диски: {0} из {1}', job.disksDone, job.disksTotal)
        : t('Сохраняем конфигурацию…'));
    }
    await new Promise((resolve) => setTimeout(resolve, 650));
  }
}

const folderParent = (path) => path.split('/').slice(0, -1).join('/');
const folderLabel = (path) => path.split('/').at(-1) || t('Конфигурации');
const folderBreadcrumb = (path) => [t('Конфигурации'), ...path.split('/').filter(Boolean)].join(' / ');
const catalogEntry = (button) => configurationItems.find((item) =>
  item.id === button.dataset.configuration && item.folder === button.dataset.parent);

function expandConfigurationPath(path) {
  for (let folder = path; folder; folder = folderParent(folder)) expandedFolders.add(folder);
}

function configurationPath(entry, action = '') {
  const folder = entry.folder ? `?folder=${encodeURIComponent(entry.folder)}` : '';
  return `/api/configurations/${entry.id}${action}${folder}`;
}

function renderConfigurationSaveNodes(nodes) {
  const stop = { pending: 'Работает', inProgress: 'Останавливается', done: 'Остановлен', failed: 'Не остановилось' };
  const restart = { inProgress: 'Запускается', done: 'Снова работает', warning: 'Запуск с предупреждением', failed: 'Не запустилось', skipped: 'Пуск пропущен' };
  $('#configuration-save-nodes').replaceChildren(...nodes.map(node => {
    const row = document.createElement('li');
    const name = document.createElement('strong');
    name.textContent = node.name;
    const status = document.createElement('span');
    const steps = [stop[node.stop ?? 'pending'], restart[node.restart]].filter(Boolean).map(label => t(label));
    const detail = node.restartError || node.stopError;
    status.textContent = [...steps, detail && localizeDiagnostic(detail)].filter(Boolean).join(' · ');
    status.classList.toggle('form-error', ['failed', 'warning'].includes(node.restart) || node.stop === 'failed');
    row.append(name, status);
    return row;
  }));
}

function configurationSaveStatus(message, failed = false) {
  const status = $('#configuration-save-status');
  status.textContent = message;
  status.hidden = !message;
  status.classList.toggle('form-error', failed);
}

function confirmConfigurationSave(name, folder, plan) {
  const confirm = $('#configuration-save-confirm');
  const cancel = $('#configuration-save-cancel');
  $('#configuration-save-target').textContent = `${name} · ${folderBreadcrumb(folder)}`;
  confirm.hidden = cancel.disabled = false;
  cancel.textContent = t('Отмена');
  configurationSaveStatus('');
  renderConfigurationSaveNodes(plan.nodes);
  configurationSaveDialog.showModal();
  return new Promise(resolve => {
    function cancelled() {
      confirm.removeEventListener('click', accepted);
      resolve(false);
    }
    function accepted() {
      configurationSaveDialog.removeEventListener('close', cancelled);
      confirm.hidden = cancel.disabled = true;
      resolve(true);
    }
    configurationSaveDialog.addEventListener('close', cancelled, { once: true });
    confirm.addEventListener('click', accepted, { once: true });
  });
}

$('#configuration-save-cancel').addEventListener('click', () => configurationSaveDialog.close());
configurationSaveDialog.addEventListener('cancel', (event) => {
  if ($('#configuration-save-cancel').disabled) event.preventDefault();
});

function renderConfigurationTree() {
  const folderChildren = new Map();
  for (const path of configurationFolders) {
    const parent = folderParent(path);
    if (!folderChildren.has(parent)) folderChildren.set(parent, []);
    folderChildren.get(parent).push(path);
  }
  const archiveChildren = new Map();
  for (const entry of configurationItems) {
    const folder = entry.folder || '';
    if (!archiveChildren.has(folder)) archiveChildren.set(folder, []);
    archiveChildren.get(folder).push(entry);
  }
  function treeRow(label, symbol, selected) {
    const row = document.createElement('li');
    const controls = document.createElement('div');
    controls.className = 'catalog-row';
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'catalog-entry';
    button.setAttribute('aria-current', selected ? 'true' : 'false');
    button.innerHTML = icon(symbol);
    const text = document.createElement('span');
    text.textContent = label;
    button.append(text);
    controls.append(button);
    row.append(controls);
    return { row, button, controls };
  }
  function addRenameButton(controls, label) {
    const rename = document.createElement('button');
    rename.type = 'button';
    rename.className = 'catalog-rename-button';
    rename.setAttribute('aria-label', t('Переименовать {0}', label));
    rename.title = t('Переименовать (F2)');
    rename.innerHTML = icon('edit');
    controls.append(rename);
  }
  function folderRow(path) {
    const open = expandedFolders.has(path);
    const label = folderLabel(path);
    const { row, button, controls } = treeRow(label, 'folder', configurationFolder === path && !configurationSelection);
    button.dataset.folder = path;
    if (path) addRenameButton(controls, label);
    const folders = folderChildren.get(path) || [];
    const archives = archiveChildren.get(path) || [];
    if (folders.length || archives.length) button.setAttribute('aria-expanded', String(open));
    if (open && (folders.length || archives.length)) {
      const branches = document.createElement('ul');
      branches.append(...folders.map(folderRow));
      for (const entry of archives) {
        const selected = configurationSelection?.id === entry.id && configurationFolder === path;
        const archive = treeRow(entry.name, 'archive', selected);
        archive.button.dataset.configuration = entry.id;
        archive.button.dataset.parent = path;
        addRenameButton(archive.controls, entry.name);
        branches.append(archive.row);
      }
      row.append(branches);
    }
    return row;
  }
  configurationList.replaceChildren(folderRow(''));
}

function renderConfigurationPreview() {
  const entry = configurationSelection;
  const details = configurationDetails;
  $('#configuration-location').textContent = folderBreadcrumb(configurationFolder);
  $('#selected-configuration-name').textContent = entry?.name ||
    (configurationFolder ? folderLabel(configurationFolder) : t('Выберите конфигурацию'));
  const info = $('#selected-configuration-info');
  info.hidden = !entry && !configurationFolder;
  info.textContent = entry ? configurationDate.format(new Date(entry.created)) :
    (emptyConfigurationFolders.has(configurationFolder) ? t('Папка пуста.') : t('Удалить можно только пустую папку.'));
  if (details) info.textContent += ' ' + t('· Устройств: {0} · Соединений: {1}', details.nodes.length, details.links.length);
  if (Number.isSafeInteger(details?.bytes)) info.textContent += ' ' + t('· Размер архива: {0}', projectFileSize(details.bytes));
  const devices = $('#configuration-devices');
  devices.hidden = !details?.nodes.length;
  const description = $('#configuration-device-list');
  description.replaceChildren();
  const preview = $('#configuration-preview');
  preview.replaceChildren();
  previewScale = 1;
  $('#configuration-zoom').hidden = !details?.nodes.length;
  if (!details?.nodes.length) {
    const empty = document.createElement('p');
    empty.textContent = details ? t('В этой конфигурации нет устройств.') :
      entry ? t('Предпросмотр схемы недоступен.') : t('Здесь появится схема сохранённого стенда.');
    preview.append(empty);
    return;
  }
  for (const node of details.nodes) {
    const item = document.createElement('li');
    const name = document.createElement('strong');
    const parts = document.createElement('span');
    parts.className = 'device-comment';
    name.textContent = node.name;
    const profile = chrProfileOf(node);
    const description = [subtitleOf(node, details.roles), profile && chrProfileLabel(profile)].filter(Boolean).join(' · ');
    parts.textContent = t('{0} · Ethernet-портов: {1}', description, node.ports.length);
    item.append(name, parts);
    description.append(item);
  }
  preview.append(buildTopologyPreview(details.nodes, details.links, t('Схема топологии сохранённого стенда'), details.roles));
  setPreviewScale(1);
}

function buildTopologyPreview(nodes, links, label, roles) {
  const byId = new Map(nodes.map((node) => [node.id, node]));
  const ns = 'http://www.w3.org/2000/svg';
  function element(tag, attributes) {
    const item = document.createElementNS(ns, tag);
    for (const [key, value] of Object.entries(attributes)) item.setAttribute(key, value);
    return item;
  }
  const minX = Math.min(...nodes.map((node) => node.x)) - 28;
  const minY = Math.min(...nodes.map((node) => node.y)) - 28;
  const maxX = Math.max(...nodes.map((node) => node.x + 132)) + 28;
  const maxY = Math.max(...nodes.map((node) => node.y + 52)) + 28;
  const diagram = element('svg', { viewBox: `${minX} ${minY} ${maxX - minX} ${maxY - minY}`, role: 'img', 'aria-label': label });
  function endpoint(from, to) {
    const node = byId.get(from[0]);
    const peer = byId.get(to[0]);
    const direction = peer.x >= node.x ? 1 : -1;
    const y = node.y + 15 + node.ports.indexOf(from[1]) * 25 / node.ports.length;
    return { x: node.x + (direction > 0 ? 132 : 0), y, direction };
  }
  for (const link of links) {
    diagram.append(element('path', { d: curve(endpoint(link.a, link.b), endpoint(link.b, link.a)),
      class: link.enabled === false ? 'preview-link disabled-link' : 'preview-link' }));
  }
  for (const node of nodes) {
    const kind = kindOf(node);
    const group = element('g', { transform: `translate(${node.x} ${node.y})`, class: `preview-node ${kind}` });
    const symbol = element('use', { href: `#i-${kind}`, x: 9, y: 13, width: 23, height: 23 });
    const title = element('text', { x: 40, y: 22 });
    const subtitle = element('text', { x: 40, y: 40, class: 'preview-node-type' });
    title.textContent = node.name.length > 12 ? node.name.slice(0, 11) + '…' : node.name;
    const firstLine = displayComment(node, roles).split('\n', 1)[0];
    const type = firstLine || (kind === 'router' ? 'CHR' : kinds[kind].label);
    subtitle.textContent = type.length > 16 ? type.slice(0, 15) + '…' : type;
    const tooltip = element('title', {});
    tooltip.textContent = `${node.name} · ${subtitleOf(node, roles)}`;
    group.append(tooltip, element('rect', { width: 132, height: 52, rx: 8 }));
    const role = roleOf(node, roles);
    if (role) group.append(element('path', { d: 'M 3 12 V 40', stroke: role.color, 'stroke-width': 3 }));
    group.append(symbol, title, subtitle);
    diagram.append(group);
  }
  return diagram;
}

function setPreviewScale(scale) {
  const preview = $('#configuration-preview');
  const diagram = preview.querySelector('svg');
  if (!diagram) return;
  const ratio = scale / previewScale;
  const left = (preview.scrollLeft + preview.clientWidth / 2) * ratio - preview.clientWidth / 2;
  const top = (preview.scrollTop + preview.clientHeight / 2) * ratio - preview.clientHeight / 2;
  previewScale = scale;
  diagram.style.width = `${scale * 100}%`;
  diagram.style.height = `${scale * 100}%`;
  preview.scrollTo(scale === 1 ? 0 : left, scale === 1 ? 0 : top);
  $('#preview-zoom-out').disabled = scale === 1;
  $('#preview-zoom-fit').disabled = scale === 1;
  $('#preview-zoom-in').disabled = scale === 3;
}

$('#preview-zoom-out').addEventListener('click', () => setPreviewScale(Math.max(1, previewScale - .5)));
$('#preview-zoom-fit').addEventListener('click', () => setPreviewScale(1));
$('#preview-zoom-in').addEventListener('click', () => setPreviewScale(Math.min(3, previewScale + .5)));

function renderConfiguration() {
  renderConfigurationTree();
  renderConfigurationPreview();
  const destinations = configurationSelection ? ['', ...configurationFolders].filter((path) => path !== configurationFolder) : [];
  configurationDestination.replaceChildren(new Option(t('Переместить в…'), ''),
    ...destinations.map((path) => new Option(folderBreadcrumb(path), '/' + path)));
  configurationDestination.hidden = !destinations.length;
  renderConfigurationControls();
}

async function selectConfiguration(entry) {
  configurationSelection = entry;
  configurationDetails = null;
  if (entry) {
    configurationFolder = entry.folder || '';
    expandConfigurationPath(configurationFolder);
    try {
      configurationDetails = await api(configurationPath(entry));
    } finally {
      renderConfiguration();
    }
  } else {
    renderConfiguration();
  }
}

async function refreshConfigurations(selection = configurationSelection) {
  const { configurations, folders, emptyFolders } = await api('/api/configurations');
  configurationItems = configurations;
  configurationFolders = folders;
  emptyConfigurationFolders = new Set(emptyFolders);
  while (configurationFolder && !folders.includes(configurationFolder)) configurationFolder = folderParent(configurationFolder);
  const entry = selection && configurations.find((item) => item.id === selection.id && item.folder === selection.folder);
  await selectConfiguration(entry || null);
}

async function configurationOperation(message, operation) {
  if (configurationBusy) return;
  configurationBusy = true;
  writes += 1;
  version += 1;
  configurationStatus(message);
  renderConfigurationControls();
  try {
    configurationStatus(await operation());
  } catch (error) {
    configurationStatus(error.message, true);
  } finally {
    configurationBusy = false;
    writes -= 1;
    renderConfigurationControls();
  }
}

function restoreSnapshot({ checkpoint, ...snapshot }) {
  closeTopologyTitleEditor();
  armed = null;
  selected = null;
  groupArrangement = null;
  closeRoleWorkspace(false);
  roleChoice = null;
  nodeSelection.clear();
  collapsedPorts.clear();
  savePortView();
  shownCredentials = null;
  autoFit = true;
  configurationEstimateActive = undefined;
  apply(snapshot);
  render();
  viewport.scrollTo(0, 0);
  return checkpoint ? t('Стенд загружен. Точка возврата «{0}» сохранена ({1}).', checkpoint.name, projectFileSize(checkpoint.bytes))
    : t('Стенд загружен.');
}

function chooseCheckpoint(incoming) {
  return window.prompt(t('Точка возврата перед загрузкой «{0}». Текущий проект: {1} устройств, {2} соединений{3}. Введите имя копии или оставьте поле пустым для загрузки без копии.',
    incoming, lab.nodes.length, lab.links.length, $('#configuration-estimate').textContent),
  t('Перед загрузкой · {0}', lab.title).slice(0, 80));
}

const newProjectDialog = $('#new-project-dialog');
const projectBackupDialog = $('#project-backup-dialog');
const projectBackupOption = $('#new-project-keep-copy');
const projectSize = new Intl.NumberFormat(uiLanguage, { maximumFractionDigits: 2 });
let resetPreview = null;
let resetBusy = false;
let projectBackupBusy = false;

function projectFileSize(bytes) {
  const units = ['{0} Б', '{0} КиБ', '{0} МиБ', '{0} ГиБ', '{0} ТиБ'];
  let unit = 0;
  while (bytes >= 1024 && unit < units.length - 1) {
    bytes /= 1024;
    unit += 1;
  }
  return t(units[unit], projectSize.format(bytes));
}

const resourcesDialog = $('#server-resources');
let resourcesTimer;
let waveRequestPending = false;

function renderWave(wave) {
  const active = wave?.status === 'running';
  $('#start-wave').disabled = !!active || waveRequestPending;
  $('#resume-wave').hidden = wave?.status !== 'paused';
  $('#resume-wave').disabled = waveRequestPending;
  if (!wave) { $('#wave-status').textContent = ''; return; }
  const current = nodeById(wave.current)?.name ?? wave.current ?? '—';
  const message = t('Запущено: {0} · Осталось: {1}', wave.started.length, wave.remaining.length);
  $('#wave-status').textContent = wave.status !== 'paused' ? message : (wave.reason === 'memory'
    ? t('Очередь приостановлена: {0}. Доступно {1} МиБ, требуется {2} МиБ.', current, wave.availableMiB, wave.requiredMiB)
    : t('Очередь приостановлена на {0}. Проверьте состояние устройства.', current)) + ' ' + message;
}

let resourceRequest = 0;
async function refreshResources() {
  const request = ++resourceRequest;
  const project = lab.projectInstance;
  try {
    const [resources, { wave }] = await Promise.all([api('/api/lab/resources'), api('/api/lab/wave')]);
    if (!resourcesDialog.open || request !== resourceRequest || project !== lab.projectInstance) return;
    const { availableBytes, totalBytes, cpuPercent, devices } = resources;
    $('#linux-resource-summary').textContent = t('RAM: {0} доступно из {1} · CPU: {2}', projectFileSize(availableBytes),
      projectFileSize(totalBytes), cpuPercent === null ? '—' : `${projectSize.format(cpuPercent)}%`);
    $('#device-resource-list').replaceChildren(...devices.map(({ name, configuredMiB, rssBytes }) => {
      const row = document.createElement('li');
      row.textContent = t('{0} · выделено: {1} · RSS: {2}', name,
        configuredMiB === null ? '—' : t('{0} МиБ', configuredMiB), rssBytes === null ? '—' : projectFileSize(rssBytes));
      return row;
    }));
    if (!waveRequestPending) renderWave(wave);
  } catch (error) {
    if (request === resourceRequest && project === lab.projectInstance) $('#linux-resource-summary').textContent = error.message;
  } finally {
    if (resourcesDialog.open && request === resourceRequest) resourcesTimer = setTimeout(refreshResources, 1800);
  }
}

$('#open-server-resources').addEventListener('click', () => {
  const routers = lab.nodes.filter(node => kindOf(node) === 'router');
  $('#wave-routers').textContent = routers.map(node => node.name).join(', ');
  $('#wave-order').value = routers.filter(canStartNode).map(node => node.name).join(', ');
  resourcesDialog.showModal();
  void refreshResources();
});
$('#close-server-resources').addEventListener('click', () => resourcesDialog.close());
resourcesDialog.addEventListener('close', () => clearTimeout(resourcesTimer));

const clientDiagnostics = $('#client-diagnostics');
const clientProbeTarget = $('#client-probe-target');
const clientProbeStorage = 'mikrotik-client-diagnostics-v1';
const clientProbeAttempts = 5;
const clientProbeTimeout = 2000;
const clientProbeHistoryLimit = 30;
const clientProbeDate = new Intl.DateTimeFormat(uiLanguage, { dateStyle: 'short', timeStyle: 'medium' });
const clientProbeMs = new Intl.NumberFormat(uiLanguage, { maximumFractionDigits: 1 });
const clientProbeDelta = new Intl.NumberFormat(uiLanguage, { maximumFractionDigits: 1, signDisplay: 'exceptZero' });
const clientProbeFailures = { network: 'Браузер не получил ответ', timeout: 'Истёк тайм-аут', response: 'Ошибка ответа панели' };
const clientProbeSelected = new Set();
let clientProbeTargets = new Map();
let clientProbeHistory = readClientProbeHistory();
let clientProbeRun;

function readClientProbeHistory() {
  try {
    const records = JSON.parse(localStorage.getItem(clientProbeStorage));
    if (Array.isArray(records)) {
      return records.slice(0, clientProbeHistoryLimit).filter(item =>
        item && typeof item.id === 'string' && Number.isSafeInteger(item.at) && item.at >= 0 && item.at <= 8.64e15
        && typeof item.label === 'string' && typeof item.target === 'string'
        && Array.isArray(item.samples) && item.samples.length === clientProbeAttempts
        && item.samples.every(sample => Number.isFinite(sample) && sample >= 0 && sample <= clientProbeTimeout
          || typeof sample === 'string' && Object.hasOwn(clientProbeFailures, sample)));
    }
  } catch {
    // History remains in memory when the browser restricts storage.
  }
  return [];
}

function clientProbeValues(samples) {
  const ok = samples.filter(Number.isFinite).sort((a, b) => a - b);
  const middle = Math.floor(ok.length / 2);
  const median = ok.length % 2 ? ok[middle] : ok.length ? (ok[middle - 1] + ok[middle]) / 2 : null;
  return { count: ok.length, median, range: ok.length ? `${clientProbeMs.format(ok[0])} – ${clientProbeMs.format(ok.at(-1))}` : null };
}

function clientProbeSummary(samples) {
  const { count, median } = clientProbeValues(samples);
  return t('Ответы {0} из {1} · медиана {2}', count, samples.length,
    median === null ? '—' : t('{0} мс', clientProbeMs.format(median)));
}

function clientProbeFailureText(samples) {
  return [...new Set(samples.filter(sample => typeof sample === 'string'))]
    .map(reason => t(clientProbeFailures[reason])).join(' · ');
}

function clientProbeName(item) {
  return item.target === 'panel' ? t('Веб-панель') : item.label;
}

function renderClientProbeHistory(focusId) {
  const rows = $('#client-probe-rows');
  for (const id of clientProbeSelected) {
    if (!clientProbeHistory.some(item => item.id === id)) clientProbeSelected.delete(id);
  }
  rows.replaceChildren();
  for (const item of clientProbeHistory) {
    const row = rows.insertRow();
    const select = document.createElement('input');
    const timestamp = clientProbeDate.format(item.at);
    select.type = 'checkbox';
    select.dataset.probeId = item.id;
    select.setAttribute('aria-label', t('Сравнить замер {0}', timestamp));
    select.checked = clientProbeSelected.has(item.id);
    select.disabled = !select.checked && clientProbeSelected.size === 2;
    row.insertCell().append(select);
    const stats = clientProbeValues(item.samples);
    row.insertCell().textContent = timestamp;
    row.insertCell().textContent = clientProbeName(item);
    const responses = row.insertCell();
    responses.textContent = t('{0} из {1}', stats.count, item.samples.length);
    responses.title = clientProbeFailureText(item.samples);
    responses.classList.toggle('form-error', stats.count < item.samples.length);
    row.insertCell().textContent = stats.median === null ? '—' : t('{0} мс', clientProbeMs.format(stats.median));
    row.insertCell().textContent = stats.range === null ? '—' : t('{0} мс', stats.range);
    if (focusId === item.id) select.focus();
  }
  $('#client-probe-history').hidden = !clientProbeHistory.length;
  $('#client-probe-empty').hidden = !!clientProbeHistory.length;

  const compared = clientProbeHistory.filter(item => clientProbeSelected.has(item.id)).reverse();
  $('#client-probe-comparison').hidden = compared.length !== 2;
  if (compared.length !== 2) return;
  $('#client-probe-compared').replaceChildren(...compared.map(item => {
    const block = document.createElement('div');
    const label = document.createElement('strong');
    label.textContent = `${clientProbeName(item)} · ${clientProbeDate.format(item.at)}`;
    const summary = document.createElement('p');
    summary.textContent = clientProbeSummary(item.samples);
    const failure = clientProbeFailureText(item.samples);
    if (failure) summary.append(document.createElement('br'), failure);
    block.append(label, summary);
    return block;
  }));
  const [before, after] = compared;
  const first = clientProbeValues(before.samples);
  const second = clientProbeValues(after.samples);
  const responses = clientProbeDelta.format(100 * (second.count / after.samples.length - first.count / before.samples.length));
  $('#client-probe-difference').textContent = before.target !== after.target
    ? t('Выбраны разные цели. Для расчёта разницы выберите замеры одной цели.')
    : first.median === null || second.median === null
      ? t('Изменение доли ответов {0} п. п. · для разницы задержек нужны ответы в обоих замерах.', responses)
      : t('Изменение медианы {0} мс · изменение доли ответов {1} п. п.',
          clientProbeDelta.format(second.median - first.median), responses);
}

function renderClientProbeControl() {
  const target = clientProbeTargets.get(clientProbeTarget.value);
  const description = t('Замер из браузера, до {0} секунд на каждый из {1} запросов.',
    clientProbeTimeout / 1000, clientProbeAttempts);
  $('#client-probe-note').textContent = target?.webfig
    ? `${description} ${t('Для WebFig считается получение HTTP-ответа. HTTPS требует доверенного сертификата.')}`
    : description;
  clientProbeTarget.disabled = !!clientProbeRun;
  $('#client-probe-start').disabled = !!clientProbeRun;
  $('#client-probe-cancel').hidden = !clientProbeRun;
}

function clientProbeStatus(message, failed = false) {
  const status = $('#client-probe-status');
  status.hidden = !message;
  status.textContent = message;
  status.classList.toggle('form-error', failed);
}

function loadClientProbeTargets() {
  const selected = clientProbeTarget.value;
  clientProbeTargets = new Map([['panel', { label: t('Веб-панель'), url: '/healthz' }]]);
  const scheme = location.protocol === 'https:' ? 'https' : 'http';
  for (const node of lab.nodes) {
    const port = node[scheme];
    if (kindOf(node) !== 'router' || !Number.isInteger(port) || port < 1 || port > 65535) continue;
    const url = new URL('/favicon.png', location.origin);
    url.port = String(port);
    clientProbeTargets.set(`webfig:${port}`, {
      label: `WebFig · ${node.name} · ${scheme.toUpperCase()}`, url: url.href, webfig: true,
    });
  }
  clientProbeTarget.replaceChildren(...[...clientProbeTargets].map(([key, target]) => new Option(target.label, key)));
  if (clientProbeTargets.has(selected)) clientProbeTarget.value = selected;
}

async function sampleClientConnection(target, signal) {
  const timer = AbortSignal.timeout(clientProbeTimeout);
  const started = performance.now();
  try {
    const response = await fetch(target.url, {
      mode: target.webfig ? 'no-cors' : 'same-origin',
      cache: 'no-store', credentials: 'omit', redirect: target.webfig ? 'follow' : 'error', referrerPolicy: 'no-referrer',
      signal: AbortSignal.any([timer, signal]),
    });
    if (!target.webfig && (!response.ok || (await response.json().catch(() => null))?.status !== 'ok')) {
      return timer.aborted ? 'timeout' : 'response';
    }
    const elapsed = performance.now() - started;
    return elapsed <= clientProbeTimeout ? Math.round(elapsed * 10) / 10 : 'timeout';
  } catch {
    return timer.aborted ? 'timeout' : 'network';
  }
}

$('#open-client-diagnostics').addEventListener('click', () => {
  loadClientProbeTargets();
  renderClientProbeControl();
  clientProbeStatus('');
  renderClientProbeHistory();
  clientDiagnostics.showModal();
});
clientProbeTarget.addEventListener('change', renderClientProbeControl);
$('#client-probe-cancel').addEventListener('click', () => clientProbeRun?.abort());
clientDiagnostics.addEventListener('close', () => clientProbeRun?.abort());
$('#client-probe-rows').addEventListener('change', event => {
  const input = event.target;
  if (!input.dataset.probeId) return;
  if (input.checked && clientProbeSelected.size < 2) clientProbeSelected.add(input.dataset.probeId);
  else clientProbeSelected.delete(input.dataset.probeId);
  renderClientProbeHistory(input.dataset.probeId);
});
$('#client-probe-form').addEventListener('submit', async event => {
  event.preventDefault();
  const targetKey = clientProbeTarget.value;
  const target = clientProbeTargets.get(targetKey);
  if (!target || clientProbeRun) return;
  const controller = clientProbeRun = new AbortController();
  const samples = [];
  renderClientProbeControl();
  try {
    for (let index = 0; index < clientProbeAttempts; index += 1) {
      clientProbeStatus(t('Запрос {0} из {1}…', index + 1, clientProbeAttempts));
      samples.push(await sampleClientConnection(target, controller.signal));
      if (controller.signal.aborted) {
        clientProbeStatus(t('Замер прерван.'));
        return;
      }
    }
    const at = Date.now();
    const nonce = crypto.getRandomValues(new Uint32Array(2)).join('-');
    const item = { id: `${at}-${nonce}`, at, label: target.label, target: targetKey, samples };
    const previous = new Map([...readClientProbeHistory(), ...clientProbeHistory].map(record => [record.id, record]));
    clientProbeHistory = [item, ...[...previous.values()].sort((a, b) => b.at - a.at)].slice(0, clientProbeHistoryLimit);
    let status = [clientProbeSummary(samples), clientProbeFailureText(samples)].filter(Boolean).join(' · ');
    try {
      localStorage.setItem(clientProbeStorage, JSON.stringify(clientProbeHistory));
    } catch {
      status += ` · ${t('История доступна до закрытия страницы.')}`;
    }
    clientProbeStatus(status, clientProbeValues(samples).count !== samples.length);
    renderClientProbeHistory();
  } finally {
    clientProbeRun = undefined;
    renderClientProbeControl();
  }
});

async function sendWave(resume) {
  if (waveRequestPending) return;
  const names = $('#wave-order').value.split(',').map(name => name.trim().toLowerCase()).filter(Boolean);
  const ids = names.map(name => lab.nodes.find(node => kindOf(node) === 'router' && node.name.toLowerCase() === name)?.id);
  if (!resume && (!ids.length || ids.some(id => id === undefined))) {
    $('#wave-status').textContent = t('Укажите имена CHR из текущей топологии');
    return;
  }
  waveRequestPending = $('#start-wave').disabled = $('#resume-wave').disabled = true;
  try {
    const { wave } = await api('/api/lab/wave', 'POST', { ids: resume ? [] : ids, resume,
      delaySeconds: $('#wave-delay').valueAsNumber, minimumMiB: $('#wave-minimum').valueAsNumber });
    waveRequestPending = false;
    renderWave(wave);
  } catch (error) {
    $('#wave-status').textContent = error.message;
  } finally {
    waveRequestPending = false;
  }
}

$('#wave-form').addEventListener('submit', event => { event.preventDefault(); void sendWave(false); });
$('#resume-wave').addEventListener('click', () => void sendWave(true));

function renderNewProjectControls() {
  if (!newProjectDialog.open) return;
  const blocked = resetPreview?.blocked || startable().some((node) => !['stopped', 'error'].includes(node.status));
  const ready = resetPreview && !blocked && !resetBusy;
  $('#new-project-confirm').disabled = !ready;
  projectBackupOption.disabled = !ready;
  $('#new-project-cancel').disabled = resetBusy;
  const status = $('#new-project-status');
  status.textContent = t(resetBusy ? (resetPreview ? 'Очищаем текущий проект…' : 'Проверяем текущий проект…')
    : blocked ? 'Остановите все CHR и ПК перед очисткой проекта'
      : resetPreview ? 'Все CHR и ПК остановлены' : '');
  status.classList.toggle('form-error', !!blocked);
}

function newProjectError(message = '') {
  const element = $('#new-project-error');
  element.textContent = message;
  element.hidden = !message;
}

function clearProjectBackupOption() {
  projectBackupOption.checked = false;
  $('#new-project-saved').hidden = true;
}

async function loadProjectResetPreview() {
  const data = await api('/api/lab/new-project');
  if (resetPreview && resetPreview.version !== data.version) clearProjectBackupOption();
  resetPreview = data;
  $('#new-project-description').textContent = t('Текущий проект «{0}»', data.title);
  $('#new-project-topology').textContent = [data.nodes, data.links, data.roles].join(' · ');
  for (const [kind, info] of Object.entries({ chr: data.disks.chr, pc: data.disks.pc, captures: data.captures })) {
    $(`#new-project-${kind}`).textContent = `${info.count} · ${projectFileSize(info.bytes)}`;
  }
  $('#new-project-pc-row').hidden = !data.disks.pc.count;
  $('#new-project-backups').textContent = data.backups;
  $('#new-project-backups-row').hidden = !data.backups;
  $('#new-project-files').hidden = false;
}

$('#new-project').addEventListener('click', async () => {
  resetPreview = null;
  resetBusy = true;
  clearProjectBackupOption();
  newProjectError();
  $('#new-project-files').hidden = true;
  $('#new-project-description').textContent = '';
  newProjectDialog.showModal();
  renderNewProjectControls();
  try {
    await loadProjectResetPreview();
  } catch (error) {
    newProjectError(error.message);
  } finally {
    resetBusy = false;
    renderNewProjectControls();
  }
});

$('#new-project-cancel').addEventListener('click', () => newProjectDialog.close());
newProjectDialog.addEventListener('cancel', (event) => {
  if (resetBusy || projectBackupDialog.open) event.preventDefault();
});

$('#new-project-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  if ($('#new-project-confirm').disabled) return;
  resetBusy = true;
  version += 1;
  writes += 1;
  newProjectError();
  renderNewProjectControls();
  try {
    const snapshot = await api('/api/lab/new-project', 'POST', { confirmed: true, version: resetPreview.version }, 0);
    newProjectDialog.close();
    restoreSnapshot(snapshot);
  } catch (error) {
    newProjectError(error.message);
    try {
      await loadProjectResetPreview();
    } catch {
      resetPreview = null;
      $('#new-project-files').hidden = true;
    }
  } finally {
    writes -= 1;
    resetBusy = false;
    renderNewProjectControls();
  }
});

function projectBackupStatus(message = '', failed = false) {
  const element = $('#project-backup-status');
  element.textContent = message;
  element.classList.toggle('form-error', failed);
  element.hidden = !message;
}

projectBackupOption.addEventListener('change', async () => {
  $('#new-project-saved').hidden = true;
  if (!projectBackupOption.checked) return;
  const name = $('#project-backup-name');
  const folder = $('#project-backup-folder');
  const save = $('#project-backup-save');
  name.value = resetPreview.title;
  folder.replaceChildren(new Option(folderBreadcrumb(''), ''));
  save.disabled = true;
  projectBackupStatus(t('Загружаем список…'));
  projectBackupDialog.showModal();
  try {
    const { folders } = await api('/api/configurations');
    if (!projectBackupDialog.open) return;
    folder.replaceChildren(new Option(folderBreadcrumb(''), ''),
      ...folders.map((path) => new Option(folderBreadcrumb(path), path)));
    if (folders.includes(configurationFolder)) folder.value = configurationFolder;
    save.disabled = false;
    projectBackupStatus();
  } catch (error) {
    projectBackupStatus(error.message, true);
  }
});

$('#project-backup-cancel').addEventListener('click', () => projectBackupDialog.close());
projectBackupDialog.addEventListener('keydown', (event) => {
  if (event.key !== 'Escape') return;
  event.preventDefault();
  if (!projectBackupBusy) projectBackupDialog.close();
});
projectBackupDialog.addEventListener('cancel', (event) => {
  if (projectBackupBusy) event.preventDefault();
});
projectBackupDialog.addEventListener('close', () => {
  if ($('#new-project-saved').hidden) clearProjectBackupOption();
  projectBackupOption.focus();
});

$('#project-backup-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const name = $('#project-backup-name');
  const folder = $('#project-backup-folder');
  const cancel = $('#project-backup-cancel');
  const save = $('#project-backup-save');
  if (save.disabled) return;
  projectBackupBusy = name.disabled = folder.disabled = cancel.disabled = save.disabled = true;
  projectBackupStatus(t('Сохраняем конфигурацию…'));
  try {
    const entry = await saveConfiguration(name.value, folder.value, projectBackupStatus);
    const saved = $('#new-project-saved');
    saved.textContent = t('Конфигурация «{0}» сохранена.', entry.name);
    saved.hidden = false;
    projectBackupDialog.close();
  } catch (error) {
    projectBackupStatus(error.message, true);
  } finally {
    projectBackupBusy = name.disabled = folder.disabled = cancel.disabled = save.disabled = false;
  }
});

$('#configurations').addEventListener('click', () => {
  configurationEstimateActive = undefined;
  configurationDialog.showModal();
  void configurationOperation(t('Загружаем список…'), async () => {
    await refreshConfigurations();
    return '';
  });
});

$('#new-configuration-folder').addEventListener('click', () => {
  const form = $('#new-folder-form');
  form.hidden = !form.hidden;
  if (!form.hidden) $('#new-folder-name').focus();
});

$('#new-folder-form').addEventListener('submit', (event) => {
  event.preventDefault();
  const input = $('#new-folder-name');
  void configurationOperation(t('Создаём папку…'), async () => {
    const { folder } = await api('/api/configurations/folders', 'POST', { name: input.value, parent: configurationFolder });
    expandedFolders.add(configurationFolder);
    configurationFolder = folder;
    expandedFolders.add(folder);
    input.value = '';
    event.target.hidden = true;
    await refreshConfigurations(null);
    $('#new-configuration-folder').focus();
    return t('Папка создана.');
  });
});

$('#download-configuration').addEventListener('click', (event) => {
  if (event.currentTarget.getAttribute('aria-disabled') === 'true') event.preventDefault();
});
$('#choose-configuration').addEventListener('click', () => $('#configuration-file').click());
$('#configuration-file').addEventListener('change', (event) => {
  const file = event.target.files[0];
  event.target.value = '';
  if (!file) return;
  const checkpoint = chooseCheckpoint(file.name);
  if (checkpoint === null) return;
  void configurationOperation(t('Проверяем архив и загружаем стенд…'), async () => {
    const query = checkpoint.trim() ? '?' + new URLSearchParams({ checkpoint: checkpoint.trim() }) : '';
    const response = await fetch('/api/lab/archive' + query, {
      method: 'POST', headers: { 'Content-Type': 'application/zip' }, body: file,
    });
    const snapshot = await response.json();
    if (!response.ok) throw new Error(localizeDiagnostic(snapshot.error) || `HTTP ${response.status}`);
    const message = restoreSnapshot(snapshot);
    if (snapshot.checkpoint) await refreshConfigurations(snapshot.checkpoint);
    return message;
  });
});

$('#save-configuration-form').addEventListener('submit', (event) => {
  event.preventDefault();
  if ($('#save-configuration').disabled) return;
  const name = $('#configuration-name');
  const title = name.value;
  const folder = configurationFolder;
  void configurationOperation(t('Проверяем работающие устройства…'), async () => {
    const plan = await api('/api/configurations/save-plan');
    if (!configurationDialog.open) return '';
    const managed = plan.nodes.length > 0;
    if (managed && !await confirmConfigurationSave(title, folder, plan)) return '';
    const progress = managed ? configurationSaveStatus : configurationStatus;
    const saved = t('Конфигурация сохранена в каталоге.');
    try {
      const entry = await saveConfiguration(title, folder, progress, managed ? {
        stopPlan: plan.plan, onJob: job => { if (job.nodes?.length) renderConfigurationSaveNodes(job.nodes); },
      } : {});
      name.value = '';
      progress(saved);
      await refreshConfigurations(entry);
      return saved;
    } catch (error) {
      if (managed) progress(error.message, true);
      throw error;
    } finally {
      if (managed) {
        const cancel = $('#configuration-save-cancel');
        cancel.textContent = t('Закрыть');
        cancel.disabled = false;
        cancel.focus();
      }
    }
  });
});

configurationList.addEventListener('click', (event) => {
  if (ignoreCatalogClick) return;
  const rename = event.target.closest('.catalog-rename-button');
  if (rename) {
    beginCatalogRename(rename.parentElement.querySelector('.catalog-entry'));
    return;
  }
  const button = event.target.closest('.catalog-entry');
  if (!button) return;
  if ('folder' in button.dataset) {
    const path = button.dataset.folder;
    if (path && path === configurationFolder && !configurationSelection && expandedFolders.has(path)) {
      expandedFolders.delete(path);
    } else {
      expandedFolders.add(path);
    }
    configurationFolder = path;
    configurationStatus('');
    void selectConfiguration(null);
    configurationList.querySelector(`[data-folder="${CSS.escape(path)}"]`)?.focus();
  } else {
    const entry = catalogEntry(button);
    if (!entry) return;
    void configurationOperation(t('Читаем схему конфигурации…'), async () => {
      await selectConfiguration(entry);
      return '';
    }).then(() => configurationList.querySelector('[data-configuration][aria-current=true]')?.focus());
  }
});

configurationList.addEventListener('keydown', (event) => {
  const row = event.target.closest('.catalog-row');
  if (event.key !== 'F2' || !row) return;
  event.preventDefault();
  beginCatalogRename(row.querySelector('.catalog-entry'));
});

function beginCatalogRename(button) {
  if (configurationBusy || !button) return;
  const folder = button.dataset.folder;
  const entry = catalogEntry(button);
  if (!folder && !entry) return;
  const existing = configurationList.querySelector('.catalog-rename input');
  if (existing) {
    existing.focus();
    return;
  }
  const form = document.createElement('form');
  form.className = 'catalog-rename';
  form.innerHTML = `<input type="text" required autocomplete="off">
    <button type="submit" class="catalog-rename-button" aria-label="${t('Сохранить имя')}" title="${t('Сохранить имя')}">${icon('check')}</button>
    <button type="button" class="catalog-rename-button" aria-label="${t('Отменить переименование')}" title="${t('Отмена')}">${icon('close')}</button>`;
  const input = form.querySelector('input');
  input.maxLength = folder ? 60 : 80;
  input.setAttribute('aria-label', folder ? t('Новое название папки') : t('Новое название конфигурации'));
  input.value = folder ? folderLabel(folder) : entry.name;
  const row = button.parentElement;
  const targetAttribute = folder ? 'data-folder' : 'data-configuration';
  function focusRow(value) {
    const target = configurationList.querySelector(`[${targetAttribute}="${CSS.escape(value)}"]`);
    target?.focus({ preventScroll: true });
  }
  function cancel() {
    renderConfigurationTree();
    focusRow(folder || entry.id);
  }
  form.querySelector('[type=button]').addEventListener('click', cancel);
  form.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && !configurationBusy) {
      event.preventDefault();
      event.stopPropagation();
      cancel();
    }
  });
  form.addEventListener('submit', (event) => {
    event.preventDefault();
    if (configurationBusy) return;
    const name = input.value;
    let updated = null;
    void configurationOperation(t('Переименовываем…'), async () => {
      if (folder) {
        const renamed = await api('/api/configurations/folders', 'PATCH', { folder, name });
        for (const expanded of [...expandedFolders]) {
          if (expanded === folder || expanded.startsWith(folder + '/')) {
            expandedFolders.delete(expanded);
            expandedFolders.add(renamed.folder + expanded.slice(folder.length));
          }
        }
        configurationFolder = renamed.folder;
        await refreshConfigurations(null);
        updated = renamed.folder;
      } else {
        const renamed = await api(configurationPath(entry), 'PATCH', { name });
        await refreshConfigurations(renamed);
        updated = renamed.id;
      }
      return t('Название изменено.');
    }).then(() => updated ? focusRow(updated) : input.focus());
  });
  row.replaceChildren(form);
  input.select();
}

function markConfigurationDrop(target) {
  if (configurationDropTarget === target) return;
  configurationDropTarget?.classList.remove('drop-folder');
  configurationDropTarget = target;
  target?.classList.add('drop-folder');
}

function clearConfigurationDrag() {
  configurationDrag?.button.classList.remove('dragging-archive');
  configurationList.classList.remove('moving-archive');
  configurationDrag = null;
  markConfigurationDrop(null);
}

function moveCatalogEntry(entry, folder) {
  if (!entry || entry.folder === folder) return;
  void configurationOperation(t('Перемещаем конфигурацию…'), async () => {
    const moved = await api(configurationPath(entry), 'PATCH', { folder });
    await refreshConfigurations(moved);
    return t('Конфигурация перемещена.');
  }).then(() => configurationList.querySelector('[data-configuration][aria-current=true]')?.focus());
}

configurationList.addEventListener('pointerdown', (event) => {
  if (event.button !== 0 || event.pointerType === 'touch' || configurationBusy) return;
  const button = event.target.closest('[data-configuration]');
  const entry = button && catalogEntry(button);
  if (!entry) return;
  configurationDrag = { entry, button, pointerId: event.pointerId, x: event.clientX, y: event.clientY, moved: false };
});

function configurationFolderAt(x, y, entry) {
  const target = document.elementFromPoint(x, y)?.closest('.catalog-row')?.querySelector('[data-folder]');
  return target && configurationList.contains(target) && target.dataset.folder !== entry.folder ? target : null;
}

document.addEventListener('pointermove', (event) => {
  const drag = configurationDrag;
  if (!drag || drag.pointerId !== event.pointerId) return;
  if (!drag.moved) {
    if (Math.hypot(event.clientX - drag.x, event.clientY - drag.y) < 6) return;
    drag.moved = true;
    drag.button.setPointerCapture(event.pointerId);
    drag.button.classList.add('dragging-archive');
    configurationList.classList.add('moving-archive');
  }
  event.preventDefault();
  const bounds = configurationList.getBoundingClientRect();
  if (event.clientX >= bounds.left && event.clientX <= bounds.right) {
    if (event.clientY >= bounds.top && event.clientY < bounds.top + 24) configurationList.scrollTop -= 12;
    if (event.clientY <= bounds.bottom && event.clientY > bounds.bottom - 24) configurationList.scrollTop += 12;
  }
  markConfigurationDrop(configurationFolderAt(event.clientX, event.clientY, drag.entry));
});

document.addEventListener('pointerup', (event) => {
  const drag = configurationDrag;
  if (!drag || drag.pointerId !== event.pointerId) return;
  const target = drag.moved && configurationFolderAt(event.clientX, event.clientY, drag.entry);
  clearConfigurationDrag();
  if (!drag.moved) return;
  event.preventDefault();
  ignoreCatalogClick = true;
  requestAnimationFrame(() => { ignoreCatalogClick = false; });
  if (target) moveCatalogEntry(drag.entry, target.dataset.folder);
});

document.addEventListener('pointercancel', (event) => {
  if (configurationDrag?.pointerId === event.pointerId) clearConfigurationDrag();
});
configurationDialog.addEventListener('close', clearConfigurationDrag);

configurationDestination.addEventListener('change', () => {
  const destination = configurationDestination.value;
  configurationDestination.value = '';
  if (destination) moveCatalogEntry(configurationSelection, destination.slice(1));
});

$('#delete-catalog-folder').addEventListener('click', () => {
  const folder = configurationFolder;
  if (!folder || configurationSelection || !emptyConfigurationFolders.has(folder)) return;
  void configurationOperation(t('Удаляем папку…'), async () => {
    await api('/api/configurations/folders', 'DELETE', { folder });
    expandedFolders.delete(folder);
    configurationFolder = folderParent(folder);
    await refreshConfigurations(null);
    return t('Папка удалена.');
  }).then(() => configurationList.querySelector('[data-folder][aria-current=true]')?.focus());
});

$('#load-catalog-entry').addEventListener('click', () => {
  const entry = configurationSelection;
  if (!entry) return;
  const checkpoint = chooseCheckpoint(entry.name);
  if (checkpoint === null) return;
  void configurationOperation(t('Проверяем архив и загружаем стенд…'), async () => {
    const snapshot = await api(configurationPath(entry, '/load'), 'POST', { checkpoint: checkpoint.trim() || null }, 0);
    const message = restoreSnapshot(snapshot);
    if (snapshot.checkpoint) await refreshConfigurations(snapshot.checkpoint);
    return message;
  });
});

$('#delete-catalog-entry').addEventListener('click', () => {
  const entry = configurationSelection;
  if (!entry || !window.confirm(t('Удалить «{0}» из каталога?', entry.name))) return;
  void configurationOperation(t('Удаляем конфигурацию…'), async () => {
    await api(configurationPath(entry), 'DELETE');
    await refreshConfigurations(null);
    return t('Конфигурация удалена.');
  });
});

const chrDialog = $('#chr-catalog');
const chrSelect = $('#new-routeros');
const chooseChrImage = $('#choose-chr-image');
const chrDate = new Intl.DateTimeFormat(uiLanguage, { dateStyle: 'medium' });
const chrStatuses = { ready: t('В стенде'), available: t('Доступен'), queued: t('В очереди'), downloading: t('Скачивается'),
  pausing: t('Приостанавливается'), paused: t('Приостановлена'), failed: t('Сбой') };
const chrChecked = new Set();
const chrNotes = new Map();
const chrTranslations = new Map();
const chrPackageDescriptions = new Map([
  ['calea', 'Сбор данных для выполнения требований CALEA (США)'],
  ['cmr', 'Централизованный мониторинг устройств RouterOS'],
  ['container', 'Запуск Linux-контейнеров в RouterOS'],
  ['dude', 'Сервер The Dude для мониторинга сети'],
  ['gps', 'Поддержка GPS-приёмников'],
  ['iot', 'Интеграция IoT, включая MQTT'],
  ['netinstall', 'Установка RouterOS на другие устройства по сети'],
  ['openflow', 'Управление потоками через контроллер OpenFlow'],
  ['rose-storage', 'Дисковые массивы и сетевые хранилища'],
  ['tr069-client', 'Удалённая настройка устройства через TR-069'],
  ['ups', 'Мониторинг и управление ИБП APC'],
  ['user-manager', 'RADIUS-сервер для управления доступом пользователей'],
  ['wireless', 'Драйверы Wi-Fi до 802.11ac и связи на 60 ГГц'],
  ['zerotier', 'Подключение к виртуальным сетям ZeroTier'],
]);
const chrPackages = new Map();
const chrImageHashes = new Map();
const chrPackageChoices = new Map();
let chrState = { defaultVersion: '7.25.2', releases: [], queue: [], updated: null };
let chrFocus = null;
let chrTab = 'details';
let chrBusy = '';
let chrMessage = '';
let chrRequest = 0;
let chrPollTimer;
let chrPollSession = 0;
let chrOptionsKey = '';
let chrChoiceEdited = false;
let chrCatalogChoice = null;

const chrBytes = (size) => t('{0} МБ', (size / (1024 * 1024)).toLocaleString(uiLanguage, { maximumFractionDigits: 1 }));
const packageBytes = (size) => size >= 1024 * 1024 ? chrBytes(size) : t('{0} КБ', Math.round(size / 1024).toLocaleString(uiLanguage));
const chrCanQueue = (release) => ['available', 'failed', 'paused'].includes(release.status);
const chrBadge = (state) => `<span class="chr-badge ${state}">${chrStatuses[state]}</span>`;
const chrDownloadUrl = (release) => `https://download.mikrotik.com/routeros/${encodeURIComponent(release)}`;
const chrPackagePath = (release, name) => `/api/chr/${encodeURIComponent(release)}/packages${name ? '/' + encodeURIComponent(name) : ''}`;
const packageChoices = (version) => {
  if (!chrPackageChoices.has(version)) chrPackageChoices.set(version, new Set());
  return chrPackageChoices.get(version);
};

function updateChrOptions() {
  const { defaultVersion, releases } = chrState;
  const defaultReady = releases.some((release) => release.version === defaultVersion && release.local);
  const options = [[defaultVersion, defaultReady ? t('{0} · по умолчанию', defaultVersion) : t('{0} · загрузка при первом запуске', defaultVersion)],
    ...releases.filter((release) => release.local && release.version !== defaultVersion).map((release) => [release.version, release.version])];
  const key = JSON.stringify(options);
  if (key === chrOptionsKey) return;
  chrOptionsKey = key;
  const current = chrSelect.value;
  chrSelect.replaceChildren(...options.map(([value, name]) => new Option(name, value)));
  chrSelect.value = chrChoiceEdited && options.some(([value]) => value === current) ? current : defaultVersion;
}

function displayedChrReleases() {
  const query = $('#chr-search').value.trim().toLowerCase();
  const channel = $('#chr-channel').value;
  const statusFilter = $('#chr-filter-status').value;
  return chrState.releases.filter((release) => release.version.toLowerCase().includes(query)
    && (!channel || release.channels.includes(channel))
    && (!statusFilter || release.local === (statusFilter === 'local')));
}

function renderChrCard() {
  const release = chrState.releases.find((item) => item.version === chrFocus);
  const title = $('#chr-card-heading');
  const body = $('#chr-card-body');
  $('.chr-card-tabs').hidden = !release;
  if (!release) {
    title.textContent = t('Выберите версию в таблице.');
    body.replaceChildren();
    return;
  }
  const number = escapeText(release.version);
  const published = release.published ? chrDate.format(new Date(release.published)) : '—';
  const isDefault = release.version === chrState.defaultVersion;
  title.innerHTML = `<h3>RouterOS ${number}</h3><p>${escapeText(release.channels.join(' · ') || 'CHR')} · ${published}
    ${chrBadge(release.status)}${isDefault ? ` <span class="chr-badge chr-default">${t('По умолчанию')}</span>` : ''}</p>`;
  $('#chr-details-tab').setAttribute('aria-pressed', chrTab === 'details');
  $('#chr-notes-tab').setAttribute('aria-pressed', chrTab === 'notes');
  $('#chr-packages-tab').setAttribute('aria-pressed', chrTab === 'packages');
  if (chrTab === 'packages') {
    renderChrPackages(body, release.version);
    return;
  }
  if (chrTab === 'details') {
    const localFile = release.source === 'local';
    const checksum = release.sha256 || chrImageHashes.get(release.version);
    const inUse = lab.nodes.some((node) => kindOf(node) === 'router' && (node.routeros_version || '7.25.2') === release.version);
    const deleteReason = isDefault ? 'Сначала выберите другую версию по умолчанию'
      : inUse ? 'Этот образ используется CHR в текущей топологии' : '';
    body.innerHTML = `<dl class="chr-facts">
      <div><dt>${t('Файл образа CHR')}</dt><dd><code>chr-${number}.img${localFile ? '' : '.zip'}</code></dd></div>
      <div><dt>${t('Формат')}</dt><dd>RAW (.img), x86-64</dd></div>
      ${release.size ? `<div><dt>${t(localFile ? 'Размер диска' : 'Размер ZIP')}</dt><dd>${chrBytes(release.size)}</dd></div>` : ''}
      <div><dt>${t('Источник')}</dt><dd>${localFile ? t('Локальный файл') : 'download.mikrotik.com'}</dd></div>
      ${release.local ? `<div><dt>${t('SHA-256 диска')}</dt><dd><code class="chr-image-hash">${escapeText(checksum || '—')}</code></dd></div>` : ''}
    </dl>
    <div class="chr-card-actions">
      ${release.local && !isDefault ? `<button type="button" class="button light" data-chr-default>${t('Сделать по умолчанию')}</button>` : ''}
      <a class="button catalog-link" href="https://mikrotik.com/download/chr" target="_blank" rel="noopener noreferrer">${icon('external')}${t('Сайт MikroTik')}</a>
      ${release.downloaded ? `<button type="button" class="button light chr-package-delete" data-chr-delete
        ${deleteReason ? `disabled title="${t(deleteReason)}"` : ''}>${icon('trash')}${t('Удалить образ и пакеты')}</button>` : ''}
    </div>${release.downloaded && deleteReason ? `<p class="form-note">${t(deleteReason)}</p>` : ''}`;
    if (release.local && !checksum && !chrImageHashes.has(release.version)) {
      chrImageHashes.set(release.version, '');
      void api(`/api/chr/${release.version}/image`).then(({ sha256 }) => {
        chrImageHashes.set(release.version, sha256);
        if (chrDialog.open && chrFocus === release.version && chrTab === 'details') renderChrCard();
      }).catch(() => {});
    }
    return;
  }
  const notes = chrNotes.get(release.version);
  if (notes?.text) {
    const source = `${chrDownloadUrl(release.version)}/CHANGELOG`;
    const translation = chrTranslations.get(release.version);
    const showTranslation = translation?.show;
    body.innerHTML = `<div class="chr-card-actions">
      ${uiLanguage === 'en' ? '' : `<button class="button light" type="button" data-notes-translate ${translation?.pending ? 'disabled' : ''}>
        ${t(translation?.pending ? 'Переводим…' : showTranslation ? 'Показать оригинал' : 'Перевести')}</button>`}
      <a class="button catalog-link" href="${source}" target="_blank" rel="noopener noreferrer">${icon('external')}${t('Оригинал MikroTik')}</a>
    </div>${translation?.error ? `<p class="form-error" role="alert">${escapeText(translation.error)}</p>` : ''}
    <pre class="chr-notes" lang="${showTranslation ? uiLanguage : 'en'}" translate="no" aria-busy="${!!translation?.pending}">${escapeText(showTranslation ? translation.text : notes.text)}</pre>`;
    return;
  }
  body.innerHTML = notes?.error ? `<p class="form-error">${escapeText(notes.error)}</p><button class="button light" type="button" data-notes-retry>${t('Повторить')}</button>`
      : `<p role="status">${t('Загрузка changelog…')}</p>`;
}

function chrPackageRows(packages, checked, installed = null) {
  return `<ul class="chr-package-list">${packages.map((item) => {
    const available = !item.local && chrCanQueue(item);
    const installedHere = installed?.includes(item.name);
    const selectable = installed ? item.local && !installedHere : available;
    const description = t(chrPackageDescriptions.get(item.name) ?? 'Описание пакета отсутствует');
    return `<li class="chr-package-row"><label>
      <input type="checkbox" data-package-check="${item.name}" aria-label="${t('Выбрать пакет {0}', item.name)}"
        ${selectable ? '' : 'disabled'} ${checked.has(item.name) && selectable ? 'checked' : ''}>
      <span><code>${escapeText(item.name)}</code>
        <small class="chr-package-description">${escapeText(description)}</small>
        <small>${item.size ? packageBytes(item.size) + ' · ' : ''}x86</small>
      </span>
      </label>
      ${installedHere || item.local ? `<span class="chr-badge ready">${t(installedHere ? 'Установлен на CHR' : 'Скачан')}</span>` : chrBadge(item.status)}
      ${item.local ? `<button type="button" class="button light chr-package-delete" data-package-delete="${item.name}"
        aria-label="${t('Удалить скачанный пакет')} ${item.name}" title="${t('Удалить скачанный пакет')}">${icon('trash')}</button>` : ''}
    </li>`;
  }).join('')}</ul>`;
}

function renderChrPackages(body, version) {
  const listing = chrPackages.get(version);
  if (!listing) {
    body.innerHTML = `<p role="status">${t('Загрузка списка пакетов…')}</p>`;
    return;
  }
  const checked = packageChoices(version);
  const jobs = new Map((chrState.packageQueue || []).filter((job) => job.version === version).map((job) => [job.name, job]));
  const packages = listing.packages.map((item) => {
    const status = jobs.get(item.name)?.status || item.status;
    return { ...item, status, local: status === 'ready' };
  });
  const count = packages.filter((item) => chrCanQueue(item) && checked.has(item.name)).length;
  body.innerHTML = `${listing.warning ? `<p class="form-error">${escapeText(localizeDiagnostic(listing.warning))}</p>
    <button class="button light" type="button" data-package-refresh>${t('Повторить')}</button>` : ''}
    ${packages.length ? chrPackageRows(packages, checked) : listing.warning ? '' : `<p>${t('В этой версии нет доступных пакетов x86.')}</p>`}
    ${packages.length ? `<div class="chr-card-actions"><button type="button" class="button confirm" data-package-download
      ${count ? '' : 'disabled'}>${icon('download')}${t('Скачать пакеты ({0})', count)}</button></div>` : ''}`;
}

async function loadChrPackages(version = chrFocus, refresh = false) {
  if (!version || (!refresh && chrPackages.has(version))) return;
  try {
    chrPackages.set(version, await api(chrPackagePath(version), 'GET', null, 16000));
  } catch (error) {
    chrPackages.set(version, { packages: [], warning: error.message });
  }
  renderChrCatalog();
}

const devicePackagesDialog = $('#device-packages-dialog');
const devicePackageList = $('#device-packages-list');
const devicePackageInstall = $('#device-packages-install');
const deviceSelection = new Set();
const installStatus = {
  queued: 'Пакеты ожидают установки',
  downloading: 'Загрузка пакетов целевой версии…',
  uploading: 'Передача пакетов на CHR…',
  restarting: 'CHR перезагружается и устанавливает пакеты…',
  ready: 'Установка подтверждена RouterOS.',
};
let devicePackageTarget;
let deviceInfo;
let deviceError = '';
let deviceWorking = false;
let devicePackageTimer;
let devicePackageRequest = 0;

function packageInstallationActive(info) {
  return ['queued', 'downloading', 'uploading', 'restarting'].includes(info?.operation?.status);
}

function updateDevicePackageActions() {
  devicePackageInstall.disabled = !deviceInfo?.canInstall || !deviceSelection.size || deviceWorking;
  for (const button of devicePackageList.querySelectorAll('[data-package-delete]')) {
    button.disabled = deviceWorking || packageInstallationActive(deviceInfo);
  }
}

function renderDevicePackages() {
  const operation = deviceInfo?.operation;
  const status = $('#device-packages-status');
  const error = deviceError || (operation?.status === 'failed' ? localizeDiagnostic(operation.error) : '');
  const message = installStatus[operation?.status]
    || (!deviceInfo ? 'Загрузка списка пакетов…' : !deviceInfo.canInstall ? 'Запустите CHR и дождитесь доступности SSH' : '');
  status.classList.toggle('form-error', !!error);
  status.textContent = error || t(message);
  const installed = deviceInfo?.installed || [];
  const cached = deviceInfo?.packages || [];
  const packages = [...cached, ...installed.filter((name) => name !== 'routeros' && !cached.some((item) => item.name === name))
    .map((name) => ({ name }))].sort((a, b) => a.name.localeCompare(b.name));
  for (const name of deviceSelection) {
    if (installed.includes(name) || !cached.some((item) => item.name === name)) deviceSelection.delete(name);
  }
  const markup = packages.length ? chrPackageRows(packages, deviceSelection, installed)
    : deviceInfo ? `<p class="form-note">${t('Скачайте пакеты этой версии в каталоге RouterOS.')}</p>` : '';
  if (devicePackageList.dataset.markup !== markup) {
    devicePackageList.dataset.markup = markup;
    devicePackageList.innerHTML = markup;
  }
  updateDevicePackageActions();
}

function setDevicePackageInfo(info) {
  deviceInfo = { ...info, installed: info.installed ?? deviceInfo?.installed };
  if (info.version && devicePackageTarget) {
    devicePackageTarget.version = info.version;
    $('#device-packages-version').textContent = `RouterOS ${info.version} · x86`;
  }
}

async function loadDevicePackages(target, inventory = false) {
  clearTimeout(devicePackageTimer);
  const request = ++devicePackageRequest;
  try {
    const info = await api(`/api/nodes/${target.id}/packages${inventory || !deviceInfo?.installed ? '?inventory=1' : ''}`, 'GET', null, 15000);
    if (devicePackageTarget !== target || request !== devicePackageRequest) return;
    setDevicePackageInfo(info);
    deviceError = '';
  } catch (error) {
    if (devicePackageTarget !== target || request !== devicePackageRequest) return;
    deviceError = localizeDiagnostic(error.message);
  }
  renderDevicePackages();
  if (packageInstallationActive(deviceInfo) || !deviceInfo?.canInstall && !deviceError) {
    devicePackageTimer = setTimeout(() => loadDevicePackages(target), 1500);
  }
}

function openDevicePackages(node) {
  const target = { id: node.id, name: node.name, version: node.installed_routeros_version || node.routeros_version || '7.25.2' };
  devicePackageTarget = target;
  deviceInfo = null;
  deviceError = '';
  deviceWorking = false;
  deviceSelection.clear();
  $('#device-packages-title').textContent = t('{0} · Пакеты RouterOS', target.name);
  $('#device-packages-version').textContent = `RouterOS ${target.version} · x86`;
  renderDevicePackages();
  devicePackagesDialog.showModal();
  void loadDevicePackages(target, true);
}

devicePackagesDialog.addEventListener('close', () => {
  clearTimeout(devicePackageTimer);
  devicePackageTarget = null;
});
$('#device-packages-catalog').addEventListener('click', () => {
  const target = devicePackageTarget;
  if (!target || chrDialog.open) return;
  chrDialog.addEventListener('close', () => {
    if (devicePackagesDialog.open && devicePackageTarget === target && !deviceWorking) {
      void loadDevicePackages(target);
    }
  }, { once: true });
  void openChrCatalog(target.version, 'packages');
});
devicePackageList.addEventListener('change', (event) => {
  const name = event.target.dataset.packageCheck;
  if (!name) return;
  if (event.target.checked) deviceSelection.add(name);
  else deviceSelection.delete(name);
  updateDevicePackageActions();
});
devicePackageList.addEventListener('click', async (event) => {
  const name = event.target.closest('[data-package-delete]')?.dataset.packageDelete;
  const target = devicePackageTarget;
  if (!name || !target || deviceWorking || packageInstallationActive(deviceInfo)
      || !window.confirm(t('Удалить скачанный файл {0}?', `${name}-${target.version}.npk`))) return;
  deviceWorking = true;
  clearTimeout(devicePackageTimer);
  ++devicePackageRequest;
  updateDevicePackageActions();
  try {
    applyChrState(await api(chrPackagePath(target.version, name), 'DELETE'));
    chrPackages.delete(target.version);
    if (devicePackageTarget === target) await loadDevicePackages(target);
  } catch (error) {
    if (devicePackageTarget === target) deviceError = localizeDiagnostic(error.message);
  } finally {
    if (devicePackageTarget === target) {
      deviceWorking = false;
      renderDevicePackages();
    }
  }
});
devicePackageInstall.addEventListener('click', async () => {
  const target = devicePackageTarget;
  const names = [...deviceSelection];
  if (!target || devicePackageInstall.disabled
      || !window.confirm(t('Установить пакеты {0} на {1} и перезагрузить CHR?', names.join(', '), target.name))) return;
  deviceWorking = true;
  clearTimeout(devicePackageTimer);
  ++devicePackageRequest;
  updateDevicePackageActions();
  try {
    const info = await api(`/api/nodes/${target.id}/packages`, 'POST',
      { packages: names, expectedVersion: target.version, reboot: true });
    if (devicePackageTarget !== target) return;
    deviceError = '';
    setDevicePackageInfo(info);
    devicePackageTimer = setTimeout(() => loadDevicePackages(target), 750);
  } catch (error) {
    if (devicePackageTarget === target) deviceError = localizeDiagnostic(error.message);
  } finally {
    if (devicePackageTarget === target) {
      deviceWorking = false;
      renderDevicePackages();
    }
  }
});

async function toggleChrTranslation() {
  const release = chrFocus;
  if (uiLanguage === 'en' || !chrNotes.get(release)?.text) return;
  const current = chrTranslations.get(release);
  if (current?.pending) return;
  if (current?.text) {
    current.show = !current.show;
    renderChrCard();
    return;
  }
  chrTranslations.set(release, { pending: true });
  renderChrCard();
  try {
    const data = await api(`/api/chr/${encodeURIComponent(release)}/changelog/translation`,
      'POST', { language: uiLanguage }, 65000);
    chrTranslations.set(release, { text: data.text, show: true });
  } catch (error) {
    chrTranslations.set(release, { error: error.message });
  }
  if (chrFocus === release && chrTab === 'notes') renderChrCard();
}

async function loadChrNotes(release = chrFocus, retry = false) {
  if (!release || chrNotes.get(release)?.pending || (chrNotes.has(release) && !retry)) return;
  chrNotes.set(release, { pending: true });
  if (chrFocus === release && chrTab === 'notes') renderChrCard();
  try {
    chrNotes.set(release, await api(`/api/chr/${encodeURIComponent(release)}/changelog`, 'GET', null, 18000));
  } catch (error) {
    chrNotes.set(release, { error: error.message });
  }
  if (chrFocus === release && chrTab === 'notes') renderChrCard();
}

function renderChrCatalog() {
  if (!chrDialog.open) return;
  const releases = displayedChrReleases();
  const previousFocus = chrFocus;
  if (chrState.releases.length && !releases.some((release) => release.version === chrFocus)) {
    chrFocus = releases[0]?.version ?? null;
  }
  chooseChrImage.hidden = !chrCatalogChoice;
  chooseChrImage.disabled = !chrCatalogChoice || !!chrBusy
    || !releases.some((release) => release.version === chrFocus && release.local
      && release.version !== chrCatalogChoice.excludedVersion);
  const selectable = releases.filter(chrCanQueue);
  const chosen = selectable.filter((release) => chrChecked.has(release.version));
  const selectAll = $('#chr-select-all');
  selectAll.checked = selectable.length > 0 && chosen.length === selectable.length;
  selectAll.indeterminate = chosen.length > 0 && !selectAll.checked;
  selectAll.disabled = !selectable.length;
  const rows = $('#chr-rows');
  const focused = rows.contains(document.activeElement) ? document.activeElement : null;
  const rowMarkup = releases.map((release) => {
    const key = encodeURIComponent(release.version);
    const checked = chrChecked.has(release.version);
    const date = release.published ? chrDate.format(new Date(release.published)) : '—';
    return `<tr data-chr-release="${key}" class="${chrFocus === release.version ? 'focused' : checked ? 'checked' : ''}">
      <td>${chrCanQueue(release) ? `<input type="checkbox" data-chr-check="${key}" aria-label="${t('Выбрать RouterOS {0}', key)}" ${checked ? 'checked' : ''}>` : ''}</td>
      <td><button class="chr-version-button" type="button" data-chr-open="${key}" aria-pressed="${chrFocus === release.version}"><code>${escapeText(release.version)}</code></button>
        ${release.version === chrState.defaultVersion ? `<span class="chr-badge chr-default">${t('По умолчанию')}</span>` : ''}</td>
      <td>${escapeText(release.channels.join(', ') || '—')}</td><td>${date}</td><td>${chrBadge(release.status)}</td></tr>`;
  }).join('') || `<tr><td colspan="5">${t('Версии не найдены.')}</td></tr>`;
  if (rows.dataset.markup !== rowMarkup) {
    rows.dataset.markup = rowMarkup;
    rows.innerHTML = rowMarkup;
    const attribute = focused?.getAttributeNames().find((name) => name.startsWith('data-chr-'));
    if (attribute) rows.querySelector(`[${attribute}="${CSS.escape(focused.getAttribute(attribute))}"]`)?.focus({ preventScroll: true });
  }
  $('#chr-status').textContent = chrMessage || (chrState.updated ? t('Список обновлён {0}', configurationDate.format(new Date(chrState.updated))) : t('Обновите список версий с сайта MikroTik.'));
  $('#chr-refresh').disabled = !!chrBusy;
  $('#chr-choice-count').textContent = t('Выбрано образов: {0}', chrChecked.size);
  $('#chr-clear').disabled = !chrChecked.size || !!chrBusy;
  $('#chr-download').disabled = !chrChecked.size || !!chrBusy;
  $('#chr-download').lastChild.textContent = chrChecked.size ? t('Скачать выбранные ({0})', chrChecked.size) : t('Скачать выбранные');
  const jobs = [...chrState.queue, ...(chrState.packageQueue || [])];
  $('#chr-queue-section').hidden = !jobs.length;
  const queue = $('#chr-queue');
  const queueMarkup = jobs.map((job) => {
    const progress = job.total ? `max="${job.total}" value="${Math.min(job.received, job.total)}"` : '';
    const label = job.name ? `${job.name}-${job.version}.npk` : job.version;
    const size = job.name ? packageBytes : chrBytes;
    const retryPackage = job.name ? ` data-package-retry="${job.name}"` : '';
    const badge = job.name && job.status === 'ready' ? `<span class="chr-badge ready">${t('Скачан')}</span>` : chrBadge(job.status);
    return `<li class="chr-job"><header><code>${escapeText(label)}</code>${badge}</header>
      ${['downloading', 'pausing'].includes(job.status) || job.received && ['paused', 'failed'].includes(job.status)
        ? `<progress ${progress} aria-label="${escapeText(label)}"></progress><p>${size(job.received)}${job.total ? ' ' + t('из {0}', size(job.total)) : ''}</p>` : ''}
      ${job.status === 'failed' ? `<p>${escapeText(localizeDiagnostic(job.error) || t('Загрузка не завершена'))}</p>` : ''}
      ${['paused', 'failed'].includes(job.status) ? `<button type="button" class="button light" data-chr-retry="${encodeURIComponent(job.version)}"${retryPackage}>
        ${t(job.status === 'paused' || !job.name && job.received ? 'Продолжить загрузку' : 'Повторить')}</button>` : ''}
      ${!job.name && ['queued', 'downloading'].includes(job.status) ? `<button type="button" class="button light" data-chr-pause="${job.version}">${t('Приостановить')}</button>` : ''}
      ${!job.name && ['paused', 'failed'].includes(job.status) ? `<button type="button" class="button light" data-chr-discard="${job.version}">${t('Отменить загрузку')}</button>` : ''}
      </li>`;
  }).join('');
  if (queue.dataset.markup !== queueMarkup) {
    queue.dataset.markup = queueMarkup;
    queue.innerHTML = queueMarkup;
  }
  const packageKey = chrTab === 'packages' ? [chrPackages.get(chrFocus), [...packageChoices(chrFocus)],
    (chrState.packageQueue || []).filter((job) => job.version === chrFocus).map(({ name, status }) => [name, status])] : null;
  const cardKey = JSON.stringify([chrState.releases.find((release) => release.version === chrFocus), chrTab,
    chrState.defaultVersion, packageKey, lab.nodes.some((node) => kindOf(node) === 'router' && node.routeros_version === chrFocus)]);
  if ($('#chr-card-heading').dataset.key !== cardKey) {
    $('#chr-card-heading').dataset.key = cardKey;
    renderChrCard();
  }
  if (previousFocus !== chrFocus && chrTab === 'notes') void loadChrNotes();
  if (previousFocus !== chrFocus && chrTab === 'packages') void loadChrPackages();
}

function applyChrState(state) {
  chrState = state;
  for (const release of state.releases) {
    if (!chrCanQueue(release)) chrChecked.delete(release.version);
  }
  updateChrOptions();
  if (chrChangeDialog.open && !chrChangePending) updateChrChangeOptions();
  renderChrCatalog();
}

async function readChrState() {
  if (chrBusy) return;
  const serial = ++chrRequest;
  try {
    const state = await api('/api/chr');
    if (serial === chrRequest) applyChrState(state);
  } catch (error) {
    if (serial === chrRequest && chrDialog.open) {
      chrMessage = error.message;
      renderChrCatalog();
    }
  }
}

async function changeChr(path, body, message, method = 'POST') {
  if (chrBusy) return;
  chrBusy = path;
  ++chrRequest;
  chrMessage = message;
  renderChrCatalog();
  try {
    applyChrState(await api(path, method, body, 22000));
    chrMessage = '';
    return true;
  } catch (error) {
    chrMessage = error.message;
    return false;
  } finally {
    chrBusy = '';
    renderChrCatalog();
  }
}

function scheduleChrPoll(session) {
  if (!chrDialog.open || session !== chrPollSession) return;
  chrPollTimer = setTimeout(async () => {
    await readChrState();
    scheduleChrPoll(session);
  }, 1200);
}

async function openChrCatalog(version = null, tab = 'details', choice = null) {
  if (chrDialog.open) return;
  const session = ++chrPollSession;
  chrMessage = '';
  chrTab = tab;
  chrCatalogChoice = choice;
  if (version) chrFocus = version;
  delete $('#chr-card-heading').dataset.key;
  chrDialog.showModal();
  renderChrCatalog();
  await readChrState();
  if (!chrDialog.open || session !== chrPollSession) return;
  renderChrCatalog();
  if (!chrState.updated && !chrMessage) {
    void changeChr('/api/chr/refresh', {}, t('Обновление списка MikroTik…'));
  }
  if (chrTab === 'packages') void loadChrPackages();
  scheduleChrPoll(session);
}

$('#open-chr-catalog').addEventListener('click', () => void openChrCatalog());
$('#chr-catalog-from-form').addEventListener('click', () => void openChrCatalog(chrSelect.value, 'details', {
  apply(version) {
    updateChrOptions();
    chrChoiceEdited = true;
    chrSelect.value = version;
  },
}));
chooseChrImage.addEventListener('click', () => {
  if (chooseChrImage.disabled || !chrCatalogChoice) return;
  chrCatalogChoice.apply(chrFocus);
  chrDialog.close();
});
chrDialog.addEventListener('close', () => {
  ++chrPollSession;
  clearTimeout(chrPollTimer);
  chrCatalogChoice = null;
});
$('#chr-refresh').addEventListener('click', () => changeChr('/api/chr/refresh', {}, t('Обновление списка MikroTik…')));
$('#chr-download').addEventListener('click', () => changeChr('/api/chr/downloads', { versions: [...chrChecked] }, t('Добавление в очередь…')));
$('#chr-clear').addEventListener('click', () => { chrChecked.clear(); renderChrCatalog(); });
for (const selector of ['#chr-search', '#chr-channel', '#chr-filter-status']) {
  $(selector).addEventListener('input', renderChrCatalog);
}
$('#chr-select-all').addEventListener('change', (event) => {
  for (const release of displayedChrReleases().filter(chrCanQueue)) {
    if (event.target.checked) chrChecked.add(release.version);
    else chrChecked.delete(release.version);
  }
  renderChrCatalog();
});
$('#chr-rows').addEventListener('change', (event) => {
  if (!event.target.dataset.chrCheck) return;
  const release = decodeURIComponent(event.target.dataset.chrCheck);
  if (event.target.checked) chrChecked.add(release);
  else chrChecked.delete(release);
  renderChrCatalog();
});
$('#chr-rows').addEventListener('click', (event) => {
  const row = event.target.closest('tr[data-chr-release]');
  if (!row || event.target.closest('input[type="checkbox"]')) return;
  chrFocus = decodeURIComponent(row.dataset.chrRelease);
  if (chrTab === 'notes') void loadChrNotes();
  if (chrTab === 'packages') void loadChrPackages();
  renderChrCatalog();
});
$('#chr-details-tab').addEventListener('click', () => { chrTab = 'details'; renderChrCatalog(); });
$('#chr-notes-tab').addEventListener('click', () => { chrTab = 'notes'; void loadChrNotes(); renderChrCatalog(); });
$('#chr-packages-tab').addEventListener('click', () => { chrTab = 'packages'; void loadChrPackages(); renderChrCatalog(); });
$('#chr-card-body').addEventListener('change', (event) => {
  const name = event.target.dataset.packageCheck;
  if (!name) return;
  const checked = packageChoices(chrFocus);
  if (event.target.checked) checked.add(name);
  else checked.delete(name);
  const count = $('#chr-card-body').querySelectorAll('[data-package-check]:checked:not(:disabled)').length;
  const button = $('#chr-card-body [data-package-download]');
  button.lastChild.textContent = t('Скачать пакеты ({0})', count);
  button.disabled = !count;
});

async function queueChrPackages(version, names) {
  if (await changeChr(chrPackagePath(version), { packages: names }, t('Добавление в очередь…'))) {
    for (const name of names) packageChoices(version).delete(name);
    renderChrCatalog();
  }
}

$('#chr-card-body').addEventListener('click', (event) => {
  const version = chrFocus;
  const deletePackage = event.target.closest('[data-package-delete]')?.dataset.packageDelete;
  if (deletePackage && window.confirm(t('Удалить скачанный файл {0}?', `${deletePackage}-${version}.npk`))) {
    void changeChr(chrPackagePath(version, deletePackage), {}, t('Удаляем пакет…'), 'DELETE').then((changed) => {
      if (changed) void loadChrPackages(version, true);
    });
  }
  if (event.target.closest('[data-package-refresh]')) void loadChrPackages(version, true);
  if (event.target.closest('[data-package-download]')) {
    const names = [...$('#chr-card-body').querySelectorAll('[data-package-check]:checked:not(:disabled)')].map((input) => input.dataset.packageCheck);
    if (names.length) void queueChrPackages(version, names);
  }
  if (event.target.closest('[data-chr-delete]') && window.confirm(t('Удалить образ RouterOS {0} и все скачанные пакеты этой версии?', version))) {
    void changeChr(`/api/chr/${encodeURIComponent(version)}/image`, {}, t('Удаляем образ и пакеты…'), 'DELETE').then((changed) => {
      if (changed) {
        chrPackages.delete(version);
        chrImageHashes.delete(version);
        packageChoices(version).clear();
      }
    });
  }
  if (event.target.closest('[data-notes-retry]')) void loadChrNotes(chrFocus, true);
  if (event.target.closest('[data-notes-translate]')) void toggleChrTranslation();
  if (event.target.closest('[data-chr-default]')) {
    void changeChr('/api/chr/default', { version: chrFocus }, t('Сохранение версии по умолчанию…'));
  }
});
$('#chr-queue').addEventListener('click', (event) => {
  const discard = event.target.closest('[data-chr-discard]')?.dataset.chrDiscard;
  if (discard) {
    if (window.confirm(t('Отменить загрузку RouterOS {0} и удалить частичный файл?', discard))) {
      void changeChr(`/api/chr/${discard}/downloads`, {}, t('Отменяем загрузку…'), 'DELETE');
    }
    return;
  }
  const pause = event.target.closest('[data-chr-pause]')?.dataset.chrPause;
  if (pause) {
    void changeChr(`/api/chr/${pause}/downloads/pause`, {}, t('Приостанавливаем загрузку…'));
    return;
  }
  const retry = event.target.closest('[data-chr-retry]');
  if (retry?.dataset.packageRetry) {
    void queueChrPackages(decodeURIComponent(retry.dataset.chrRetry), [retry.dataset.packageRetry]);
    return;
  }
  if (retry) void changeChr('/api/chr/downloads', { versions: [decodeURIComponent(retry.dataset.chrRetry)] }, t('Повтор загрузки…'));
});

const chrUploadDialog = $('#chr-upload-dialog');
const chrUploadForm = $('#chr-upload-form');
const chrUploadFile = $('#chr-upload-file');
const chrUploadVersion = $('#chr-upload-version');
const chrUploadStatus = $('#chr-upload-status');
let chrUploadPending = false;

$('#open-chr-upload').addEventListener('click', () => {
  chrUploadForm.reset();
  chrUploadStatus.textContent = '';
  chrUploadDialog.showModal();
});
$('#chr-upload-close').addEventListener('click', () => chrUploadDialog.close());
chrUploadDialog.addEventListener('cancel', (event) => {
  if (chrUploadPending) event.preventDefault();
});
chrUploadFile.addEventListener('change', () => {
  const version = chrUploadFile.files[0]?.name.match(/(?:^|[^\d])([67]\.\d{1,3}(?:\.\d{1,3})?(?:(?:beta|rc)\d{1,3})?)(?=\.|-|_|$)/i)?.[1];
  if (version) chrUploadVersion.value = version.toLowerCase();
});
chrUploadForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  if (chrUploadPending) return;
  const file = chrUploadFile.files[0];
  const version = chrUploadVersion.value.trim();
  const format = file?.name.split('.').at(-1).toLowerCase();
  if (!file || !['zip', 'img'].includes(format)) {
    chrUploadStatus.textContent = t('Укажите версию RouterOS и файл .img или .zip');
    return;
  }
  const params = new URLSearchParams({ version, format, sha256: $('#chr-upload-hash').value.trim() });
  const controls = [...chrUploadForm.elements];
  chrUploadStatus.textContent = t('Передаём и проверяем файл…');
  chrUploadPending = true;
  controls.forEach((element) => { element.disabled = true; });
  try {
    const response = await fetch(`/api/chr/upload?${params}`, { method: 'POST', headers: { 'Content-Type': 'application/octet-stream' }, body: file });
    const data = await response.json();
    if (!response.ok) throw new Error(localizeDiagnostic(data.error) || `HTTP ${response.status}`);
    chrFocus = version;
    chrTab = 'details';
    for (const selector of ['#chr-search', '#chr-channel', '#chr-filter-status']) $(selector).value = '';
    ++chrRequest;
    applyChrState(data);
    chrUploadDialog.close();
  } catch (error) {
    chrUploadStatus.textContent = error.message;
  } finally {
    chrUploadPending = false;
    controls.forEach((element) => { element.disabled = false; });
  }
});

const chrChangeDialog = $('#chr-change-dialog');
const chrChangeForm = $('#chr-change-form');
const chrChangeCurrent = $('#chr-change-current');
const chrChangeVersion = $('#chr-change-version');
const chrChangeConfirm = $('#chr-change-confirm');
const chrChangeStatus = $('#chr-change-status');
let chrChangeTarget;
let chrChangePending = false;

function updateChrImageConfirm() {
  $('#chr-change-submit').disabled = chrChangePending || !chrChangeVersion.value || !chrChangeConfirm.checked;
}

function updateChrChangeOptions(preferred = chrChangeVersion.value) {
  const versions = chrState.releases.filter((release) => release.local && release.version !== chrChangeTarget.version)
    .map((release) => release.version);
  const { options } = chrChangeVersion;
  if (options.length !== versions.length || versions.some((version, index) => options[index].value !== version)) {
    chrChangeVersion.replaceChildren(...versions.map((version) => new Option(version, version)));
  }
  if (versions.includes(preferred)) chrChangeVersion.value = preferred;
  updateChrImageConfirm();
  const missingImage = t('Скачайте другой образ в каталоге RouterOS.');
  if (!versions.length) chrChangeStatus.textContent = missingImage;
  else if (chrChangeStatus.textContent === missingImage) chrChangeStatus.textContent = '';
}

async function openChrImageChange(node) {
  const target = { id: node.id, version: node.routeros_version };
  chrChangeTarget = target;
  chrChangeForm.reset();
  chrChangeVersion.replaceChildren();
  $('#chr-change-submit').disabled = true;
  chrChangeCurrent.textContent = t('{0} · текущая версия RouterOS {1}', node.name, target.version);
  chrChangeStatus.textContent = '';
  chrChangeDialog.showModal();
  await readChrState();
  if (chrChangeTarget !== target || !chrChangeDialog.open) return;
  updateChrChangeOptions();
}

$('#chr-change-close').addEventListener('click', () => chrChangeDialog.close());
chrChangeConfirm.addEventListener('change', updateChrImageConfirm);
$('#chr-change-catalog').addEventListener('click', () => {
  void openChrCatalog(chrChangeVersion.value || chrChangeTarget.version, 'details', {
    excludedVersion: chrChangeTarget.version,
    apply: updateChrChangeOptions,
  });
});
chrChangeDialog.addEventListener('cancel', (event) => {
  if (chrChangePending) event.preventDefault();
});
chrChangeForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  if (!chrChangeTarget || chrChangePending || !chrChangeVersion.value || !chrChangeConfirm.checked) return;
  const { id } = chrChangeTarget;
  const imageVersion = chrChangeVersion.value;
  const controls = [...chrChangeForm.elements];
  chrChangePending = true;
  ++writes;
  ++version;
  controls.forEach((element) => { element.disabled = true; });
  chrChangeStatus.textContent = t('Сохраняем прежний диск и меняем образ…');
  try {
    const result = await api(`/api/nodes/${id}/image`, 'POST', { version: imageVersion, confirmed: true }, 120000);
    if (writes === 1) apply(result.snapshot);
    notify(result.backup ? t('Образ заменён. Резервная копия сохранена в {0}', result.backup) : t('Образ заменён.'));
    chrChangeDialog.close();
  } catch (error) {
    chrChangeStatus.textContent = error.message;
  } finally {
    chrChangePending = false;
    controls.forEach((element) => { element.disabled = false; });
    updateChrImageConfirm();
    --writes;
  }
});

updateChrOptions();
chrSelect.addEventListener('change', () => { chrChoiceEdited = true; });

const newResources = $('#new-chr-resources');
const newChrProfile = $('#new-chr-profile');
const newNatSettings = $('#new-nat-settings');
const newNatMode = $('#new-nat-mode');
const newNatInterface = $('#new-nat-interface');
let newNatLoad = 0;
let suggestedNewName = '';
const settingsResources = $('#settings-chr-resources');
const resourceChoices = { memory_mib: [256, 512, 1024, 2048, 4096], vcpus: [1, 2, 4] };
for (const fields of [newResources, settingsResources]) {
  for (const select of fields.querySelectorAll('select')) {
    for (const value of resourceChoices[select.name]) select.add(new Option(String(value), String(value)));
  }
}

function readResources(fields) {
  return Object.fromEntries([...fields.querySelectorAll('select')].map((select) => [select.name, Number(select.value)]));
}

function showNatInterfaces(select, interfaces, chosen = '') {
  select.replaceChildren(new Option(t('Автовыбор по маршруту при подключении'), ''));
  for (const { name, addresses } of interfaces) {
    select.add(new Option([name, ...addresses].join(' · '), name));
  }
  if (chosen && !interfaces.some(({ name }) => name === chosen)) {
    const unavailable = new Option(`${chosen} · ${t('Исходящий интерфейс NAT недоступен')}`, chosen);
    unavailable.disabled = true;
    select.add(unavailable);
  }
  select.value = chosen;
}

async function loadNewNatInterfaces(load) {
  const status = $('#new-nat-status');
  showNatInterfaces(newNatInterface, []);
  newNatInterface.disabled = true;
  status.textContent = t('Загрузка исходящих интерфейсов…');
  status.hidden = false;
  const isCurrent = () => newNatLoad === load && $('#new-device').open;
  try {
    const { interfaces } = await api('/api/nat/interfaces');
    if (!isCurrent()) return;
    showNatInterfaces(newNatInterface, interfaces);
    status.hidden = true;
  } catch {
    if (!isCurrent()) return;
    status.textContent = t('Список интерфейсов недоступен. Можно использовать автовыбор.');
  } finally {
    if (isCurrent()) newNatInterface.disabled = false;
  }
}

function nextDeviceName(prefix) {
  let next = 1;
  while (lab.nodes.some((node) => node.name.toLowerCase() === `${prefix}${next}`.toLowerCase())) next += 1;
  return `${prefix}${next}`;
}

function applyNewChrProfile() {
  const profile = lab.chrProfiles?.[newChrProfile.value];
  if (!profile) return;
  const name = $('#new-name');
  const suggestion = nextDeviceName(profile.prefix);
  if (!name.value || name.value === suggestedNewName) name.value = suggestion;
  suggestedNewName = suggestion;
  $('#new-ports').value = profile.ports;
  for (const select of newResources.querySelectorAll('select')) select.value = profile[select.name];
  const notes = [chrProfileHardware(profile), t('В CHR используются виртуальные Ethernet-порты. Число портов, RAM и vCPU можно изменить.')];
  $('#new-device-note').textContent = notes.filter(Boolean).join('. ');
}

function setNewKind(kind) {
  const type = kinds[kind];
  $('#new-name').value = suggestedNewName = nextDeviceName(type.prefix);
  $('#new-ports').value = type.ports;
  $('#new-ports').max = portLimits[kind];
  $('#new-ports-field').hidden = ['nat', 'pc', 'linux', 'physical'].includes(kind);
  $('#new-ports').disabled = $('#new-ports-field').hidden;
  $('#new-routeros-field').hidden = kind !== 'router';
  chrSelect.disabled = kind !== 'router';
  newResources.hidden = kind !== 'router';
  const natLoad = ++newNatLoad;
  newNatSettings.hidden = kind !== 'nat';
  if (kind === 'nat') {
    newNatMode.value = 'internet';
    void loadNewNatInterfaces(natLoad);
  }
  $('#new-device-note').textContent = type.note;
  const profiles = kind === 'router' ? Object.entries(lab.chrProfiles ?? {}) : [];
  $('#new-chr-profile-field').hidden = !profiles.length;
  newChrProfile.replaceChildren();
  const groups = {};
  const categoryLabels = { router: 'Маршрутизаторы', switch: 'Коммутаторы', ap: 'Точки доступа' };
  for (const [id, profile] of profiles) {
    if (profile.category === 'generic') {
      newChrProfile.add(new Option(chrProfileLabel(profile), id));
      continue;
    }
    const category = profile.category;
    if (!groups[category]) {
      groups[category] = document.createElement('optgroup');
      groups[category].label = t(categoryLabels[category]);
      newChrProfile.add(groups[category]);
    }
    groups[category].append(new Option(profile.model, id));
  }
  if (profiles.length) {
    applyNewChrProfile();
  } else {
    for (const select of newResources.querySelectorAll('select')) select.selectedIndex = 0;
  }
}

newChrProfile.addEventListener('change', applyNewChrProfile);

function openAdd(position, kind) {
  if (!hasLoaded || $('#new-device').open) return;
  const offset = mapProjection?.offset ?? { x: 0, y: 0 };
  nodePlacement = { x: position.x - offset.x, y: position.y - offset.y };
  $('#new-kind').value = kind;
  setNewKind(kind);
  chrChoiceEdited = false;
  chrSelect.value = chrState.defaultVersion;
  if (kind === 'router') void readChrState();
  $('#new-comment').value = '';
  fillRoleSelect($('#new-role'));
  $('#form-error').hidden = true;
  $('#new-device').showModal();
  $('#new-name').select();
}

function addInView(kind) {
  const rect = viewport.getBoundingClientRect();
  const point = canvasPoint(rect.left + rect.width * .53, rect.top + rect.height * .44);
  while (mapProjection.nodes.some(node => {
    const position = mapPosition(node);
    return Math.abs(position.x - point.x) < 138 && Math.abs(position.y - point.y) < 100;
  })) {
    point.y += 52;
  }
  openAdd(point, kind);
}

function moveEquipmentPicker({ x, y }) {
  const { width, height } = equipmentPicker.getBoundingClientRect();
  const { clientWidth, clientHeight } = document.documentElement;
  palettePosition = {
    x: Math.max(8, Math.min(x, clientWidth - width - 8)),
    y: Math.max(8, Math.min(y, clientHeight - height - 8)),
  };
  equipmentPicker.style.left = `${palettePosition.x}px`;
  equipmentPicker.style.top = `${palettePosition.y}px`;
}

function closeEquipmentPicker() {
  equipmentPicker.hidden = true;
  addNodeButton.setAttribute('aria-expanded', 'false');
  if (paletteMove && equipmentPickerHandle.hasPointerCapture(paletteMove.id)) {
    equipmentPickerHandle.releasePointerCapture(paletteMove.id);
  }
  addNodeButton.focus();
}

addNodeButton.addEventListener('click', () => {
  if (roleMapAssignment?.busy) return;
  closeRoleWorkspace(false);
  if (!equipmentPicker.hidden) {
    closeEquipmentPicker();
    return;
  }
  equipmentPicker.hidden = false;
  addNodeButton.setAttribute('aria-expanded', 'true');
  const canvas = viewport.getBoundingClientRect();
  moveEquipmentPicker(palettePosition ?? { x: canvas.right - equipmentPicker.offsetWidth - 14, y: canvas.top + 16 });
  equipmentPicker.querySelector('.palette').focus();
});

$('#close-equipment-picker').addEventListener('click', closeEquipmentPicker);
equipmentPicker.addEventListener('keydown', (event) => {
  if (event.key !== 'Escape') return;
  event.preventDefault();
  event.stopPropagation();
  closeEquipmentPicker();
});
equipmentPickerHandle.addEventListener('pointerdown', (event) => {
  if (event.button !== 0 || paletteMove || event.target.closest('button')) return;
  event.preventDefault();
  const { left, top } = equipmentPicker.getBoundingClientRect();
  paletteMove = { id: event.pointerId, x: event.clientX - left, y: event.clientY - top };
  equipmentPickerHandle.setPointerCapture(event.pointerId);
  equipmentPickerHandle.classList.add('moving');
});
equipmentPickerHandle.addEventListener('pointermove', (event) => {
  if (paletteMove?.id === event.pointerId) {
    moveEquipmentPicker({ x: event.clientX - paletteMove.x, y: event.clientY - paletteMove.y });
  }
});
equipmentPickerHandle.addEventListener('lostpointercapture', (event) => {
  if (paletteMove?.id !== event.pointerId) return;
  paletteMove = null;
  equipmentPickerHandle.classList.remove('moving');
});
window.addEventListener('resize', () => {
  if (!equipmentPicker.hidden) moveEquipmentPicker(palettePosition);
});

$('#new-kind').addEventListener('change', (event) => setNewKind(event.target.value));
for (const palette of equipmentPicker.querySelectorAll('.palette[data-kind]')) {
  const { kind } = palette.dataset;
  palette.addEventListener('click', () => addInView(kind));
  palette.addEventListener('dragstart', (event) => {
    paletteDrag = kind;
    event.dataTransfer.setData('text/plain', kinds[kind].label);
    event.dataTransfer.effectAllowed = 'copy';
  });
  palette.addEventListener('dragend', () => {
    paletteDrag = null;
    viewport.classList.remove('drop-target');
  });
}
viewport.addEventListener('dragover', (event) => {
  if (!paletteDrag) return;
  event.preventDefault();
  event.dataTransfer.dropEffect = 'copy';
  viewport.classList.add('drop-target');
});
viewport.addEventListener('dragleave', (event) => {
  if (!viewport.contains(event.relatedTarget)) viewport.classList.remove('drop-target');
});
viewport.addEventListener('drop', (event) => {
  if (!paletteDrag) return;
  event.preventDefault();
  viewport.classList.remove('drop-target');
  openAdd(canvasPoint(event.clientX, event.clientY), paletteDrag);
  paletteDrag = null;
});

$('#cancel-add').addEventListener('click', () => $('#new-device').close());
$('#new-device-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const name = $('#new-name').value;
  $('#create-device').disabled = true;
  $('#form-error').hidden = true;
  try {
    const kind = $('#new-kind').value;
    const snapshot = await change('/api/nodes', 'POST', {
      name, kind, ports: +$('#new-ports').value,
      ...(activeSiteId ? { site: activeSiteId } : {}),
      ...(kind === 'router' && chrChoiceEdited ? { routeros_version: chrSelect.value } : {}),
      ...(kind === 'router' && newChrProfile.value ? { chr_profile: newChrProfile.value } : {}),
      ...(kind === 'router' ? readResources(newResources) : {}),
      ...(kind === 'nat' ? { nat: { mode: newNatMode.value, interface: newNatInterface.value } } : {}),
      role: $('#new-role').value,
      comment: $('#new-comment').value,
      x: coordinate(nodePlacement.x), y: coordinate(nodePlacement.y),
    }, false);
    $('#new-device').close();
    const node = snapshot.nodes.find((item) => item.name === name);
    select('node', node.id);
    if (kind === 'physical') void openExternalSettings(node);
  } catch (error) {
    $('#form-error').textContent = error.message;
    $('#form-error').hidden = false;
  } finally {
    $('#create-device').disabled = false;
  }
});

function zoom(factor) {
  const middleX = (viewport.scrollLeft + viewport.clientWidth / 2 - world.offsetLeft) / scale;
  const middleY = (viewport.scrollTop + viewport.clientHeight / 2) / scale;
  autoFit = false;
  scale = clamp(scale * factor, .01, 1.7);
  sizeWorld();
  viewport.scrollLeft = middleX * scale + world.offsetLeft - viewport.clientWidth / 2;
  viewport.scrollTop = middleY * scale - viewport.clientHeight / 2;
}
$('#zoom-in').addEventListener('click', () => zoom(1.19));
$('#zoom-out').addEventListener('click', () => zoom(1 / 1.19));

function syncFreePortsButton() {
  freePortsButton.setAttribute('aria-pressed', String(showFreePorts));
  freePortsButton.title = t(showFreePorts ? 'Скрыть свободные порты' : 'Показать свободные порты');
}

syncFreePortsButton();
freePortsButton.addEventListener('click', () => {
  if (gesture) return;
  showFreePorts = !showFreePorts;
  savePortView();
  syncFreePortsButton();
  if (!showFreePorts) armed = null;
  if (groupArrangement) updateGroupArrangement();
  else renderCanvas();
});
$('#fit').addEventListener('click', () => {
  autoFit = true;
  sizeWorld();
  viewport.scrollTo(0, 0);
});
new ResizeObserver(sizeWorld).observe(viewport);
void poll();

let settingsLoad = 0;
let settingsScriptRevision;
let settingsScriptMode;
let settingsScriptSaving = false;

async function openSettings(id, mode) {
  const node = nodeById(id);
  const dialog = $('#node-settings');
  if (!node || dialog.open) return;
  const load = ++settingsLoad;
  settingsScriptRevision = undefined;
  settingsScriptMode = undefined;
  dialog.dataset.id = id;
  dialog.dataset.mode = mode;
  const titles = { name: t('Редактировать устройство'), ports: t('Порты'), script: t('Скрипт запуска'),
    resources: t('Ресурсы CHR'), nat: t('Настроить NAT') };
  $('#settings-title').textContent = `${node.name} · ${titles[mode]}`;
  $('#settings-identity').hidden = mode !== 'name';
  const name = $('#settings-name-input');
  name.required = mode === 'name';
  name.value = node.name;
  $('#settings-comment-input').value = node.comment ?? '';
  fillRoleSelect($('#settings-role'), roleOf(node)?.id);
  $('#settings-ports').hidden = mode !== 'ports';
  $('#settings-nat').hidden = mode !== 'nat';
  settingsResources.hidden = mode !== 'resources';
  if (mode === 'resources') {
    for (const select of settingsResources.querySelectorAll('select')) {
      select.value = node[select.name] ?? resourceChoices[select.name][0];
    }
  }
  $('#settings-script').hidden = mode !== 'script';
  $('#open-rsc-from-script').hidden = mode !== 'script';
  $('#settings-error').hidden = true;
  const scriptField = $('#script-content');
  const scriptMode = $('#script-mode');
  const submit = $('#settings-form [type=submit]');
  const adapt = $('#open-rsc-from-script');
  scriptField.value = '';
  scriptMode.value = 'always';
  adapt.disabled = scriptField.disabled = scriptMode.disabled = mode === 'script';
  submit.disabled = mode === 'script' || mode === 'nat';
  if (mode === 'nat') {
    $('#settings-nat-mode').value = node.nat?.mode ?? 'internet';
    showNatInterfaces($('#settings-nat-interface'), []);
  }
  if (mode === 'ports') {
    $('#port-choices').innerHTML = Array.from({ length: portLimits[kindOf(node)] }, (_, index) => {
      const port = index + 1;
      const link = linkAt([id, port]);
      return `<label class="port-choice"><input type="checkbox" value="${port}"
              ${node.ports.includes(port) ? 'checked' : ''} ${link ? 'disabled' : ''}>
              <code>ether${port}</code>${link ? `<small>${t('Подключён')}</small>` : ''}</label>`;
    }).join('');
  }
  dialog.showModal();
  if (mode === 'name') name.select();
  if (mode === 'script' || mode === 'nat') {
    try {
      const data = await api(mode === 'script' ? `/api/nodes/${id}/startup-script` : '/api/nat/interfaces');
      if (settingsLoad !== load || !dialog.open) return;
      if (mode === 'script') {
        scriptField.value = data.script;
        settingsScriptRevision = data.revision;
        settingsScriptMode = scriptMode.value = data.mode;
        adapt.disabled = scriptField.disabled = scriptMode.disabled = false;
      } else {
        showNatInterfaces($('#settings-nat-interface'), data.interfaces, node.nat?.interface);
      }
      submit.disabled = false;
    } catch (error) {
      if (settingsLoad !== load || !dialog.open) return;
      const message = $('#settings-error');
      message.textContent = error.message;
      message.hidden = false;
    }
  }
}

$('#cancel-settings').addEventListener('click', () => $('#node-settings').close());
$('#node-settings').addEventListener('cancel', (event) => {
  if (settingsScriptSaving) event.preventDefault();
});
$('#node-settings').addEventListener('close', () => {
  $('#script-content').value = '';
});
$('#settings-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const dialog = $('#node-settings');
  const error = $('#settings-error');
  const submit = event.currentTarget.querySelector('[type=submit]');
  if (submit.disabled) return;
  submit.disabled = true;
  error.hidden = true;
  const savingScript = dialog.dataset.mode === 'script';
  const scriptField = $('#script-content');
  const scriptMode = $('#script-mode');
  const cancel = $('#cancel-settings');
  const adapt = $('#open-rsc-from-script');
  let settings;
  switch (dialog.dataset.mode) {
    case 'name':
      settings = { name: $('#settings-name-input').value, comment: $('#settings-comment-input').value,
        role: $('#settings-role').value };
      break;
    case 'ports':
      settings = { ports: [...$('#port-choices').querySelectorAll('input:checked')].map((input) => Number(input.value)) };
      break;
    case 'resources':
      settings = readResources(settingsResources);
      break;
    case 'nat':
      settings = { nat: { mode: $('#settings-nat-mode').value, interface: $('#settings-nat-interface').value } };
      break;
  }
  try {
    if (savingScript) {
      settingsScriptSaving = cancel.disabled = adapt.disabled = scriptField.disabled = scriptMode.disabled = true;
      await saveStartupScript(dialog.dataset.id, scriptField.value, settingsScriptRevision, scriptMode.value, settingsScriptMode);
    } else {
      await change(`/api/nodes/${dialog.dataset.id}/settings`, 'PATCH', settings, false);
    }
    dialog.close();
  } catch (failure) {
    error.textContent = failure.message;
    error.hidden = false;
  } finally {
    if (savingScript) settingsScriptSaving = cancel.disabled = adapt.disabled = scriptField.disabled = scriptMode.disabled = false;
    submit.disabled = false;
  }
});

const topologyImport = $('#topology-import');
const topologyImportManifest = $('#topology-import-manifest');
const topologyImportFiles = $('#topology-import-files');
const topologyImportPreview = $('#topology-import-preview');
const topologyImportDevices = $('#topology-import-devices');
const topologyImportLinks = $('#topology-import-links');
const topologyImportStatus = $('#topology-import-status');
let topologyDraft;

function syncTopologyImport() {
  const { plan, devices, links, busy, dirty } = topologyDraft;
  const editable = plan && !busy;
  topologyImportPreview.hidden = !plan;
  topologyImportManifest.disabled = topologyImportFiles.disabled = busy;
  for (const button of topologyImport.querySelectorAll('form button')) button.disabled = busy;
  const check = $('#topology-import-check');
  check.textContent = t(plan ? 'Обновить предпросмотр' : 'Проверить файлы');
  check.disabled = busy || !(topologyDraft.manifest || topologyImportManifest.files.length);
  $('#topology-import-apply').disabled = !editable || dirty || !devices.size;
  if (!plan) return;
  const chosenPorts = new Set(plan.links.filter(link => links.has(link.id)).flatMap(link =>
    [link.a.join(':'), link.b.join(':')]));
  for (const field of topologyImportDevices.querySelectorAll('input, select')) {
    field.disabled = !editable || field.hasAttribute('data-unavailable');
  }
  for (const field of topologyImportLinks.querySelectorAll('input')) {
    const link = plan.links[Number(field.value) - 1];
    field.checked = links.has(link.id);
    field.disabled = !editable || !link.valid || ![link.a, link.b].every(([name]) => devices.has(name))
      || (!field.checked && [link.a, link.b].some(end => chosenPorts.has(end.join(':'))));
  }
}

function renderTopologyImport() {
  const { plan, devices, mappings } = topologyDraft;
  topologyImportDevices.replaceChildren();
  topologyImportLinks.replaceChildren();
  if (plan) {
    for (const row of plan.devices) {
      const card = document.createElement('article');
      card.className = 'topology-import-row';
      const label = document.createElement('label');
      const field = document.createElement('input');
      field.type = 'checkbox';
      field.value = row.name;
      field.checked = devices.has(row.name);
      field.toggleAttribute('data-unavailable', !!row.error);
      const title = document.createElement('strong');
      title.textContent = row.name;
      const info = document.createElement('small');
      const ports = row.ports.length > 1 ? 'ether1–ether' + row.ports.at(-1) : 'ether1';
      info.textContent = [kinds[row.kind].label, row.version, ports, row.rsc].filter(Boolean).join(' · ');
      label.append(field, title);
      card.append(label, info);
      if (row.error) {
        const error = document.createElement('p');
        error.className = 'form-error';
        error.textContent = localizeDiagnostic(row.error);
        card.append(error);
      }
      if (row.adaptation) {
        const details = document.createElement('details');
        details.open = !!row.adaptation.missing.length;
        const summary = document.createElement('summary');
        summary.textContent = t('Адаптированный скрипт запуска');
        details.append(summary);
        const current = mappings[row.name] ?? {};
        for (const entry of row.adaptation.interfaces) {
          const label = document.createElement('label');
          const select = document.createElement('select');
          select.dataset.device = row.name;
          select.dataset.interface = entry.name;
          if (!entry.suggested) select.add(new Option(t('Без сопоставления'), ''));
          for (const port of row.ports) select.add(new Option('ether' + port, 'ether' + port));
          select.value = current[entry.name] || entry.suggested;
          label.append(entry.name, select);
          details.append(label);
        }
        const code = document.createElement('pre');
        code.className = 'rsc-code';
        code.tabIndex = 0;
        code.textContent = row.adaptation.script || t('Нет переносимых команд');
        details.append(code);
        if (row.adaptation.excluded.length) {
          const list = document.createElement('ul');
          for (const issue of row.adaptation.excluded) {
            const item = document.createElement('li');
            item.textContent = t(issue.kind === 'hardware' ? 'Строка {0} · аппаратная настройка'
              : 'Строка {0} · неподдерживаемая команда или параметр', issue.line);
            list.append(item);
          }
          const note = document.createElement('strong');
          note.textContent = t('Исключённые строки');
          details.append(note, list);
        }
        card.append(details);
      }
      topologyImportDevices.append(card);
    }
    for (const link of plan.links) {
      const label = document.createElement('label');
      label.className = 'topology-import-row';
      const field = document.createElement('input');
      field.type = 'checkbox';
      field.value = link.id;
      const title = document.createElement('span');
      title.textContent = [link.a, link.b].map(([name, port]) => name + ' · ether' + port).join(' ↔ ');
      const flags = document.createElement('small');
      flags.textContent = [
        topologyDraft.observationNotes.get(['ether' + link.a[1], link.b[0], 'ether' + link.b[1]].join('/'))
          || (link.uncertain && t('Неопределённая связь')), link.conflict && t('Конфликт портов'),
        !link.valid && t('Недоступный порт или связь с тем же устройством'),
      ].filter(Boolean).join(' · ');
      label.append(field, title);
      if (flags.textContent) label.append(flags);
      topologyImportLinks.append(label);
    }
    if (!plan.links.length) topologyImportLinks.textContent = t('Связей в черновике нет');
  }
  syncTopologyImport();
}

function showTopologyImportStatus(error = '') {
  const { devices, links, plan, dirty } = topologyDraft;
  topologyImportStatus.classList.toggle('form-error', !!error);
  topologyImportStatus.textContent = error || (plan ? t(dirty ? 'Обновить предпросмотр'
    : 'Выбрано устройств: {0}, связей: {1}', devices.size, links.size) : '');
}

function openTopologyImport(manifest = null, observationNotes = new Map()) {
  topologyDraft = { plan: null, devices: new Set(), links: new Set(), mappings: Object.create(null),
    busy: false, dirty: false, manifest, observationNotes };
  topologyImportManifest.value = topologyImportFiles.value = '';
  topologyImport.querySelector('.topology-import-files').hidden = Boolean(manifest);
  $('#topology-import-file-hint').hidden = Boolean(manifest);
  $('#topology-import-neighbor-hint').hidden = !manifest;
  $('#topology-import-check').hidden = Boolean(manifest);
  renderTopologyImport();
  showTopologyImportStatus();
  topologyImport.showModal();
  if (manifest) void checkTopologyImport();
}

$('#open-topology-import').addEventListener('click', () => openTopologyImport());
topologyImport.addEventListener('cancel', (event) => {
  if (topologyDraft.busy) event.preventDefault();
});
topologyImport.addEventListener('close', () => {
  topologyImportManifest.value = topologyImportFiles.value = '';
  topologyImportDevices.replaceChildren();
  topologyImportLinks.replaceChildren();
  topologyDraft = null;
});

for (const input of [topologyImportManifest, topologyImportFiles]) {
  input.addEventListener('change', () => {
    topologyDraft.plan = null;
    topologyDraft.mappings = Object.create(null);
    renderTopologyImport();
    showTopologyImportStatus();
  });
}

$('#topology-import-example').addEventListener('click', () => {
  const manifest = {
    devices: [
      { name: 'R1', kind: 'router', ports: 2 },
      { name: 'SW1', kind: 'switch', ports: 3 },
      { name: 'PC1', kind: 'pc', ports: 1 },
    ],
    links: [
      { a: ['R1', 1], b: ['SW1', 1] }, { a: ['SW1', 2], b: ['PC1', 1], uncertain: true },
    ],
  };
  const url = URL.createObjectURL(new Blob([JSON.stringify(manifest, null, 2) + '\n'], { type: 'application/json' }));
  const link = document.createElement('a');
  link.href = url;
  link.download = 'topology-draft.json';
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});

topologyImportDevices.addEventListener('change', ({ target }) => {
  const draft = topologyDraft;
  if (target instanceof HTMLSelectElement) {
    const mapping = draft.mappings[target.dataset.device] ??= Object.create(null);
    if (target.value) mapping[target.dataset.interface] = target.value;
    else delete mapping[target.dataset.interface];
    draft.dirty = true;
  } else if (target.checked) draft.devices.add(target.value);
  else {
    draft.devices.delete(target.value);
    for (const link of draft.plan.links) {
      if ([link.a[0], link.b[0]].includes(target.value)) draft.links.delete(link.id);
    }
  }
  syncTopologyImport();
  showTopologyImportStatus();
});
topologyImportLinks.addEventListener('change', ({ target }) => {
  const id = Number(target.value);
  if (target.checked) topologyDraft.links.add(id);
  else topologyDraft.links.delete(id);
  syncTopologyImport();
  showTopologyImportStatus();
});

async function checkTopologyImport() {
  const draft = topologyDraft;
  const file = topologyImportManifest.files[0];
  if (!(file || draft.manifest) || draft.busy) return;
  const exports = [...topologyImportFiles.files];
  const maxBytes = 2 * 1024 ** 2;
  const oversized = () => new Error(t('Превышен допустимый размер файлов черновика (2 МиБ на запрос, 128 КиБ на .rsc).'));
  draft.busy = true;
  syncTopologyImport();
  try {
    if (exports.length > 64 || (file?.size ?? 0) + exports.reduce((size, exported) => size + exported.size, 0) > maxBytes
        || exports.some(exported => exported.size > 128 * 1024)) throw oversized();
    if (new Set(exports.map(exported => exported.name)).size !== exports.length) {
      throw new Error(t('Выбраны файлы .rsc с одинаковыми именами'));
    }
    let manifest = draft.manifest;
    if (file) {
      try { manifest = JSON.parse((await file.text()).replace(/^\uFEFF/, '')); }
      catch { throw new Error(t('Некорректный JSON черновика')); }
    }
    const mappings = Object.assign(Object.create(null), draft.mappings);
    if (Array.isArray(manifest?.devices)) {
      for (const { name, mapping } of manifest.devices.filter(entry => entry && typeof entry.name === 'string')) {
        if (!Object.hasOwn(mappings, name) && mapping !== undefined) mappings[name] = mapping;
      }
    }
    const scripts = Object.fromEntries(await Promise.all(exports.map(async item => [item.name, await item.text()])));
    const body = { manifest, scripts, mappings };
    if (new TextEncoder().encode(JSON.stringify(body)).length > maxBytes) throw oversized();
    const plan = await api('/api/lab/topology-import', 'POST', body, 20000);
    if (draft !== topologyDraft || !topologyImport.open) return;
    const availableBefore = new Set(draft.plan?.devices.filter(row => !row.error).map(row => row.name));
    const devices = new Set(plan.devices.filter(row => !row.error && (!availableBefore.has(row.name)
      || draft.devices.has(row.name))).map(row => row.name));
    const links = new Set(plan.links.filter(link => {
      const endpoints = [link.a[0], link.b[0]];
      if (!link.valid || !endpoints.every(name => devices.has(name))) return false;
      if (draft.plan && endpoints.every(name => draft.devices.has(name))) return draft.links.has(link.id);
      return !link.uncertain && !link.conflict;
    }).map(link => link.id));
    Object.assign(draft, { plan, devices, links, mappings, dirty: false });
    renderTopologyImport();
    showTopologyImportStatus();
  } catch (error) {
    if (draft === topologyDraft && topologyImport.open) showTopologyImportStatus(error.message);
  } finally {
    draft.busy = false;
    if (draft === topologyDraft && topologyImport.open) syncTopologyImport();
  }
}

$('#topology-import-check').addEventListener('click', checkTopologyImport);

$('#topology-import-apply').addEventListener('click', async () => {
  const draft = topologyDraft;
  if (!draft.plan || !draft.devices.size || draft.dirty || draft.busy) return;
  draft.busy = true;
  syncTopologyImport();
  try {
    await change('/api/lab/topology-import', 'PATCH',
      { draft: draft.plan.draft, devices: [...draft.devices], links: [...draft.links] }, false);
    topologyImport.close();
    if (draft.manifest) systemSettings.close();
    else configurationDialog.close();
    notify(t('Черновик добавлен в топологию.'));
  } catch (error) {
    if (error.status === 409) draft.dirty = true;
    showTopologyImportStatus(error.message);
  } finally {
    draft.busy = false;
    if (topologyImport.open) syncTopologyImport();
  }
});

const rscDialog = $('#rsc-dialog');
const rscSource = $('#rsc-source');
const rscTarget = $('#rsc-target');
const rscTemplate = $('#rsc-template');
const rscExclude = $('#rsc-exclude');
const rscEdit = $('#rsc-edit');
const rscError = $('#rsc-error');
const rscPickBanner = $('#rsc-topology-pick');
let rscDraft;
let rscPicking = false;

function showRscError(message) {
  rscError.textContent = message;
  rscError.hidden = !message;
}

function openRscWizard(id) {
  const routers = lab.nodes.filter((node) => kindOf(node) === 'router');
  rscDraft = { id: routers.find((node) => node.id === id)?.id ?? routers[0]?.id,
    source: '', name: '', step: 0, template: 'empty', exclude: true, mapping: Object.create(null),
    edited: undefined, plan: null, busy: false };
  rscSource.value = '';
  rscTemplate.value = 'empty';
  rscExclude.checked = true;
  rscTarget.replaceChildren(...routers.map((node) => new Option(`${node.name} · ${node.routeros_version || '7.25.2'}`, node.id)));
  rscTarget.value = rscDraft.id ?? '';
  $('#rsc-source-info').textContent = '';
  rscEdit.value = '';
  $('#rsc-diff').hidden = true;
  $('#rsc-open-diff').setAttribute('aria-expanded', 'false');
  showRscError('');
  renderRscWizard();
  rscDialog.showModal();
}

function renderRscTargetPorts() {
  const node = nodeById(rscDraft.id);
  const chips = (node?.ports || []).map((port) => {
    const item = document.createElement('li');
    const link = linkAt([node.id, port]);
    item.textContent = `ether${port}${link ? ' · ' + portLabel(farPort(link, [node.id, port])) : ''}`;
    return item;
  });
  $('#rsc-target-ports').replaceChildren(...chips);
}

function renderRscWizard() {
  const draft = rscDraft;
  const target = nodeById(draft.id);
  const plan = draft.plan;
  for (const [index, selector] of ['#rsc-source-pane', '#rsc-map-pane', '#rsc-preview-pane'].entries()) {
    $(selector).hidden = draft.step !== index;
    const step = $('.rsc-steps').children[index];
    if (draft.step === index) step.setAttribute('aria-current', 'step');
    else step.removeAttribute('aria-current');
  }
  const preview = draft.step === 2;
  $('#rsc-back').disabled = draft.busy || draft.step === 0;
  $('#rsc-next').hidden = preview;
  $('#rsc-next').disabled = draft.busy || !target || !draft.source.trim();
  $('#rsc-save').hidden = !preview;
  $('#rsc-save').disabled = draft.busy || !target || !plan?.script.trim() || !!plan?.importError;
  $('#rsc-download').hidden = !preview;
  $('#rsc-download').disabled = !plan?.script.trim();
  $('#rsc-pick').disabled = !rscTarget.options.length;
  $('#rsc-close').disabled = draft.busy;
  $('#rsc-update-diff').disabled = draft.busy;
  for (const control of [rscSource, rscTarget, rscTemplate, rscExclude, rscEdit, ...$('#rsc-mappings').querySelectorAll('select')]) {
    control.disabled = draft.busy;
  }
  if (draft.step === 0) renderRscTargetPorts();
  if (preview && plan) {
    $('#rsc-preview-info').textContent = t('{0} · частей импорта: {1}', target?.name || '—', plan.parts.length);
    $('#rsc-preview').textContent = plan.script;
  }
}

function rscIssueText(issue) {
  if (issue.kind === 'rename') return t('Строка {0} · сохранено имя порта CHR вместо {1}', issue.line, issue.name);
  if (issue.kind === 'script') return t('Строка {0} · проверьте интерфейсы во вложенном скрипте', issue.line);
  return t(issue.excluded ? 'Строка {0} · {1} · исключено' : 'Строка {0} · {1} · требуется проверка', issue.line, issue.name);
}

function renderRscMapping(plan) {
  const node = nodeById(rscDraft.id);
  const available = node?.ports || [];
  const container = $('#rsc-mappings');
  container.replaceChildren(...plan.interfaces.map((entry) => {
    const label = document.createElement('label');
    const name = document.createElement('code');
    name.textContent = entry.name;
    const field = document.createElement('select');
    field.dataset.interface = entry.name;
    field.add(new Option(t('Без сопоставления'), ''));
    for (const port of available) {
      const link = linkAt([node.id, port]);
      field.add(new Option(`ether${port}${link ? ' · ' + portLabel(farPort(link, [node.id, port])) : ''}`, `ether${port}`));
    }
    field.add(new Option(t('Оставить как есть'), 'keep'));
    field.value = rscDraft.mapping[entry.name] ?? entry.suggested;
    label.append(name, field);
    return label;
  }));
  if (!plan.interfaces.length) container.textContent = t('Интерфейсы для сопоставления не найдены.');
  const list = $('#rsc-issues');
  list.replaceChildren(...plan.issues.map((issue) => {
    const item = document.createElement('li');
    item.textContent = rscIssueText(issue);
    return item;
  }));
  if (!plan.issues.length) list.textContent = t('Замечаний по аппаратным параметрам нет.');
}

async function requestRscPlan(edited, diff = false) {
  const draft = rscDraft;
  if (!draft || draft.busy || !draft.id) return null;
  draft.busy = true;
  renderRscWizard();
  showRscError(t('Проверяем экспорт…'));
  try {
    const data = await api(`/api/nodes/${draft.id}/rsc`, 'POST', { source: draft.source, mapping: draft.mapping,
      template: draft.template, excludeHardware: draft.exclude, edited, diff }, 20000);
    if (rscDraft !== draft) return null;
    showRscError(data.importError);
    return data;
  } catch (error) {
    if (rscDraft === draft) showRscError(error.message);
    return null;
  } finally {
    draft.busy = false;
    if (rscDraft === draft) renderRscWizard();
  }
}

function renderRscDiff(result) {
  const before = rscDraft.source.replace(/\r\n?/g, '\n').split('\n');
  const after = result.script.split('\n');
  const original = [];
  const adapted = [];
  for (const [kind, start, end, nextStart, nextEnd] of result.diff) {
    const height = Math.max(end - start, nextEnd - nextStart);
    const pad = (text, lines) => text + '\n'.repeat(height - Math.max(1, lines));
    const from = before.slice(start, end).map(escapeText).join('\n');
    const to = after.slice(nextStart, nextEnd).map(escapeText).join('\n');
    original.push(pad(kind === 'equal' || !from ? from : `<span class="removed">${from}</span>`, end - start));
    adapted.push(pad(kind === 'equal' || !to ? to : `<span class="added">${to}</span>`, nextEnd - nextStart));
  }
  $('#rsc-diff-source').innerHTML = original.join('\n');
  $('#rsc-diff-result').innerHTML = adapted.join('\n');
}

async function refreshRscDiff() {
  const result = await requestRscPlan(rscEdit.value, true);
  if (!result) return false;
  rscDraft.plan = result;
  renderRscDiff(result);
  renderRscWizard();
  return !result.importError;
}

function stopRscPicking(id) {
  if (!rscPicking || !rscDraft) return;
  if (id !== undefined) {
    rscDraft.id = id;
    rscTarget.value = id;
    rscDraft.mapping = Object.create(null);
    rscDraft.edited = undefined;
  }
  rscPicking = false;
  rscPickBanner.hidden = true;
  viewport.classList.remove('rsc-choosing');
  renderRscWizard();
  rscDialog.showModal();
}

$('#open-rsc-from-configurations').addEventListener('click', () => {
  configurationDialog.close();
  openRscWizard(selected?.id);
});
$('#open-rsc-from-script').addEventListener('click', () => {
  const dialog = $('#node-settings');
  const id = Number(dialog.dataset.id);
  dialog.close();
  openRscWizard(id);
});
$('#rsc-pick').addEventListener('click', () => {
  if (roleMapAssignment?.busy) return;
  closeRoleWorkspace(false);
  rscPicking = true;
  rscDialog.close();
  rscPickBanner.hidden = false;
  viewport.classList.add('rsc-choosing');
  $('#rsc-pick-cancel').focus();
});
$('#rsc-pick-cancel').addEventListener('click', () => stopRscPicking());
viewport.addEventListener('click', (event) => {
  if (!rscPicking) return;
  event.stopImmediatePropagation();
  const id = Number(event.target.closest('.card[data-card]')?.dataset.card);
  const node = nodeById(id);
  if (node && kindOf(node) === 'router') stopRscPicking(id);
}, true);
document.addEventListener('keydown', (event) => {
  if (rscPicking && event.key === 'Escape') {
    event.stopImmediatePropagation();
    stopRscPicking();
  }
}, true);
rscDialog.addEventListener('close', () => {
  if (rscPicking || rscDialog.open) return;
  rscDraft = null;
  rscSource.value = '';
  rscEdit.value = '';
  for (const selector of ['#rsc-preview', '#rsc-diff-source', '#rsc-diff-result']) $(selector).replaceChildren();
});
rscDialog.addEventListener('cancel', (event) => {
  if (rscDraft?.busy) event.preventDefault();
});
$('#rsc-close').addEventListener('click', () => rscDialog.close());
rscSource.addEventListener('change', async () => {
  const draft = rscDraft;
  const file = rscSource.files[0];
  if (!draft) return;
  draft.source = '';
  draft.mapping = Object.create(null);
  draft.edited = undefined;
  draft.name = '';
  showRscError('');
  $('#rsc-source-info').textContent = '';
  renderRscWizard();
  if (!file) return;
  try {
    if (!/\.rsc$/i.test(file.name) || !file.size || file.size > 128 * 1024) throw new Error();
    const source = new TextDecoder('utf-8', { fatal: true }).decode(await file.arrayBuffer());
    if (rscDraft !== draft || rscSource.files[0] !== file) return;
    if (!source.trim()) throw new Error();
    draft.source = source;
    draft.name = file.name;
    $('#rsc-source-info').textContent = file.name;
  } catch {
    if (rscDraft === draft && rscSource.files[0] === file) showRscError(t('Выберите файл .rsc до 128 КиБ в кодировке UTF-8.'));
  }
  if (rscDraft === draft) renderRscWizard();
});
rscTarget.addEventListener('change', () => {
  rscDraft.id = Number(rscTarget.value);
  rscDraft.mapping = Object.create(null);
  rscDraft.edited = undefined;
  renderRscWizard();
});
rscTemplate.addEventListener('change', () => { rscDraft.template = rscTemplate.value; rscDraft.edited = undefined; });
rscExclude.addEventListener('change', () => {
  rscDraft.exclude = rscExclude.checked;
  rscDraft.edited = undefined;
  const issues = rscDraft.plan.issues.map((issue) => issue.kind === 'hardware' ? { ...issue, excluded: rscDraft.exclude } : issue);
  renderRscMapping({ ...rscDraft.plan, issues });
});
$('#rsc-mappings').addEventListener('change', (event) => {
  const name = event.target.dataset.interface;
  if (name) {
    rscDraft.mapping[name] = event.target.value;
    rscDraft.edited = undefined;
  }
});
$('#rsc-back').addEventListener('click', () => {
  rscDraft.step -= 1;
  showRscError('');
  renderRscWizard();
});
$('#rsc-next').addEventListener('click', async () => {
  const draft = rscDraft;
  const plan = await requestRscPlan(draft.step === 1 ? draft.edited : undefined);
  if (!plan || rscDraft !== draft) return;
  draft.plan = plan;
  renderRscMapping(plan);
  if (draft.step === 0) {
    draft.step = 1;
  } else if (plan.missing.length) {
    showRscError(t('Сопоставьте интерфейсы или оставьте их имена без изменений.'));
  } else {
    draft.step = 2;
    rscEdit.value = plan.script;
    $('#rsc-diff').hidden = true;
    $('#rsc-preview').hidden = false;
    $('#rsc-open-diff').setAttribute('aria-expanded', 'false');
  }
  renderRscWizard();
});
$('#rsc-open-diff').addEventListener('click', () => {
  const diff = $('#rsc-diff');
  diff.hidden = !diff.hidden;
  $('#rsc-preview').hidden = !diff.hidden;
  $('#rsc-open-diff').setAttribute('aria-expanded', String(!diff.hidden));
  if (!diff.hidden) void refreshRscDiff();
});
$('#rsc-update-diff').addEventListener('click', () => void refreshRscDiff());
rscEdit.addEventListener('input', () => {
  rscDraft.edited = rscEdit.value;
  const hasText = !!rscEdit.value.trim();
  $('#rsc-download').disabled = !hasText;
  $('#rsc-save').disabled = !hasText || rscDraft.busy;
});
$('#rsc-download').addEventListener('click', () => {
  const file = new Blob([rscEdit.value], { type: 'text/plain;charset=utf-8' });
  const url = URL.createObjectURL(file);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = rscDraft.name.replace(/\.rsc$/i, '') + '-chr.rsc';
  anchor.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
});
$('#rsc-save').addEventListener('click', async () => {
  const draft = rscDraft;
  const selectedNode = nodeById(draft?.id);
  if (!draft || draft.busy || !selectedNode) return;
  const plan = await requestRscPlan(rscEdit.value);
  if (!plan || plan.importError || !plan.script.trim() || rscDraft !== draft) return;
  if (nodeById(draft.id)?.hasStartupScript && !window.confirm(t('Заменить текущий скрипт запуска {0}?', selectedNode.name))) return;
  draft.busy = true;
  renderRscWizard();
  showRscError(t('Сохраняем скрипт запуска…'));
  try {
    const id = draft.id;
    if (draft.saveRevision?.id !== id) {
      const { revision } = await api(`/api/nodes/${id}/startup-script`);
      draft.saveRevision = { id, revision };
    }
    if (rscDraft !== draft || draft.id !== id) return;
    await saveStartupScript(id, plan.script, draft.saveRevision.revision);
    if (rscDraft !== draft) return;
    rscDialog.close();
    notify(t('Скрипт сохранён. Он выполнится при следующем запуске {0}.', selectedNode.name));
  } catch (error) {
    if (rscDraft === draft) showRscError(error.message);
  } finally {
    draft.busy = false;
    if (rscDraft === draft) renderRscWizard();
  }
});

const pcNetworkDialog = $('#pc-network-dialog');
const pcNetworkMode = $('#pc-network-mode');
const pcNetworkError = $('#pc-network-error');
const pcTerminal = $('#pc-terminal-dialog');
const pcOutput = $('#pc-output');
const pcCommand = $('#pc-command');
let pcTerminalNode = null;
let pcTerminalVersion = 0;

function renderPcNetworkMode() {
  const staticMode = pcNetworkMode.value === 'static';
  $('#pc-static-network').hidden = !staticMode;
  $('#pc-network-address').required = staticMode;
}

function openPcNetwork(id) {
  const node = nodeById(id);
  const network = node.network || { mode: 'dhcp' };
  pcNetworkDialog.dataset.node = id;
  $('#pc-network-title').textContent = t('{0} · Настройки IPv4', node.name);
  pcNetworkMode.value = network.mode;
  for (const field of ['address', 'gateway', 'dns']) {
    $(`#pc-network-${field}`).value = network[field] || '';
  }
  pcNetworkError.hidden = true;
  renderPcNetworkMode();
  pcNetworkDialog.showModal();
}

pcNetworkMode.addEventListener('change', renderPcNetworkMode);
$('#cancel-pc-network').addEventListener('click', () => pcNetworkDialog.close());
$('#pc-network-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const button = event.submitter;
  if (button.disabled) return;
  button.disabled = true;
  pcNetworkError.hidden = true;
  const network = { mode: pcNetworkMode.value };
  if (network.mode === 'static') {
    for (const field of ['address', 'gateway', 'dns']) network[field] = $(`#pc-network-${field}`).value.trim();
  }
  try {
    await change(`/api/nodes/${pcNetworkDialog.dataset.node}/settings`, 'PATCH', { network }, false);
    pcNetworkDialog.close();
  } catch (error) {
    pcNetworkError.textContent = error.message;
    pcNetworkError.hidden = false;
  } finally {
    button.disabled = false;
  }
});

function openPcTerminal(id) {
  pcTerminalNode = id;
  pcTerminalVersion += 1;
  $('#pc-terminal-title').textContent = t('{0} · Терминал', nodeById(id).name);
  pcOutput.textContent = t('Команды: ip, dhcp, ping, traceroute, port, curl, help.') + '\n';
  pcCommand.value = '';
  pcTerminal.querySelector('button[type=submit]').disabled = false;
  pcTerminal.showModal();
  pcCommand.focus();
}

$('#pc-command-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const command = pcCommand.value.trim();
  const button = event.submitter;
  if (!command || button.disabled) return;
  const terminalVersion = pcTerminalVersion;
  const path = `/api/nodes/${pcTerminalNode}/terminal`;
  pcCommand.value = '';
  button.disabled = true;
  pcOutput.textContent = pcOutput.textContent.slice(-65536) + `\n> ${command}\n`;
  pcOutput.scrollTop = pcOutput.scrollHeight;
  let output;
  try {
    ({ output } = await api(path, 'POST', { command }, 22000));
  } catch (error) {
    output = error.message;
  }
  if (pcTerminal.open && terminalVersion === pcTerminalVersion) {
    const localized = /^curl(?:\s|$)/.test(command) && !output.startsWith('Ошибка: ')
      ? output : output.split('\n').map(localizeDiagnostic).join('\n');
    pcOutput.textContent += localized.trimEnd() + '\n';
    pcOutput.scrollTop = pcOutput.scrollHeight;
    button.disabled = false;
    pcCommand.focus();
  }
});

const routerDiagnostics = $('#router-diagnostics-dialog');
const routerDiagnosticsForm = $('#router-diagnostics-form');
const routerDiagnosticsCommand = $('#router-diagnostics-command');
const routerDiagnosticsStatus = $('#router-diagnostics-status');
const routerDiagnosticsOutput = $('#router-diagnostics-output');
const routerDiagnosticsCopy = $('#copy-router-diagnostics');
const routerDiagnosticLabels = { system: 'Сведения о системе', interfaces: 'Интерфейсы', addresses: 'IP-адреса',
  routes: 'Таблица маршрутов', ospf: 'Соседи OSPF', bgp: 'Сеансы BGP', ldp: 'Соседи LDP' };
let routerDiagnosticVersion = 0;

async function copyTextField(field, copied, fallback) {
  try {
    if (navigator.clipboard) await navigator.clipboard.writeText(field.value);
    else {
      field.select();
      if (!document.execCommand('copy')) throw new Error();
    }
    notify(t(copied));
  } catch {
    field.focus();
    field.select();
    notify(t(fallback));
  }
}

function openRouterDiagnostics(node) {
  routerDiagnosticVersion += 1;
  routerDiagnostics.dataset.node = node.id;
  $('#router-diagnostics-title').textContent = t('{0} · SSH-диагностика', node.name);
  routerDiagnosticsCommand.replaceChildren(...Object.entries(routerDiagnosticLabels).map(([name, label]) => new Option(t(label), name)));
  routerDiagnosticsOutput.value = '';
  routerDiagnosticsForm.querySelector('button').disabled = false;
  routerDiagnosticsCopy.disabled = true;
  routerDiagnosticsStatus.hidden = true;
  routerDiagnostics.showModal();
  routerDiagnosticsCommand.focus();
}

routerDiagnosticsForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  const button = event.submitter || routerDiagnosticsForm.querySelector('button');
  if (button.disabled) return;
  const session = routerDiagnosticVersion;
  button.disabled = true;
  routerDiagnosticsCopy.disabled = true;
  routerDiagnosticsOutput.value = '';
  routerDiagnosticsStatus.textContent = t('Выполняется команда…');
  routerDiagnosticsStatus.hidden = false;
  let output = '';
  let status = '';
  try {
    const result = await api(`/api/nodes/${routerDiagnostics.dataset.node}/diagnostics`, 'POST',
      { command: routerDiagnosticsCommand.value }, 15000);
    output = result.output;
    if (result.truncated) status = t('Вывод сокращён до 64 КиБ.');
    else if (result.exitCode) status = t('Команда завершилась с кодом {0}.', result.exitCode);
    else if (!output.trim()) status = t('Команда выполнена. Данных для вывода нет.');
  } catch (error) {
    status = error.message;
  }
  if (!routerDiagnostics.open || session !== routerDiagnosticVersion) return;
  routerDiagnosticsOutput.value = output;
  routerDiagnosticsStatus.textContent = status;
  routerDiagnosticsStatus.hidden = !status;
  routerDiagnosticsCopy.disabled = !output.trim();
  button.disabled = false;
});

routerDiagnosticsCopy.addEventListener('click', () =>
  copyTextField(routerDiagnosticsOutput, 'Вывод скопирован', 'Скопируйте выделенный вывод с помощью Ctrl+C'));

const consoleDialog = $('#console-dialog');

function exchangeConsole(session) {
  const chunk = session.input.slice(0, 1000);
  session.input = session.input.slice(chunk.length);
  const encoded = String.fromCharCode(...new TextEncoder().encode(chunk));
  session.exchange = api(session.path, 'POST', { token: session.token, input: btoa(encoded) });
  return session.exchange;
}

async function openConsole(id) {
  const node = nodeById(id);
  if (!node?.console) {
    notify(t('Консоль доступна после запуска устройства.'));
    return;
  }
  if (consoleDialog.open) return;
  const path = `/api/nodes/${id}/console`;
  const message = $('#console-message');
  $('#console-title').textContent = `${node.name} · ${kindOf(node) === 'linux' ? t('Терминал Linux') : t('Консоль QEMU')}`;
  message.textContent = t('Подключение…');
  consoleDialog.showModal();

  const terminal = new Terminal({
    cols: 80, rows: 24, scrollback: 1000, fontSize: 13,
    theme: { background: '#0f1d2c', foreground: '#e8f3fb', cursor: '#84e1cc' },
  });
  const session = { path, terminal, input: '\r', token: null };
  terminalSession = session;
  terminal.open($('#terminal'));
  terminal.focus();
  terminal.onData((data) => { session.input += data; });
  try {
    await closingConsole;
    if (terminalSession !== session) return;
    const { token } = await api(path, 'POST');
    if (terminalSession !== session) {
      await api(path, 'DELETE', { token });
      return;
    }
    session.token = token;
    message.textContent = t('Подключено к последовательному порту');
    while (terminalSession === session) {
      const data = await exchangeConsole(session);
      if (terminalSession !== session) break;
      if (data.output) terminal.write(Uint8Array.from(atob(data.output), (byte) => byte.charCodeAt(0)));
      if (data.closed) {
        message.textContent = t('Последовательный порт отключён');
        break;
      }
    }
  } catch (error) {
    if (terminalSession === session) message.textContent = error.message;
  }
}

consoleDialog.addEventListener('close', () => {
  const session = terminalSession;
  terminalSession = null;
  if (!session) return;
  session.terminal.dispose();
  if (!session.token) return;
  closingConsole = (async () => {
    try {
      await session.exchange;
      while (session.input) {
        const reply = await exchangeConsole(session);
        if (reply.closed) break;
      }
    } finally {
      await api(session.path, 'DELETE', { token: session.token });
    }
  })().catch(() => {});
});

const wifiDialog = $('#wifi-dialog');
const wifiContent = $('#wifi-content');
const wifiPicker = $('#wifi-device');
const wifiDrawer = $('#wifi-drawer');
const wifiPlanSteps = $('#wifi-plan-steps');
const wifiSectionButtons = [...wifiDialog.querySelectorAll('[data-wifi-section]')];
const wifiSections = {
  'wifi-capsman': { fields: 'enabled listen-ports', singleton: true },
  'wifi-cap-client': { fields: 'enabled caps-man-addresses discovery-ports slaves-datapath', singleton: true },
  'wifi-security': { fields: 'name authentication-types management-protection' },
  'wifi-channels': { fields: 'name band frequency width' },
  'wifi-datapaths': { fields: 'name bridge vlan-id client-isolation traffic-processing' },
  'wifi-configurations': { fields: 'name ssid mode security channel datapath' },
  'wifi-provisioning': { fields: 'action master-configuration slave-configurations supported-bands radio-mac disabled comment',
    columns: 'action master-configuration supported-bands radio-mac disabled', ordered: true },
  'wifi-remote-caps': { columns: 'identity address board-name version state connected-time' },
  'wifi-registrations': { columns: 'interface ssid mac-address vlan-id signal auth-type uptime' },
};
const wifiLabels = {
  name: 'Имя', enabled: 'Включить Manager', 'listen-ports': 'Порты прослушивания',
  'discovery-ports': 'Порты обнаружения', interfaces: 'Порты прослушивания',
  'discovery-interfaces': 'Порты обнаружения',
  'caps-man-addresses': 'IP-адреса менеджеров', 'slaves-datapath': 'Datapath для дополнительных SSID',
  'authentication-types': 'Типы аутентификации', 'management-protection': 'Защита кадров управления',
  band: 'Диапазон', frequency: 'Частота, МГц', width: 'Ширина канала', bridge: 'Мост',
  'vlan-id': 'VLAN ID', 'client-isolation': 'Изоляция клиентов', 'traffic-processing': 'Обработка трафика',
  mode: 'Режим', comment: 'Комментарий', action: 'Действие', 'master-configuration': 'Основная конфигурация',
  'slave-configurations': 'Дополнительные конфигурации', 'supported-bands': 'Диапазон',
  'radio-mac': 'MAC радио', disabled: 'Правило выключено', identity: 'Точка', address: 'Адрес',
  'board-name': 'Модель', version: 'Версия RouterOS', state: 'Состояние', 'connected-time': 'Время подключения',
  interface: 'Интерфейс', signal: 'Сигнал', 'auth-type': 'Типы аутентификации', uptime: 'Время работы',
  ssid: 'SSID', security: 'Security', channel: 'Channel', datapath: 'Datapath', 'mac-address': 'MAC',
};
const wifiMultiFields = new Set(['authentication-types', 'supported-bands', 'slave-configurations']);
const wifiPortFields = {'listen-ports': 'interfaces', 'discovery-ports': 'discovery-interfaces'};
const wifiBooleanFields = new Set(['enabled', 'disabled', 'client-isolation']);
const wifiClearable = new Set(['caps-man-addresses', 'slaves-datapath', 'comment']);
const wifiLastApplied = new Map();
let wifiSlot = null;
let wifiSection = 'wifi-capsman';
let wifiOffset = 0;
let wifiData;
let wifiSummary;
let wifiEditor = null;
let wifiDraft = [];
let wifiPlan = null;
let wifiBusy = false;

const wifiTitle = resource => wifiSectionButtons.find(button => button.dataset.wifiSection === resource).textContent.trim();
const wifiFieldLabel = (key, resource = wifiSection) => t(resource === 'wifi-cap-client' && key === 'enabled'
  ? 'Включить CAP Client' : wifiLabels[key] ?? key);
const wifiPath = (resource, offset = wifiOffset) => `/api/nodes/${wifiSlot}/wifi?resource=${resource}&offset=${offset}`;
const wifiAttribute = value => escapeText(String(value)).replaceAll('"', '&quot;');

function showWifiStatus(message = '', failed = false) {
  const status = $('#wifi-status');
  status.textContent = message;
  status.classList.toggle('form-error', failed);
}

function syncWifiControls() {
  wifiContent.inert = wifiBusy;
  wifiDrawer.inert = wifiBusy;
  wifiPicker.disabled = wifiBusy || !wifiPicker.options.length;
  $('#wifi-refresh').disabled = wifiBusy || wifiSlot === null;
  $('#wifi-close').disabled = wifiBusy;
  for (const button of wifiSectionButtons) button.disabled = wifiBusy || wifiSlot === null;
  $('#wifi-preview').disabled = wifiBusy || !wifiDraft.length;
  $('#wifi-preview').textContent = wifiDraft.length ? `${t('Предпросмотр')} (${wifiDraft.length})` : t('Предпросмотр');
  $('#wifi-apply').hidden = wifiDrawer.hidden || wifiPlan?.state !== 'planned';
  $('#wifi-apply').disabled = wifiBusy;
  $('#wifi-undo').hidden = !wifiLastApplied.has(wifiSlot);
  $('#wifi-undo').disabled = wifiBusy || !!wifiDraft.length || !wifiData;
}

function wifiValue(value, field) {
  if (wifiBooleanFields.has(field) && ['true', 'yes', true].includes(value)) return t('Да');
  if (wifiBooleanFields.has(field) && ['false', 'no', false].includes(value)) return t('Нет');
  return value == null || value === '' ? '—' : Array.isArray(value) ? value.join(', ') : String(value);
}

function wifiTable(resource, data, editable = false) {
  const section = wifiSections[resource];
  const fields = (section.columns ?? section.fields).split(' ');
  if (!data.rows.length) return `<p class="form-note">${t('В этом разделе пока нет записей.')}</p>`;
  const head = fields.map(key => `<th scope="col">${escapeText(wifiFieldLabel(key, resource))}</th>`).join('');
  const rows = data.rows.map((row, index) => {
    const values = row.values ?? row;
    const disabled = row.readOnly ? 'disabled' : '';
    const action = (name, title, label = title, blocked = disabled) => `<button type="button" class="button light"
      data-wifi-action="${name}" data-wifi-row="${index}" title="${t(title)}" ${blocked}>${label}</button>`;
    const move = section.ordered
      ? action('up', 'Выше', '↑', row.position === 0 ? 'disabled' : disabled)
        + action('down', 'Ниже', '↓', row.position >= data.total - 1 ? 'disabled' : disabled) : '';
    return `<tr>${section.ordered ? `<td>${row.position + 1}</td>` : ''}
      ${fields.map(key => `<td>${escapeText(wifiValue(values[key], key))}</td>`).join('')}
      ${editable ? `<td><div class="wifi-row-actions">${move}
        ${action('edit', 'Редактировать', t('Редактировать'))}
        ${action('remove', 'Удалить', t('Удалить'), values['has-profile-details'] ? 'disabled' : disabled)}</div></td>` : ''}</tr>`;
  });
  return `<div class="wifi-table"><table><thead><tr>${section.ordered ? `<th scope="col">${t('Позиция')}</th>` : ''}${head}
    ${editable ? `<th scope="col" aria-label="${t('Действия')}"></th>` : ''}</tr></thead><tbody>${rows.join('')}</tbody></table></div>`;
}

function wifiOriginalValue(values, field) {
  if (field in wifiPortFields) {
    const assigned = (values[wifiPortFields[field]] ?? '').split(',');
    return Object.entries(wifiData.ports).filter(([, name]) => assigned.includes(name)).map(([port]) => Number(port));
  }
  if (wifiBooleanFields.has(field)) return field === 'enabled' || values[field] !== undefined
    ? ['yes', 'true', true].includes(values[field]) : '';
  return field === 'vlan-id' && values[field] ? Number(values[field]) : (values[field] ?? '');
}

function wifiInput(field, values, creating, pending) {
  const label = escapeText(wifiFieldLabel(field));
  const value = pending?.[field] ?? wifiOriginalValue(values, field);
  const name = `name="${field}"`;
  const required = creating && wifiData.requiredForAdd.includes(field) ? 'required' : '';
  if (field in wifiPortFields) {
    return `<fieldset class="wifi-port-picker"><legend>${label}</legend>
      ${Object.entries(wifiData.ports).map(([port, portName]) => `<label><input type="checkbox" ${name}
        value="${port}" ${value.includes(Number(port)) ? 'checked' : ''}>${escapeText(portName)}</label>`).join('')}</fieldset>`;
  }
  if (field === 'enabled') {
    return `<label class="mcp-toggle"><input type="checkbox" ${name} ${value ? 'checked' : ''}>${label}</label>`;
  }
  const source = wifiData.references[field];
  const references = (source ?? []).concat(wifiDraft.filter(step => step.action === 'add' && step.values.name
    && ({security:'wifi-security', channel:'wifi-channels', datapath:'wifi-datapaths',
      'slaves-datapath':'wifi-datapaths', 'master-configuration':'wifi-configurations',
      'slave-configurations':'wifi-configurations'})[field] === step.resource).map(step => step.values.name));
  const choices = wifiData.choices[field] ?? (source ? references : null) ??
    (wifiBooleanFields.has(field) ? ['true', 'false'] : null);
  if (choices) {
    const multi = wifiMultiFields.has(field);
    const selected = multi ? String(value).split(',').filter(Boolean) : [String(value)];
    const options = [...new Set([...choices, ...selected])].filter(Boolean).map(option =>
      `<option value="${wifiAttribute(option)}" ${selected.includes(option) ? 'selected' : ''}>${escapeText(wifiValue(option, field))}</option>`);
    return `<label>${label}<select ${name} ${multi ? 'multiple size="3"' : ''} ${required}>
      ${multi ? '' : '<option value="">—</option>'}${options.join('')}</select></label>`;
  }
  const type = field === 'vlan-id' ? 'type="number" min="1" max="4094"' : 'type="text" maxlength="253"';
  return `<label>${label}<input ${name} ${type} ${required} ${field === 'name' && !creating ? 'readonly' : ''}
    value="${wifiAttribute(value)}"></label>`;
}

function wifiForm(row, singleton) {
  const creating = !row;
  const values = row?.values ?? {};
  const section = wifiSections[wifiSection];
  const pending = row && wifiDraft.find(step => step.resource === wifiSection && step.recordId === row.id
    && step.action === 'update')?.values;
  return `<form class="mcp-card wifi-card" id="wifi-editor-form">
    <div class="wifi-card-head"><h3>${escapeText(singleton ? t('Параметры') : values.name ??
      t(section.ordered ? 'Новое правило' : 'Новый профиль'))}</h3></div>
    <div class="wifi-form-fields">${section.fields.split(' ').map(field => wifiInput(field, values, creating, pending)).join('')}</div>
    <div class="dialog-actions">
      ${singleton ? '' : `<button type="button" class="button light" data-wifi-action="cancel">${t('Отмена')}</button>`}
      <button type="submit" class="button light">${t('Добавить в план')}</button>
    </div>
  </form>`;
}

function renderWifiContent() {
  if (!wifiData) return;
  const section = wifiSections[wifiSection];
  const row = wifiData.rows.find(item => item.id === wifiEditor);
  const pager = wifiOffset > 0 || wifiData.total > wifiOffset + wifiData.rows.length
    ? `<div class="wifi-card-head"><small>${wifiOffset + 1}–${wifiOffset + wifiData.rows.length} / ${wifiData.total}</small>
      <div class="wifi-row-actions"><button type="button" class="button light" data-wifi-action="previous"
      aria-label="${t('Предыдущая страница')}" ${wifiOffset ? '' : 'disabled'}>‹</button>
      <button type="button" class="button light" data-wifi-action="next" aria-label="${t('Следующая страница')}"
      ${wifiData.total > wifiOffset + wifiData.rows.length ? '' : 'disabled'}>›</button></div></div>` : '';
  const main = section.singleton ? wifiForm(wifiData.rows[0], true) : `<section class="mcp-card wifi-card">
    ${wifiSection === 'wifi-security' ? `<p class="form-note">${t('Пароли Wi-Fi задаются в RouterOS.')}</p>` : ''}
    ${pager}${wifiTable(wifiSection, wifiData, !!section.fields)}
    ${wifiData.rows.some(item => item.readOnly || item.values?.['has-profile-details'])
      ? `<p class="form-note">${t('Встроенные записи и параметры вне поддерживаемых полей доступны для просмотра.')}</p>` : ''}
    </section>`;
  const summary = wifiSummary && `<aside>${Object.entries(wifiSummary).map(([resource, data]) =>
    `<section class="mcp-card wifi-card"><div class="wifi-card-head"><h3>${wifiTitle(resource)}</h3>
      <button class="button light" type="button" data-wifi-report="${resource}">${t('Открыть список')}</button></div>
      ${data ? wifiTable(resource, data) : '—'}</section>`).join('')}</aside>`;
  wifiContent.innerHTML = `<div class="wifi-heading"><h3>${wifiTitle(wifiSection)}</h3>
    ${section.fields && !section.singleton ? `<button type="button" class="button light" data-wifi-action="new">
      + ${t(section.ordered ? 'Новое правило' : 'Новый профиль')}</button>` : ''}</div>
    ${summary ? `<div class="wifi-layout">${main}${summary}</div>` : main}
    ${wifiEditor !== null && !section.singleton ? wifiForm(row, false) : ''}`;
}

async function loadWifiSection() {
  wifiBusy = true;
  wifiData = wifiSummary = null;
  wifiEditor = null;
  syncWifiControls();
  try {
    const node = nodeById(wifiSlot);
    const message = !node ? 'Выберите CHR' : 'Запустите CHR с RouterOS 7 и дождитесь доступности HTTP.';
    if (!node || node.status !== 'running' || !node.ready?.includes('http')) {
      wifiContent.textContent = t(message);
      return;
    }
    wifiContent.textContent = t('Читаю настройки RouterOS…');
    wifiData = await api(wifiPath(wifiSection), 'GET', null, 25000);
    if (wifiSection === 'wifi-capsman') {
      wifiSummary = {};
      for (const report of ['wifi-remote-caps', 'wifi-registrations']) {
        try {
          const data = await api(wifiPath(report), 'GET', null, 12000);
          wifiSummary[report] = {...data, rows: data.rows.slice(0, 3)};
        } catch { wifiSummary[report] = null; }
      }
    }
    renderWifiContent();
  } catch (error) {
    wifiContent.textContent = error.message;
  } finally {
    wifiBusy = false;
    syncWifiControls();
  }
}

function wifiDiff(step) {
  const preview = step.preview;
  if (!preview) return Object.entries(step.values).map(([key, value]) =>
    `<dt>${escapeText(wifiFieldLabel(key, step.resource))}</dt><dd>${escapeText(wifiValue(value, key))}</dd>`).join('');
  const prior = preview.previous?.values ?? {};
  if (step.action === 'move') {
    return `<dt>${t('Позиция')}</dt><dd class="before">− ${preview.position + 1}</dd>
      <dd class="after">+ ${preview.newPosition + 1}</dd>`;
  }
  const fields = step.action === 'remove' ? prior : preview.values;
  return Object.entries(fields).map(([key, value]) => `<dt>${escapeText(wifiFieldLabel(key, step.resource))}</dt>
    ${step.action === 'add' ? '' : `<dd class="before">− ${escapeText(wifiValue(prior[key], key))}</dd>`}
    ${step.action === 'remove' ? '' : `<dd class="after">+ ${escapeText(wifiValue(value, key))}</dd>`}`).join('');
}

function drawWifiPlan() {
  const labels = {add: 'Добавить', update: 'Редактировать', remove: 'Удалить', move: 'Позиция'};
  $('#wifi-drawer-title').textContent = t(wifiPlan ? 'Предпросмотр' : 'План изменений');
  wifiPlanSteps.innerHTML = (wifiPlan?.steps ?? wifiDraft).map((step, index) => `<section class="mcp-card wifi-diff">
    <div class="wifi-card-head"><strong>${wifiTitle(step.resource)} · ${t(labels[step.action])}</strong>
    ${wifiDraft.length ? `<button class="button light" type="button" data-wifi-drop="${index}">${t('Убрать из плана')}</button>` : ''}</div>
    <dl>${wifiDiff(step)}</dl></section>`).join('');
  const state = {applied: 'Изменения применены.', rolled_back: 'Исходные значения восстановлены.',
    stale: 'План устарел. Повторите предпросмотр.', needs_review: 'Транзакция требует проверки.'}[wifiPlan?.state];
  const status = $('#wifi-plan-status');
  status.textContent = state ? t(state) : '';
  status.hidden = !state;
  syncWifiControls();
}

function stageWifiStep(step) {
  const index = step.recordId ? wifiDraft.findIndex(item => item.resource === step.resource && item.recordId === step.recordId) : -1;
  if (index >= 0 && step.action !== wifiDraft[index].action) {
    showWifiStatus(t('Запись уже есть в плане. Уберите её из плана перед другим действием.'), true);
    return;
  }
  if (index < 0 && wifiDraft.length >= 8) {
    showWifiStatus(t('Для плана доступно не более восьми изменений.'), true);
    return;
  }
  if (index < 0) wifiDraft.push(step);
  else wifiDraft[index] = step;
  wifiPlan = null;
  wifiEditor = null;
  wifiDrawer.hidden = false;
  showWifiStatus(t('Правки в плане: {0}', wifiDraft.length));
  renderWifiContent();
  drawWifiPlan();
}

async function wifiChange(action) {
  if (wifiBusy) return;
  const history = wifiLastApplied.get(wifiSlot) ?? [];
  const transaction = action === 'rollback' ? history.at(-1) : action === 'apply' ? wifiPlan?.transaction : null;
  if (action !== 'preview' && !transaction) return;
  wifiBusy = true;
  wifiDrawer.hidden = false;
  syncWifiControls();
  showWifiStatus();
  const path = `/api/nodes/${wifiSlot}/wifi/changes`;
  const submit = (body, timeout) => api(path, 'POST', body, timeout);
  try {
    const body = action === 'preview' ? {action, steps: wifiDraft} : {action, transaction, confirmed: true};
    wifiPlan = await submit(body, 110000);
  } catch (error) {
    showWifiStatus(error.message, true);
    try { wifiPlan = transaction ? await submit({action: 'status', transaction}, 5000) : null; }
    catch { wifiPlan = null; }
  }
  if (wifiPlan?.state === 'applied' || wifiPlan?.state === 'rolled_back') {
    if (wifiPlan.state === 'applied' && !history.includes(wifiPlan.transaction)) history.push(wifiPlan.transaction);
    if (wifiPlan.state === 'rolled_back' && history.at(-1) === wifiPlan.transaction) history.pop();
    if (history.length) wifiLastApplied.set(wifiSlot, history);
    else wifiLastApplied.delete(wifiSlot);
    wifiDraft = [];
    await loadWifiSection();
  } else wifiBusy = false;
  drawWifiPlan();
}

$('#open-wifi').addEventListener('click', () => {
  if (!hasLoaded || wifiDialog.open) return;
  const routers = lab.nodes.filter(node => kindOf(node) === 'router');
  wifiPicker.replaceChildren(...routers.map(node => new Option(node.name, node.id)));
  const current = routers.find(node => node.id === wifiSlot) ??
    routers.find(node => node.status === 'running' && node.ready?.includes('http')) ?? routers[0];
  wifiSlot = current?.id ?? null;
  if (current) wifiPicker.value = current.id;
  wifiDialog.showModal();
  void loadWifiSection();
});

wifiPicker.addEventListener('change', () => {
  if (wifiDraft.length) {
    wifiPicker.value = wifiSlot;
    showWifiStatus(t('Уберите неприменённые правки из плана или примените их перед сменой CHR.'), true);
    return;
  }
  wifiSlot = Number(wifiPicker.value);
  wifiPlan = null;
  wifiDrawer.hidden = true;
  wifiOffset = 0;
  showWifiStatus();
  void loadWifiSection();
});

function selectWifiSection(resource) {
  wifiSection = resource;
  wifiOffset = 0;
  for (const button of wifiSectionButtons) {
    if (button.dataset.wifiSection === resource) button.setAttribute('aria-current', 'page');
    else button.removeAttribute('aria-current');
  }
  void loadWifiSection();
}

for (const button of wifiSectionButtons) button.addEventListener('click', () => selectWifiSection(button.dataset.wifiSection));
$('#wifi-refresh').addEventListener('click', loadWifiSection);
$('#wifi-preview').addEventListener('click', () => wifiChange('preview'));
$('#wifi-apply').addEventListener('click', () => wifiChange('apply'));
$('#wifi-undo').addEventListener('click', () => {
  if (confirm(t('Откатить последнюю транзакцию на выбранном CHR?'))) void wifiChange('rollback');
});
$('#wifi-drawer-close').addEventListener('click', () => { wifiDrawer.hidden = true; syncWifiControls(); });
function closeWifiDialog() {
  if (!wifiBusy && (!wifiDraft.length || confirm(t('Закрыть окно и сбросить неприменённые правки?')))) {
    wifiDialog.close();
    wifiPlan = null;
    wifiDraft = [];
    wifiDrawer.hidden = true;
    showWifiStatus();
  }
}
$('#wifi-close').addEventListener('click', closeWifiDialog);
wifiDialog.addEventListener('cancel', (event) => { event.preventDefault(); closeWifiDialog(); });

function dropWifiStep(index) {
  wifiDraft.splice(index, 1);
  wifiPlan = null;
  if (!wifiDraft.length) wifiDrawer.hidden = true;
  showWifiStatus(wifiDraft.length ? t('Правки в плане: {0}', wifiDraft.length) : '');
  renderWifiContent();
  drawWifiPlan();
}
wifiPlanSteps.addEventListener('click', (event) => {
  const button = event.target.closest('[data-wifi-drop]');
  if (button && !wifiBusy) dropWifiStep(Number(button.dataset.wifiDrop));
});

wifiContent.addEventListener('click', async (event) => {
  const report = event.target.closest('[data-wifi-report]');
  if (report) { selectWifiSection(report.dataset.wifiReport); return; }
  const button = event.target.closest('[data-wifi-action]');
  if (!button || wifiBusy) return;
  const action = button.dataset.wifiAction;
  const index = Number(button.dataset.wifiRow);
  const row = wifiData.rows[index];
  if (action === 'previous' || action === 'next') {
    wifiOffset += action === 'next' ? 25 : -25;
    void loadWifiSection();
  } else if (action === 'new' || action === 'edit' || action === 'cancel') {
    wifiEditor = action === 'new' ? '' : action === 'edit' ? row.id : null;
    renderWifiContent();
    $('#wifi-editor-form')?.scrollIntoView({block: 'nearest'});
  } else {
    const move = action === 'up' || action === 'down';
    let before = null;
    if (move) {
      const position = row.position + (action === 'up' ? -1 : 2);
      if (position < wifiData.total) {
        before = wifiData.rows.find(item => item.position === position)?.id;
        if (!before) {
          wifiBusy = true;
          syncWifiControls();
          try {
            const page = await api(wifiPath(wifiSection, position));
            before = page.rows[0]?.id;
            if (!before) return;
          } catch (error) {
            showWifiStatus(error.message, true);
            return;
          } finally {
            wifiBusy = false;
            syncWifiControls();
          }
        }
      }
    }
    stageWifiStep({resource: wifiSection, recordId: row.id, values: {}, action: move ? 'move' : 'remove',
      ...(move ? {before} : {})});
  }
});

wifiContent.addEventListener('submit', (event) => {
  if (event.target.id !== 'wifi-editor-form') return;
  event.preventDefault();
  if (wifiBusy) return;
  const section = wifiSections[wifiSection];
  const row = wifiData.rows.find(item => item.id === (section.singleton ? 'settings' : wifiEditor));
  const form = new FormData(event.target);
  const values = {};
  for (const field of section.fields.split(' ')) {
    const selected = form.getAll(field);
    const raw = selected[0] ?? '';
    const value = field in wifiPortFields ? selected.map(Number) : field === 'enabled' ? form.has(field) :
      wifiMultiFields.has(field) ? selected.join(',') : wifiBooleanFields.has(field) && raw ? raw === 'true' :
      field === 'vlan-id' && raw ? Number(raw) : raw;
    const previous = wifiOriginalValue(row?.values ?? {}, field);
    if (row && JSON.stringify(value) === JSON.stringify(previous) || !row && value === '') continue;
    if (value === '' && !wifiClearable.has(field)) {
      showWifiStatus(`${wifiFieldLabel(field)}. ${t('Для указанного поля выберите значение.')}`, true);
      return;
    }
    values[field] = value;
  }
  if (!Object.keys(values).length) {
    const index = row ? wifiDraft.findIndex(step => step.resource === wifiSection && step.recordId === row.id
      && step.action === 'update') : -1;
    if (index >= 0) dropWifiStep(index);
    return;
  }
  stageWifiStep({resource: wifiSection, values, ...(row ? {action: 'update', recordId: row.id} : {action: 'add'})});
});

const servicesDialog = $('#services-dialog');
const openServices = $('#open-services');
const mcpToolGroups = ['Все инструменты', 'Стенд', 'Диагностика CHR', 'Настройки RouterOS', 'Транзакции', 'Архивы', 'Журналы', 'Обслуживание RouterOS'];
const mcpToolText = {
  chr_package_catalog: [7, 'Показывает официальные пакеты x86 для версии и состояние их загрузки.', 'Rāda versijas oficiālās x86 pakotnes un to lejupielādes stāvokli.'],
  chr_package_status: [7, 'Показывает версию образа, подтверждённую установленную версию RouterOS, пакеты и итог обслуживания.', 'Rāda attēla versiju, apstiprināto instalēto RouterOS versiju, pakotnes un uzturēšanas rezultātu.'],
  chr_download_packages: [7, 'Ставит выбранные пакеты в очередь загрузки на сервер стенда.', 'Ievieto atlasītās pakotnes laboratorijas servera lejupielādes rindā.'],
  chr_install_packages: [7, 'После подтверждения устанавливает скачанные пакеты и перезагружает CHR.', 'Pēc apstiprinājuma instalē lejupielādētās pakotnes un pārstartē CHR.'],
  chr_upgrade_routeros: [7, 'Обновляет RouterOS 7 на существующем диске CHR с сохранением дополнительных пакетов.', 'Atjaunina RouterOS 7 esošajā CHR diskā, saglabājot papildu pakotnes.'],
  chr_plan_maintenance: [7, 'Показывает порядок обновлений и перезапусков, версии, пакеты и контрольные проверки.', 'Parāda atjaunināšanas un pārstartēšanas secību, versijas, pakotnes un pārbaudes.'],
  chr_apply_maintenance: [7, 'Выполняет подтверждённое обслуживание по одному CHR, проверяя каждый этап.', 'Veic apstiprināto uzturēšanu pa vienai CHR ierīcei un pārbauda katru posmu.'],
  chr_maintenance_status: [7, 'Показывает результаты обновлений, перезапусков и проверок для каждого CHR.', 'Parāda katras CHR ierīces atjauninājumu, pārstartēšanas un pārbaužu rezultātus.'],
  lab_topology: [1, 'Читает топологию, устройства и состояние кабелей.', 'Nolasa topoloģiju, ierīces un kabeļu stāvokli.'],
  lab_interfaces: [1, 'Показывает порты устройства и их подключения.', 'Rāda ierīces portus un to savienojumus.'],
  lab_power: [1, 'Запускает или останавливает выбранные устройства.', 'Palaiž vai aptur atlasītās ierīces.'],
  lab_link_state: [1, 'Включает или отключает существующий кабель.', 'Iespējo vai atspējo esošu kabeli.'],
  lab_create_node: [1, 'Добавляет устройство на схему и возвращает его ID.', 'Pievieno ierīci shēmai un atgriež tās ID.'],
  lab_update_node: [1, 'Меняет RAM и vCPU остановленного CHR. Параметры применяются при следующем запуске.', 'Maina apturēta CHR RAM un vCPU. Parametri stājas spēkā nākamajā palaišanas reizē.'],
  lab_delete_nodes: [1, 'Удаляет выбранные устройства и их кабели со схемы. Для удаления CHR и ПК их нужно остановить.', 'Dzēš atlasītās ierīces un to kabeļus no shēmas. Pirms dzēšanas apturiet CHR un datorus.'],
  lab_create_link: [1, 'Соединяет два свободных порта и возвращает ID кабеля.', 'Savieno divus brīvus portus un atgriež kabeļa ID.'],
  lab_delete_link: [1, 'После подтверждения удаляет кабель по ID.', 'Pēc apstiprinājuma dzēš kabeli pēc ID.'],
  lab_capture_status: [1, 'Показывает состояние захвата и число кадров на кабеле.', 'Rāda tveršanas stāvokli un kadru skaitu kabelī.'],
  lab_capture_control: [1, 'Начинает или останавливает захват на кабеле стенда.', 'Sāk vai aptur tveršanu laboratorijas kabelī.'],
  lab_capture_filter: [1, 'Считает кадры на выбранном кабеле по протоколу, VLAN, IP-адресам и портам.', 'Saskaita kadrus izvēlētajā kabelī pēc protokola, VLAN, IP adresēm un portiem.'],
  lab_capture_export: [1, 'Готовит отфильтрованный PCAP и возвращает путь для скачивания.', 'Sagatavo filtrētu PCAP un atgriež lejupielādes ceļu.'],
  chr_read: [2, 'Читает выбранный раздел RouterOS на одном CHR, включая подключённые CAP и регистрации Wi-Fi-клиентов.', 'Nolasa atlasīto RouterOS sadaļu vienā CHR, tostarp pievienotās CAP ierīces un Wi-Fi klientu reģistrācijas.'],
  chr_read_fleet: [2, 'Читает один раздел RouterOS сразу на нескольких CHR, до четырёх за запрос.', 'Nolasa vienu RouterOS sadaļu līdz četrām CHR ierīcēm.'],
  chr_inventory: [2, 'Перечисляет CHR, версии образов, подтверждённые установленные версии и готовность SSH и HTTP.', 'Uzskaita CHR ierīces, attēlu versijas, apstiprinātās instalētās versijas un SSH un HTTP gatavību.'],
  chr_inspect: [2, 'Выполняет выбранную SSH-диагностику RouterOS.', 'Veic atlasīto RouterOS diagnostiku, izmantojot SSH.'],
  chr_diagnostic: [2, 'Выполняет разрешённый print, однократный monitor или экспорт без секретов на CHR.', 'Izpilda atļautu print, vienreizēju monitor vai eksportu bez slepeniem datiem CHR ierīcē.'],
  chr_catalog: [2, 'Перечисляет разделы RouterOS, поля записей и типы операций с откатом.', 'Uzskaita RouterOS sadaļas, ierakstu laukus un atsaucamo darbību veidus.'],
  chr_policy_table: [3, 'Показывает записи таблиц RouterOS, включая Firewall, маршрутизацию и Wi-Fi/CAPsMAN, с ID и порядком.', 'Rāda RouterOS tabulu ierakstus, tostarp ugunsmūra, maršrutēšanas un Wi-Fi/CAPsMAN ierakstus, to ID un secību.'],
  lab_routes: [2, 'Читает IPv4-адреса или маршруты CHR через SSH.', 'Nolasa CHR IPv4 adreses vai maršrutus, izmantojot SSH.'],
  chr_ping: [2, 'Посылает с CHR три запроса ICMP к одному IP-адресу.', 'Nosūta trīs ICMP pieprasījumus no CHR uz vienu IP adresi.'],
  chr_dns_probe: [2, 'Запрашивает A или AAAA у указанного DNS-сервера с CHR.', 'Pieprasa A vai AAAA ierakstu no norādītā DNS servera, izmantojot CHR.'],
  chr_bridge_port_vlan: [2, 'Показывает мост порта, PVID и фактическое членство в VLAN.', 'Parāda porta tiltu, PVID un faktisko dalību VLAN.'],
  chr_traceroute: [2, 'Проверяет путь от CHR до указанного IP-адреса, до 12 переходов.', 'Pārbauda ceļu no CHR līdz IP adresei, ne vairāk kā 12 posmus.'],
  chr_route_lookup: [2, 'Находит самые точные активные маршруты до адреса в выбранной таблице.', 'Atrod precīzākos aktīvos maršrutus līdz adresei atlasītajā tabulā.'],
  chr_port_traffic: [2, 'Измеряет скорость приёма и передачи на порту данных CHR.', 'Mēra saņemšanas un nosūtīšanas ātrumu CHR datu portā.'],
  chr_torch: [2, 'Измеряет потоки на порту CHR через Torch. Во время замера FastPath и FastTrack временно отключаются.', 'Mēra plūsmas CHR portā ar Torch. Mērījuma laikā FastPath un FastTrack tiek īslaicīgi atspējoti.'],
  chr_p2_inventory: [2, 'Показывает параметры VPN, доступа, файлов, телеметрии и приложений CHR.', 'Rāda CHR VPN, piekļuves, failu, telemetrijas un lietotņu parametrus.'],
  chr_metrics: [2, 'Показывает ресурсы CHR, счётчики интерфейсов и статус Netwatch.', 'Rāda CHR resursus, saskarņu skaitītājus un Netwatch stāvokli.'],
  chr_check_connection: [2, 'Проверяет SSH и REST запущенного CHR отдельными запросами.', 'Ar atsevišķiem pieprasījumiem pārbauda darbojošās CHR ierīces SSH un REST.'],
  chr_fleet_versions: [2, 'Показывает версии образов и подтверждённые установленные версии CHR рядом с последними стабильными версиями из каталога.', 'Rāda CHR attēlu un apstiprinātās instalētās versijas kopā ar jaunākajām stabilajām versijām katalogā.'],
  chr_version_changelog: [2, 'Читает официальный журнал изменений выбранной версии RouterOS.', 'Nolasa atlasītās RouterOS versijas oficiālo izmaiņu žurnālu.'],
  chr_static_ipv4: [3, 'Показывает, добавляет или удаляет статический IPv4-адрес порта.', 'Priekšskata, pievieno vai noņem statisku porta IPv4 adresi.'],
  chr_change_record: [3, 'Показывает, добавляет или удаляет запись поддерживаемого типа в RouterOS.', 'Priekšskata, pievieno vai noņem atbalstīta veida RouterOS ierakstu.'],
  chr_preview_startup_script: [3, 'Показывает адаптированный скрипт запуска CHR перед сохранением.', 'Pirms saglabāšanas rāda pielāgoto CHR palaišanas skriptu.'],
  chr_save_startup_script: [3, 'После подтверждения сохраняет просмотренный скрипт для последующих запусков CHR.', 'Pēc apstiprinājuma saglabā priekšskatīto skriptu turpmākām CHR palaišanas reizēm.'],
  chr_ppp_account_state: [3, 'Включает или отключает существующую учётную запись PPP.', 'Iespējo vai atspējo esošu PPP kontu.'],
  chr_wireguard_state: [3, 'Включает или отключает интерфейс либо пир WireGuard.', 'Iespējo vai atspējo WireGuard saskarni vai partneri.'],
  chr_read_port_comment: [3, 'Читает текущий комментарий порта данных.', 'Nolasa datu porta pašreizējo komentāru.'],
  chr_set_port_comment: [3, 'Меняет комментарий порта после сверки прежнего значения.', 'Maina porta komentāru pēc iepriekšējās vērtības pārbaudes.'],
  chr_capture_settings: [3, 'Сохраняет снимок выбранных разделов RouterOS.', 'Saglabā atlasīto RouterOS sadaļu momentuzņēmumu.'],
  chr_list_settings: [3, 'Перечисляет снимки настроек RouterOS и включённые разделы.', 'Uzskaita RouterOS iestatījumu momentuzņēmumus un iekļautās sadaļas.'],
  chr_compare_settings: [3, 'Сравнивает два снимка по составу и порядку записей.', 'Salīdzina divu momentuzņēmumu ierakstus un to secību.'],
  chr_fleet_diff: [3, 'Сравнивает до четырёх сохранённых снимков с одним эталоном.', 'Salīdzina līdz četriem saglabātiem momentuzņēmumiem ar vienu etalonu.'],
  chr_plan_changes: [4, 'Готовит план до восьми изменений на одном CHR.', 'Sagatavo plānu līdz astoņām izmaiņām vienā CHR.'],
  chr_apply_changes: [4, 'Применяет подтверждённый план и откатывает подтверждённые шаги при сбое.', 'Piemēro apstiprināto plānu un kļūdas gadījumā atsauc apstiprinātos soļus.'],
  chr_apply_fleet: [4, 'Применяет планы на нескольких CHR и откатывает уже выполненные изменения при сбое.', 'Piemēro plānus vairākām CHR ierīcēm un kļūdas gadījumā atsauc veiktās izmaiņas.'],
  chr_rollback_fleet: [4, 'Откатывает планы нескольких CHR в обратном порядке.', 'Atsauc vairāku CHR ierīču plānus pretējā secībā.'],
  chr_plan_rollout: [4, 'Показывает порядок изменений и контрольные проверки для нескольких CHR.', 'Parāda izmaiņu secību un pārbaudes vairākām CHR ierīcēm.'],
  chr_apply_rollout: [4, 'Запускает поэтапное применение в фоне. При сбое запускает откат.', 'Sāk pakāpenisku piemērošanu fonā. Kļūdas gadījumā sāk atsaukšanu.'],
  chr_rollout_status: [4, 'Показывает текущий этап, результаты проверок и отката.', 'Rāda pašreizējo posmu, pārbaužu un atsaukšanas rezultātus.'],
  chr_rollback_rollout: [4, 'Откатывает применённые этапы в обратном порядке.', 'Atsauc piemērotos posmus pretējā secībā.'],
  chr_rollback_changes: [4, 'Откатывает изменения, подтверждённые RouterOS.', 'Atsauc RouterOS apstiprinātās izmaiņas.'],
  chr_finalize_changes: [4, 'Завершает применённую транзакцию и фиксирует результат.', 'Pabeidz piemēroto transakciju un apstiprina rezultātu.'],
  chr_transaction_status: [4, 'Показывает состояние плана, применения и отката.', 'Rāda plāna, piemērošanas un atsaukšanas stāvokli.'],
  lab_list_archives: [5, 'Перечисляет архивы стенда и папки каталога.', 'Uzskaita laboratorijas arhīvus un kataloga mapes.'],
  lab_preview_archive: [5, 'Показывает содержимое архива перед восстановлением.', 'Rāda arhīva saturu pirms atjaunošanas.'],
  lab_compare_archive: [5, 'Сравнивает устройства и кабели архива с текущей схемой.', 'Salīdzina arhīva ierīces un kabeļus ar pašreizējo shēmu.'],
  lab_save_archive: [5, 'Сохраняет полный архив остановленного стенда.', 'Saglabā apturētas laboratorijas pilnu arhīvu.'],
  lab_restore_archive: [5, 'По подтверждению восстанавливает схему и диски, сохраняя прежнее состояние стенда.', 'Pēc apstiprinājuma atjauno shēmu un diskus, saglabājot iepriekšējo stāvokli.'],
  chr_list_backups: [5, 'Показывает локальные резервные копии одного CHR.', 'Rāda vienas CHR ierīces lokālās dublējumkopijas.'],
  chr_save_backup: [5, 'Сохраняет резервную копию диска одного остановленного CHR.', 'Saglabā vienas apturētas CHR ierīces diska dublējumkopiju.'],
  chr_restore_backup: [5, 'Восстанавливает диск того же CHR и сохраняет текущий диск отдельной копией.', 'Atjauno tās pašas CHR ierīces disku un saglabā pašreizējo disku atsevišķā kopijā.'],
  lab_log: [6, 'Читает последние строки журнала процесса устройства.', 'Nolasa ierīces procesa žurnāla pēdējās rindas.'],
  lab_audit_log: [6, 'Показывает изменения через MCP и их результаты.', 'Rāda ar MCP veiktās izmaiņas un to rezultātus.'],
  chr_log_summary: [6, 'Подсчитывает недавние записи журнала RouterOS по темам.', 'Saskaita jaunākos RouterOS žurnāla ierakstus pa tēmām.'],
  chr_log_entries: [6, 'Показывает недавние события RouterOS с фильтром по теме.', 'Rāda jaunākos RouterOS notikumus ar tēmu filtru.'],
  chr_log_watch: [6, 'Показывает новые события RouterOS за заданный интервал с фильтром по теме.', 'Rāda jaunus RouterOS notikumus norādītajā intervālā ar tēmu filtru.'],
  chr_vpn_client: [3, 'Управляет клиентами PPPoE и OpenVPN на CHR.', 'Pārvalda PPPoE un OpenVPN klientus CHR ierīcē.'],
  chr_vpn_credential: [3, 'Управляет записями PPP, идентификацией IPsec и ключом пира WireGuard.', 'Pārvalda PPP ierakstus, IPsec identitātes un WireGuard partnera atslēgu.'],
  chr_vpn_tunnel: [3, 'Создаёт и переключает туннели GRE, IPIP и EoIP.', 'Izveido un pārslēdz GRE, IPIP un EoIP tuneļus.'],
  chr_pki: [6, 'Создаёт CSR, импортирует публичную цепочку и настраивает доверие.', 'Izveido CSR, importē publisko ķēdi un iestata uzticamību.'],
  chr_service_account: [6, 'Управляет служебными учётными записями и группами чтения.', 'Pārvalda servisa kontus un lasīšanas grupas.'],
  chr_service_settings: [6, 'Настраивает разрешённые службы и назначает сертификат TLS.', 'Iestata atļautos servisus un piešķir TLS sertifikātu.'],
  chr_export_rsc: [6, 'Формирует RSC из разрешённых полей конфигурации.', 'Veido RSC no atļautajiem konfigurācijas laukiem.'],
  chr_read_managed_file: [6, 'Читает управляемый текстовый файл и его SHA-256.', 'Nolasa pārvaldītu teksta failu un tā SHA-256.'],
  chr_manage_file: [6, 'Создаёт управляемый файл или удаляет его после сверки хеша.', 'Izveido pārvaldītu failu vai dzēš to pēc kontrolsummas pārbaudes.'],
  chr_telemetry: [6, 'Настраивает SNMPv3, IPFIX, Syslog и Netwatch.', 'Iestata SNMPv3, IPFIX, Syslog un Netwatch.'],
  chr_passive_audit: [6, 'Проверяет доступность открытых служб и правила SNMP.', 'Pārbauda atvērtos servisus un SNMP noteikumus.'],
  chr_review_audit: [6, 'Записывает решение оператора по актуальному выводу аудита.', 'Saglabā operatora lēmumu par aktuālu audita rezultātu.'],
  chr_app_control: [6, 'Управляет жизненным циклом контейнеров и приложений CHR.', 'Pārvalda CHR konteineru un lietotņu dzīves ciklu.'],
  chr_flow_summary: [2, 'Группирует IPv4-соединения по протоколу и состоянию TCP.', 'Grupē IPv4 savienojumus pēc protokola un TCP stāvokļa.'],
  chr_certificate: [3, 'Выпускает локальный сертификат УЦ или меняет доверие для IPsec и RADIUS.', 'Izsniedz lokālu CA sertifikātu vai maina uzticamību IPsec un RADIUS vajadzībām.'],
  chr_radius_client: [3, 'Добавляет, включает, отключает или удаляет клиент RADIUS для входа или PPP.', 'Pievieno, iespējo, atspējo vai noņem RADIUS klientu pieteikšanās vai PPP vajadzībām.'],
  chr_aaa_radius: [3, 'Переключает аутентификацию RADIUS для входа в RouterOS или PPP.', 'Pārslēdz RADIUS autentifikāciju RouterOS pieteikšanās vai PPP vajadzībām.'],
  lab_security_events: [6, 'Показывает недавние события CrowdSec и Suricata.', 'Rāda jaunākos CrowdSec un Suricata notikumus.'],
  lab_security_summary: [6, 'Группирует события по сценариям CrowdSec и сигнатурам Suricata.', 'Grupē notikumus pēc CrowdSec scenārijiem un Suricata signatūrām.'],
};
let refreshMcpStatus;

function openServicesDialog() {
  if (servicesDialog.open) return;
  servicesDialog.showModal();
  renderMcpFleet();
  refreshMcpStatus ??= initMcpDialog();
  void refreshMcpStatus();
}

openServices.addEventListener('click', openServicesDialog);
initSectionNavigation(servicesDialog);
servicesDialog.addEventListener('close', () => {
  if (location.pathname === '/services') {
    const url = new URL(location.href);
    url.pathname = '/';
    url.hash = '';
    history.replaceState(null, '', url);
  }
  openServices.focus();
});
if (location.pathname === '/services') openServicesDialog();

function renderMcpFleet() {
  const rows = lab.nodes.filter((node) => kindOf(node) === 'router').map((node) => {
    const row = document.createElement('tr');
    const ready = node.ready ?? [];
    for (const value of [
      `${node.name} · ${node.id}`, node.routeros_version ?? '—', node.installed_routeros_version ?? t('Не определена'), labels[node.status] ?? '—',
      ready.includes('ssh') ? t('Доступен') : '—', ready.includes('http') ? t('Доступен') : '—',
    ]) row.insertCell().textContent = value;
    return row;
  });
  $('#mcp-fleet-empty').hidden = !!rows.length;
  $('#mcp-fleet-table').hidden = !rows.length;
  $('#mcp-fleet-rows').replaceChildren(...rows);
}

function initMcpDialog() {
  const controls = {
    enabled: $('#mcp-enabled'), legacy: $('#mcp-legacy'), power: $('#mcp-power'), links: $('#mcp-links'),
    chrWrite: $('#mcp-chr-write'), archives: $('#mcp-archives'), maintenance: $('#mcp-maintenance'),
    topologyWrite: $('#mcp-topology-write'), scriptWrite: $('#mcp-script-write'),
  };
  const newToken = $('#mcp-new-token');
  const rotate = $('#mcp-rotate');
  const builtinCheck = $('#mcp-check-builtin');
  const status = $('#mcp-status');
  const group = $('#mcp-tool-group');
  const search = $('#mcp-tool-search');
  const date = new Intl.DateTimeFormat(uiLanguage, { dateStyle: 'short', timeStyle: 'medium' });
  let state;
  let busy = false;
  let tokenDisplaySession = 0;
  let journalPage = 0;
  const journalPager = $('#mcp-journal-pager');

  $('#mcp-http-url').value = new URL('/mcp', location.origin);
  $('#mcp-sse-url').value = new URL('/mcp/sse', location.origin);
  mcpToolGroups.forEach((name, index) => group.add(new Option(t(name), index)));
  search.addEventListener('input', () => renderTools(true));
  group.addEventListener('change', () => renderTools(true));
  journalPager.addEventListener('click', (event) => {
    const button = event.target.closest('[data-mcp-page]');
    if (!button || !state) return;
    journalPage += Number(button.dataset.mcpPage);
    renderJournal();
  });
  window.addEventListener('resize', () => {
    if (!servicesDialog.open) return;
    if (state) renderJournal();
  });

  function showMessage(message, failure = false) {
    status.textContent = message;
    status.classList.toggle('failure', failure);
  }

  function setDisabled() {
    for (const control of Object.values(controls)) control.disabled = busy || !state;
    rotate.disabled = busy || !state;
    builtinCheck.disabled = busy || !state?.enabled;
  }

  function resultText(check) {
    if (!check.ok) return localizeDiagnostic(check.error);
    return [t('Проверка пройдена'), check.server, protocolText(check), t('Инструментов: {0}', check.count),
      t(check.labTools ? 'Инструмент lab_topology доступен.' : 'Инструмента lab_topology нет в списке.')].filter(Boolean).join(' · ');
  }

  function protocolText(entry) {
    const transport = entry.transport === 'sse' ? 'HTTP + SSE' : 'Streamable HTTP';
    const details = [transport, t('Запрошена {0}, согласована {1}', entry.requested || '—', entry.protocol)];
    if ('header' in entry) details.push(t('Заголовок MCP {0}', entry.header || '—'));
    return details.join(' · ');
  }

  function renderTools(resetScroll = false) {
    if (!state) return;
    const term = search.value.toLocaleLowerCase(uiLanguage).trim();
    const selectedGroup = Number(group.value);
    const items = [];
    for (const name of state.tools) {
      const [category, ru, lv] = mcpToolText[name] ?? [];
      const details = state.toolDetails?.[name];
      const description = (uiLanguage === 'ru' ? ru : uiLanguage === 'lv' ? lv : null) ?? details?.description ?? '';
      if ((selectedGroup && selectedGroup !== category)
          || !`${name} ${description}`.toLocaleLowerCase(uiLanguage).includes(term)) continue;
      const item = document.createElement('li');
      const header = document.createElement('header');
      const label = document.createElement('code');
      label.textContent = name;
      header.append(label);
      if (details) {
        const badge = document.createElement('span');
        badge.className = 'chr-badge';
        badge.classList.toggle('ready', !details.readOnly);
        badge.textContent = t(details.readOnly ? 'Чтение' : 'Действие');
        header.append(badge);
      }
      const text = document.createElement('p');
      text.textContent = description;
      item.append(header, text);
      items.push(item);
    }
    const list = $('#mcp-tool-list');
    const scroller = list.parentElement;
    const scrollTop = resetScroll ? 0 : scroller.scrollTop;
    list.replaceChildren(...items);
    scroller.scrollTop = scrollTop;
    $('#mcp-tools-empty').hidden = !!items.length;
    $('#mcp-tool-total').textContent = state.tools.length;
    $('#mcp-tool-count').textContent = t('{0} из {1}', items.length, state.tools.length);
  }

  function operationDetails(entry) {
    const details = document.createElement('details');
    const summary = document.createElement('summary');
    const labels = { planned: 'Предпросмотр', running: 'В работе', completed: 'Завершено',
      failed: 'Ошибка', expired: 'Истёк срок', needs_review: 'Требует проверки', pending: 'Ожидание',
      verified: 'Проверено', applying: 'Применение', applied: 'Применено', rolling_back: 'Откат',
      rolled_back: 'Отменено', stale: 'План устарел', reboot: 'Перезагрузка', upgrade: 'Обновление', apply: 'Настройка' };
    const label = key => t(labels[key] || key);
    summary.textContent = label(entry.state) + ' · ' + entry.operation;
    details.append(summary);
    const line = text => {
      const item = document.createElement('div');
      item.textContent = text;
      details.append(item);
    };
    if (entry.previewAt) line(t('Предпросмотр') + ' · ' + date.format(new Date(entry.previewAt)));
    if (entry.confirmedAt) line(t('Подтверждено') + ' · ' + date.format(new Date(entry.confirmedAt)));
    if (entry.rollbackAt) line(t('Откат') + ' · ' + date.format(new Date(entry.rollbackAt)));
    for (const stage of entry.stages) {
      const checks = stage.checks.map(check => check.type + (check.passed ? ' ✓' : ' ✗'));
      for (const type of (stage.plannedChecks || []).slice(checks.length)) checks.push(type + ' …');
      line(['CHR ' + stage.id, label(stage.action), stage.version, label(stage.status), ...checks,
        stage.rollback && t('Откат') + ' ' + label(stage.rollback)].filter(Boolean).join(' · '));
    }
    if (entry.finishedAt) line(label(entry.state) + ' · ' + date.format(new Date(entry.finishedAt)));
    const failure = entry.failure;
    if (failure.phase) line([t('Остановка'), failure.id && 'CHR ' + failure.id, failure.phase, failure.detail]
      .filter(Boolean).join(' · '));
    return details;
  }

  let operations = [];
  function renderJournal() {
    const builtinChecks = state.checks.filter((check) => check.target === 'builtin');
    const latest = builtinChecks[0];
    const result = $('#mcp-result-builtin');
    result.textContent = latest ? resultText(latest) : '';
    result.classList.toggle('success', !!latest?.ok);
    result.classList.toggle('failure', latest?.ok === false);
    const events = [...builtinChecks, ...(state.negotiations ?? []), ...operations]
      .sort((a, b) => b.at.localeCompare(a.at));
    const rows = events.map((check) => {
      const row = document.createElement('tr');
      row.insertCell().textContent = check.at ? date.format(new Date(check.at)) : '—';
      if (check.operation) {
        row.insertCell().textContent = t(check.kind === 'maintenance' ? 'Обслуживание' : 'Настройка');
        row.insertCell().append(operationDetails(check));
        return row;
      }
      row.insertCell().textContent = t(check.target === 'builtin' ? 'Самопроверка' : 'Клиент MCP');
      row.insertCell().textContent = check.target === 'builtin' ? resultText(check) : protocolText(check);
      return row;
    });
    $('#mcp-empty-journal').hidden = !!rows.length;
    const pageSize = innerWidth <= 620 || innerHeight < 700 ? 4 : 8;
    const pages = Math.ceil(rows.length / pageSize);
    journalPage = Math.min(journalPage, Math.max(0, pages - 1));
    $('#mcp-journal-scroll').hidden = !rows.length;
    $('#mcp-journal-rows').replaceChildren(...rows.slice(journalPage * pageSize, (journalPage + 1) * pageSize));
    journalPager.hidden = pages < 2;
    journalPager.firstElementChild.disabled = journalPage === 0;
    journalPager.lastElementChild.disabled = journalPage >= pages - 1;
    journalPager.querySelector('span').textContent = t('{0} из {1}', journalPage + 1, pages);
  }

  function render() {
    for (const [key, input] of Object.entries(controls)) input.checked = state[key];
    $('#mcp-sse-field').hidden = !state.legacy;
    const builtinState = $('#mcp-builtin-state');
    builtinState.textContent = t(state.enabled ? 'Включён' : 'Выключен');
    builtinState.classList.toggle('ready', state.enabled);
    $('#mcp-token-status').textContent = t(state.hasToken ? 'Токен выпущен.' : 'Токен ещё не выпущен.');
    rotate.lastElementChild.textContent = t(state.hasToken ? 'Обновить токен' : 'Выпустить токен');
    renderTools();
    renderJournal();
    setDisabled();
  }

  let mcpRequest = 0;
  async function operation(run, refresh = false) {
    if (busy && !refresh) return;
    const request = ++mcpRequest;
    busy = true;
    showMessage('');
    setDisabled();
    try {
      const response = await run();
      if (request !== mcpRequest) return;
      state = response;
      showMessage('');
      const history = await api('/api/system/operations');
      if (request === mcpRequest) {
        operations = history.operations.map(entry => ({ ...entry,
          at: entry.finishedAt || entry.rollbackAt || entry.confirmedAt || entry.previewAt || '' }));
      }
    } catch (error) {
      if (request === mcpRequest) showMessage(error.message, true);
    } finally {
      if (request === mcpRequest) {
        busy = false;
        if (state) render();
        else setDisabled();
      }
    }
  }

  for (const [key, input] of Object.entries(controls)) {
    input.addEventListener('change', () => void operation(async () => {
      return api('/api/mcp', 'PATCH', { [key]: input.checked });
    }));
  }
  builtinCheck.addEventListener('click', () => void operation(async () => {
    showMessage(t('Проверяем подключение…'));
    await api('/api/mcp/check', 'POST', { target: 'builtin' }, 17000);
    journalPage = 0;
    return api('/api/mcp');
  }));
  rotate.addEventListener('click', () => {
    if (state.hasToken && !window.confirm(t('Обновить токен MCP? Прежний токен перестанет действовать.'))) return;
    const session = tokenDisplaySession;
    void operation(async () => {
      const { token } = await api('/api/mcp/token', 'POST', {});
      if (servicesDialog.open && session === tokenDisplaySession) {
        newToken.value = token;
        $('#mcp-token').hidden = false;
      }
      return api('/api/mcp');
    });
  });
  function hideMcpToken() {
    newToken.value = '';
    $('#mcp-token').hidden = true;
  }
  $('#mcp-hide-token').addEventListener('click', () => {
    hideMcpToken();
    rotate.focus();
  });
  servicesDialog.addEventListener('close', () => {
    mcpRequest++;
    busy = false;
    tokenDisplaySession += 1;
    hideMcpToken();
  });
  for (const button of servicesDialog.querySelectorAll('[data-mcp-copy]')) {
    button.addEventListener('click', () => {
      const field = document.getElementById(button.dataset.mcpCopy);
      if (!field.value) return;
      void copyTextField(field, field === newToken ? 'Токен скопирован' : 'Адрес скопирован',
        field === newToken ? 'Скопируйте выделенный токен с помощью Ctrl+C' : 'Скопируйте выделенный адрес с помощью Ctrl+C');
    });
  }
  return () => {
    operations = [];
    $('#mcp-journal-rows').replaceChildren();
    return operation(() => api('/api/mcp'), true);
  };
}
