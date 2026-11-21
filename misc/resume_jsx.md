Вот краткое резюме того, как мы починили рендеринг чертежей и решили проблему с их размером.

### Хронология решения проблемы:
1. **Диагностика 404 и конфликтов:** Чертержи не отображались из-за ошибки загрузки `scripts.js` (он лежал в `static/js/`, а в `<head>` был указан путь `/static/scripts.js`). Также в `base.html` дважды подключались разные версии JSXGraph и MathJax, что вызывало конфликты. Мы очистили `<head>`.
2. **Починка JS-парсинга:** Даже после загрузки библиотек чертежи не появлялись. Проблема оказалась в функциях `initAllJSXGraphs` и `initJSXGraphInElement` в файле `scripts.js` — они молча падали при обработке JSON. Мы заменили их на версии с логированием и надежным парсингом HTML-entities.
3. **Починка размеров чертежей:** ИИ генерировал огромные `boundingbox` (например, от -1 до 11 для маленького треугольника). Чтобы исправить это на уровне бэкенда, мы написали функцию-постпроцессор, которая автоматически обрезает рамку чертежа до адекватных размеров.

---

### Код, который решил проблему

#### 1. Очистка `<head>` в `templates/base.html`
Убрали дубликаты скриптов и исправили пути:

```html
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, shrink-to-fit=no">
    <title>АРЕТЕ</title>
    
    <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/jsxgraph@1.8.0/distrib/jsxgraph.css">
    <script src="https://cdn.jsdelivr.net/npm/jsxgraph@1.8.0/distrib/jsxgraphcore.js"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/marked/4.3.0/marked.min.js"></script>

    <script>
        window.MathJax = {
            tex: {
                inlineMath: [['$', '$'], ['\\(', '\\)']],
                displayMath: [['$$', '$$'], ['\\[', '\\]']],
                packages: {'[+]': ['base', 'tikz', 'xcolor']}
            },
            options: {
                skipHtmlTags: ['script', 'noscript', 'style', 'textarea', 'pre', 'button', 'option']
            }
        };
    </script>
    <script id="MathJax-script" async src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-svg-full.js"></script>
</head>
```
*(В конце `<body>` остался только правильный вызов `<script src="{{ url_for('static', filename='js/scripts.js') }}"></script>`)*

#### 2. Обновленные функции в `static/js/scripts.js`
Они надежно парсят JSON из атрибута `data-jsxgraph` и не задают жесткий `aspectRatio: 1`:

```javascript
function initAllJSXGraphs(blocks) {
    console.log('[JSXGraph] initAllJSXGraphs called with', blocks.length, 'blocks');
    blocks.forEach(function(block, index) {
        try {
            var jsonStr = block.getAttribute('data-jsxgraph');
            if (!jsonStr) return;
            
            // Декодируем HTML entities
            jsonStr = jsonStr.replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>');
            
            var config = JSON.parse(jsonStr);
            initJSXGraphInElement(block, config);
        } catch(e) {
            console.error('[JSXGraph] Block error:', e);
            block.innerHTML = '<p style="color:#c00; padding:20px;">Ошибка чертежа: ' + e.message + '</p>';
        }
    });
}

function initJSXGraphInElement(container, config) {
    if (!container || !config || config.format !== 'jsxgraph') return;
    
    var id = container.id || ('jsx-' + Date.now() + '-' + Math.random().toString(36).substr(2, 9));
    container.id = id;
    
    setTimeout(function() {
        try {
            container.innerHTML = '';
            container.style.minHeight = config.height || '300px';
            container.className = (container.className || '') + ' jsxgraph-container';
            
            var boardOpts = {
                boundingbox: [config.board.xmin, config.board.ymax, config.board.xmax, config.board.ymin],
                axis: config.board.axis || false,
                grid: config.board.grid || false,
                showNavigation: false,
                showCopyright: false,
                pan: {x: false, y: false},
                zoom: {wheel: false}
            };
            if (config.board.aspectRatio !== undefined) {
                boardOpts.aspectRatio = config.board.aspectRatio;
            }
            
            var board = JXG.JSXGraph.initBoard(id, boardOpts);
            var elements = {};
            
            if (config.points) {
                config.points.forEach(function(p) {
                    elements[p.id] = board.create('point', [p.x, p.y], {
                        name: p.name || p.id,
                        size: p.size || 3,
                        fixed: p.fixed !== false,
                        strokeColor: p.color || '#4a7c59',
                        fillColor: p.color || '#4a7c59',
                        withLabel: p.withLabel !== false
                    });
                });
            }
            
            if (config.elements) {
                config.elements.forEach(function(el) {
                    try {
                        var pts = el.points ? el.points.map(function(id) { return elements[id]; }) : [];
                        var style = el.style || {};
                        switch(el.type) {
                            case 'segment': if (pts.length >= 2) board.create('segment', [pts[0], pts[1]], style); break;
                            case 'line': if (pts.length >= 2) board.create('line', [pts[0], pts[1]], style); break;
                            case 'circle':
                                var center = elements[el.center] || pts[0];
                                if (center) {
                                    if (el.radius !== undefined) board.create('circle', [center, el.radius], style);
                                    else if (pts.length >= 2) board.create('circle', [center, pts[1]], style);
                                }
                                break;
                            case 'polygon': if (pts.length >= 3) board.create('polygon', pts, style); break;
                            case 'arc': if (pts.length >= 3) board.create('arc', [pts[0], pts[1], pts[2]], style); break;
                            case 'angle':
                                if (pts.length >= 3) {
                                    board.create('angle', [pts[0], pts[1], pts[2]], {
                                        radius: el.radius || 0.5, name: el.name || '',
                                        fillColor: 'yellow', fillOpacity: 0.3, withLabel: true
                                    });
                                }
                                break;
                            case 'functiongraph':
                                if (el.expr) {
                                    var expr = el.expr;
                                    board.create('functiongraph', [function(x) {
                                        try { return eval(expr); } catch(e) { return 0; }
                                    }], style);
                                }
                                break;
                            case 'text': if (el.x !== undefined && el.y !== undefined && el.text) board.create('text', [el.x, el.y, el.text], style); break;
                        }
                    } catch(e) { console.error('[JSXGraph] Element error:', el, e); }
                });
            }
        } catch(e) {
            console.error('[JSXGraph] Fatal error:', e);
            container.innerHTML = '<p style="color:#c00; padding:20px;">Ошибка рендеринга чертежа</p>';
        }
    }, 100);
}
```

#### 3. Пост-процессинг в `app/routes/chat.py`
Автоматически обрезает `boundingbox` до минимальных размеров (+1.5 единицы от краев фигуры):

```python
import re

def fix_jsxgraph_boundingbox(json_str):
    try:
        config = json.loads(json_str)
        if config.get('format') != 'jsxgraph': return json_str
        
        board = config.get('board', {})
        points = config.get('points', [])
        if not points: return json_str
        
        xs = [p['x'] for p in points if 'x' in p]
        ys = [p['y'] for p in points if 'y' in p]
        if not xs or not ys: return json_str
        
        board['xmin'] = min(xs) - 1.5
        board['xmax'] = max(xs) + 1.5
        board['ymin'] = min(ys) - 1.5
        board['ymax'] = max(ys) + 1.5
        
        if 'aspectRatio' in board: del board['aspectRatio']
            
        return json.dumps(config)
    except Exception as e:
        print(f"[JSON FIX ERROR] {e}")
        return json_str

def fix_jsxgraph_in_html(html_content):
    def fix_match(match):
        return f"data-jsxgraph='{fix_jsxgraph_boundingbox(match.group(1))}'"
    
    pattern = r"data-jsxgraph=\'([^\']*)\'"
    return re.sub(pattern, fix_match, html_content)
```
*(Вызывается в `process_chat_with_tools` при обработке `update_collection` и в блоке fallback в `chat_send`)*
