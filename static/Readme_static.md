# Папка static/ — статические файлы

## CSS (`style.css`)
Основной файл стилей.
- Базовые переменные (цвета, отступы, радиусы)
- **Редизайн шапки**: `.header-center` для логотипа и переключателя, `.logo-flip` для зеркального отражения буквы, `.mode-switch-header` в виде compact pill-переключателя.
- Стили HTML-подборок: `.task-card`, `.task-number`, `.task-condition`, `.diagram`
- **Стили интерактивных тренировок**: `.interactive-task`, `.task-options`, `.task-result`, `.match-rows`, `.order-list`, `.categorize-container`, `.jsxgraph-container`.
- **Стили полей ответов**: `.task-answer-wrapper`, `.task-answer-editor`, `.task-editor-btn`, `.task-preview-btn`, `.task-image-upload`.
- Адаптивность и печать

## JavaScript (`scripts.js`)
### Рендеринг контента:
- `safeMarkdown(text)` — безопасный рендерер Markdown + LaTeX + JSXGraph JSON-блоков
- `renderHTMLContent(container, html)` — рендер HTML с поддержкой MathJax и JSXGraph
- `initAllJSXGraphs(blocks)` — рендер чертежей из `data-jsxgraph` атрибутов

### UI-функции:
- `openEditorTab()` — переключение вкладок в редакторах
- `openInfoModal()`, `openPromptModal()`, `openSaveModal()`, `printWithFilename()`, `downloadCollectionAsPDF()`
- Изображения: `openImageModal()`, `uploadImage()`, `insertImageUrl()`, `selectImageForInsert()`

### Функции настроек чата (в `chat_view.html`):
- `openSettingsModal()` / `closeSettingsModal()`, `saveChatSettings()`

### Функции тренировок (в `training_view.html`):
- `checkTask(btn)` — универсальная проверка интерактивных заданий (поддерживает 6 типов: mcq, fill, numeric, match, order, categorize)
- `parseTaskData(container)` — парсинг JSON из `data-task` (с декодированием HTML entities)
- `addTaskAnswerFields()` — динамическая генерация полей ответов под каждым `.task-card` с AJAX-загрузкой изображений
- `shuffleOrderLists()` — перемешивание элементов в заданиях типа "order"

## uploads/images/
Папка для изображений, загружаемых через админку. На Render файлная система ephemeral, поэтому чат-изображения и изображения для ответов на тренировки хранятся в Supabase Storage.
