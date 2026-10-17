# Папка static/ — статические файлы

Раздаются Flask напрямую. Структура:
static/
├── css/ # Стили
├── js/ # JavaScript
├── images/ # Изображения интерфейса
└── uploads/
└── images/ # Загруженные админом изображения (UUID-имена, ephemeral)

## CSS

Стили для интерфейса. Один основной файл + кастомные компоненты.

## JavaScript

### `scripts.js` — основной файл

Содержит рендереры и UI-функции:

**Рендеринг контента:**
- `safeMarkdown(text)` — безопасный рендерер Markdown + LaTeX + JSON-блоков JSXGraph:
  1. Извлекает JSON-блоки (```json ... ```), заменяет на `<div class="jsxgraph-container">`
  2. Защищает display math `$$...$$` и inline math `$...$` от Markdown-парсера
  3. Парсит Markdown через `marked`
  4. Восстанавливает math
  5. **Вызывает `renderJSXGraphBlocks(jsonBlocks)`** для рендеринга чертежей
- `renderJSXGraphBlocks(jsonBlocks)` — рендерит JSXGraph-чертежи из JSON-конфигов:
  - Поддерживает: points, segment, line, circle (по радиусу или точке), polygon, arc, angle, functiongraph, text
  - `aspectRatio: 1` для сохранения пропорций
  - Параметры доски: boundingbox, axis, grid
- `renderMathJax(element)` — безопасный вызов MathJax typesetPromise
- `renderEditorPreview(editorName)` — рендеринг превью в редакторах (с поддержкой JSXGraph + TikZ)
- `renderTikZBlocks()` — рендеринг TikZ через CodeCogs API

**UI-функции:**
- `openEditorTab()` — переключение вкладок в редакторах
- `openInfoModal()`, `openPromptModal()` — модальные окна
- `openSaveModal()`, `submitSaveModal()` — сохранение подборок
- `printWithFilename()` — печать с кастомным заголовком
- `filterPrompts()`, `generateFromCard()` — каталог
- `saveCurrentQuery()` — сохранение запроса
- Заметки об ученике: `openNoteModal()`, `editCurrentNote()`, `saveEditedNote()`, `deleteCurrentNote()`
- Изображения: `openImageModal()`, `uploadImage()`, `insertImageUrl()` — вставка изображений в редакторы

### Чат-специфичный JS

Логика чата (`chat_view.html`) содержится inline в шаблоне:
- `sendMessage()` — отправка сообщения через fetch, рендеринг ответа ИИ
- `handleImageSelect()` — прикрепление изображения через кнопку 📎
- **Вставка через Ctrl+V** — обработчик `paste` на `#messageInput`
- `switchTab()` — переключение между вкладками «Чат» и «Подборка»
- `renderCollection()` — рендеринг подборки из JS-переменной `currentCollectionContent`
- `toggleCollectionEdit()` — ручное редактирование подборки
- `saveTitle()`, `changePrompt()`, `saveToCollections()`, `openAssignModal()`, `submitAssign()`

## uploads/images/

Папка для изображений, загружаемых через админку (`/admin/upload-image`). Файлы именуются UUID + расширение.

**Внимание:** на Render файловая система ephemeral — загруженные изображения исчезнут после перезапуска. Для постоянного хранения используется **Supabase Storage** (бакет `chat-images`), куда загружаются изображения из чата через `app/models/storage.py`.
