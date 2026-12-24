# Пост для соцсетей (RU)

**DeFormer Studio v0.4 — 12 стэмов из одной песни, локально на вашей видеокарте**

Выложил в опенсорс свой интерфейс к DeFormer (Or Tal, Yossi Adi / Meta): кидаете трек — получаете 12 дорожек — drums, bass, vocals, piano, acoustic guitar, electric guitar, wind, pitched percussion, keys, sitar, sfx, strings — плюс instrumental (сумма всего, кроме вокала).

Всё считается на вашем компьютере, аудио никуда не уходит в облако.

**Что внутри:**
- очередь, прогресс, отмена и повтор;
- выбор нужных стэмов — можно писать только то, что нужно;
- встроенный микшер: play/seek, громкость, solo/mute, волны;
- скачивание отдельных WAV или всего ZIP;
- русский и английский интерфейс;
- DeFormer-S и DeFormer-M: веса качаются с Hugging Face по кнопке, SHA-256 проверяется.

**На RTX 3060 12 ГБ:**
- DeFormer-S: пик ~4,6 ГБ VRAM, 10-секундный тест — ~23 с;
- DeFormer-M: пик ~7,4 ГБ VRAM, качество выше;
- полную 4-минутную песню S разделил примерно за 11 минут.

Это не Electron и не веб-сервер: нативное окно на Python + Edge WebView2. Windows-сборка onedir — exe 34,7 МБ + библиотеки в `_internal`; запуск ~1 секунда, без консоли и cmd.

Код приложения — MIT. DeFormer и веса — CC-BY-NC 4.0 (некоммерчески). Я не аффилирован с Meta.

GitHub: https://github.com/zvyagaaa/deformer-studio
Релиз v0.4.0: https://github.com/zvyagaaa/deformer-studio/releases/tag/v0.4.0

#музыка #разделениестемов #DeFormer #opensource #python #нейросети
