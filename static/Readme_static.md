# Папка static/ — статические файлы

## CSS (`style.css`)
Основной файл стилей.
- Базовые переменные (цвета, отступы, радиусы)
- **Стили шапки:**
  - `.main-header` — высота 80px, flexbox
  - `.header-center` — абсолютное позиционирование по центру, flex-column для логотипа и переключателя
  - `.header-logo` — 34px, font-weight 800, letter-spacing 3px
  - `.logo-flip` — `display: inline-block; transform: scaleX(-1)` для зеркального отражения последней Е
  - `.mode-switch-header` — compact pill-переключатель (rgba фон, padding 2px, border-radius 20px)
  - `.mode-switch-header a.active` — белый фон, зелёный текст
  - `.header-btn` — padding 7px 14px, font-size 13px, border-radius 6px
- Стили меню, кнопок, форм, карточек, модальных окон
- **Стили HTML-подборок**: `.task-card`, `.task-number`, `.task-condition`, `.diagram`, `.two-columns`, `.task-grid`
- Бейдж для счётчика заявок: `.badge`
- Класс `.group-tab-content` — `display: none` по умолчанию, `.active` — `display: block`
- **Стили настроек чата**: `.settings-section`, `.settings-slider-row`, `.recipient-badge`
- **Стили интерактивных тренировок**:
  - `.interactive-task` — контейнер интерактивного задания
  - `.task-options` — список вариантов ответа (MCQ)
  - `.task-options li` — вариант с hover-эффектом и состоянием `.selected`
  - `.task-result` — блок результата проверки
  - `.task-input` — поле ввода для fill/numeric
  - `.match-rows`, `.match-row`, `.match-left`, `.match-select` — сопоставление
  - `.order-list`, `.order-item`, `.order-up`, `.order-down` — упорядочивание
  - `.categorize-container`, `.category-pool`, `.category-item`, `.category-boxes`, `.category-box`, `.category-drop`, `.category-placed-item` — категории
  - `.jsxgraph-container` — контейнер для чертежей JSXGraph
  - `.answer-form-wrapper` — обёртка формы ответа на тренировку
  - `.image-upload-area`, `.image-preview-item` — загрузка изображений в ответ
- **Стили полей ответов в тренировках:**
  - `.task-answer-wrapper` — обёртка поля ответа под заданием (background #f9f9f9, border-radius 8px)
  - `.task-answer-editor` — textarea (Courier New, min-height 120px, focus с зелёной рамкой)
  - `.task-editor-btn`, `.task-preview-btn` — кнопки переключения вкладок
  - `.task-image-upload` — кнопка загрузки изображения
  - `.task-preview-content` — блок превью (display: none по умолчанию)
- **Стили дополнительных заметок:**
  - `.additional-notes-wrapper` — обёртка (background #f5f5f5, border-radius 8px)
- Адаптивность и печать
  - На мобильных (max-width: 768px): `.mode-switch-header` остаётся видимым, шрифт уменьшается

## JavaScript (`scripts.js`)
### Рендеринг контента:
- `safeMarkdown(text)` — безопасный рендерер Markdown + LaTeX + JSXGraph JSON-блоков
- `renderEditorPreview(editorName)` — рендер превью для Markdown-полей
- `safeRenderHTML(html)` — безопасный рендер HTML (удаляет скрипты, on* атрибуты, сохраняет inline SVG)
- `renderHTMLContent(container, html)` — рендер HTML с поддержкой MathJax и JSXGraph
- `renderEditorPreviewHTML(editorName)` — рендер превью для HTML-полей (подборки, тренировки)
- `initAllJSXGraphs(blocks)` — рендер чертежей из `data-jsxgraph` атрибутов
- `initJSXGraphInElement(container, config)` — инициализация одного чертежа
- `renderMathJax(element)` — вызов MathJax typesetPromise

### UI-функции:
- `openEditorTab()` — переключение вкладок в редакторах
- `openInfoModal()`, `openPromptModal()` — модальные окна
- `openSaveModal()`, `submitSaveModal()` — сохранение подборок
- `printWithFilename()`, `downloadCollectionAsPDF()`, `printChatWithoutSaving()` — печать и экспорт
- Изображения: `openImageModal()`, `uploadImage()`, `insertImageUrl()`, `selectImageForInsert()`

### Функции настроек чата (в `chat_view.html`):
- `openSettingsModal()` / `closeSettingsModal()` — открытие/закрытие модального окна настроек
- `updateRecipientSelects()` — переключение видимости выпадающих списков учеников/групп
- `saveChatSettings()` — отправка настроек на `POST /chat/<id>/settings`, обновление бейджа адресата

### Функции тренировок (в `training_view.html`):
- **`checkTask(btn)`** — универсальная проверка интерактивных заданий (поддерживает 6 типов: mcq, fill, numeric, match, order, categorize)
- **`parseTaskData(container)`** — парсинг JSON из `data-task` (с декодированием HTML entities)
- **`checkMCQTask(container, taskData)`** — проверка MCQ (одиночный и множественный выбор)
- **`checkFillTask(container, taskData)`** — проверка текстового ввода (с учётом регистра)
- **`checkNumericTask(container, taskData)`** — проверка числового ввода (с погрешностью)
- **`checkMatchTask(container, taskData)`** — проверка сопоставления
- **`checkOrderTask(container, taskData)`** — проверка упорядочивания
- **`checkCategorizeTask(container, taskData)`** — проверка распределения по категориям
- **`moveOrderItem(btn, direction)`** — перемещение элемента в задании order
- **`shuffleOrderLists()`** — перемешивание элементов в заданиях типа "order" при загрузке
- **`addTaskAnswerFields()`** — динамическая генерация полей ответов под каждым `.task-card`:
  - Создаёт textarea с Markdown+LaTeX поддержкой
  - Создаёт кнопки «Редактор»/«Просмотр»
  - Создаёт кнопку загрузки изображения (AJAX на `/my/trainings/<id>/upload-image`)
  - Создаёт скрытое поле для URL изображения
  - Вставляет wrapper после task-card через `insertBefore(taskCard.nextSibling)`
- **`collectInteractiveAnswers()`** — сбор ответов интерактивных заданий перед отправкой
- `initAllJSXGraphs()` — рендер чертежей в тренировках
- Обработка кликов по `.task-options li` — переключение класса `selected`
- Обработка кликов по `.category-item` и `.category-box` — распределение по категориям

### Функции админки тренировок (в `admin_training_edit.html`):
- `openPublishModal()` / `closePublishModal()` / `confirmPublish()` — публикация с конвертацией UTC
- `openGenerateModal()` / `closeGenerateModal()` / `generateTrainingAI()` — ИИ-генерация тренировки
- `openHTMLEditorTab()` — переключение вкладок в HTML-редакторе тренировки

### Функции админки проверок (в `admin_training_checks.html`):
- Рендеринг интерактивных заданий в read-only режиме с подсветкой правильных ответов
- Поддержка всех 6 типов заданий в read-only (через `task-locked` класс)

### Функции онлайн-доски (в `whiteboard.html`):
- Использование `pointerdown`, `pointermove`, `pointerup` для рисования
- `setPointerCapture` для предотвращения обрыва штриха при выходе за пределы canvas
- Защита от ладони (Palm rejection): попытка блокировки touch-событий при использовании стилуса
- `eraseAtPoint` — hit-test точек штриха для удаления целых линий
- `pollStrokes` — фоновый опрос сервера каждые 200 мс
- Сохранение штрихов как массив координат `{x, y}` в JSONB

## uploads/images/
Папка для изображений, загружаемых через админку. На Render файлная система ephemeral, поэтому чат-изображения и изображения для ответов на тренировки хранятся в Supabase Storage.
