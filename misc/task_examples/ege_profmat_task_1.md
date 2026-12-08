# ЕГЭ профильная математика, задание 1, пример 1

Через концы $A$, $B$ дуги окружности в $64°$ проведены касательные $AC$ и $BC$. Найдите угол $ACB$. Ответ дайте в градусах.

<svg xmlns="http://w3.org" viewBox="0 0 200 160" width="200" height="160">
  <!-- Окружность -->
  <circle cx="75" cy="85" r="55" fill="none" stroke="black" stroke-width="1.2"/>

  <!-- Радиусы OA и OB -->
  <line x1="75" y1="85" x2="128.8" y2="96.4" stroke="#d97724" stroke-width="1.2"/>
  <line x1="75" y1="85" x2="108.9" y2="41.7" stroke="#d97724" stroke-width="1.2"/>

  <!-- Хорда AB -->
  <line x1="128.8" y1="96.4" x2="108.9" y2="41.7" stroke="black" stroke-width="1.2"/>

  <!-- Касательные AC и BC (с небольшим продолжением за точки касания) -->
  <line x1="123.8" y1="119.9" x2="135.9" y2="62.8" stroke="#1f77b4" stroke-width="1.2"/>
  <line x1="90.0" y1="26.9" x2="135.9" y2="62.8" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Подписи точек -->
  <text x="63" y="96" font-size="13" font-style="italic">O</text>
  <text x="111" y="36" font-size="13" font-style="italic">B</text>
  <text x="133" y="102" font-size="13" font-style="italic">A</text>
  <text x="140" y="66" font-size="13" font-style="italic">C</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 2

В равнобедренной трапеции основания равны $6$ и $16$, острый угол равен $60°$. Найдите её периметр.

<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 110" width="200" height="110">
<!--Равнобедренная трапеция ABCD (основания 6 и 16, угол 60°)-->
  <polygon points="28,93 172,93 127,15 73,15" fill="none" stroke="black" stroke-width="1.2"/>
<!--Дуга угла C = 60°-->
  <path d="M 44,93 A 16,16 0 0,0 36,79.1" fill="none" stroke="#1f77b4" stroke-width="1.2"/>
  <text x="46" y="86" font-size="11" fill="#1f77b4">60°</text>
<!--Подписи вершин-->
  <text x="63" y="13" font-size="12" font-style="italic">B</text>
  <text x="130" y="13" font-size="12" font-style="italic">C</text>
  <text x="17" y="98" font-size="12" font-style="italic">A</text>
  <text x="175" y="98" font-size="12" font-style="italic">D</text>
<!--Подписи оснований-->
  <text x="97" y="12" font-size="11">6</text>
  <text x="94" y="105" font-size="11">16</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 3

В треугольнике $ABC$ угол $C$ равен $90°$, $\cos A = \dfrac{4}{5}$. Найдите $AC$.

<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 130" width="200" height="130">
  <!-- Прямоугольный треугольник ABC (AC : BC = 4 : 3) -->
  <polygon points="35,105 155,105 35,15" fill="none" stroke="black" stroke-width="1.2"/>
  
  <!-- Прямой угол C -->
  <polyline points="35,95 45,95 45,105" fill="none" stroke="black" stroke-width="1"/>
  
  <!-- Дуга угла A -->
  <path d="M 35,33 A 18,18 0 0,0 49.4,25.8" fill="none" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Подписи вершин -->
  <text x="23" y="16" font-size="12" font-style="italic">A</text>
  <text x="160" y="110" font-size="12" font-style="italic">B</text>
  <text x="23" y="112" font-size="12" font-style="italic">C</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 4

Боковые стороны равнобедренного треугольника равны $10$, основание равно $12$. Найдите радиус вписанной окружности.

<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 160" width="200" height="160">
<!--Равнобедренный треугольник (боковые 10, основание 12, высота 8)-->
  <polygon points="100,20 16,132 184,132" fill="none" stroke="black" stroke-width="1.2"/>
<!--Вписанная окружность (r = 3 -> 42px, центр (100, 90))-->
  <circle cx="100" cy="90" r="42" fill="none" stroke="#d97724" stroke-width="1.2"/>
  <circle cx="100" cy="90" r="1.5" fill="#d97724"/>
<!--Подписи вершин-->
  <text x="96" y="14" font-size="12" font-style="italic">A</text>
  <text x="5" y="138" font-size="12" font-style="italic">B</text>
  <text x="187" y="138" font-size="12" font-style="italic">C</text>
<!--Подписи длин-->
  <text x="45" y="72" font-size="11">10</text>
  <text x="145" y="72" font-size="11">10</text>
  <text x="94" y="145" font-size="11">12</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 5

В треугольнике $ABC$ отрезок $DE$ — средняя линия. Площадь треугольника $CDE$ равна $15$. Найдите площадь треугольника $ABC$.

<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 140" width="200" height="140">
  <!-- Треугольник ABC (вершина C сверху для наглядности треугольника CDE) -->
  <polygon points="100,18 25,122 175,122" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Средняя линия DE -->
  <line x1="62.5" y1="70" x2="137.5" y2="70" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Подписи вершин -->
  <text x="96" y="13" font-size="12" font-style="italic">C</text>
  <text x="13" y="128" font-size="12" font-style="italic">A</text>
  <text x="178" y="128" font-size="12" font-style="italic">B</text>
  <text x="49" y="72" font-size="12" font-style="italic">D</text>
  <text x="142" y="72" font-size="12" font-style="italic">E</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 6

Найдите площадь ромба, если его диагонали равны $6$ и $10$.

<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 160" width="200" height="160">
  <!-- Ромб (диагонали 10 и 6 -> 130px и 78px) -->
  <polygon points="100,41 165,80 100,119 35,80" fill="none" stroke="black" stroke-width="1.2"/>
  
  <!-- Диагонали -->
  <line x1="35" y1="80" x2="165" y2="80" stroke="#d97724" stroke-width="1.1" stroke-dasharray="3,2"/>
  <line x1="100" y1="41" x2="100" y2="119" stroke="#1f77b4" stroke-width="1.1" stroke-dasharray="3,2"/>

  <!-- Прямой угол пересечения диагоналей -->
  <polyline points="100,73 107,73 107,80" fill="none" stroke="black" stroke-width="0.9"/>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 7

В треугольнике $ABC$ $AC = BC$, угол $C$ равен $46°$. Найдите внешний угол $CBD$. Ответ дайте в градусах.

<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 210 140" width="210" height="140">
  <!-- Равнобедренный треугольник ABC (AC = BC, угол C = 46°) -->
  <polygon points="120,18 62,115 178,115" fill="none" stroke="black" stroke-width="1.2"/>
  
  <!-- Прямое продолжение основания AB за точку B к точке D -->
  <line x1="62" y1="115" x2="18" y2="115" stroke="black" stroke-width="1.2" stroke-dasharray="3,2"/>
  <!-- Дуга угла C = 46° -->
  <path d="M 110.8,33.5 A 18,18 0 0,0 129.2,33.5" fill="none" stroke="#1f77b4" stroke-width="1.2"/>
  <text x="111" y="48" font-size="11" fill="#1f77b4">46°</text>
  <!-- Дуга внешнего угла CBD -->
  <path d="M 70.2,101.2 A 16,16 0 0,0 46,115" fill="none" stroke="#d97724" stroke-width="1.2"/>
  <!-- Подписи точек -->
  <text x="116" y="13" font-size="12" font-style="italic">C</text>
  <text x="58" y="128" font-size="12" font-style="italic">B</text>
  <text x="179" y="128" font-size="12" font-style="italic">A</text>
  <text x="7" y="128" font-size="12" font-style="italic">D</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 8

Основания равнобедренной трапеции равны $12$ и $4$. Радиус описанной окружности равен $20$. Центр окружности лежит внутри трапеции. Найдите высоту трапеции.

<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 160" width="200" height="160">
  <!-- Описанная окружность (центр O(100, 80), R = 55) -->
  <circle cx="100" cy="80" r="55" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Вписанная равнобедренная трапеция ABCD (все вершины строго на окружности) -->
  <polygon points="82,29 118,29 148,107 52,107" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Центр окружности O -->
  <circle cx="100" cy="80" r="1.5" fill="black"/>
  <text x="104" y="83" font-size="12" font-style="italic">O</text>
  <!-- Подписи вершин -->
  <text x="71" y="28" font-size="12" font-style="italic">B</text>
  <text x="121" y="28" font-size="12" font-style="italic">C</text>
  <text x="151" y="113" font-size="12" font-style="italic">D</text>
  <text x="41" y="113" font-size="12" font-style="italic">A</text>
  <!-- Подписи оснований -->
  <text x="97" y="41" font-size="11" fill="#1f77b4">4</text>
  <text x="94" y="119" font-size="11" fill="#1f77b4">12</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 9

Центральный угол на $20°$ больше острого вписанного угла, опирающегося на ту же дугу окружности. Найдите вписанный угол. Ответ дайте в градусах.

<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 150" width="200" height="150">
  <!-- Окружность (центр O(100, 75), R = 55) -->
  <circle cx="100" cy="75" r="55" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Центральный угол AOB = 40° (оранжевый) -->
  <polyline points="81.2,126.7 100,75 118.8,126.7" fill="none" stroke="#d97724" stroke-width="1.2"/>
  <!-- Вписанный угол ACB = 20° (синий) -->
  <polyline points="81.2,126.7 100,20 118.8,126.7" fill="none" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Центр O -->
  <circle cx="100" cy="75" r="1.5" fill="black"/>
  <!-- Подписи точек -->
  <text x="70" y="136" font-size="12" font-style="italic">A</text>
  <text x="122" y="136" font-size="12" font-style="italic">B</text>
  <text x="96" y="15" font-size="12" font-style="italic">C</text>
  <text x="95" y="71" font-size="12" font-style="italic">O</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 10

Дуга окружности $AC$, не содержащая точки $B$, составляет $215°$. А дуга окружности $BC$, не содержащая точки $A$, составляет $25°$. Найдите вписанный угол $ACB$. Ответ дайте в градусах.

<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 150" width="200" height="150">
  <!-- Окружность (центр (100, 75), R = 52) -->
  <circle cx="100" cy="75" r="52" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Стороны вписанного угла ACB (C внизу, B справа-внизу, A вверху-справа) -->
  <polyline points="117.8,26.1 100,127 130.0,117.1" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Подписи вершин -->
  <text x="121" y="23" font-size="12" font-style="italic">A</text>
  <text x="130" y="128" font-size="12" font-style="italic">B</text>
  <text x="95" y="140" font-size="12" font-style="italic">C</text>
  <!-- Подписи дуг снаружи -->
  <text x="20" y="78" font-size="11" fill="#1f77b4">215°</text>
  <text x="112" y="138" font-size="11" fill="#d97724">25°</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 11

Основания равнобедренной трапеции равны $2$ и $10$. Боковые стороны равны $5$. Найдите синус острого угла трапеции.

<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 220 110" width="220" height="110">
  <!-- Равнобедренная трапеция (масштаб 1 ед. = 16 px; высота = 3 ед. = 48 px) -->
  <polygon points="30,85 190,85 126,37 94,37" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Высота BH -->
  <line x1="94" y1="37" x2="94" y2="85" stroke="#d97724" stroke-width="1.2"/>
  <!-- Знак прямого угла -->
  <polyline points="94,79 100,79 100,85" fill="none" stroke="#d97724" stroke-width="1"/>
  <!-- Подписи вершин и высоты -->
  <text x="17" y="92" font-size="13" font-style="italic">A</text>
  <text x="87" y="31" font-size="13" font-style="italic">B</text>
  <text x="128" y="31" font-size="13" font-style="italic">C</text>
  <text x="194" y="92" font-size="13" font-style="italic">D</text>
  <text x="90" y="99" font-size="13" font-style="italic">H</text>
  <!-- Подписи длин -->
  <text x="108" y="32" font-size="12" fill="#1f77b4">2</text>
  <text x="125" y="98" font-size="12" fill="#1f77b4">10</text>
  <text x="50" y="58" font-size="12" fill="#1f77b4">5</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 12

В треугольнике $ABC$ отрезок $DE$ — средняя линия, параллельная стороне $AB$. Площадь треугольника $ABC$ равна $60$. Найдите площадь трапеции $ABED$.

<!-- Пример 12 -->
<svg xmlns="http://w3.org" viewBox="0 0 210 150" width="210" height="150">
  <!-- Треугольник ABC -->
  <polygon points="30,130 180,130 115,25" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Средняя линия DE -->
  <line x1="72.5" y1="77.5" x2="147.5" y2="77.5" stroke="#d97724" stroke-width="1.2"/>
  <!-- Подписи вершин и точек -->
  <text x="17" y="136" font-size="13" font-style="italic">A</text>
  <text x="184" y="136" font-size="13" font-style="italic">B</text>
  <text x="111" y="19" font-size="13" font-style="italic">C</text>
  <text x="58" y="80" font-size="13" font-style="italic">D</text>
  <text x="152" y="80" font-size="13" font-style="italic">E</text>
</svg>


---

# ЕГЭ профильная математика, задание 1, пример 13

В треугольнике $ABC$ $AC = BC = 13$, $\cos A = \dfrac{5}{13}$. Найдите $AB$.

<!-- Пример 13 -->
<svg xmlns="http://w3.org" viewBox="0 0 200 165" width="200" height="165">
  <!-- Равнобедренный треугольник ABC (масштаб 1 ед. = 10 px; основание = 10, высота = 12) -->
  <polygon points="50,145 150,145 100,25" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Высота CH -->
  <line x1="100" y1="25" x2="100" y2="145" stroke="#d97724" stroke-width="1.2"/>
  <!-- Знак прямого угла -->
  <polyline points="100,139 106,139 106,145" fill="none" stroke="#d97724" stroke-width="1"/>
  <!-- Подписи вершин и высоты -->
  <text x="37" y="151" font-size="13" font-style="italic">A</text>
  <text x="154" y="151" font-size="13" font-style="italic">B</text>
  <text x="96" y="19" font-size="13" font-style="italic">C</text>
  <text x="96" y="159" font-size="13" font-style="italic">H</text>
  <!-- Подписи длин -->
  <text x="60" y="82" font-size="12" fill="#1f77b4">13</text>
  <text x="131" y="82" font-size="12" fill="#1f77b4">13</text>
</svg>


---

# ЕГЭ профильная математика, задание 1, пример 14

Периметр параллелограмма равен $50$. Одна сторона параллелограмма на $3$ больше другой. Найдите меньшую сторону параллелограмма.

<!-- Пример 14 -->
<svg xmlns="http://w3.org" viewBox="0 0 220 130" width="220" height="130">
  <!-- Параллелограмм ABCD -->
  <polygon points="25,105 165,105 195,30 55,30" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Подписи вершин -->
  <text x="42" y="27" font-size="13" font-style="italic">A</text>
  <text x="199" y="27" font-size="13" font-style="italic">B</text>
  <text x="169" y="114" font-size="13" font-style="italic">C</text>
  <text x="12" y="114" font-size="13" font-style="italic">D</text>
  <!-- Подписи сторон -->
  <text x="115" y="23" font-size="12" fill="#1f77b4">x+3</text>
  <text x="186" y="72" font-size="12" fill="#1f77b4">x</text>
</svg>


---

# ЕГЭ профильная математика, задание 1, пример 15

В треугольнике $ABC$ известно, что $AC = 12$, $BC = 9$, угол $C$ равен $90°$. Найдите радиус вписанной окружности.

<!-- Пример 15 -->
<svg xmlns="http://w3.org" viewBox="0 0 180 185" width="180" height="185">
  <!-- Прямоугольный треугольник ABC (масштаб 1 ед. = 12 px; катеты 9 и 12) -->
  <polygon points="40,160 148,160 40,16" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Знак прямого угла -->
  <polyline points="40,152 48,152 48,160" fill="none" stroke="black" stroke-width="1"/>
  <!-- Вписанная окружность (радиус r = 3 ед. = 36 px) -->
  <circle cx="76" cy="124" r="36" fill="none" stroke="#d97724" stroke-width="1.2"/>
  <!-- Подписи вершин и радиуса -->
  <text x="27" y="168" font-size="13" font-style="italic">C</text>
  <text x="152" y="168" font-size="13" font-style="italic">B</text>
  <text x="27" y="18" font-size="13" font-style="italic">A</text>
</svg>


---

# ЕГЭ профильная математика, задание 1, пример 16

В треугольнике $ABC$ угол $C$ равен $90°$, $AB=6\,5$ $\cos A = \dfrac{12}{13}$. Найдите $BC$.

<!-- Пример 16 -->
<svg xmlns="http://w3.org" viewBox="0 0 190 120" width="190" height="120">
  <!-- Прямоугольный треугольник ABC (неравнобедренный: катеты 120 и 50 px) -->
  <polygon points="35,95 155,95 35,45" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Знак прямого угла -->
  <polyline points="35,88 42,88 42,95" fill="none" stroke="black" stroke-width="1"/>
  <!-- Дуга угла A -->
  <path d="M 35,63 A 18,18 0 0,0 51.6,51.9" fill="none" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Подписи вершин -->
  <text x="22" y="102" font-size="13" font-style="italic">C</text>
  <text x="159" y="102" font-size="13" font-style="italic">B</text>
  <text x="22" y="42" font-size="13" font-style="italic">A</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 17

Найдите угол $ACO$, если его сторона $CA$ касается окружности, $O$ — центр окружности, сторона $CO$ пересекает окружность в точках $B$ и $D$, а дуга $AD$ окружности, заключенная внутри этого угла, равна $128°$. Ответ дайте в градусах.

<!-- Пример 17 -->
<!-- Пример 17 -->
<svg xmlns="http://w3.org" viewBox="0 0 210 150" width="210" height="150">
  <!-- Окружность -->
  <circle cx="80" cy="80" r="55" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Радиус OD (дуга AD = 128°) -->
  <line x1="80" y1="80" x2="25" y2="80" stroke="#d97724" stroke-width="1.2"/>
  <!-- Касательная CA (с продолжением за точку касания A) и секущая CO -->
  <line x1="94.1" y1="21.2" x2="169.3" y2="80" stroke="#1f77b4" stroke-width="1.2"/>
  <line x1="25" y1="80" x2="169.3" y2="80" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Подписи точек -->
  <text x="76" y="95" font-size="13" font-style="italic">O</text>
  <text x="116" y="32" font-size="13" font-style="italic">A</text>
  <text x="139" y="75" font-size="13" font-style="italic">B</text>
  <text x="13" y="84" font-size="13" font-style="italic">D</text>
  <text x="174" y="84" font-size="13" font-style="italic">C</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 18

Около трапеции описана окружность. Периметр трапеции равен $28$, средняя линия равна $12$. Найдите боковую сторону трапеции.

<!-- Пример 18 -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 155" width="180" height="155">
  <!-- Описанная окружность -->
  <circle cx="90" cy="80" r="65" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Равнобедренная трапеция ABCD -->
  <polygon points="48,30 132,30 152,100 28,100" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Средняя линия MN -->
  <line x1="38" y1="65" x2="142" y2="65" stroke="#d97724" stroke-width="1.2"/>
  <!-- Подписи вершин и средней линии -->
  <text x="36" y="27" font-size="13" font-style="italic">A</text>
  <text x="135" y="27" font-size="13" font-style="italic">B</text>
  <text x="155" y="106" font-size="13" font-style="italic">C</text>
  <text x="16" y="106" font-size="13" font-style="italic">D</text>
  <text x="40" y="80" font-size="13" font-style="italic">M</text>
  <text x="128" y="80" font-size="13" font-style="italic">N</text>
</svg>


---

# ЕГЭ профильная математика, задание 1, пример 19

В тупоугольном треугольнике $ABC$ $AC = BC = 10$, высота $AH$ равна $8$. Найдите $\sin C$.

<!-- Пример 19 -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 230 130" width="230" height="130">
  <!-- Тупоугольный равнобедренный треугольник ABC (AC = BC = 10, угол C = 126.9°, высота AH = 8) -->
  <polygon points="15,105 115,105 175,25" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Продолжение стороны BC -->
  <line x1="115" y1="105" x2="175" y2="105" stroke="black" stroke-width="1.2" stroke-dasharray="3,2"/>
  <!-- Высота AH -->
  <line x1="175" y1="25" x2="175" y2="105" stroke="#d97724" stroke-width="1.2"/>
  <!-- Знак прямого угла -->
  <polyline points="175,99 169,99 169,105" fill="none" stroke="#d97724" stroke-width="1"/>
  <!-- Дуга тупого угла C -->
  <path d="M 101,105 A 14,14 0 0,1 123.4,93.8" fill="none" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Подписи вершин и основания высоты -->
  <text x="179" y="25" font-size="13" font-style="italic">A</text>
  <text x="5" y="116" font-size="13" font-style="italic">B</text>
  <text x="110" y="119" font-size="13" font-style="italic">C</text>
  <text x="172" y="119" font-size="13" font-style="italic">H</text>
</svg>


---

# ЕГЭ профильная математика, задание 1, пример 20

Угол A прямоугольного треугольника равен $15°$. Найдите угол между высотой и биссектрисой, проведенными из вершины прямого угла. Ответ дайте в градусах.

<!-- Пример 20 -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 215 115" width="215" height="115">
  <!-- Прямоугольный треугольник ABC (острые углы 75° и 15°, гипотенуза AB = 170 px) -->
  <polygon points="20,90 190,90 178.6,47.5" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Высота CH -->
  <line x1="178.6" y1="47.5" x2="178.6" y2="90" stroke="#d97724" stroke-width="1.2"/>
  <!-- Биссектриса CD -->
  <line x1="178.6" y1="47.5" x2="136.1" y2="90" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Знаки прямых углов при C и H -->
  <polyline points="172.8,49.1 174.4,54.9 180.2,53.3" fill="none" stroke="black" stroke-width="1"/>
  <polyline points="178.6,84 172.6,84 172.6,90" fill="none" stroke="#d97724" stroke-width="1"/>
  <!-- Дуги острых углов A и B -->
  <path d="M 38,90 A 18,18 0 0,0 37.4,85.3" fill="none" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Подписи вершин и точек -->
  <text x="8" y="95" font-size="13" font-style="italic">A</text>
  <text x="194" y="95" font-size="13" font-style="italic">B</text>
  <text x="177" y="41" font-size="13" font-style="italic">C</text>
  <text x="175" y="103" font-size="13" font-style="italic">H</text>
  <text x="131" y="103" font-size="13" font-style="italic">D</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 21

Сторона правильного треугольника равна $6\sqrt{3}$. Найдите радиус окружности, описанной около этого треугольника.

<!-- Пример 21 -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 155" width="160" height="155">
  <!-- Описанная окружность -->
  <circle cx="80" cy="80" r="60" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Правильный треугольник ABC -->
  <polygon points="80,20 28.04,110 131.96,110" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Радиус OA -->
  <line x1="80" y1="80" x2="80" y2="20" stroke="#d97724" stroke-width="1.2"/>
  <!-- Подписи вершин и центра -->
  <text x="76" y="14" font-size="13" font-style="italic">A</text>
  <text x="15" y="118" font-size="13" font-style="italic">B</text>
  <text x="135" y="118" font-size="13" font-style="italic">C</text>
  <text x="84" y="85" font-size="13" font-style="italic">O</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 22

В окружности с центром $O$ отрезки $AC$ и $BD$ — диаметры. Центральный угол $AOD$ равен $80°$. Найдите вписанный угол $ACB$. Ответ дайте в градусах.

<!-- Пример 22 -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 170 155" width="170" height="155">
  <!-- Окружность -->
  <circle cx="85" cy="78" r="58" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Диаметры AC и BD (угол AOD = 80°) -->
  <line x1="40.6" y1="40.7" x2="129.4" y2="115.3" stroke="black" stroke-width="1.2"/>
  <line x1="129.4" y1="40.7" x2="40.6" y2="115.3" stroke="black" stroke-width="1.2"/>
  <!-- Хорда BC для вписанного угла ACB -->
  <line x1="129.4" y1="40.7" x2="129.4" y2="115.3" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Дуга центрального угла AOD -->
  <path d="M 74.3,69 A 14,14 0 0,0 74.3,87" fill="none" stroke="#d97724" stroke-width="1.2"/>
  <!-- Дуга вписанного угла ACB -->
  <path d="M 117.1,105 A 16,16 0 0,1 129.4,99.3" fill="none" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Подписи точек -->
  <text x="27" y="39" font-size="13" font-style="italic">A</text>
  <text x="133" y="39" font-size="13" font-style="italic">B</text>
  <text x="133" y="123" font-size="13" font-style="italic">C</text>
  <text x="27" y="123" font-size="13" font-style="italic">D</text>
  <text x="81" y="95" font-size="13" font-style="italic">O</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 23

Два угла треугольника равны $54°$ и $68°$. Найдите тупой угол, который образуют высоты треугольника, выходящие из вершин этих углов. Ответ дайте в градусах.

<!-- Пример 23 -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 210 155" width="210" height="155">
  <!-- Остроугольный треугольник ABC (углы B = 54°, C = 68°, A = 58°) -->
  <polygon points="30,135 180,135 119.3,22.4" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Высота BH1 к стороне AC -->
  <line x1="30" y1="135" x2="147.6" y2="75" stroke="#d97724" stroke-width="1.2"/>
  <!-- Высота CH2 к стороне AB -->
  <line x1="180" y1="135" x2="77.2" y2="75.7" stroke="#d97724" stroke-width="1.2"/>
  <!-- Знаки прямых углов -->
  <polyline points="142.3,77.7 145,83 150.3,80.3" fill="none" stroke="#d97724" stroke-width="1"/>
  <polyline points="82.4,78.7 79.4,83.9 74.2,80.9" fill="none" stroke="#d97724" stroke-width="1"/>
  <!-- Дуги углов B и C -->
  <path d="M 46,135 A 16,16 0 0,0 39.4,122.1" fill="none" stroke="#1f77b4" stroke-width="1.2"/>
  <path d="M 174,122.1 A 14,14 0 0,0 166,135" fill="none" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Подписи вершин и точки пересечения высот -->
  <text x="115" y="16" font-size="13" font-style="italic">A</text>
  <text x="17" y="141" font-size="13" font-style="italic">B</text>
  <text x="184" y="141" font-size="13" font-style="italic">C</text>
  <text x="108" y="108" font-size="13" font-style="italic">H</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 24

Около окружности, радиус которой равен $4$, описан многоугольник, периметр которого равен $40$. Найдите его площадь.

<!-- Пример 24 -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 185 160" width="185" height="160">
  <!-- Описанный пятиугольник (все стороны касаются окружности) -->
  <polygon points="92,16 167,67 142,144 42,144 17,67" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Вписанная окружность -->
  <circle cx="92" cy="86.5" r="57" fill="none" stroke="#d97724" stroke-width="1.2"/>
  <!-- Радиус в точку касания -->
  <line x1="92" y1="92" x2="92" y2="144" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Знак прямого угла -->
  <polyline points="92,138 98,138 98,144" fill="none" stroke="#1f77b4" stroke-width="1"/>
  <!-- Подписи центра и радиуса -->
  <text x="88" y="86" font-size="13" font-style="italic">O</text>
  <text x="96" y="122" font-size="12" font-style="italic" fill="#1f77b4">r</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 25

Площадь параллелограмма $ABCD$ равна $180$. Точка $E$ — середина стороны $CD$. Найдите площадь треугольника $ADE$.

<!-- Пример 25 -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 220 125" width="220" height="125">
  <!-- Параллелограмм ABCD -->
  <polygon points="55,25 195,25 165,100 25,100" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Отрезок AE (E — середина CD) -->
  <line x1="55" y1="25" x2="180" y2="62.5" stroke="#d97724" stroke-width="1.2"/>
  <!-- Подписи вершин и середины стороны -->
  <text x="42" y="22" font-size="13" font-style="italic">A</text>
  <text x="199" y="22" font-size="13" font-style="italic">B</text>
  <text x="169" y="110" font-size="13" font-style="italic">C</text>
  <text x="12" y="110" font-size="13" font-style="italic">D</text>
  <text x="185" y="66" font-size="13" font-style="italic">E</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 26

Чему равен больший угол равнобедренной трапеции, если известно, что разность противолежащих углов равна $40°$? Ответ дайте в градусах.

<!-- Пример 26 -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 215 110" width="215" height="110">
  <!-- Равнобедренная трапеция ABCD (углы 70° и 110°) -->
  <polygon points="25,90 190,90 160,25 55,25" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Дуги противолежащих углов A и C -->
  <path d="M 41,90 A 16,16 0 0,0 31.7,75.5" fill="none" stroke="#1f77b4" stroke-width="1.2"/>
  <path d="M 146,25 A 14,14 0 0,0 165.9,37.7" fill="none" stroke="#d97724" stroke-width="1.2"/>
  <!-- Подписи вершин -->
  <text x="12" y="96" font-size="13" font-style="italic">A</text>
  <text x="43" y="21" font-size="13" font-style="italic">B</text>
  <text x="164" y="21" font-size="13" font-style="italic">C</text>
  <text x="194" y="96" font-size="13" font-style="italic">D</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 27

Через концы $A$ и $B$ дуги окружности с центром $O$ проведены касательные $AC$ и $BC$. Угол $CAB$ равен $25°$. Найдите угол $AOB$. Ответ дайте в градусах.

<!-- Пример 27 -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 205 160" width="205" height="160">
  <!-- Окружность -->
  <circle cx="75" cy="85" r="55" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Радиусы OA и OB (угол AOB = 50°) -->
  <line x1="75" y1="85" x2="124.8" y2="108.2" stroke="#d97724" stroke-width="1.2"/>
  <line x1="75" y1="85" x2="124.8" y2="61.8" stroke="#d97724" stroke-width="1.2"/>
  <!-- Хорда AB -->
  <line x1="124.8" y1="108.2" x2="124.8" y2="61.8" stroke="black" stroke-width="1.2"/>
  <!-- Касательные AC и BC (с продолжением за точки касания) -->
  <line x1="115.5" y1="128.2" x2="135.7" y2="85" stroke="#1f77b4" stroke-width="1.2"/>
  <line x1="115.5" y1="41.8" x2="135.7" y2="85" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Дуга угла CAB -->
  <path d="M 124.8,92.2 A 16,16 0 0,1 131.6,93.7" fill="none" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Подписи точек -->
  <text x="63" y="96" font-size="13" font-style="italic">O</text>
  <text x="129" y="60" font-size="13" font-style="italic">B</text>
  <text x="129" y="114" font-size="13" font-style="italic">A</text>
  <text x="140" y="89" font-size="13" font-style="italic">C</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 28

Найдите площадь треугольника, две стороны которого равны $16$ и $10$, а угол между ними равен $30°$.

<!-- Пример 28 -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 215 115" width="215" height="115">
  <!-- Треугольник ABC (стороны AB = 160 px, AC = 100 px, угол A = 30°) -->
  <polygon points="25,90 185,90 111.6,40" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Дуга угла A (30°) -->
  <path d="M 45,90 A 20,20 0 0,0 42.3,80" fill="none" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Подписи вершин -->
  <text x="12" y="96" font-size="13" font-style="italic">A</text>
  <text x="189" y="96" font-size="13" font-style="italic">B</text>
  <text x="108" y="34" font-size="13" font-style="italic">C</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 29

Угол между двумя соседними сторонами правильного многоугольника равен $150°$. Найдите число вершин многоугольника.

<!-- Пример 29 -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 160" width="160" height="160">
  <!-- Правильный 12-угольник (центр O(80, 80), радиус R = 60) -->
  <polygon points="80,20 110,28 132,50 140,80 132,110 110,132 80,140 50,132 28,110 20,80 28,50 50,28" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Дуга внутреннего угла 150° -->
  <path d="M 65.5,23.9 A 15,15 0 0,0 94.5,23.9" fill="none" stroke="#1f77b4" stroke-width="1.2"/>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 30

Стороны параллелограмма равны $18$ и $15$. Высота, опущенная на меньшую из этих сторон, равна $20$. Найдите высоту, опущенную на большую сторону параллелограмма.

<!-- Пример 30 -->
<!-- Пример 30 -->
<svg xmlns="http://w3.org" viewBox="0 0 240 140" width="240" height="140">
  <!-- Параллелограмм ABCD (стороны AD = 126 px, CD = 105 px; угол D тупой) -->
  <polygon points="30,115 156,115 219,31 93,31" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Высота BH к большей стороне AD -->
  <line x1="93" y1="31" x2="93" y2="115" stroke="#d97724" stroke-width="1.2"/>
  <!-- Высота BK к меньшей стороне CD (строго перпендикулярна CD, точка K лежит на отрезке CD) -->
  <line x1="93" y1="31" x2="173.64" y2="91.48" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Знаки прямых углов -->
  <polyline points="93,109 99,109 99,115" fill="none" stroke="#d97724" stroke-width="1"/>
  <polyline points="168.84,87.88 172.44,83.08 177.24,86.68" fill="none" stroke="#1f77b4" stroke-width="1"/>
  <!-- Подписи вершин и оснований высот -->
  <text x="17" y="121" font-size="13" font-style="italic">A</text>
  <text x="81" y="27" font-size="13" font-style="italic">B</text>
  <text x="223" y="27" font-size="13" font-style="italic">C</text>
  <text x="159" y="121" font-size="13" font-style="italic">D</text>
  <text x="89" y="129" font-size="13" font-style="italic">H</text>
  <text x="178" y="96" font-size="13" font-style="italic">K</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 31

В треугольнике $ABC$ угол $C$ равен $90°$, $BC=10$, $\mathrm{tg}\, A = \dfrac{5}{12}$. Найдите $AC$.

<!-- Пример 31 -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 190 120" width="190" height="120">
  <!-- Прямоугольный треугольник ABC (катеты AC = 120 px, BC = 50 px) -->
  <polygon points="35,95 155,95 35,45" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Знак прямого угла -->
  <polyline points="35,88 42,88 42,95" fill="none" stroke="black" stroke-width="1"/>
  <!-- Дуга угла A -->
  <path d="M 35,63 A 18,18 0 0,0 51.6,51.9" fill="none" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Подписи вершин -->
  <text x="22" y="102" font-size="13" font-style="italic">C</text>
  <text x="159" y="102" font-size="13" font-style="italic">B</text>
  <text x="22" y="42" font-size="13" font-style="italic">A</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 32

Угол между двумя соседними сторонами правильного многоугольника, вписанного в окружность, равен $160°$. Найдите число вершин многоугольника.

<!-- Пример 32 -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 160" width="160" height="160">
  <!-- Описанная окружность -->
  <circle cx="80" cy="80" r="60" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Правильный 18-угольник -->
  <polygon points="80,20 100.5,23.6 118.6,34 132,50 139.1,69.6 139.1,90.4 132,110 118.6,126 100.5,136.4 80,140 59.5,136.4 41.4,126 28,110 20.9,90.4 20.9,69.6 28,50 41.4,34 59.5,23.6" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Дуга внутреннего угла 160° -->
  <path d="M 65.2,22.6 A 15,15 0 0,0 94.8,22.6" fill="none" stroke="#1f77b4" stroke-width="1.2"/>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 33

В четырёхугольник $ABCD$ вписана окружность, $AB = 15$, $CD = 35$. Найдите периметр четырёхугольника $ABCD$.

<svg xmlns="http://w3.org" viewBox="0 0 210 155" width="210" height="155">
  <!-- Описанная трапеция ABCD (все 4 стороны строго касаются окружности) -->
  <polygon points="71.3,28 144.1,28 169.0,128 30.9,128" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Вписанная окружность (центр O(105, 78), радиус r = 50) -->
  <circle cx="105" cy="78" r="50" fill="none" stroke="#d97724" stroke-width="1.2"/>
  <!-- Подписи вершин -->
  <text x="58" y="24" font-size="13" font-style="italic">A</text>
  <text x="148" y="24" font-size="13" font-style="italic">B</text>
  <text x="173" y="135" font-size="13" font-style="italic">C</text>
  <text x="17" y="135" font-size="13" font-style="italic">D</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 34

В треугольнике $ABC$ $AC = BC$. Внешний угол при вершине $B$ равен $125°$. Найдите угол $C$. Ответ дайте в градусах.

<!-- Пример 34 -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 215 135" width="215" height="135">
  <!-- Равнобедренный треугольник ABC (AC = BC, углы при основании 55°, угол C = 70°) -->
  <polygon points="185,105 75,105 130,26.5" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Продолжение стороны AB за вершину B -->
  <line x1="75" y1="105" x2="25" y2="105" stroke="black" stroke-width="1.2" stroke-dasharray="3,2"/>
  <!-- Дуга внешнего угла при вершине B (125°) -->
  <path d="M 59,105 A 16,16 0 0,1 84.2,91.9" fill="none" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Подписи вершин -->
  <text x="189" y="111" font-size="13" font-style="italic">A</text>
  <text x="71" y="120" font-size="13" font-style="italic">B</text>
  <text x="126" y="20" font-size="13" font-style="italic">C</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 35

Основания прямоугольной трапеции равны $10$ и $6$. Её площадь равна $32$. Найдите острый угол этой трапеции. Ответ дайте в градусах.

<svg xmlns="http://w3.org" viewBox="0 0 205 110" width="205" height="110">
  <!-- Прямоугольная трапеция ABCD (масштаб 1 ед. = 15 px; основания 10 и 6, высота 4) -->
  <polygon points="30,85 180,85 120,25 30,25" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Знаки прямых углов -->
  <polyline points="30,79 36,79 36,85" fill="none" stroke="black" stroke-width="1"/>
  <polyline points="30,31 36,31 36,25" fill="none" stroke="black" stroke-width="1"/>
  <!-- Высота CH -->
  <line x1="120" y1="25" x2="120" y2="85" stroke="#d97724" stroke-width="1.2"/>
  <polyline points="120,79 126,79 126,85" fill="none" stroke="#d97724" stroke-width="1"/>
  <!-- Дуга острого угла D (45°, sweep-flag = 1 для обхода по часовой стрелке от AD к CD) -->
  <path d="M 164,85 A 16,16 0 0,1 168.7,73.7" fill="none" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Подписи вершин и основания высоты -->
  <text x="17" y="91" font-size="13" font-style="italic">A</text>
  <text x="17" y="22" font-size="13" font-style="italic">B</text>
  <text x="123" y="22" font-size="13" font-style="italic">C</text>
  <text x="184" y="91" font-size="13" font-style="italic">D</text>
  <text x="116" y="99" font-size="13" font-style="italic">H</text>
</svg>


---

# ЕГЭ профильная математика, задание 1, пример 36

Найдите хорду, на которую опирается угол $150°$, вписанный в окружность радиуса $4$.

<!-- Пример 36 -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 155" width="160" height="155">
  <!-- Окружность (центр O(80, 78), радиус R = 58) -->
  <circle cx="80" cy="78" r="58" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Хорда AB (стягивает дугу 60°, AB = R) -->
  <line x1="51" y1="27.8" x2="109" y2="27.8" stroke="#d97724" stroke-width="1.2"/>
  <!-- Стороны вписанного тупого угла ACB (150°) -->
  <line x1="51" y1="27.8" x2="80" y2="20" stroke="black" stroke-width="1.2"/>
  <line x1="109" y1="27.8" x2="80" y2="20" stroke="black" stroke-width="1.2"/>
  <!-- Подписи точек -->
  <text x="38" y="28" font-size="13" font-style="italic">A</text>
  <text x="113" y="28" font-size="13" font-style="italic">B</text>
  <text x="76" y="14" font-size="13" font-style="italic">C</text>
  <text x="76" y="83" font-size="13" font-style="italic">O</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 37

Радиус окружности, описанной около правильного треугольника, равен $6$. Найдите высоту этого треугольника.

<!-- Пример 37 -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 155" width="160" height="155">
  <!-- Описанная окружность (центр O(80, 80), радиус R = 60) -->
  <circle cx="80" cy="80" r="60" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Правильный треугольник ABC -->
  <polygon points="80,20 28.04,110 131.96,110" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Высота AH (проходит через центр O) -->
  <line x1="80" y1="20" x2="80" y2="110" stroke="#d97724" stroke-width="1.2"/>
  <!-- Знак прямого угла -->
  <polyline points="80,104 86,104 86,110" fill="none" stroke="#d97724" stroke-width="1"/>
  <!-- Подписи вершин, центра и основания высоты -->
  <text x="76" y="14" font-size="13" font-style="italic">A</text>
  <text x="15" y="118" font-size="13" font-style="italic">B</text>
  <text x="135" y="118" font-size="13" font-style="italic">C</text>
  <text x="84" y="83" font-size="13" font-style="italic">O</text>
  <text x="76" y="124" font-size="13" font-style="italic">H</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 38

Меньшее основание равнобедренной трапеции равно $4$. Высота трапеции равна $8$. Тангенс острого угла равен $2$. Найдите большее основание.

<!-- Пример 38 -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 215 135" width="215" height="135">
  <!-- Равнобедренная трапеция ABCD (масштаб 1 ед. = 12 px; основания 12 и 4, высота 8) -->
  <polygon points="35,115 179,115 131,19 83,19" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Высота BH -->
  <line x1="83" y1="19" x2="83" y2="115" stroke="#d97724" stroke-width="1.2"/>
  <!-- Знак прямого угла -->
  <polyline points="83,109 89,109 89,115" fill="none" stroke="#d97724" stroke-width="1"/>
  <!-- Дуга острого угла A -->
  <path d="M 51,115 A 16,16 0 0,0 42.2,100.7" fill="none" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Подписи вершин и основания высоты -->
  <text x="22" y="121" font-size="13" font-style="italic">A</text>
  <text x="77" y="14" font-size="13" font-style="italic">B</text>
  <text x="133" y="14" font-size="13" font-style="italic">C</text>
  <text x="183" y="121" font-size="13" font-style="italic">D</text>
  <text x="79" y="129" font-size="13" font-style="italic">H</text>
</svg>


---

# ЕГЭ профильная математика, задание 1, пример 39

Острый угол $B$ прямоугольного треугольника $ABC$ равен $53°$. Найдите угол между высотой $CH$ и биссектрисой $CD$, проведёнными из вершины прямого угла. Ответ дайте в градусах.

<!-- Пример 39 -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 215 125" width="215" height="125">
  <!-- Прямоугольный треугольник ABC (угол B = 53°, угол A = 37°, гипотенуза AB = 170 px) -->
  <polygon points="20,100 190,100 128.6,18.5" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Высота CH -->
  <line x1="128.6" y1="18.5" x2="128.6" y2="100" stroke="#d97724" stroke-width="1.2"/>
  <!-- Биссектриса CD -->
  <line x1="128.6" y1="18.5" x2="116.5" y2="100" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Знаки прямых углов при C и H -->
  <polyline points="123.8,22.1 127.4,26.9 132.2,23.3" fill="none" stroke="black" stroke-width="1"/>
  <polyline points="128.6,94 122.6,94 122.6,100" fill="none" stroke="#d97724" stroke-width="1"/>
  <!-- Дуга угла B (53°) -->
  <path d="M 180.4,87.2 A 16,16 0 0,0 174,100" fill="none" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Подписи вершин и точек -->
  <text x="8" y="105" font-size="13" font-style="italic">A</text>
  <text x="194" y="105" font-size="13" font-style="italic">B</text>
  <text x="125" y="13" font-size="13" font-style="italic">C</text>
  <text x="125" y="113" font-size="13" font-style="italic">H</text>
  <text x="110" y="113" font-size="13" font-style="italic">D</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 40

Площадь параллелограмма $ABCD$ равна $180$. Точка $E$ — середина стороны $AD$. Найдите площадь трапеции $BCDE$.

<!-- Пример 40 -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 220 125" width="220" height="125">
  <!-- Параллелограмм ABCD -->
  <polygon points="55,25 195,25 165,100 25,100" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Отрезок BE (E — середина AD) -->
  <line x1="195" y1="25" x2="40" y2="62.5" stroke="#d97724" stroke-width="1.2"/>
  <!-- Подписи вершин и середины стороны -->
  <text x="42" y="22" font-size="13" font-style="italic">A</text>
  <text x="199" y="22" font-size="13" font-style="italic">B</text>
  <text x="169" y="110" font-size="13" font-style="italic">C</text>
  <text x="12" y="110" font-size="13" font-style="italic">D</text>
  <text x="27" y="66" font-size="13" font-style="italic">E</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 41

У треугольника со сторонами $9$ и $12$ проведены высоты к этим сторонам. Высота, проведённая к первой стороне, равна $16$. Найдите длину высоты, проведенной ко второй стороне.


<!-- Пример 41 -->
<svg xmlns="http://w3.org" viewBox="0 0 215 150" width="215" height="150">
  <!-- Остроугольный треугольник ABC -->
  <polygon points="30,125 185,125 95,25" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Высота CH к стороне AB -->
  <line x1="95" y1="25" x2="95" y2="125" stroke="#d97724" stroke-width="1.2"/>
  <!-- Высота BK к стороне AC -->
  <line x1="185" y1="125" x2="76.04" y2="54.17" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Знаки прямых углов при H и K -->
  <polyline points="95,119 101,119 101,125" fill="none" stroke="#d97724" stroke-width="1"/>
  <polyline points="79.31,49.14 84.34,52.41 81.07,57.44" fill="none" stroke="#1f77b4" stroke-width="1"/>
  <!-- Подписи вершин и оснований высот -->
  <text x="17" y="131" font-size="13" font-style="italic">A</text>
  <text x="189" y="131" font-size="13" font-style="italic">B</text>
  <text x="91" y="19" font-size="13" font-style="italic">C</text>
  <text x="91" y="139" font-size="13" font-style="italic">H</text>
  <text x="63" y="53" font-size="13" font-style="italic">K</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 42

В треугольнике $ABC$ угол $A$ равен $42°$, $AC = BC$. Найдите угол $C$. Ответ дайте в градусах.

<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 210 115" width="210" height="115">
  <!-- Равнобедренный треугольник ABC (AC = BC, углы A и B по 42°, угол C = 96°) -->
  <polygon points="25,95 185,95 105,23" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Дуга угла A (42°) -->
  <path d="M 43,95 A 18,18 0 0,0 38.4,83" fill="none" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Подписи вершин -->
  <text x="12" y="101" font-size="13" font-style="italic">A</text>
  <text x="189" y="101" font-size="13" font-style="italic">B</text>
  <text x="101" y="17" font-size="13" font-style="italic">C</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 43

Касательные $CA$ и $CB$ к окружности образуют угол $ACB$, равный $28°$. Найдите величину меньшей дуги $AB$, стягиваемой точками касания. Ответ дайте в градусах.

<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 230 150" width="230" height="150">
  <!-- Окружность (центр O(55, 75), радиус R = 38) -->
  <circle cx="55" cy="75" r="38" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Меньшая дуга AB (152°) -->
  <path d="M 64.2,111.9 A 38,38 0 0,0 64.2,38.1" fill="none" stroke="#d97724" stroke-width="1.6"/>
  <!-- Касательные CA и CB (с продолжением за точки касания, угол ACB = 28°) -->
  <line x1="46.5" y1="116.3" x2="212.1" y2="75" stroke="#1f77b4" stroke-width="1.2"/>
  <line x1="46.5" y1="33.7" x2="212.1" y2="75" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Дуга угла ACB (28°) -->
  <path d="M 188.8,69.2 A 24,24 0 0,0 188.8,80.8" fill="none" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Подписи точек -->
  <text x="50" y="79" font-size="13" font-style="italic">O</text>
  <text x="61" y="125" font-size="13" font-style="italic">A</text>
  <text x="61" y="32" font-size="13" font-style="italic">B</text>
  <text x="216" y="79" font-size="13" font-style="italic">C</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 44

Найдите центральный угол $AOB$, если он на $20°$ больше вписанного угла $ACB$, опирающегося на ту же дугу. Ответ дайте в градусах.

<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 165 155" width="165" height="155">
  <!-- Окружность (центр O(80, 80), радиус R = 58) -->
  <circle cx="80" cy="80" r="58" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Радиусы OA и OB (центральный угол AOB = 40°) -->
  <line x1="80" y1="80" x2="60.2" y2="25.5" stroke="#d97724" stroke-width="1.2"/>
  <line x1="80" y1="80" x2="99.8" y2="25.5" stroke="#d97724" stroke-width="1.2"/>
  <!-- Стороны вписанного угла ACB (20°) -->
  <line x1="46.7" y1="127.5" x2="60.2" y2="25.5" stroke="#1f77b4" stroke-width="1.2"/>
  <line x1="46.7" y1="127.5" x2="99.8" y2="25.5" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Дуги центрального и вписанного углов -->
  <path d="M 74.5,65 A 16,16 0 0,1 85.5,65" fill="none" stroke="#d97724" stroke-width="1.2"/>
  <path d="M 49.6,105.7 A 22,22 0 0,1 56.8,108" fill="none" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Подписи точек -->
  <text x="48" y="23" font-size="13" font-style="italic">A</text>
  <text x="103" y="23" font-size="13" font-style="italic">B</text>
  <text x="35" y="137" font-size="13" font-style="italic">C</text>
  <text x="76" y="95" font-size="13" font-style="italic">O</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 45

Периметр четырехугольника, описанного около окружности, равен $32$, две его стороны равны $7$ и $8$. Найдите большую из оставшихся сторон.

<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 210 155" width="210" height="155">
  <!-- Описанный четырёхугольник ABCD (все 4 стороны строго касаются окружности) -->
  <polygon points="36.2,28 169.0,28 144.1,128 68.7,128" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Вписанная окружность (центр O(105, 78), радиус r = 50) -->
  <circle cx="105" cy="78" r="50" fill="none" stroke="#d97724" stroke-width="1.2"/>
  <!-- Подписи вершин -->
  <text x="23" y="24" font-size="13" font-style="italic">A</text>
  <text x="173" y="24" font-size="13" font-style="italic">B</text>
  <text x="148" y="135" font-size="13" font-style="italic">C</text>
  <text x="56" y="135" font-size="13" font-style="italic">D</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 46

В треугольнике $ABC$ угол $C$ равен $90°$, высота $CH$ равна $6$, $AH = 4$. Найдите $AB$.

<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 215 130" width="215" height="130">
  <!-- Прямоугольный треугольник ABC (масштаб 1 ед. = 13 px; AH = 4, HB = 9, CH = 6) -->
  <polygon points="20,105 189,105 72,27" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Высота CH -->
  <line x1="72" y1="27" x2="72" y2="105" stroke="#d97724" stroke-width="1.2"/>
  <!-- Знаки прямых углов при C и H -->
  <polyline points="68.7,32 73.7,35.3 77,30.3" fill="none" stroke="black" stroke-width="1"/>
  <polyline points="72,99 78,99 78,105" fill="none" stroke="#d97724" stroke-width="1"/>
  <!-- Подписи вершин и основания высоты -->
  <text x="8" y="111" font-size="13" font-style="italic">A</text>
  <text x="193" y="111" font-size="13" font-style="italic">B</text>
  <text x="68" y="21" font-size="13" font-style="italic">C</text>
  <text x="68" y="119" font-size="13" font-style="italic">H</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 47

В треугольнике $ABC$ $AC = BC$, $AB = 10$. Высота $CH$, проведённая к основанию, равна $12$. Найдите $AC$.

<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 165" width="200" height="165">
  <!-- Равнобедренный треугольник ABC (масштаб 1 ед. = 10 px; AB = 10, CH = 12, AC = BC = 13) -->
  <polygon points="50,145 150,145 100,25" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Высота CH -->
  <line x1="100" y1="25" x2="100" y2="145" stroke="#d97724" stroke-width="1.2"/>
  <!-- Знак прямого угла -->
  <polyline points="100,139 106,139 106,145" fill="none" stroke="#d97724" stroke-width="1"/>
  <!-- Подписи вершин и основания высоты -->
  <text x="37" y="151" font-size="13" font-style="italic">A</text>
  <text x="154" y="151" font-size="13" font-style="italic">B</text>
  <text x="96" y="19" font-size="13" font-style="italic">C</text>
  <text x="96" y="159" font-size="13" font-style="italic">H</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 48

В треугольнике $ABC$ сторона $AB$ равна $6\sqrt{3}$, угол $C$ равен $120°$. Найдите радиус описанной около этого треугольника окружности.

<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 165 155" width="165" height="155">
  <!-- Описанная окружность (центр O(80, 78), радиус R = 58) -->
  <circle cx="80" cy="78" r="58" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Тупоугольный треугольник ABC (угол C = 120°, хорда AB стягивает дугу 120°) -->
  <polygon points="29.8,49 130.2,49 80,20" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Дуга тупого угла C (120°) -->
  <path d="M 67.9,27 A 14,14 0 0,0 92.1,27" fill="none" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Подписи вершин и центра -->
  <text x="17" y="51" font-size="13" font-style="italic">A</text>
  <text x="134" y="51" font-size="13" font-style="italic">B</text>
  <text x="76" y="14" font-size="13" font-style="italic">C</text>
  <text x="76" y="83" font-size="13" font-style="italic">O</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 49

Острый угол ромба равен $30°$. Радиус вписанной в этот ромб окружности равен $6$. Найдите сторону ромба.

<svg xmlns="http://w3.org" viewBox="0 0 250 110" width="250" height="110">
  <!-- Ромб ABCD (острый угол A = 30°, высота h = 2r = 64 px, сторона a = 128 px; смещение по x = 128 * cos 30° = 110.85 px) -->
  <polygon points="15,88 143,88 253.85,24 125.85,24" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Вписанная окружность (центр O(134.43, 56), радиус r = 32 px; все 4 стороны касаются окружности) -->
  <circle cx="134.43" cy="56" r="32" fill="none" stroke="#d97724" stroke-width="1.2"/>
  <!-- Дуга острого угла A (30°, от луча AB (125.85, 24) к лучу AD (143, 88)) -->
  <path d="M 35.78,76 A 24,24 0 0,1 39,88" fill="none" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Подписи вершин, центра и радиуса -->
  <text x="3" y="94" font-size="13" font-style="italic">A</text>
  <text x="114" y="20" font-size="13" font-style="italic">B</text>
  <text x="257" y="20" font-size="13" font-style="italic">C</text>
  <text x="147" y="94" font-size="13" font-style="italic">D</text>
  <text x="130" y="50" font-size="13" font-style="italic">O</text>
</svg>

---

# ЕГЭ профильная математика, задание 1, пример 50

Найдите площадь ромба, если его диагонали равны $8$ и $14$.

<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 210 130" width="210" height="130">
  <!-- Ромб ABCD (диагонали d1 = 168 px и d2 = 96 px, пропорция 14:8) -->
  <polygon points="21,65 105,17 189,65 105,113" fill="none" stroke="black" stroke-width="1.2"/>
  <!-- Диагонали AC и BD -->
  <line x1="21" y1="65" x2="189" y2="65" stroke="#d97724" stroke-width="1.2"/>
  <line x1="105" y1="17" x2="105" y2="113" stroke="#1f77b4" stroke-width="1.2"/>
  <!-- Подписи вершин -->
  <text x="8" y="69" font-size="13" font-style="italic">A</text>
  <text x="101" y="12" font-size="13" font-style="italic">B</text>
  <text x="193" y="69" font-size="13" font-style="italic">C</text>
  <text x="101" y="125" font-size="13" font-style="italic">D</text>
</svg>
