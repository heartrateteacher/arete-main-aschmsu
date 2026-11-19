# Папка static/ — статические файлы

## CSS (`style.css`)
Основной файл стилей.
- Базовые переменные (цвета, отступы, радиусы)
- Стили шапки, меню, кнопок, форм, карточек, модальных окон
- **Стили HTML-подборок**: `.task-card`, `.task-number`, `.task-condition`, `.diagram.float-right`, `.two-columns`
- Адаптивность и печать

## JavaScript (`scripts.js`)
### Рендеринг контента:
- `safeMarkdown(text)` — безопасный рендерер Markdown + LaTeX + JSXGraph JSON-блоков
- `renderEditorPreview(editorName)` — рендер превью для Markdown-полей (статьи, задачи, тесты)
- `safeRenderHTML(html)` — безопасный рендер HTML (удаляет скрипты, on* атрибуты)
- `renderHTMLContent(container, html)` — рендер HTML с поддержкой MathJax и JSXGraph
- `renderEditorPreviewHTML(editorName)` — рендер превью для HTML-полей (подборки)
- `initAllJSXGraphs(blocks)` — рендер чертежей из `data-jsxgraph` атрибутов
- `renderMathJax(element)` — вызов MathJax typesetPromise

### UI-функции:
- `openEditorTab()` — переключение вкладок в редакторах
- `openInfoModal()`, `openPromptModal()` — модальные окна
- `openSaveModal()`, `submitSaveModal()` — сохранение подборок
- `printWithFilename()` — печать с кастомным заголовком
- Изображения: `openImageModal()`, `uploadImage()`, `insertImageUrl()`

## uploads/images/
Папка для изображений, загружаемых через админку. На Render файловая система ephemeral, поэтому чат-изображения хранятся в Supabase Storage.
