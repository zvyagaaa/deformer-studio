🎛 DeFormer Studio v0.4 — 12 стэмов из одной песни, локально на вашей видеокарте

Выложил в опенсорс свой интерфейс к DeFormer (Or Tal, Yossi Adi / Meta): кидаете трек — получаете 12 дорожек (drums, bass, vocals, piano, guitars, wind, pitched perc, keys, sitar, sfx, strings) + instrumental.

Всё считается на вашем компьютере, аудио никуда не уходит.

Внутри: очередь и прогресс, выбор нужных стэмов, встроенный микшер (solo/mute/громкость/волны), WAV/ZIP, RU/EN интерфейс. DeFormer-S/M, веса качаются с Hugging Face по кнопке.

На RTX 3060 12 ГБ: S — пик ~4,6 ГБ, 10-секундный тест ~23 с; 4-минутная песня ~11 минут. M — ~7,4 ГБ, качество выше.

Это не Electron и не веб-сервер: нативное окно Python + WebView2, onedir-сборка (exe 34,7 МБ + `_internal`), запуск ~1 с.

Код приложения — MIT. DeFormer и веса — CC-BY-NC 4.0 (некоммерчески). Не аффилирован с Meta.

GitHub: https://github.com/zvyagaaa/deformer-studio
#DeFormer #opensource #музыка
