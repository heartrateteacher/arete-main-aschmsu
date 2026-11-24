# Папка static/ — статические файлы

## CSS (`style.css`)
Основной файл стилей.
- Базовые переменные (цвета, отступы, радиусы)
- Стили шапки, меню, кнопок, форм, карточек, модальных окон
- **Стили HTML-подборок**: `.task-card`, `.task-number`, `.task-condition`, `.diagram.float-right`, `.diagram.float-left`, `.diagram.small/medium/large`, `.two-columns`, `.task-grid`
- Бейдж для счётчика заявок: `.badge` (красный, круглый)
- Класс `.group-tab-content` — `display: none` по умолчанию, `.active` — `display: block`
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

## uploads/images/
Папка для изображений, загружаемых через админку. На Render файлная система ephemeral, поэтому чат-изображения хранятся в Supabase Storage.
