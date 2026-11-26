# Папка static/ — статические файлы

## CSS (`style.css`)
Основной файл стилей.
- Базовые переменные (цвета, отступы, радиусы)
- Стили шапки, меню, кнопок, форм, карточек, модальных окон
- **Стили HTML-подборок**: `.task-card`, `.task-number`, `.task-condition`, `.diagram.float-right`, `.diagram.float-left`, `.diagram.small/medium/large`, `.two-columns`, `.task-grid`
- Бейдж для счётчика заявок: `.badge` (красный, круглый)
- Класс `.group-tab-content` — `display: none` по умолчанию, `.active` — `display: block`
- **Стили настроек чата** (в `chat_view.html`): `.settings-section`, `.settings-slider-row`, `.settings-slider-label`, `.settings-slider-value`, `.settings-input-row`, `.settings-checkbox-row`, `.recipient-badge`
- Адаптивность и печать

## JavaScript (`scripts.js`)
### Рендеринг контента:
- `safeMarkdown(text)` — безопасный рендерер Markdown + LaTeX + JSXGraph JSON-блоков
- `renderEditorPreview(editorName)` — рендер превью для Markdown-полей
- `safeRenderHTML(html)` — безопасный рендер HTML (удаляет скрипты, on* атрибуты, сохраняет inline SVG)
- `renderHTMLContent(container, html)` — рендер HTML с поддержкой MathJax и JSXGraph
- `renderEditorPreviewHTML(editorName)` — рендер превью для HTML-полей (подборки)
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

## uploads/images/
Папка для изображений, загружаемых через админку. На Render файлная система ephemeral, поэтому чат-изображения хранятся в Supabase Storage.
