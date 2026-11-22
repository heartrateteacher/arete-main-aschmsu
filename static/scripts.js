// === Безопасный рендерер Markdown + LaTeX + JSON ===

function safeMarkdown(text) {
    if (!text) return "";

    // 1. Извлекаем JSON-блоки
    var jsonBlocks = [];
    text = text.replace(/```json\s*([\s\S]*?)```/g, function(match, json) {
        var id = 'jsxdrawing-' + jsonBlocks.length + '-' + Date.now().toString(36);
        jsonBlocks.push({id: id, json: json.trim()});
        return '\n\n<div id="' + id + '" class="jsxgraph-container" style="width:100%; height:400px; min-width:400px;"></div>\n\n';
    });

    // 2. Защищаем display math $$...$$
    var displayBlocks = [];
    text = text.replace(/\$\$[\s\S]*?\$\$/g, function(match) {
        displayBlocks.push(match);
        return '%%DISPLAY_' + (displayBlocks.length - 1) + '%%';
    });

    // 3. Защищаем inline math $...$
    var inlineBlocks = [];
    text = text.replace(/\$([^\$\n]+?)\$/g, function(match, content) {
        if (!content || content.trim() === '') return match;
        inlineBlocks.push(match);
        return '%%INLINE_' + (inlineBlocks.length - 1) + '%%';
    });

    // 4. Markdown
    if (typeof marked !== 'undefined') {
        try {
            marked.setOptions({ breaks: true, gfm: true });
            text = marked.parse(text);
        } catch (e) {
            console.error('Marked error:', e);
            text = text.replace(/\n/g, '<br>');
        }
    } else {
        text = text.replace(/\n/g, '<br>');
    }

    // 5. Восстанавливаем inline math
    for (var i = 0; i < inlineBlocks.length; i++) {
        text = text.replace('%%INLINE_' + i + '%%', inlineBlocks[i]);
    }

    // 6. Восстанавливаем display math
    for (var i = 0; i < displayBlocks.length; i++) {
        text = text.replace('%%DISPLAY_' + i + '%%', displayBlocks[i]);
    }

    // 7. Рендерим JSXGraph, если есть JSON-блоки
    if (jsonBlocks.length > 0) {
        renderJSXGraphBlocks(jsonBlocks);
    }

    return text;
}

// === Рендеринг JSXGraph ===
function renderJSXGraphBlocks(jsonBlocks) {
    if (!jsonBlocks || jsonBlocks.length === 0) return;

    setTimeout(function() {
        jsonBlocks.forEach(function(block) {
            try {
                var container = document.getElementById(block.id);
                if (!container) return;

                var config = JSON.parse(block.json);
                if (config.format !== 'jsxgraph') return;

                container.innerHTML = '';
                container.style.height = config.height || '400px';

                var board = JXG.JSXGraph.initBoard(block.id, {
                    boundingbox: [config.board.xmin, config.board.ymax, config.board.xmax, config.board.ymin],
                    axis: config.board.axis || false,
                    grid: config.board.grid || false,
                    showNavigation: false,
                    showCopyright: false,
                    aspectRatio: 1,
                    // Отключаем перетаскивание для статических чертежей
                    pan: {x: false, y: false},
                    zoom: {wheel: false}
                });

                var elements = {};

                // Точки
                if (config.points) {
                    config.points.forEach(function(p) {
                        elements[p.id] = board.create('point', [p.x, p.y], {
                            name: p.id,
                            size: p.size || 3,
                            fixed: p.fixed !== false,
                            strokeColor: p.color || '#4a7c59',
                            fillColor: p.color || '#4a7c59'
                        });
                    });
                }

                // Элементы
                if (config.elements) {
                    config.elements.forEach(function(el) {
                        var style = el.style || {};
                        switch(el.type) {
                            case 'segment':
                                board.create('segment', [elements[el.points[0]], elements[el.points[1]]], style);
                                break;
                            case 'line':
                                board.create('line', [elements[el.points[0]], elements[el.points[1]]], style);
                                break;
                            case 'circle':
                                // Центр круга
                                var center = null;
                                if (el.center) {
                                    center = elements[el.center];
                                } else if (el.points && el.points.length > 0) {
                                    center = elements[el.points[0]];
                                }
                                
                                if (!center) {
                                    console.log('Circle: центр не найден');
                                    break;
                                }
                                
                                // Радиус
                                var radius = el.radius;
                                if (radius === undefined && el.points && el.points.length > 1) {
                                    var pointOnCircle = elements[el.points[1]];
                                    if (pointOnCircle) {
                                        var dx = pointOnCircle.X() - center.X();
                                        var dy = pointOnCircle.Y() - center.Y();
                                        radius = Math.sqrt(dx * dx + dy * dy);
                                    }
                                }
                                
                                if (radius !== undefined) {
                                    board.create('circle', [center, radius], style);
                                } else {
                                    console.log('Circle: радиус не найден');
                                }
                                break;
                            case 'polygon':
                                board.create('polygon', el.points.map(function(id) { return elements[id]; }), style);
                                break;
                            case 'functiongraph':
                                var expr = el.expr;
                                board.create('functiongraph', [function(x) {
                                    try { return eval(expr); } catch(e) { return 0; }
                                }], { strokeColor: el.color || '#4a7c59', strokeWidth: 2 });
                                break;
                            case 'arc':
                                if (el.points && el.points.length >= 3) {
                                    board.create('arc', [elements[el.points[0]], elements[el.points[1]], elements[el.points[2]]], style);
                                }
                                break;
                            case 'angle':
                                if (el.points && el.points.length >= 3) {
                                    var angleOpts = {
                                        radius: style.radius || el.radius || 0.5,
                                        name: style.name || el.name || '',
                                        fillColor: style.fillColor || 'yellow',
                                        fillOpacity: 0.3,
                                        strokeColor: style.strokeColor || 'black',
                                        withLabel: true
                                    };
                                    board.create('angle', [elements[el.points[0]], elements[el.points[1]], elements[el.points[2]]], angleOpts);
                                }
                                break;
                            case 'text':
                                if (el.x !== undefined && el.y !== undefined && el.text) {
                                    board.create('text', [el.x, el.y, el.text], style);
                                }
                                break;
                            default:
                                console.log('Неизвестный тип элемента:', el.type);
                        }
                    });
                }

                // Функции
                if (config.functions) {
                    config.functions.forEach(function(f) {
                        var style = f.style || {};
                        var expr = f.expr;
                        board.create('functiongraph', [function(x) {
                            try { return eval(expr); } catch(e) { return 0; }
                        }], { strokeColor: f.color || '#4a7c59', strokeWidth: 2 });
                    });
                }

            } catch (e) {
                console.log('JSXGraph error:', e);
                var container = document.getElementById(block.id);
                if (container) {
                    container.innerHTML = '<p style="color:#c00; padding:20px;">Ошибка рендеринга чертежа. Проверьте формат JSON.</p>';
                }
            }
        });
    }, 100);
}

// === Рендеринг MathJax ===
function renderMathJax(element) {
    if (window.MathJax && window.MathJax.typesetPromise) {
        MathJax.typesetPromise([element]).catch(function(err) {
            console.log('MathJax error:', err);
        });
    }
}

// === Рендеринг редактора ===
// === Рендеринг TikZ через CodeCogs API ===
function renderTikZBlocks() {
    var tikzBlocks = document.querySelectorAll('script[type="text/tikz"]');

    tikzBlocks.forEach(function(block) {
        var code = block.textContent || block.innerHTML;
        if (!code.trim()) return;

        // Формируем URL для CodeCogs
        var encoded = encodeURIComponent(code);
        var url = 'https://latex.codecogs.com/svg.latex?' + encoded;

        // Создаём img элемент
        var img = document.createElement('img');
        img.src = url;
        img.style.maxWidth = '100%';
        img.style.height = 'auto';
        img.alt = 'TikZ diagram';

        // Заменяем script на img
        var container = document.createElement('div');
        container.className = 'tikz-container';
        container.style.textAlign = 'center';
        container.style.margin = '20px 0';
        container.appendChild(img);

        block.parentNode.replaceChild(container, block);
    });
}

// === Обновлённая функция рендеринга ===
function renderEditorPreview(editorName) {
    var textarea = document.getElementById('input-' + editorName);
    var previewDiv = document.getElementById('pane-' + editorName + '-preview');

    if (!textarea || !previewDiv) {
        console.log('Editor not found:', editorName);
        return;
    }

    var text = textarea.value;
    if (!text) {
        previewDiv.innerHTML = '';
        return;
    }

    // 1. Извлекаем JSON-блоки
    var jsonBlocks = [];
    text = text.replace(/```json\s*([\s\S]*?)```/g, function(match, json) {
        var id = 'jsxdrawing-' + jsonBlocks.length + '-' + Date.now().toString(36);
        jsonBlocks.push({id: id, json: json.trim()});
        return '\n\n<div id="' + id + '" class="jsxgraph-container" style="width:100%; height:400px; background:#f9f9f9; border:1px solid #e0e0e0; border-radius:4px;"></div>\n\n';
    });

    // 2. Извлекаем TikZ-блоки
    var tikzBlocks = [];
    text = text.replace(/\$\$\\begin\{tikzpicture\}[\s\S]*?\\end\{tikzpicture\}\$\$/g, function(match) {
        var id = 'tikz-' + tikzBlocks.length + '-' + Date.now().toString(36);
        var code = match.replace(/^\$\$/, '').replace(/\$\$$/, '');
        tikzBlocks.push({id: id, code: code});
        return '\n\n<div id="' + id + '" class="tikz-container" style="text-align:center; margin:20px 0; min-height:100px; background:#f9f9f9; border:1px dashed #ccc; border-radius:4px; display:flex; align-items:center; justify-content:center;"><span style="color:#888;">Загрузка чертежа...</span></div>\n\n';
    });

    // 3. Защищаем display math $$...$$
    var displayBlocks = [];
    text = text.replace(/\$\$[\s\S]*?\$\$/g, function(match) {
        displayBlocks.push(match);
        return '%%DISPLAY_' + (displayBlocks.length - 1) + '%%';
    });

    // 4. Защищаем inline math $...$
    var inlineBlocks = [];
    text = text.replace(/\$([^\$\n]+?)\$/g, function(match, content) {
        if (!content || content.trim() === '') return match;
        inlineBlocks.push(match);
        return '%%INLINE_' + (inlineBlocks.length - 1) + '%%';
    });

    // 5. Обрабатываем Markdown
    if (typeof marked !== 'undefined') {
        try {
            marked.setOptions({ breaks: true, gfm: true });
            text = marked.parse(text);
        } catch (e) {
            console.error('Marked error:', e);
            text = text.replace(/\n/g, '<br>');
        }
    } else {
        text = text.replace(/\n/g, '<br>');
    }

    // 6. Восстанавливаем inline math
    for (var i = 0; i < inlineBlocks.length; i++) {
        text = text.replace('%%INLINE_' + i + '%%', inlineBlocks[i]);
    }

    // 7. Восстанавливаем display math
    for (var i = 0; i < displayBlocks.length; i++) {
        text = text.replace('%%DISPLAY_' + i + '%%', displayBlocks[i]);
    }

    // 8. Устанавливаем HTML
    previewDiv.innerHTML = text;

    // 9. Рендерим MathJax
    if (window.MathJax && window.MathJax.typesetPromise) {
        MathJax.typesetPromise([previewDiv]).catch(function(err) {
            console.log('MathJax error:', err);
        });
    }

    // 10. Рендерим JSXGraph
    if (jsonBlocks.length > 0 && window.JXG) {
        setTimeout(function() {
            jsonBlocks.forEach(function(block) {
                try {
                    var container = document.getElementById(block.id);
                    if (!container) return;

                    var config = JSON.parse(block.json);
                    if (config.format !== 'jsxgraph') return;

                    container.innerHTML = '';
                    container.style.height = config.height || '400px';

                    var board = JXG.JSXGraph.initBoard(block.id, {
                        boundingbox: [config.board.xmin, config.board.ymax, config.board.xmax, config.board.ymin],
                        axis: config.board.axis || false,
                        grid: config.board.grid || false,
                        showNavigation: false,
                        showCopyright: false
                    });

                    var elements = {};

                    // === ВСПОМОГАТЕЛЬНАЯ ФУНКЦИЯ: ПАРСИНГ OPTIONS ===
                    // Поддерживает: объект, строку "key: value, key2: value2", и плоские свойства
                    function parseStyle(el) {
                        var style = {
                            strokeColor: 'black',
                            strokeWidth: 2,
                            fillColor: 'none',
                            dash: 0,
                            fixed: true
                        };

                        // 1. Плоские свойства (приоритет)
                        if (el.strokeColor) style.strokeColor = el.strokeColor;
                        if (el.strokeWidth) style.strokeWidth = el.strokeWidth;
                        if (el.fillColor) style.fillColor = el.fillColor;
                        if (el.dash) style.dash = 2;
                        if (el.fixed !== undefined) style.fixed = el.fixed;

                        // 2. Вложенный объект style/options
                        var opts = el.style || el.options || {};

                        // Если options - это строка, парсим её
                        if (typeof opts === 'string') {
                            opts = parseOptionsString(opts);
                        }

                        // 3. Применяем из объекта
                        if (opts.strokeColor) style.strokeColor = opts.strokeColor;
                        if (opts.strokeWidth) style.strokeWidth = opts.strokeWidth;
                        if (opts.fillColor) style.fillColor = opts.fillColor;
                        if (opts.dash) style.dash = 2;
                        if (opts.fixed !== undefined) style.fixed = opts.fixed;
                        if (opts.name) style.name = opts.name;
                        if (opts.radius) style.radius = opts.radius;

                        // 4. Специфичные для angle
                        if (el.name || opts.name) {
                            style.name = el.name || opts.name;
                            style.withLabel = true;
                        }

                        return style;
                    }

                    // === ПАРСИНГ СТРОКИ OPTIONS ===
                    function parseOptionsString(str) {
                        var result = {};
                        if (!str || typeof str !== 'string') return result;

                        // Удаляем внешние кавычки если есть
                        str = str.trim();

                        // Разбиваем по запятым, но учитываем вложенные объекты
                        // Простая реализация для основных случаев
                        var parts = str.split(/,(?![^{]*})/); // Запятая не внутри {}

                        parts.forEach(function(part) {
                            part = part.trim();
                            var match = part.match(/^(\w+)\s*:\s*(.+)$/);
                            if (match) {
                                var key = match[1];
                                var value = match[2].trim();

                                // Убираем кавычки
                                if ((value.startsWith("'") && value.endsWith("'")) ||
                                    (value.startsWith('"') && value.endsWith('"'))) {
                                    value = value.slice(1, -1);
                                }

                                // Числа
                                if (!isNaN(value) && value !== '') {
                                    value = parseFloat(value);
                                }

                                // Булевы
                                if (value === 'true') value = true;
                                if (value === 'false') value = false;

                                result[key] = value;
                            }
                        });

                        return result;
                    }

                    // === ТОЧКИ ===
                    if (config.points) {
                        config.points.forEach(function(p) {
                            var style = parseStyle(p);
                            elements[p.id] = board.create('point', [p.x, p.y], {
                                name: p.name || p.id,
                                size: p.size || 3,
                                fixed: style.fixed,
                                strokeColor: p.color || style.strokeColor,
                                fillColor: p.color || style.fillColor,
                                withLabel: p.withLabel !== false
                            });
                        });
                    }

                    // === ЭЛЕМЕНТЫ ===
                    if (config.elements) {
                        config.elements.forEach(function(el) {
                            try {
                                var style = parseStyle(el);

                                // Получаем точки
                                var pts = el.points ? el.points.map(function(id) {
                                    return elements[id];
                                }) : [];

                                switch(el.type) {
                                    case 'segment':
                                        if (pts.length >= 2) {
                                            board.create('segment', [pts[0], pts[1]], style);
                                        }
                                        break;

                                    case 'line':
                                        if (pts.length >= 2) {
                                            board.create('line', [pts[0], pts[1]], style);
                                        }
                                        break;

                                    case 'circle':
                                        // Центр: может быть el.center или el.points[0]
                                        var center = elements[el.center] || pts[0];

                                        if (!center) break;

                                        // Вариант 1: По радиусу
                                        if (el.radius !== undefined) {
                                            board.create('circle', [center, el.radius], style);
                                        }
                                        // Вариант 2: По точке на окружности
                                        else if (el.point_on_circle && elements[el.point_on_circle]) {
                                            board.create('circle', [center, elements[el.point_on_circle]], style);
                                        }
                                        // Вариант 3: По точке из points[1]
                                        else if (pts.length >= 2) {
                                            board.create('circle', [center, pts[1]], style);
                                        }
                                        break;

                                    case 'polygon':
                                        if (pts.length >= 3) {
                                            board.create('polygon', pts, style);
                                        }
                                        break;

                                    case 'arc':
                                        if (pts.length >= 3) {
                                            board.create('arc', [pts[0], pts[1], pts[2]], style);
                                        }
                                        break;

                                    case 'angle':
                                        if (pts.length >= 3) {
                                            var angleOpts = {
                                                radius: style.radius || el.radius || 0.5,
                                                name: style.name || el.name || '',
                                                fillColor: style.fillColor || 'yellow',
                                                fillOpacity: 0.3,
                                                strokeColor: style.strokeColor || 'black',
                                                withLabel: true
                                            };
                                            board.create('angle', [pts[0], pts[1], pts[2]], angleOpts);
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

                                    case 'text':
                                        if (el.x !== undefined && el.y !== undefined && el.text) {
                                            board.create('text', [el.x, el.y, el.text], style);
                                        }
                                        break;

                                    default:
                                        console.log('Неизвестный тип элемента:', el.type);
                                }
                            } catch (e) {
                                console.error('Ошибка рендеринга элемента:', el, e);
                            }
                        });
                    }

                    // === ФУНКЦИИ ===
                    if (config.functions) {
                        config.functions.forEach(function(f) {
                            var style = parseStyle(f);
                            var expr = f.expr;
                            board.create('functiongraph', [function(x) {
                                try { return eval(expr); } catch(e) { return 0; }
                            }], style);
                        });
                    }

                } catch (e) {
                    console.error('JSXGraph error:', e);
                    var container = document.getElementById(block.id);
                    if (container) {
                        container.innerHTML = '<p style="color:#c00; padding:20px;">Ошибка рендеринга чертежа. Проверьте формат JSON.</p>';
                    }
                }
            });
        }, 100);
    }

    // 11. Рендерим TikZ
    if (tikzBlocks.length > 0) {
        setTimeout(function() {
            tikzBlocks.forEach(function(block) {
                var container = document.getElementById(block.id);
                if (!container) return;

                var preamble = '\\documentclass[tikz,border=5pt]{standalone}\\usepackage{tikz}\\usetikzlibrary{shapes,arrows,positioning,calc}';
                var fullCode = preamble + '\\begin{document}' + block.code + '\\end{document}';

                var encoded = encodeURIComponent(fullCode);
                var url = 'https://latex2image.swiftlatex.com/render?content=' + encoded;

                var img = document.createElement('img');
                img.src = url;
                img.style.maxWidth = '100%';
                img.style.height = 'auto';
                img.alt = 'TikZ diagram';

                img.onerror = function() {
                    container.innerHTML = '<p style="color:#666; padding:20px;">TikZ-чертёж не загрузился.</p>';
                };

                img.onload = function() {
                    container.innerHTML = '';
                    container.style.background = 'transparent';
                    container.style.border = 'none';
                    container.style.minHeight = 'auto';
                    container.style.display = 'block';
                    container.appendChild(img);
                };
            });
        }, 200);
    }
}

// === Переключение вкладок ===
function openEditorTab(evt, editorName, tabName) {
    var container = evt.currentTarget.closest('.editor-wrapper');
    if (!container) container = evt.currentTarget.closest('.editor-container');

    // Переключаем кнопки
    var btns = container.querySelectorAll('.tab-btn');
    for (var i = 0; i < btns.length; i++) {
        btns[i].classList.remove('active');
    }
    evt.currentTarget.classList.add('active');

    // Переключаем панели
    var panes = container.querySelectorAll('.tab-pane');
    for (var i = 0; i < panes.length; i++) {
        panes[i].classList.remove('active');
        panes[i].style.display = 'none';
    }

    var targetPane = document.getElementById('pane-' + editorName + '-' + tabName);
    if (targetPane) {
        targetPane.classList.add('active');
        targetPane.style.display = 'block';
    }

    // Рендерим при переключении на preview
    if (tabName === 'preview') {
        renderEditorPreview(editorName);
    }
}

// === Модальные окна ===
function openInfoModal(key) {
    var contentDiv = document.getElementById('tooltip-data-' + key);
    if (!contentDiv) {
        alert('Справка недоступна');
        return;
    }
    var rawText = contentDiv.textContent || contentDiv.innerText || '';
    document.getElementById('infoModalBody').innerHTML = safeMarkdown(rawText);
    document.getElementById('infoModal').style.display = 'flex';
    renderMathJax(document.getElementById('infoModalBody'));
}

function closeInfoModal(e) {
    var modal = document.getElementById('infoModal');
    if (!e || e.target === modal) {
        modal.style.display = 'none';
    }
}

// === Меню ===
function toggleDesktopMenu() {
    document.getElementById('desktopMenu').classList.toggle('show');
}

function openNav(id) {
    document.getElementById(id).style.width = '250px';
}

function closeNav(id) {
    document.getElementById(id).style.width = '0';
}

// === Клик вне меню ===
window.onclick = function(event) {
    if (!event.target.matches('.header-btn')) {
        var dropdowns = document.getElementsByClassName('dropdown-menu-custom');
        for (var i = 0; i < dropdowns.length; i++) {
            if (dropdowns[i].classList.contains('show')) {
                dropdowns[i].classList.remove('show');
            }
        }
    }
}

// === Модальное окно промпта ===
var currentPromptId = null;

function openPromptModal(id, contentText) {
    currentPromptId = id;
    document.getElementById('promptModalBody').innerHTML = safeMarkdown(contentText);
    document.getElementById('promptModal').style.display = 'flex';
    renderMathJax(document.getElementById('promptModalBody'));
}

function closePromptModal(e) {
    var modal = document.getElementById('promptModal');
    if (!e || e.target === modal) {
        modal.style.display = 'none';
    }
}

function generateFromModal() {
    if (currentPromptId) {
        window.location.href = '/catalog/generate/' + currentPromptId;
    }
}

async function saveFavoriteFromModal() {
    if (!currentPromptId) return;
    try {
        var response = await fetch('/catalog/favorite/' + currentPromptId, { method: 'POST' });
        if (response.ok) {
            alert('Добавлено в избранное!');
            closePromptModal();
        } else {
            alert('Ошибка сохранения.');
        }
    } catch(e) {
        alert('Ошибка сети.');
    }
}

// === Сохранение подборок ===
function openSaveModal() {
    var textarea = document.getElementById('input-main');
    if (!textarea) textarea = document.getElementById('input-result');
    var hiddenContent = document.getElementById('saveContent');
    if (textarea && hiddenContent) {
        hiddenContent.value = textarea.value;
    }
    document.getElementById('saveModal').style.display = 'flex';
}

function closeSaveModal() {
    document.getElementById('saveModal').style.display = 'none';
}

async function submitSaveModal() {
    var title = document.getElementById('saveTitle').value;
    var query = document.getElementById('saveQuery').value;
    var content = document.getElementById('saveContent').value;

    if (!title) {
        alert('Введите название!');
        return;
    }

    try {
        var response = await fetch('/my/collections/save', {
            method: 'POST',
            headers: {'Content-Type': 'application/x-www-form-urlencoded'},
            body: 'title=' + encodeURIComponent(title) + '&query=' + encodeURIComponent(query) + '&content=' + encodeURIComponent(content)
        });
        var result = await response.json();
        if (result.success) {
            closeSaveModal();
            alert('Сохранено!');
        } else {
            alert('Ошибка: ' + (result.message || 'Неизвестная ошибка'));
        }
    } catch (e) {
        alert('Ошибка соединения');
    }
}

// === Печать с названием файла ===
function printWithCustomTitle(title) {
    // Сохраняем оригинальный заголовок
    var originalTitle = document.title;

    // Устанавливаем новый
    document.title = title || 'АРЕТЕ';

    // Печатаем
    window.print();

    // Восстанавливаем (с задержкой, чтобы успело сработать)
    setTimeout(function() {
        document.title = originalTitle;
    }, 1000);
}

function printWithFilename(filename) {
    // Создаём скрытый iframe
    var iframe = document.createElement('iframe');
    iframe.style.position = 'absolute';
    iframe.style.left = '-10000px';
    iframe.style.top = '-10000px';
    iframe.style.width = '1px';
    iframe.style.height = '1px';
    document.body.appendChild(iframe);

    // Находим контент для печати
    var content = document.getElementById('pane-coll-preview') ||
                  document.getElementById('pane-main-preview') ||
                  document.getElementById('pane-result-preview');

    if (!content) {
        alert('Контент не найден');
        return;
    }

    // Формируем HTML для печати
    var printHTML = '<!DOCTYPE html><html><head>';
    printHTML += '<meta charset="UTF-8">';
    printHTML += '<title>' + (filename || 'Подборка') + '</title>';
    printHTML += '<link rel="stylesheet" href="/static/style.css">';
    printHTML += '<style>';
    printHTML += 'body { font-family: "Times New Roman", serif; font-size: 12pt; line-height: 1.5; margin: 2cm; }';
    printHTML += 'h1, h2, h3 { page-break-after: avoid; }';
    printHTML += '.no-print { display: none !important; }';
    printHTML += '</style>';
    printHTML += '</head><body>';
    printHTML += '<h1 style="text-align: center; margin-bottom: 20pt;">' + (filename || 'Подборка') + '</h1>';
    printHTML += content.innerHTML;
    printHTML += '</body></html>';

    // Пишем в iframe
    var iframeDoc = iframe.contentDocument || iframe.contentWindow.document;
    iframeDoc.open();
    iframeDoc.write(printHTML);
    iframeDoc.close();

    // Печатаем
    setTimeout(function() {
        iframe.contentWindow.focus();
        iframe.contentWindow.print();

        // Удаляем iframe после печати
        setTimeout(function() {
            document.body.removeChild(iframe);
        }, 1000);
    }, 500);
}

/*
// === Сохранение чертежей ===
function openSaveDrawModal() {
    var textarea = document.getElementById('input-result');
    var hiddenContent = document.getElementById('saveContent');
    if (textarea && hiddenContent) {
        hiddenContent.value = textarea.value;
    }
    document.getElementById('saveModal').style.display = 'flex';
}

function closeSaveDrawModal() {
    document.getElementById('saveModal').style.display = 'none';
}

async function submitSaveDrawModal() {
    var title = document.getElementById('saveTitle').value;
    var query = document.getElementById('saveQuery').value;
    var content = document.getElementById('saveContent').value;

    if (!title) {
        alert('Введите название!');
        return;
    }

    try {
        var response = await fetch('/my/drawings/save', {
            method: 'POST',
            headers: {'Content-Type': 'application/x-www-form-urlencoded'},
            body: 'title=' + encodeURIComponent(title) + '&query=' + encodeURIComponent(query) + '&content=' + encodeURIComponent(content)
        });
        var result = await response.json();
        if (result.success) {
            closeSaveDrawModal();
            alert('Чертёж сохранён!');
        } else {
            alert('Ошибка: ' + (result.message || 'Неизвестная ошибка'));
        }
    } catch (e) {
        alert('Ошибка соединения');
    }
}
*/

// === Сохранение текущего запроса ===
async function saveCurrentQuery() {
    var content = document.getElementById('input-request').value;
    if (!content.trim()) {
        alert('Поле запроса пустое.');
        return;
    }
    try {
        var response = await fetch('/save_current_query', {
            method: 'POST',
            headers: {'Content-Type': 'application/x-www-form-urlencoded'},
            body: 'content=' + encodeURIComponent(content)
        });
        var result = await response.json();
        if (result.success) {
            alert('Запрос сохранён в Избранное!');
        } else {
            alert('Ошибка сохранения');
        }
    } catch(e) {
        alert('Ошибка соединения');
    }
}

// === Каталог: фильтрация ===
function filterByTag(tag) {
    var input = document.getElementById('searchInput');
    if (input) {
        input.value = tag;
        var event = new Event('input', { bubbles: true });
        input.dispatchEvent(event);
    }
}

function filterPrompts() {
    var query = document.getElementById('searchInput').value.toLowerCase();
    var cards = document.querySelectorAll('.prompt-card');

    cards.forEach(function(card) {
        var keywords = card.getAttribute('data-keywords') || '';
        var content = card.querySelector('.prompt-content').textContent.toLowerCase();

        if (query === '' || keywords.indexOf(query) > -1 || content.indexOf(query) > -1) {
            card.style.display = 'flex';
        } else {
            card.style.display = 'none';
        }
    });
}

function generateFromCard(id) {
    window.location.href = '/catalog/generate/' + id;
}

async function saveFavoriteFromCard(id) {
    try {
        var response = await fetch('/catalog/favorite/' + id, { method: 'POST' });
        if (response.ok) {
            alert('Добавлено в избранное!');
        } else {
            alert('Ошибка сохранения.');
        }
    } catch(e) {
        alert('Ошибка сети.');
    }
}

// === Инициализация при загрузке страницы ===
document.addEventListener('DOMContentLoaded', function() {
    // Рендерим все редакторы на странице
    var editorNames = ['request', 'main', 'coll', 'edit', 'draw', 'result', 'knowledge', 'sysprompt', 'fav'];

    editorNames.forEach(function(name) {
        var textarea = document.getElementById('input-' + name);
        var preview = document.getElementById('pane-' + name + '-preview');

        if (textarea && preview && textarea.value) {
            renderEditorPreview(name);
        }
    });
});

// === ЗАМЕТКИ ОБ УЧЕНИКЕ ===

// Храним данные заметки в атрибутах элемента, а не в глобальных переменных

function showStudentTab(e, tabName) {
    document.querySelectorAll('.tab-content').forEach(function(tab) {
        tab.classList.remove('active');
    });
    document.querySelectorAll('.student-tabs .tab-btn').forEach(function(btn) {
        btn.classList.remove('active');
    });
    document.getElementById('tab-' + tabName).classList.add('active');
    e.target.classList.add('active');
}

function toggleNoteForm() {
    var form = document.getElementById('note-form');
    form.style.display = (form.style.display === 'none') ? 'block' : 'none';
}

function toggleProgressForm() {
    var form = document.getElementById('progress-form');
    form.style.display = (form.style.display === 'none') ? 'block' : 'none';
}

function openNoteModal(element) {
    // Получаем данные из атрибутов элемента
    var noteId = element.getAttribute('data-note-id');
    var noteType = element.getAttribute('data-note-type');
    var studentId = element.getAttribute('data-student-id');

    // Сохраняем в модальном окне
    var modal = document.getElementById('noteModal');
    modal.setAttribute('data-note-id', noteId);
    modal.setAttribute('data-note-type', noteType);
    modal.setAttribute('data-student-id', studentId);

    // Загружаем содержимое заметки
    var url = (noteType === 'progress')
        ? '/api/progress-note/' + noteId
        : '/api/context-note/' + noteId;

    fetch(url)
        .then(function(response) { return response.json(); })
        .then(function(data) {
            document.getElementById('noteModalTitle').textContent =
                'Заметка от ' + (data.created_at ? data.created_at.substring(0, 16) : '');
            document.getElementById('noteModalBody').innerHTML = safeMarkdown(data.content);
            renderMathJax(document.getElementById('noteModalBody'));
            document.getElementById('noteModal').style.display = 'flex';
        })
        .catch(function(err) {
            alert('Ошибка загрузки заметки');
        });
}

function closeNoteModal(e) {
    var modal = document.getElementById('noteModal');
    if (!e || e.target === modal) {
        modal.style.display = 'none';
    }
}

function editCurrentNote() {
    var modal = document.getElementById('noteModal');
    var noteId = modal.getAttribute('data-note-id');
    var noteType = modal.getAttribute('data-note-type');

    if (!noteId) {
        alert('Ошибка: ID заметки не определён');
        return;
    }

    var url = (noteType === 'progress')
        ? '/api/progress-note/' + noteId
        : '/api/context-note/' + noteId;

    fetch(url)
        .then(function(response) { return response.json(); })
        .then(function(data) {
            document.getElementById('input-editnote').value = data.content;
            document.getElementById('noteModal').style.display = 'none';
            document.getElementById('editNoteModal').style.display = 'flex';
            renderEditorPreview('editnote');
        });
}

function closeEditNoteModal(e) {
    var modal = document.getElementById('editNoteModal');
    if (!e || e.target === modal) {
        modal.style.display = 'none';
    }
}

function saveEditedNote() {
    var modal = document.getElementById('noteModal');
    var noteId = modal.getAttribute('data-note-id');
    var noteType = modal.getAttribute('data-note-type');
    var studentId = modal.getAttribute('data-student-id');

    if (!noteId || !studentId || !noteType) {
        alert('Ошибка: данные не загружены. Попробуйте закрыть и открыть заметку заново.');
        return;
    }

    var content = document.getElementById('input-editnote').value;
    var url = (noteType === 'progress')
        ? '/my/students/' + studentId + '/progress/' + noteId + '/edit'
        : '/my/students/' + studentId + '/notes/' + noteId + '/edit';

    var formData = new FormData();
    formData.append('content', content);

    fetch(url, { method: 'POST', body: formData })
        .then(function(response) {
            if (response.ok) {
                window.location.reload();
            } else {
                alert('Ошибка сохранения');
            }
        })
        .catch(function(err) {
            alert('Ошибка сети');
        });
}

function deleteCurrentNote() {
    var modal = document.getElementById('noteModal');
    var noteId = modal.getAttribute('data-note-id');
    var noteType = modal.getAttribute('data-note-type');
    var studentId = modal.getAttribute('data-student-id');

    if (!noteId) {
        alert('Ошибка: ID заметки не определён');
        return;
    }
    if (!studentId) {
        alert('Ошибка: ID ученика не определён');
        return;
    }
    if (!noteType) {
        alert('Ошибка: тип заметки не определён');
        return;
    }

    if (!confirm('Удалить заметку?')) return;

    var url = (noteType === 'progress')
        ? '/my/students/' + studentId + '/progress/' + noteId + '/delete'
        : '/my/students/' + studentId + '/notes/' + noteId + '/delete';

    fetch(url, { method: 'POST' })
        .then(function(response) {
            if (response.ok) {
                window.location.reload();
            } else {
                alert('Ошибка удаления: ' + response.status);
            }
        })
        .catch(function(err) {
            alert('Ошибка сети');
        });
}

function renderNotePreviews() {
    document.querySelectorAll('.note-row-preview').forEach(function(el) {
        var rawContent = el.getAttribute('data-raw');
        if (rawContent) {
            try {
                var decoded = decodeURIComponent(rawContent);
                var rendered = safeMarkdown(decoded);
                rendered = rendered.replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim();
                if (rendered.length > 150) {
                    rendered = rendered.substring(0, 150) + '...';
                }
                el.textContent = rendered;
            } catch(e) {
                el.textContent = rawContent.substring(0, 100) + '...';
            }
        }
    });
}

// Инициализация при загрузке
document.addEventListener('DOMContentLoaded', function() {
    // Рендерим все редакторы на странице
    var editorNames = ['request', 'main', 'coll', 'edit', 'draw', 'result', 'knowledge', 'sysprompt', 'fav', 'progress', 'note', 'editnote'];

    editorNames.forEach(function(name) {
        var textarea = document.getElementById('input-' + name);
        var preview = document.getElementById('pane-' + name + '-preview');

        if (textarea && preview && textarea.value) {
            renderEditorPreview(name);
        }
    });

    // Рендерим preview заметок
    renderNotePreviews();
});

// === ИЗОБРАЖЕНИЯ ===

var currentImageEditor = null; // Какой редактор сейчас активен

function openImageModal(editorName) {
    currentImageEditor = editorName;
    document.getElementById('imageModal').style.display = 'flex';
    loadImageGallery();
}

function closeImageModal(e) {
    var modal = document.getElementById('imageModal');
    if (!e || e.target === modal) {
        modal.style.display = 'none';
        document.getElementById('imageFileInput').value = '';
    }
}

function loadImageGallery() {
    var gallery = document.getElementById('imageGallery');
    gallery.innerHTML = '<p style="text-align:center; color:#888;">Загрузка...</p>';

    fetch('/admin/images')
        .then(function(r) { return r.json(); })
        .then(function(data) {
            gallery.innerHTML = '';

            if (!data.images || data.images.length === 0) {
                gallery.innerHTML = '<p style="text-align:center; color:#888;">Нет загруженных изображений</p>';
                return;
            }

            data.images.forEach(function(img) {
                var div = document.createElement('div');
                div.className = 'image-gallery-item';
                div.onclick = function() { insertImageUrl(img.url); };
                div.innerHTML = '<img src="' + img.url + '" alt="' + img.filename + '"><span class="image-filename">' + img.filename + '</span>';
                gallery.appendChild(div);
            });
        })
        .catch(function(err) {
            gallery.innerHTML = '<p style="text-align:center; color:#dc3545;">Ошибка загрузки</p>';
        });
}

function uploadImage() {
    var fileInput = document.getElementById('imageFileInput');
    if (!fileInput.files || !fileInput.files[0]) {
        alert('Выберите файл');
        return;
    }

    var file = fileInput.files[0];
    var maxSize = 5 * 1024 * 1024; // 5 MB

    if (file.size > maxSize) {
        alert('Файл слишком большой. Максимум 5 MB');
        return;
    }

    var formData = new FormData();
    formData.append('file', file);

    var uploadBtn = document.getElementById('uploadImageBtn');
    uploadBtn.disabled = true;
    uploadBtn.textContent = 'Загрузка...';

    fetch('/admin/upload-image', {
        method: 'POST',
        body: formData
    })
    .then(function(r) { return r.json(); })
    .then(function(data) {
        uploadBtn.disabled = false;
        uploadBtn.textContent = 'Загрузить';

        if (data.error) {
            alert('Ошибка: ' + data.error);
            return;
        }

        // Вставляем ссылку в редактор
        insertImageUrl(data.url);
    })
    .catch(function(err) {
        uploadBtn.disabled = false;
        uploadBtn.textContent = 'Загрузить';
        alert('Ошибка загрузки');
    });
}

// === СТАРЫЕ ИЗОБРАЖЕНИЯ (с настройками) ===

/*
var currentImageEditor = null; // Какой редактор сейчас активен

function openImageModal(editorName) {
    currentImageEditor = editorName;
    document.getElementById('imageModal').style.display = 'flex';
    document.getElementById('imageSettings').style.display = 'none'; // Скрываем настройки по умолчанию
    loadImageGallery();
}

function closeImageModal(e) {
    var modal = document.getElementById('imageModal');
    if (!e || e.target === modal) {
        modal.style.display = 'none';
        document.getElementById('imageFileInput').value = '';
        // Сбрасываем настройки
        document.getElementById('imageAlign').value = 'center';
        document.getElementById('imageSize').value = 'medium';
        document.getElementById('imageCustomWidth').value = '';
        document.getElementById('imageMargin').value = '15';
    }
}

function loadImageGallery() {
    var gallery = document.getElementById('imageGallery');
    gallery.innerHTML = '<p style="text-align:center; color:#888;">Загрузка...</p>';

    fetch('/admin/images')
        .then(function(r) { return r.json(); })
        .then(function(data) {
            gallery.innerHTML = '';

            if (!data.images || data.images.length === 0) {
                gallery.innerHTML = '<p style="text-align:center; color:#888;">Нет загруженных изображений</p>';
                return;
            }

            data.images.forEach(function(img) {
                var div = document.createElement('div');
                div.className = 'image-gallery-item';
                div.onclick = function() { selectImageForInsert(img.url); };
                div.innerHTML = '<img src="' + img.url + '" alt="' + img.filename + '" loading="lazy"><span class="image-filename">' + img.filename + '</span>';
                gallery.appendChild(div);
            });
        })
        .catch(function(err) {
            gallery.innerHTML = '<p style="text-align:center; color:#dc3545;">Ошибка загрузки</p>';
        });
}

function uploadImage() {
    var fileInput = document.getElementById('imageFileInput');
    if (!fileInput.files || !fileInput.files[0]) {
        alert('Выберите файл');
        return;
    }

    var file = fileInput.files[0];
    var maxSize = 5 * 1024 * 1024; // 5 MB

    if (file.size > maxSize) {
        alert('Файл слишком большой. Максимум 5 MB');
        return;
    }

    var formData = new FormData();
    formData.append('file', file);

    var uploadBtn = document.getElementById('uploadImageBtn');
    uploadBtn.disabled = true;
    uploadBtn.textContent = 'Загрузка...';

    fetch('/admin/upload-image', {
        method: 'POST',
        body: formData
    })
    .then(function(r) { return r.json(); })
    .then(function(data) {
        uploadBtn.disabled = false;
        uploadBtn.textContent = 'Загрузить';

        if (data.error) {
            alert('Ошибка: ' + data.error);
            return;
        }

        // После загрузки сразу показываем настройки
        selectImageForInsert(data.url);
    })
    .catch(function(err) {
        uploadBtn.disabled = false;
        uploadBtn.textContent = 'Загрузить';
        alert('Ошибка загрузки');
    });
}
*/


/*
function selectImageForInsert(url) {
    // Показываем настройки изображения
    document.getElementById('imageSettings').style.display = 'block';
    document.getElementById('selectedImagePreview').innerHTML = '<img src="' + url + '" alt="preview" style="max-width:100%; max-height:150px; border-radius:4px;">';
    document.getElementById('selectedImageUrl').value = url;
    document.getElementById('imageGallery').style.display = 'none';
    document.getElementById('showGalleryBtn').style.display = 'inline-block';
}

function showGallery() {
    document.getElementById('imageSettings').style.display = 'none';
    document.getElementById('imageGallery').style.display = 'grid';
    document.getElementById('showGalleryBtn').style.display = 'none';
}

function insertImageUrl() {
    if (!currentImageEditor) {
        alert('Ошибка: редактор не определён');
        return;
    }

    var textarea = document.getElementById('input-' + currentImageEditor);
    if (!textarea) {
        alert('Ошибка: поле не найдено');
        return;
    }

    var url = document.getElementById('selectedImageUrl').value;
    if (!url) {
        alert('Изображение не выбрано');
        return;
    }

    // Получаем настройки
    var align = document.getElementById('imageAlign').value;
    var size = document.getElementById('imageSize').value;
    var customWidth = document.getElementById('imageCustomWidth').value;
    var margin = document.getElementById('imageMargin').value;

    // Формируем HTML для изображения
    var imgHtml = generateImageHtml(url, align, size, customWidth, margin);

    // Получаем позицию курсора
    var start = textarea.selectionStart;
    var end = textarea.selectionEnd;
    var text = textarea.value;

    // Вставляем в позицию курсора
    textarea.value = text.substring(0, start) + imgHtml + text.substring(end);

    // Перемещаем курсор после вставки
    textarea.selectionStart = textarea.selectionEnd = start + imgHtml.length;
    textarea.focus();

    // Закрываем модальное окно
    closeImageModal();

    // Обновляем предпросмотр
    renderEditorPreview(currentImageEditor);
}

function generateImageHtml(url, align, size, customWidth, margin) {
    // Генерируем HTML-код изображения с указанными параметрами
    var style = '';
    var classes = [];

    // Размер
    if (customWidth && !isNaN(parseInt(customWidth))) {
        style += 'width:' + parseInt(customWidth) + 'px;';
    } else if (size === 'small') {
        classes.push('size-small');
    } else if (size === 'medium') {
        // По умолчанию medium - ничего не добавляем
    } else if (size === 'large') {
        classes.push('size-large');
    }

    // Выравнивание
    if (align === 'left') {
        classes.push('align-left');
    } else if (align === 'right') {
        classes.push('align-right');
    } else if (align === 'inline') {
        classes.push('inline');
    }

    // Отступы
    if (margin && !isNaN(parseInt(margin))) {
        style += 'margin:' + parseInt(margin) + 'px auto;';
        if (align === 'left') {
            style = 'margin:' + parseInt(margin) + 'px ' + parseInt(margin) + 'px ' + parseInt(margin) + ' 0;';
        } else if (align === 'right') {
            style = 'margin:' + parseInt(margin) + 'px 0 ' + parseInt(margin) + 'px ' + parseInt(margin) + 'px;';
        } else if (align === 'inline') {
            style = 'margin:0 ' + parseInt(margin) + 'px;';
        }
    }

    var classAttr = classes.length > 0 ? ' class="' + classes.join(' ') + '"' : '';
    var styleAttr = style ? ' style="' + style + '"' : '';

    // Возвращаем HTML
    return '<img src="' + url + '"' + classAttr + styleAttr + ' alt="">';
}
*/
// === ИЗОБРАЖЕНИЯ ===

var currentImageEditor = null;

function openImageModal(editorName) {
    currentImageEditor = editorName;
    var modal = document.getElementById('imageModal');
    if (!modal) {
        alert('Модальное окно не найдено');
        return;
    }
    modal.style.display = 'flex';

    var settings = document.getElementById('imageSettings');
    var gallery = document.getElementById('imageGallery');
    var galleryBtn = document.getElementById('showGalleryBtn');
    var fileInput = document.getElementById('imageFileInput');

    if (settings) settings.style.display = 'none';
    if (gallery) gallery.style.display = 'grid';
    if (galleryBtn) galleryBtn.style.display = 'none';
    if (fileInput) fileInput.value = '';

    var alignEl = document.getElementById('imageAlign');
    var sizeEl = document.getElementById('imageSize');
    var widthEl = document.getElementById('imageCustomWidth');
    var marginEl = document.getElementById('imageMargin');
    if (alignEl) alignEl.value = 'center';
    if (sizeEl) sizeEl.value = 'medium';
    if (widthEl) widthEl.value = '';
    if (marginEl) marginEl.value = '15';

    loadImageGallery();
}

function closeImageModal(e) {
    var modal = document.getElementById('imageModal');
    if (!modal) return;
    if (!e || e.target === modal) {
        modal.style.display = 'none';
    }
}

function loadImageGallery() {
    var gallery = document.getElementById('imageGallery');
    if (!gallery) return;
    gallery.innerHTML = '<p style="text-align:center; color:#888; grid-column:1/-1;">Загрузка...</p>';

    fetch('/admin/images')
        .then(function(r) {
            if (!r.ok) throw new Error('Ошибка сервера: ' + r.status);
            return r.json();
        })
        .then(function(data) {
            gallery.innerHTML = '';

            if (data.error) {
                gallery.innerHTML = '<p style="text-align:center; color:#dc3545; grid-column:1/-1;">Ошибка: ' + data.error + '</p>';
                return;
            }

            if (!data.images || data.images.length === 0) {
                gallery.innerHTML = '<p style="text-align:center; color:#888; grid-column:1/-1;">Нет загруженных изображений</p>';
                return;
            }

            data.images.forEach(function(img) {
                var div = document.createElement('div');
                div.className = 'image-gallery-item';
                div.onclick = function() { selectImageForInsert(img.url); };
                div.innerHTML = '<img src="' + img.url + '" alt="' + img.filename + '" loading="lazy">' +
                    '<span class="image-filename">' + img.filename + '</span>';
                gallery.appendChild(div);
            });
        })
        .catch(function(err) {
            gallery.innerHTML = '<p style="text-align:center; color:#dc3545; grid-column:1/-1;">Ошибка: ' + err.message + '</p>';
        });
}

function uploadImage() {
    var fileInput = document.getElementById('imageFileInput');
    if (!fileInput || !fileInput.files || !fileInput.files[0]) {
        alert('Выберите файл');
        return;
    }

    var file = fileInput.files[0];
    if (file.size > 5 * 1024 * 1024) {
        alert('Файл слишком большой. Максимум 5 MB');
        return;
    }

    var formData = new FormData();
    formData.append('file', file);

    var uploadBtn = document.getElementById('uploadImageBtn');
    var origText = uploadBtn.textContent;
    uploadBtn.disabled = true;
    uploadBtn.textContent = 'Загрузка...';

    fetch('/admin/upload-image', {
        method: 'POST',
        body: formData
    })
    .then(function(r) {
        if (!r.ok) {
            return r.text().then(function(text) {
                try {
                    var data = JSON.parse(text);
                    throw new Error(data.error || 'Ошибка ' + r.status);
                } catch(e) {
                    throw new Error('Ошибка сервера: ' + r.status);
                }
            });
        }
        return r.json();
    })
    .then(function(data) {
        uploadBtn.disabled = false;
        uploadBtn.textContent = origText;

        if (data.error) {
            alert('Ошибка: ' + data.error);
            return;
        }

        selectImageForInsert(data.url);
    })
    .catch(function(err) {
        uploadBtn.disabled = false;
        uploadBtn.textContent = origText;
        alert('Ошибка загрузки: ' + err.message);
    });
}

function selectImageForInsert(url) {
    var settings = document.getElementById('imageSettings');
    var gallery = document.getElementById('imageGallery');
    var galleryBtn = document.getElementById('showGalleryBtn');
    var preview = document.getElementById('selectedImagePreview');
    var urlInput = document.getElementById('selectedImageUrl');

    if (settings) settings.style.display = 'block';
    if (gallery) gallery.style.display = 'none';
    if (galleryBtn) galleryBtn.style.display = 'inline-block';
    if (preview) preview.innerHTML = '<img src="' + url + '" alt="preview" style="max-width:100%; max-height:150px; border-radius:4px;">';
    if (urlInput) urlInput.value = url;
}

function showGallery() {
    var settings = document.getElementById('imageSettings');
    var gallery = document.getElementById('imageGallery');
    var galleryBtn = document.getElementById('showGalleryBtn');

    if (settings) settings.style.display = 'none';
    if (gallery) gallery.style.display = 'grid';
    if (galleryBtn) galleryBtn.style.display = 'none';
}

function insertImageUrl() {
    if (!currentImageEditor) {
        alert('Ошибка: редактор не определён');
        return;
    }

    var textarea = document.getElementById('input-' + currentImageEditor);
    if (!textarea) {
        alert('Ошибка: поле не найдено');
        return;
    }

    var urlInput = document.getElementById('selectedImageUrl');
    if (!urlInput || !urlInput.value) {
        alert('Изображение не выбрано');
        return;
    }
    var url = urlInput.value;

    var align = document.getElementById('imageAlign') ? document.getElementById('imageAlign').value : 'center';
    var size = document.getElementById('imageSize') ? document.getElementById('imageSize').value : 'medium';
    var customWidth = document.getElementById('imageCustomWidth') ? document.getElementById('imageCustomWidth').value : '';
    var margin = document.getElementById('imageMargin') ? document.getElementById('imageMargin').value : '15';

    var classes = [];
    var inlineStyle = '';

    if (align === 'center') classes.push('align-center');
    else if (align === 'left') classes.push('align-left');
    else if (align === 'right') classes.push('align-right');
    else if (align === 'inline') classes.push('inline');

    if (size === 'small') classes.push('size-small');
    else if (size === 'medium') classes.push('size-medium');
    else if (size === 'large') classes.push('size-large');

    if (size === 'custom' && customWidth && !isNaN(parseInt(customWidth))) {
        inlineStyle += 'width:' + parseInt(customWidth) + 'px;';
    }

    if (margin && !isNaN(parseInt(margin))) {
        var m = parseInt(margin);
        if (align === 'left') {
            inlineStyle += 'margin:' + m + 'px ' + m + 'px ' + m + 'px 0;';
        } else if (align === 'right') {
            inlineStyle += 'margin:' + m + 'px 0 ' + m + 'px ' + m + 'px;';
        } else if (align === 'inline') {
            inlineStyle += 'margin:0 ' + m + 'px;';
        } else {
            inlineStyle += 'margin:' + m + 'px auto;';
        }
    }

    var classAttr = classes.length > 0 ? ' class="' + classes.join(' ') + '"' : '';
    var styleAttr = inlineStyle ? ' style="' + inlineStyle + '"' : '';
    var imgTag = '<img src="' + url + '"' + classAttr + styleAttr + ' alt="">';

    var start = textarea.selectionStart;
    var end = textarea.selectionEnd;
    var text = textarea.value;

    var prefix = '';
    var suffix = '';
    if (align !== 'inline') {
        if (start > 0 && text[start - 1] !== '\n') prefix = '\n';
        suffix = '\n';
    } else {
        prefix = ' ';
        suffix = ' ';
    }

    textarea.value = text.substring(0, start) + prefix + imgTag + suffix + text.substring(end);
    textarea.selectionStart = textarea.selectionEnd = start + prefix.length + imgTag.length + suffix.length;
    textarea.focus();

    closeImageModal();
    renderEditorPreview(currentImageEditor);
}

// === РЕНДЕР HTML С ЛАТЕКСОМ И JSXGRAPH ===

function safeRenderHTML(html) {
    if (!html) return "";
    
    // Удаляем опасные теги
    html = html.replace(/<script\b[^<]*(?:(?!<\/script>)<[^<]*)*<\/script>/gi, '');
    html = html.replace(/<iframe\b[^<]*(?:(?!<\/iframe>)<[^<]*)*<\/iframe>/gi, '');
    html = html.replace(/<object\b[^<]*(?:(?!<\/object>)<[^<]*)*<\/object>/gi, '');
    html = html.replace(/<embed\b[^<]*(?:(?!<\/embed>)<[^<]*)*<\/embed>/gi, '');
    html = html.replace(/<link\b[^<]*(?:(?!<\/link>)<[^<]*)*<\/link>/gi, '');
    
    // Удаляем on* атрибуты
    html = html.replace(/\son\w+\s*=\s*("[^"]*"|'[^']*'|[^\s>]+)/gi, '');
    
    // Удаляем javascript: URLs
    html = html.replace(/href\s*=\s*("javascript:[^"]*"|'javascript:[^']*')/gi, 'href="#"');
    html = html.replace(/xlink:href\s*=\s*("javascript:[^"]*"|'javascript:[^']*')/gi, 'xlink:href="#"');
    
    return html;
}

function renderHTMLContent(container, html) {
    if (!container) return;
    
    // Очищаем и вставляем HTML
    container.innerHTML = safeRenderHTML(html);
    
    // Рендерим JSXGraph блоки с data-jsxgraph
    var jsxBlocks = container.querySelectorAll('[data-jsxgraph]');
    
    if (jsxBlocks.length === 0) {
        // Рендерим MathJax даже если нет чертежей
        renderMathJax(container);
        return;
    }
    
    // Если JXG ещё не загружен, ждём
    if (typeof JXG === 'undefined') {
        console.log('[JSXGraph] JXG not found, waiting...');
        var checkJXG = setInterval(function() {
            if (typeof JXG !== 'undefined') {
                clearInterval(checkJXG);
                console.log('[JSXGraph] JXG loaded, initializing...');
                initAllJSXGraphs(jsxBlocks);
                renderMathJax(container);
            }
        }, 100);
        // Таймаут 10 секунд
        setTimeout(function() { 
            clearInterval(checkJXG); 
            console.error('[JSXGraph] Timeout waiting for JXG');
        }, 10000);
    } else {
        console.log('[JSXGraph] JXG already loaded, initializing...');
        initAllJSXGraphs(jsxBlocks);
        renderMathJax(container);
    }
}

function initAllJSXGraphs(blocks) {
    blocks.forEach(function(block) {
        try {
            var jsonStr = block.getAttribute('data-jsxgraph');
            // Декодируем HTML entities (ИИ может их использовать)
            jsonStr = jsonStr.replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>');
            var config = JSON.parse(jsonStr);
            initJSXGraphInElement(block, config);
        } catch(e) {
            console.error('JSXGraph parse error:', e);
            block.innerHTML = '<p style="color:#c00; padding:20px;">Ошибка чертежа: ' + e.message + '</p>';
        }
    });
}

function initJSXGraphInElement(container, config) {
    if (!container || !config || config.format !== 'jsxgraph') return;
    
    var id = container.id;
    if (!id) {
        id = 'jsx-' + Date.now() + '-' + Math.random().toString(36).substr(2, 9);
        container.id = id;
    }
    
    setTimeout(function() {
        try {
            container.innerHTML = '';
            container.style.minHeight = config.height || '300px';
            container.className = (container.className || '') + ' jsxgraph-container';
            
            // Базовые опции доски
            var boardOpts = {
                boundingbox: [config.board.xmin, config.board.ymax, config.board.xmax, config.board.ymin],
                axis: config.board.axis || false,
                grid: config.board.grid || false,
                showNavigation: false,
                showCopyright: false,
                pan: {x: false, y: false},
                zoom: {wheel: false}
            };
            
            // aspectRatio — только если явно задан в конфиге
            if (config.board.aspectRatio !== undefined) {
                boardOpts.aspectRatio = config.board.aspectRatio;
            }
            
            var board = JXG.JSXGraph.initBoard(id, boardOpts);
            
            var elements = {};
            
            // Точки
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
            
            // Элементы
            if (config.elements) {
                config.elements.forEach(function(el) {
                    try {
                        var pts = el.points ? el.points.map(function(id) { return elements[id]; }) : [];
                        var style = el.style || {};
                        
                        switch(el.type) {
                            case 'segment':
                                if (pts.length >= 2) board.create('segment', [pts[0], pts[1]], style);
                                break;
                            case 'line':
                                if (pts.length >= 2) board.create('line', [pts[0], pts[1]], style);
                                break;
                            case 'circle':
                                var center = elements[el.center] || pts[0];
                                if (center) {
                                    if (el.radius !== undefined) {
                                        board.create('circle', [center, el.radius], style);
                                    } else if (pts.length >= 2) {
                                        board.create('circle', [center, pts[1]], style);
                                    }
                                }
                                break;
                            case 'polygon':
                                if (pts.length >= 3) board.create('polygon', pts, style);
                                break;
                            case 'arc':
                                if (pts.length >= 3) board.create('arc', [pts[0], pts[1], pts[2]], style);
                                break;
                            case 'angle':
                                if (pts.length >= 3) {
                                    board.create('angle', [pts[0], pts[1], pts[2]], {
                                        radius: el.radius || 0.5,
                                        name: el.name || '',
                                        fillColor: 'yellow',
                                        fillOpacity: 0.3,
                                        withLabel: true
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
                            case 'text':
                                if (el.x !== undefined && el.y !== undefined && el.text) {
                                    board.create('text', [el.x, el.y, el.text], style);
                                }
                                break;
                        }
                    } catch(e) {
                        console.error('Элемент error:', el, e);
                    }
                });
            }
            
            // Функции
            if (config.functions) {
                config.functions.forEach(function(f) {
                    var style = f.style || {};
                    var expr = f.expr;
                    board.create('functiongraph', [function(x) {
                        try { return eval(expr); } catch(e) { return 0; }
                    }], style);
                });
            }
        } catch(e) {
            console.error('JSXGraph error:', e);
            container.innerHTML = '<p style="color:#c00; padding:20px;">Ошибка рендеринга чертежа</p>';
        }
    }, 100);
}

// Рендер превью для HTML-редактора (для подборок)
// Рендер превью для HTML-редактора (для подборок)
function renderEditorPreviewHTML(editorName) {
    var textarea = document.getElementById('input-' + editorName);
    var previewDiv = document.getElementById('pane-' + editorName + '-preview');
    
    if (!textarea || !previewDiv) return;
    
    var html = textarea.value;
    if (!html) {
        previewDiv.innerHTML = '<p style="color:#999; text-align:center; padding:40px;">Подборка пуста</p>';
        return;
    }
    
    renderHTMLContent(previewDiv, html);
}

// === ДОПОЛНИТЕЛЬНАЯ ФУНКЦИЯ: ИСПРАВЛЕНИЕ JSXGRAPH JSON ===
function fixJSXGraphJSON(jsonStr) {
    try {
        var config = JSON.parse(jsonStr);
        
        // Вычисляем естественный aspect ratio из boundingbox
        var board = config.board || {};
        var width = board.xmax - board.xmin;
        var height = board.ymax - board.ymin;
        
        // Если aspectRatio явно не задан, считаем его
        if (!config.aspectRatio && width > 0 && height > 0) {
            config.aspectRatio = width / height;
        }
        
        // Уменьшаем boundingbox для более компактных чертежей
        if (width > 10 || height > 10) {
            // Масштабируем до разумных пределов
            var scaleFactor = Math.min(10 / width, 10 / height) || 1;
            board.xmin *= scaleFactor;
            board.xmax *= scaleFactor;
            board.ymin *= scaleFactor;
            board.ymax *= scaleFactor;
        }
        
        return JSON.stringify(config);
    } catch(e) {
        console.error('JSXGraph JSON fix error:', e);
        return jsonStr;
    }
}

// === ЭКСПОРТ PDF ===
async function downloadCollectionAsPDF(filename) {
    // Безопасно получаем название
    try {
        if (!filename) {
            var titleInput = document.getElementById('collectionTitleInput') ||
                           document.getElementById('chatTitleInput') ||
                           document.getElementById('collectionTitle');
            filename = titleInput ? titleInput.value.trim() : '';
        }
    } catch(e) {
        filename = '';
    }
    filename = filename || 'Подборка';

    // Ищем preview-панель
    var previewDiv = document.getElementById('pane-collection-preview') ||
                     document.getElementById('pane-coll-preview') ||
                     document.getElementById('pane-main-preview') ||
                     document.getElementById('pane-result-preview');

    if (!previewDiv) {
        alert('Контент не найден. Откройте вкладку «Подборка».');
        return;
    }

    // Если превью пустое — рендерим из текстового поля
    if (!previewDiv.innerHTML.trim() ||
        previewDiv.innerHTML.indexOf('Подборка пуста') > -1) {
        var editorName = previewDiv.id.replace('pane-', '').replace('-preview', '');
        var textarea = document.getElementById('input-' + editorName);
        if (textarea && textarea.value.trim()) {
            if (typeof renderEditorPreviewHTML === 'function') {
                renderEditorPreviewHTML(editorName);
            } else if (typeof renderEditorPreview === 'function') {
                renderEditorPreview(editorName);
            }
            // Ждём рендеринг
            await new Promise(function(r) { setTimeout(r, 1500); });
        }
    }

    // Проверяем ещё раз
    if (!previewDiv.innerHTML.trim() ||
        previewDiv.innerHTML.indexOf('Подборка пуста') > -1) {
        alert('Подборка пуста. Сначала создайте контент.');
        return;
    }

    // Ждём MathJax если он ещё рендерится
    if (window.MathJax && window.MathJax.typesetPromise) {
        try {
            await MathJax.typesetPromise([previewDiv]);
        } catch(e) {}
    }

    // Клонируем
    var clone = previewDiv.cloneNode(true);
    clone.querySelectorAll('.no-print, .editor-tabs, .action-bar, .modal-overlay').forEach(function(el) {
        el.remove();
    });

    var contentHTML = clone.innerHTML;

    // Создаём iframe
    var iframe = document.createElement('iframe');
    iframe.style.position = 'fixed';
    iframe.style.left = '-10000px';
    iframe.style.top = '-10000px';
    iframe.style.width = '800px';
    iframe.style.height = '600px';
    iframe.style.border = '0';
    document.body.appendChild(iframe);

    var doc = iframe.contentWindow.document;

    doc.open();
    doc.write('<!DOCTYPE html><html lang="ru"><head><meta charset="UTF-8">');
    doc.write('<title>' + filename + '</title>');
    doc.write('<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/jsxgraph@1.8.0/distrib/jsxgraph.css">');
    // margin: 0 убирает колонтитулы
    doc.write('<style>');
    doc.write('@page { margin: 0; size: A4; }');
    doc.write('body { font-family: "Times New Roman", serif; font-size: 12pt; line-height: 1.5; margin: 0; padding: 1.5cm 1.5cm 1.5cm 1.5cm; color: #000; background: #fff; }');
    doc.write('h1 { text-align: center; margin: 0 0 15px 0; font-size: 16pt; font-weight: bold; color: #2c5f2d; page-break-after: avoid; }');
    doc.write('.task-card { break-inside: avoid; page-break-inside: avoid; margin-bottom: 12px; border: 1px solid #ccc; padding: 12px 15px; border-radius: 4px; }');
    doc.write('.task-number { font-weight: bold; color: #2c5f2d; margin-bottom: 8px; padding-bottom: 4px; border-bottom: 1px solid #e8f5e9; }');
    doc.write('.task-condition { margin-bottom: 10px; line-height: 1.6; }');
    doc.write('.task-answer { font-weight: bold; margin-top: 8px; padding-top: 8px; border-top: 1px dashed #ccc; color: #2e7d32; }');
    doc.write('.task-hint { background: #fff8e1; padding: 8px 12px; border-left: 3px solid #ffc107; margin: 8px 0; font-size: 0.95em; }');
    doc.write('.task-solution { margin: 8px 0; line-height: 1.6; }');
    doc.write('.diagram { max-width: 100%; margin: 10px 0; border: 1px solid #e0e0e0; border-radius: 4px; background: #fafafa; }');
    doc.write('.diagram.float-right, .diagram.float-left { float: none; max-width: 400px; margin: 10px auto; }');
    doc.write('.two-columns { grid-template-columns: 1fr 1fr; display: grid; gap: 15px; }');
    doc.write('.task-grid { grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 15px; }');
    doc.write('img { max-width: 100%; height: auto; }');
    doc.write('svg { max-width: 100%; height: auto; }');
    doc.write('.jsxgraph-container { width: 100% !important; min-height: 150px !important; }');
    doc.write('.no-print { display: none !important; }');
    doc.write('</style>');
    doc.write('</head><body>');
    doc.write('<h1>' + filename + '</h1>');
    doc.write(contentHTML);
    doc.write('</body></html>');
    doc.close();

    // Ждём рендеринг в iframe
    setTimeout(function() {
        try {
            iframe.contentWindow.focus();
            iframe.contentWindow.print();
        } catch(e) {
            console.error('Print error:', e);
            alert('Ошибка печати: ' + e.message);
        }

        setTimeout(function() {
            if (iframe.parentNode) {
                document.body.removeChild(iframe);
            }
        }, 2000);
    }, 1500);
}

// Получить название подборки
function getCollectionFilename() {
    try {
        var titleInput = document.getElementById('collectionTitleInput') ||
                       document.getElementById('chatTitleInput') ||
                       document.getElementById('collectionTitle');
        return titleInput ? titleInput.value.trim() : 'Подборка';
    } catch(e) {
        return 'Подборка';
    }
}

// === ПЕЧАТЬ PDF БЕЗ СОХРАНЕНИЯ ===
function printChatWithoutSaving() {
    // 1. Берем название подборки, если оно есть, иначе — название чата
    var title = document.getElementById('collectionTitleInput').value.trim() || 
                document.getElementById('chatTitleInput').value.trim() || 
                'Подборка';
    
    // 2. Берем контент из редактора
    var content = document.getElementById('input-collection').value;
    
    if (!content.trim()) {
        alert('Подборка пуста');
        return;
    }
    
    // 3. Заполняем скрытую форму
    document.getElementById('printTitleHidden').value = title;
    document.getElementById('printContentHidden').value = content;
    
    // 4. Отправляем форму в новую вкладку
    document.getElementById('printChatForm').submit();
}
