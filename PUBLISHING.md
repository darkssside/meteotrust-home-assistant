# Выпуск Home Assistant

Репозиторий: https://github.com/darkssside/meteotrust-home-assistant

Описание: `Home Assistant integration for MeteoTrust: current weather, forecasts and sensors, with UI configuration and HACS/Marketplace support.`

Темы репозитория: `home-assistant`, `hacs`, `meteotrust`, `weather`, `custom-integration`.

1. Пройдите Tests, HACS validation и Hassfest на точном коммите выпуска. Для первой публикации проверьте, что GitHub Actions разрешены в репозитории.
2. Согласуйте версию в manifest.json, const.py, CHANGELOG.md и теге. Для текущего выпуска используется 0.2.1.
3. Создайте **GitHub Release** `v0.2.1` с описанием возможностей, ограничений и проверок. Тег без Release для подачи в каталог недостаточен. Архив исходников GitHub уже имеет подходящую структуру установки; можно также приложить архив `meteotrust.zip`, содержащий файлы папки интеграции.
4. Проверьте установку по ссылке пользовательского репозитория и обновление с предыдущей версии, когда она появится.
5. От личного аккаунта владельца создайте fork `hacs/default`, ветку и добавьте `darkssside/meteotrust-home-assistant` в файл `integration` в алфавитном порядке.
6. Откройте pull request по шаблону HACS, приложив ссылку на Release и успешные проверки без ignore. Не заявляйте, что интеграция уже включена в каталог, до принятия PR.

Заготовка описания PR:

> Add MeteoTrust, a cloud-polling weather integration with UI configuration, hourly/daily forecasts and sensors. All entities share one API request per refresh. Requires a user-provided MeteoTrust API key and subscription. Repository owner: @darkssside. Documentation, MIT license, English/Russian translations, brand assets and automated tests are included.

Дополните шаблон ссылками на фактические CI-прогоны и последний Release. Проверки, не выполненные на момент подачи, нельзя отмечать завершёнными.

Источники требований: https://contributors.home-assistant.io/marketplace/guides/catalog/ и https://hacs.xyz/docs/publish/integration/ .


Для повторного рассмотрения используйте существующую заявку https://github.com/hacs/default/pull/15807: обновите ссылки на выпуск и успешные проверки, затем снимите статус Draft. Новую заявку в каталог не создавайте. Отчёт испытаний оборудования — HARDWARE_TEST.md.
