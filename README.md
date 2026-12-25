# DeFormer Studio

**Локальное разделение песни на 12 стэмов** нейросетью DeFormer — с очередью, прогрессом, встроенным микшером и скачиванием дорожек. Никаких облаков, аккаунтов и загрузки аудио наружу: всё считается на вашем компьютере.

Репозиторий: <https://github.com/zvyagaaa/deformer-studio>

## Скачать готовую версию (Windows x64)

**[⬇ DeFormer Studio 0.4.0 — установщик для Windows x64](https://github.com/zvyagaaa/deformer-studio/releases/download/v0.4.0/DeFormer-Studio-0.4.0-Windows-x64-Setup.exe)**

Это самораспаковывающийся установщик: внутри уже `DeFormer Studio.exe`, `_internal` с Python/PyTorch/CUDA
и веса DeFormer-S в `models\deformer_s.pt`. **Python, pip и PyTorch устанавливать не нужно.** Запустите
скачанный файл, выберите папку для установки (например, `D:\DeFormer Studio`) и после распаковки откройте
`DeFormer Studio.exe` из этой папки. Нужны Windows 10/11 x64 и NVIDIA GPU; интернет — только для
дополнительной модели DeFormer-M.

Размер установщика: **1,79 ГиБ** (1 923 194 585 байт). SHA-256:
`4e7f8dc5bb5f0c8fccfc6a0f067183c5890f308d4bdaeb34a73c178c06d48743`
([файл контрольной суммы](https://github.com/zvyagaaa/deformer-studio/releases/download/v0.4.0/DeFormer-Studio-0.4.0-Windows-x64-Setup.exe.sha256)).

Если GitHub показывает «This release has no downloadable assets» — откройте
[страницу релиза v0.4.0](https://github.com/zvyagaaa/deformer-studio/releases/tag/v0.4.0), раздел **Assets**:
там должен быть файл `DeFormer-Studio-0.4.0-Windows-x64-Setup.exe`. Ссылка на автоматически
сгенерированные **Source code (zip)** — это не установщик, а исходники.

Промо-материалы для соцсетей: [пост RU](docs/social/post-ru.md) · [короткий EN](docs/social/post-en.md) · [Threads](docs/social/post-threads.md) · [картинка Kokon](docs/social/promo-kokon.jpg)

> [!NOTE]
> **Это не вирус и не майнер.** Исходники полностью открыты в этом репозитории, exe собирается из них
> командой `packaging\build.ps1`. Интернет приложению нужен только для скачивания весов DeFormer
> с Hugging Face по кнопке; аудио никуда не отправляется. Windows SmartScreen может ругаться на
> «Unknown publisher», потому что мы не покупали цифровую подпись — жмите «Подробнее» →
> «Выполнить в любом случае». Первый запуск может занять чуть больше обычного: Windows/антивирус
> проверяет 4 ГБ библиотек в `_internal` — это нормально.

![DeFormer Studio — очередь](docs/screenshot-main.png)

![DeFormer Studio — плеер стэмов](docs/screenshot-result.png)

> Проект написан с нуля. G-Labs Music Forge вдохновил только идеей интерфейса «очередь → результат»; её код и ассеты не используются (их публичный репозиторий содержит только README и скриншоты). Движок — [DeFormer](https://github.com/facebookresearch/DeFormer) (Meta), пропатченный для 12 ГБ видеопамяти.

## Что умеет

- **12 стэмов DeFormer**: барабаны, бас, вокал, пианино, акустическая гитара, электрогитара, духовые, тоновая перкуссия, клавишные, ситар, SFX, струнные.
- **Instrumental** — сумма всех стэмов, кроме вокала.
- **Выбор дорожек**: чипы в блоке «Что получится» кликабельны — можно оставить только нужные стэмы и/или `instrumental` и записать только их. По умолчанию включены все; пока идёт очередь, переключатели заблокированы. `instrumental` всегда считается как сумма всех 11 не-вокальных стэмов, даже если часть из них не выбрана на запись. Сам De-Mix всё равно считает все 12 слотов совместно, поэтому выбор влияет на набор файлов/место/ZIP, но почти не на время инференса.
- **Очередь**: добавление нескольких файлов drag & drop, прогресс по этапам, отмена, повтор, удаление из списка; готовые результаты сохраняются после перезапуска приложения.
- **Плеер-микшер**: проигрывание всех дорожек синхронно через Web Audio, кнопки **S** (solo) и **M** (mute), громкость каждой дорожки, волны (клик по волне — перемотка), общий seek-bar.
- **Скачивание**: каждая дорожка — WAV PCM 16 бит, всё сразу — ZIP-архивом; кнопка «Открыть папку».
- **Две модели**: DeFormer-S (46M, по умолчанию, ~4.6 ГБ VRAM) и DeFormer-M (152.5M, качество выше, ~7.4 ГБ VRAM). Модели скачиваются кнопкой из интерфейса или скриптом, с проверкой SHA-256.
- **Интерфейс**: русский и английский, тёмная тема, адаптивная вёрстка; всё работает офлайн, без CDN и сборщика фронтенда.
- **Десктопное приложение**: отдельное нативное окно (pywebview + Edge WebView2), а не вкладка браузера. Никаких адресов и портов выбирать не нужно; `start.cmd` открывает окно и всё.
- **Десктоп-сборка onedir**: маленький `DeFormer Studio.exe` (34,7 МБ) + папка `_internal` (4,16 ГБ) с библиотеками Python/PyTorch/CUDA рядом. Никакого cmd и консоли — двойной клик по exe, окно открывается за ~1 секунду.
- **Только то, что нужно**: разделение на дорожки. MIDI, аккорды, ноты, обложки и т. п. в проект не входят.

## Быстрый старт (Windows)

Нужен Python 3.12 (или 3.11/3.13) и NVIDIA GPU. Проверено на RTX 3060 12 ГБ, Windows, Python 3.12.16, PyTorch 2.11.0+cu128.

```powershell
cd deformer-studio
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu128
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Скачать модель (184 МБ, DeFormer-S — рекомендуется для 12 ГБ; можно и мышкой в приложении):

```powershell
.\.venv\Scripts\python.exe scripts\download_model.py s
# DeFormer-M:  .\.venv\Scripts\python.exe scripts\download_model.py m
```

Запуск — **двойной клик по `start.cmd`**. Откроется своё окно DeFormer Studio (как обычная программа); браузер, адресная строка и выбор порта не нужны.

```powershell
start.cmd
```

Если обновляетесь с v0.1.0, доустановите зависимость окна: `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` (там появился `pywebview`).
Вручную модели кладутся в `models/deformer_s.pt` / `models/deformer_m.pt`.

### Сборка exe (Windows, onedir)

Готовая сборка: папка `dist\DeFormer Studio\`:

- `DeFormer Studio.exe` — **34,7 МБ**, только код/ресурсы приложения и bootloader, без консольного окна;
- `_internal\` — **4,16 ГБ** общих библиотек: Python 3.12, PyTorch 2.11 + CUDA 12.8 (torch_cuda 774 МБ, cublasLt 643 МБ, cudnn 459 МБ и т. д.), numpy, soundfile, pywebview/WebView2, pythonnet.

Запуск — двойной клик по `DeFormer Studio.exe` внутри этой папки. `cmd`/PowerShell не нужны, окно появляется за **1–2 секунды** (в тесте API ядра ответил через 1,1 с), распаковки в temp нет. Держите exe и `_internal` вместе; папку можно свободно переносить и копировать целиком.

Почему exe маленький, а папка 4 ГБ: библиотеки лежат рядом с exe, как обычные shared libraries, а не упакованы в один файл. Если собирать одним exe (`--onefile`), они сжимаются внутрь (получается ~2,7 ГБ на диск, сборка идёт ~12 минут, каждый запуск распаковывает 4 ГБ 30–90 с) — от этого варианта мы отказались в пользу onedir. Веса DeFormer (184 МБ у S) не входят ни в exe, ни в `_internal`: положите `deformer_s.pt` в `models\` рядом с exe (или нажмите «Скачать» в приложении).

Если перенести папку в другое место, `data\` и `models\` создаются рядом с exe; для переноса прогресса/моделей просто скопируйте их вместе с папкой. В сборке учтены две особенности Windows: pythonnet .NET-загрузчик не читает `Python.Runtime.dll` из пути с кириллицей (runtime при старте копируется в ASCII-папку `C:\ProgramData\DeFormerStudio`, если путь не ASCII) и PyTorch требует свежий MSVC runtime (берётся из System32 вместо старого из JDK на PATH).

Пересобрать самому (нужны `requirements.txt` + `requirements-build.txt`):

```powershell
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

Скрипт чистит PATH от JDK, запускает PyInstaller со spec-файлом `packaging\DeFormerStudio.spec` и кладёт результат в `dist\DeFormer Studio\DeFormer Studio.exe` (плюс `_internal`). Сборка занимает ~4 минуты.

Linux/macOS:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu128   # CPU-сборка тоже запустится, но будет медленно
pip install -r requirements.txt
python scripts/download_model.py s
./start.sh
```

## Как пользоваться

1. Перетащите один или несколько аудиофайлов в левую панель (или нажмите на неё).
2. При желании отключите ненужные стэмы в блоке **«Что получится»** — чипы включаются/выключаются кликом. Кнопка «Запустить очередь» недоступна, если не выбран ни один стэм.
3. Нажмите **«Запустить очередь»**. Приложение будет разделять треки по одному; под карточкой виден этап и процент.
4. Когда трек готов — **«Открыть результат»**: в микшере только реально записанные дорожки; можно замьютить/соло, скачать отдельный WAV или весь ZIP, открыть папку с результатами.

Поддерживаемые входные форматы: WAV, FLAC, MP3, OGG, OPUS, AIFF (через `soundfile`/libsndfile). Выход: 12 стэмов + `instrumental.wav`, WAV PCM16, частота и число каналов как у исходника.

Первый запуск без весов: в очереди появляется баннер **«Движок DeFormer ещё не загружен»** с кнопкой скачать выбранную модель в 1 клик; «Запустить очередь» заблокирована до загрузки весов.

![Первый запуск без весов](docs/screenshot-no-model.png)

### Окно приложения

`desktop_app.py` открывает нативное окно через pywebview (на Windows — Microsoft Edge WebView2, он уже есть в Windows 11). Python-ядро приложения живёт в том же процессе и общается с окном через служебный loopback-канал, который выбирается автоматически и пользователю не показывается. Закрыли окно — ядро и текущий расчёт останавливаются. Скриншоты и весь UX — те же, что были в браузерной версии v0.1.0.

Для разработки/отладки всё ещё можно запустить `python app.py` (откроется браузер) — это не основной способ запуска.

### Где лежат файлы

Всё в `deformer-studio/data/` (папка в `.gitignore`):

- `data/uploads/` — загруженные исходники;
- `data/results/<id>_<имя>/` — `drums.wav`, `bass.wav`, …, `instrumental.wav` и `deformer-studio.json` (метаданные, пики волн, RMS, время);
- `data/state.json` — очередь/готовые треки для отображения после перезапуска;
- `data/logs/job_<id>.log` — stderr воркера (полезно при ошибке).

Можно переопределить `DEFORMER_STUDIO_DATA`, `DEFORMER_STUDIO_OUTPUT`, `DEFORMER_STUDIO_MODELS`, `DEFORMER_STUDIO_PORT`, `DEFORMER_STUDIO_DEVICE` (`auto`/`cuda`/`cpu`).

## Почему это работает на 12 ГБ

Оригинальный DeFormer-M при инференсе складывает все 12 слотов в батч, и пик аллокаций на одно 4-секундное окно был **25.8 ГБ** — отсюда OOM. В `vendor/deformer` внесён патч, меняющий только разбиение независимых вычислений (математика и веса не меняются):

- `Separator(..., attn_chunk=32, mlp_chunk=32768, slot_chunk=4)` — ограничивает число строк внимания, токенов MLP и слотов декодера за раз;
- остатки считаются in-place;
- в `Separator.separate` добавлен необязательный колбэк прогресса.

Замеры на этой машине (RTX 3060 12 ГБ, `test_song.wav` 10 с):

| Модель | Пик GPU-памяти | Время очереди (10 с аудио) |
|---|---|---|
| `deformer_s.pt` (46M) | **4.61 ГБ** | ~19 с чистого инференса / ~22 с вместе с загрузкой модели и записью |
| `deformer_m.pt` (152.5M) | **7.36 ГБ** | ~50 с |

Проверка эквивалентности: CPU-тесты подтверждают точное совпадение чанкованного и полного прохода; на GPU отличия только на уровне bf16-округления (≈0.7% relRMS для MLP-чанкинга, внимание и slot-чанкинг — точны).

В блоке модели есть переключатель **«Профиль GPU»**: «Экономно · 4.6 ГБ» (по умолчанию: `--attn-chunk 32 --mlp-chunk 32768 --slot-chunk 4`) и «Крупные чанки · ≈5.8 ГБ». На RTX 3060 крупные чанки **не быстрее** (19.6 с против 18.9 с на 10 с) — упирается в саму GPU, а не в переключения; поэтому по умолчанию экономный профиль. `batch_size=1`. Наблюдаемые 6.4 ГБ в `nvidia-smi` — это пик S (4.6 ГБ) + резерв аллокатора + ~0.4 ГБ система/браузер/проводник. Хотите больше качества за больший объём — выберите DeFormer-M (~7.4 ГБ).

Важно про память: GPU-пик ограничен, но CPU-RAM растёт с длительностью трека — все 12 стэмов собираются в памяти перед записью (для 3–4 минут это порядка 1–1.5 ГБ, для 10 минут — несколько ГБ). Для очень длинных треков лучше резать на части.

## Структура

```
app.py                # HTTP-сервер (stdlib), API, очередь, состояние, отдача файлов с Range, ZIP
desktop_app.py        # нативное окно приложения (pywebview / Edge WebView2)
engine_worker.py      # отдельный процесс: DeFormer -> 12 WAV + instrumental + метаданные
static/               # SPA без сборки: index.html, styles.css, app.js, favicon.svg
vendor/deformer/      # DeFormer (CC-BY-NC-4.0) с патчем памяти; см. THIRD_PARTY_NOTICES.md
packaging/            # PyInstaller spec (onedir, windowed) + build.ps1
scripts/download_model.py
models/               # .pt в git не входят; скачиваются скриптом/кнопкой
tests/test_app.py     # тесты HTTP-слоя без GPU (pytest/unittest)
data/                 # рабочее: загрузки, результаты, состояние, логи (gitignored)
docs/                 # скриншоты
requirements-build.txt # pyinstaller + pillow (только для сборки exe)
start.cmd / start.sh
```

### Внутренний API (служебный, используется окном)

- `GET /api/state` — модели, GPU, треки, очередь, прогресс скачивания;
- `POST /api/tracks?name=<file>` — тело запроса = байты аудио;
- `DELETE /api/tracks/<id>`, `POST /api/tracks/<id>/cancel|rerun|open-folder`;
- `POST /api/queue/start` `{ids?: [...]}`, `POST /api/queue/stop`;
- `GET /api/tracks/<id>/audio`, `GET /api/tracks/<id>/stems/<name>`, `GET /api/tracks/<id>/download.zip`;
- `POST /api/settings` `{model?: "s"|"m", performance?: "eco"|"fast", outputs?: [stem names / "instrumental"]}`, `POST /api/models/download` `{id}`. Пустой `outputs` → 400.

Вручную открывать эти адреса ничего не нужно — ими пользуется само окно. Сервер слушает только `127.0.0.1` на случайном/свободном порту.

## Тесты

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests
```

Проверено вживую (Playwright + Chrome): загрузка файла через drag&drop/выбор, очередь, прогресс, отмена на 24%, повтор, результат, 13 дорожек в микшере, воспроизведение Web Audio, solo/mute, скачивание WAV/ZIP; сценарий без скачанной модели (баннер, блокировка старта) проверен на временной пустой папке моделей. На реальном `test_song.wav` (10 с) пайплайн выдаёт 12 PCM16-стэмов и `instrumental.wav` с совпадающей длительностью; сумма стэмов коррелирует с миксом ≈0.995. Окно `desktop_app.py` проверено самотестом (`python desktop_app.py --selftest`): WebView2 загружает интерфейс и видит готовый трек. Onedir-сборка проверена: `DeFormer Studio.exe` (34,7 МБ + `_internal`) стартует за 1,1 с, окно открывается, разделение `test_song.wav` через встроенный worker проходит за 23,6 с (12 стэмов + instrumental). Выбор дорожек проверен: outputs `["vocals","instrumental"]` → на диске и в ZIP только `vocals.wav`, `instrumental.wav`, `deformer-studio.json`; микшер показывает 2 дорожки; попытка снять последний чип блокируется подсказкой; чипы блокируются на время очереди.

## Ограничения и заметки

- Только NVIDIA CUDA для нормальной скорости. На CPU тоже запустится (автоматический фолбэк), но очень медленно.
- Русский и английский интерфейс; другие языки легко добавить в `static/app.js` (объект `I18N`).
- Одновременно выполняется один GPU-джоб (FIFO); на 12 ГБ это сделано намеренно.
- Приложение не проверяет обновления и не обращается в сеть, кроме загрузки весов с Hugging Face по явному нажатию/скрипту.
- **Лицензия.** Наш код (`app.py`, `desktop_app.py`, `engine_worker.py`, `static/`, `scripts/`, `tests/`) — MIT (см. `LICENSE`). `vendor/deformer` и веса DeFormer — **CC-BY-NC-4.0**, только некоммерческое использование, атрибуция в `THIRD_PARTY_NOTICES.md`. Веса в репозиторий не коммитятся: они скачиваются с [facebook/DeFormer](https://huggingface.co/facebook/DeFormer). Если планируете коммерческое распространение, нужно отдельное разрешение правообладателей DeFormer.

## English TL;DR

DeFormer Studio is a local, offline 12-stem separator that opens as a **native desktop window** (pywebview / Edge WebView2) — no browser tab, no address or port to deal with. It has a queue, progress, cancel/rerun, a Web Audio stem mixer with solo/mute/waveforms, and WAV/ZIP downloads. It vendors Meta's DeFormer (CC-BY-NC-4.0) with a memory-chunking patch: DeFormer-S peaks at 4.6 GB VRAM and DeFormer-M at 7.36 GB, so both fit a 12 GB RTX 3060. Install PyTorch (CUDA build), `pip install -r requirements.txt` (includes pywebview), download a model with `python scripts/download_model.py s`, and double-click `start.cmd`; or use the PyInstaller **onedir** build (`packaging\build.ps1` → `dist\DeFormer Studio\DeFormer Studio.exe`, 34.7 MB launcher + `_internal` shared libraries, ~1 s startup). Our own code is MIT; DeFormer code and weights remain CC-BY-NC-4.0. No G-Labs code or assets are used.
