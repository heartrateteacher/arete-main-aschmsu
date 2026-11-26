# Папка static/ — статические файлы

## CSS (`style.css`)
Основной файл стилей.
- Базовые переменные (цвета, отступы, радиусы)
- Стили шапки, меню, кнопок, форм, карточек, модальных окон
- **Стили HTML-подборок**: `.task-card`, `.task-number`, `.task-condition`, `.diagram`, `.two-columns`, `.task-grid`
- Бейдж для счётчика заявок: `.badge`
- Класс `.group-tab-content` — `display: none` по умолчанию, `.active` — `display: block`
- **Стили настроек чата**: `.settings-section`, `.settings-slider-row`, `.recipient-badge`
- **Стили интерактивных тренировок**:
  - `.interactive-task` — контейнер интерактивного задания
  - `.mcq-options` — список вариантов ответа
  - `.mcq-options li` — вариант с hover-эффектом и состоянием `.selected`
  - `.mcq-result` — блок результата проверки
  - `.jsxgraph-container` — контейнер для чертежей JSXGraph
  - `.answer-form-wrapper` — обёртка формы ответа на тренировку
  - `.image-upload-area`, `.image-preview-item` — загрузка изображений в ответ
- Адаптивность и печать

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
- `checkMCQ(btn)` — проверка интерактивного задания MCQ (мультивыбор, сравнение с `data-correct`)
- Обработка кликов по `.mcq-options li` — переключение класса `selected`
- `initAllJSXGraphs()` — рендер чертежей в тренировках
- `handleAnswerImageSelect(input)` — загрузка изображения в ответ на тренировку
- `removeAnswerImagePreview()` — удаление превью изображения

### Функции админки тренировок (в `admin_training_edit.html`):
- `openPublishModal()` / `closePublishModal()` / `confirmPublish()` — публикация с конвертацией UTC
- `openGenerateModal()` / `closeGenerateModal()` / `generateTrainingAI()` — ИИ-генерация тренировки
- `openHTMLEditorTab()` — переключение вкладок в HTML-редакторе тренировки

## uploads/images/
Папка для изображений, загружаемых через админку. На Render файлная система ephemeral, поэтому чат-изображения и изображения для ответов на тренировки хранятся в Supabase Storage.
