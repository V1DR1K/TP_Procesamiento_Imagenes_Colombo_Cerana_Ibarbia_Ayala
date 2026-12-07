# Trabajo práctico 2

## Informe parcial: problemas 1 y 2.a

**Universidad Nacional de Rosario**  
Facultad de Ciencias Exactas, Ingeniería y Agrimensura  
Tecnicatura Universitaria en Inteligencia Artificial  
Procesamiento de Imágenes I · 2026

**Grupo 10:** Tomas Colombo, Franco Cerana, Juan manuel Ayala y Manuel Ibarbia.

## Alcance

Se presenta la resolución completa del problema 1: la segmentación automática de las monedas y los dados de la imagen provista (punto 1.a), la clasificación y el conteo de las monedas (punto 1.b) y la determinación del valor de la cara superior de cada dado (punto 1.c). Del problema de patentes se presenta la detección y segmentación automática de la placa (punto 2.a); la segmentación de los caracteres (punto 2.b) queda pendiente.

## Problema y dificultades

El fondo presenta un gradiente de iluminación. Las monedas tienen intensidades y texturas variadas, algunas próximas a las del fondo; los dados contienen puntos oscuros y caras laterales con sombras. Un único umbral global de intensidad no representa bien toda la escena. Se priorizaron los bordes y el tamaño de las regiones en la escala de trabajo.

![Imagen de entrada redimensionada](Assets/resultados/ejercicio_1a/01_original.png)

*Figura 1. Imagen de entrada redimensionada para procesar.*

## Procedimiento

### 1. Preparación

Se reduce la imagen de 3871 × 2681 a 1200 × 831 píxeles con interpolación lineal, se convierte a grises y se aplica un filtro gaussiano de 5 × 5 para reducir ruido fino.

![Escala de grises suavizada](Assets/resultados/ejercicio_1a/02_grises_suavizada.png)

*Figura 2. Escala de grises suavizada.*

### 2. Detección de bordes

Canny utiliza umbrales 40 y 100. El resultado conserva también detalles internos, reflejos y textura; por sí solo no constituye una máscara de objetos.

![Bordes obtenidos mediante Canny](Assets/resultados/ejercicio_1a/03_bordes_canny.png)

*Figura 3. Bordes obtenidos mediante Canny.*

### 3. Cierre morfológico y selección

Se aplica dos veces un cierre con elemento elíptico de 7 × 7 para conectar discontinuidades cercanas. Se recuperan contornos externos y se seleccionan aquellos con área entre 2000 y 15000 píxeles cuadrados, en la escala de 1200 píxeles de ancho.

![Bordes tras el cierre morfológico](Assets/resultados/ejercicio_1a/04_cierre_morfologico.png)

*Figura 4. Bordes tras el cierre morfológico.*

### 4. Máscara

Se rellena la envolvente convexa de cada contorno seleccionado. Esto completa partes faltantes, pero puede incluir fondo o perder zonas con bordes débiles; la máscara es una aproximación, no una segmentación exacta a nivel de píxel.

![Máscara binaria](Assets/resultados/ejercicio_1a/05_mascara.png)

*Figura 5. Máscara binaria de las regiones seleccionadas.*

### Resultados del punto 1.a

![Regiones segmentadas y numeradas](Assets/resultados/ejercicio_1a/06_regiones.png)

*Figura 6. Regiones segmentadas y numeradas sobre la entrada.*

En la imagen suministrada se obtuvieron **19 regiones**; la inspección visual identifica 17 monedas y 2 dados. El número de región es solo un identificador y no representa una clasificación. Los objetos están separados en esta escena, lo que facilita el filtrado de contornos.

La envolvente recupera contornos incompletos, aunque en particular la moneda oscura inferior y un lateral del dado derecho presentan diferencias visibles respecto del borde real. No se calculó una métrica de precisión por píxel ni se dispone de una máscara de referencia. Los parámetros se ajustaron a esta imagen y no se validaron en otras condiciones de iluminación, escala u objetos superpuestos.

## Punto 1.b: clasificación y conteo de monedas

El script `ejercicio_1/clasificacion_1bc.py` parte de los contornos que entrega la función `segmentar()` del punto 1.a, sin modificarla, y trabaja en la misma escala de 1200 píxeles de ancho. Como en el punto 1.a, cada etapa se guarda como imagen PNG en `Assets/resultados/ejercicio_1bc/` y los valores intermedios se informan por consola.

### 1. Descriptores de cada región

Para cada contorno se calculan el área (`cv2.contourArea`) y el perímetro (`cv2.arcLength`), y a partir de ellos el factor de forma:

**Fp = Área / Perímetro²**

Este descriptor no depende del tamaño del objeto. Para un círculo vale 1/(4π) ≈ 0.0796 y para un cuadrado 1/16 = 0.0625.

### 2. Separación entre monedas y dados

Las 17 monedas presentan valores de Fp entre 0.078 y 0.079, muy próximos al del círculo. Los dos dados quedan en 0.068 y 0.072: algo más que un cuadrado ideal, porque la envolvente convexa del punto 1.a incluye parte de las caras laterales. Se fija un umbral de 0.075, que deja un margen amplio entre ambos grupos.

![Factor de forma de cada región](Assets/resultados/ejercicio_1bc/01_factor_forma.png)

*Figura 7. Factor de forma de cada región y umbral utilizado para separar monedas (círculos) de dados (cuadrados).*

El resultado de esta separación sobre la imagen se muestra en la figura 8: las 19 regiones del punto 1.a quedan divididas en 17 monedas y 2 dados, cada una con su factor de forma.

![Separación entre monedas y dados](Assets/resultados/ejercicio_1bc/02_monedas_y_dados.png)

*Figura 8. Regiones separadas por factor de forma: monedas (magenta) y dados (amarillo).*

### 3. Clasificación por área con K-means

Las monedas presentan tres tamaños, que se corresponden con los tres tipos presentes en la imagen. Para no fijar umbrales de área a mano, se agrupan las áreas de las 17 monedas con K-means (`cv2.kmeans`, K = 3, 10 inicializaciones aleatorias con semilla fija para que el resultado sea reproducible), el algoritmo de clasificación no supervisada visto en la unidad 5. Los centros obtenidos se ordenan de menor a mayor y a cada cluster se le asigna el tipo de moneda correspondiente:

| Tipo | Centro del cluster (píxeles²) | Rango de áreas (píxeles²) |
|---|---|---|
| 10 centavos | 6134 | 5900 – 6300 |
| 1 peso | 8880 | 8500 – 9200 |
| 50 centavos | 10368 | 10250 – 10450 |

Los grupos están bien separados, por lo que el resultado es el mismo en todas las ejecuciones aunque los centros iniciales sean aleatorios. El área no puede usarse antes de separar los dados, porque estos (7055 y 7818 píxeles²) se asignarían a los clusters de 10 centavos y de 1 peso, respectivamente; por eso el factor de forma se aplica primero.

![Áreas de las monedas agrupadas con K-means](Assets/resultados/ejercicio_1bc/03_areas_monedas.png)

*Figura 9. Área de cada moneda, coloreada según el cluster asignado por K-means. Las líneas punteadas indican los centros de los clusters.*

### 4. Resultados del punto 1.b

![Clasificación de monedas](Assets/resultados/ejercicio_1bc/04_clasificacion_monedas.png)

*Figura 10. Monedas clasificadas por tipo (azul: 10 centavos; rojo: 1 peso; verde: 50 centavos) y dados (amarillo).*

| Tipo | Cantidad |
|---|---|
| 10 centavos | 9 |
| 1 peso | 5 |
| 50 centavos | 3 |
| **Total** | **17** |

## Punto 1.c: valor de la cara superior de los dados

Se procesa cada dado por separado, en cuatro etapas.

### 1. Recorte

Se dibuja el contorno del dado relleno como máscara y se le aplica una erosión con un elemento elíptico de 5 × 5, para descartar el borde de contacto con el fondo. Luego se recorta el rectángulo envolvente sobre la imagen en escala de grises.

### 2. Umbralado

Los puntos del dado son oscuros sobre una superficie blanca, por lo que se umbraliza con el método de Otsu en modo invertido (puntos en 255) y se intersecta el resultado con la máscara. Los umbrales obtenidos fueron 125 y 134.

### 3. Componentes conectadas

Se etiquetan los objetos con `cv2.connectedComponentsWithStats` (conectividad 8). Además de los puntos de la cara superior aparecen otros objetos: los puntos de las caras laterales, que por la perspectiva se ven como elipses alargadas y más pequeñas, y en el segundo dado una zona de sombra de la cara lateral.

### 4. Selección de los puntos de la cara superior

Se conservan solo los objetos que cumplen dos condiciones:

- área entre 150 y 400 píxeles² (los puntos de la cara superior miden entre 180 y 210; los laterales, entre 60 y 67);
- factor de forma mayor que 0.06 (los puntos superiores dan entre 0.067 y 0.073; los laterales, entre 0.034 y 0.045, y la sombra, 0.018).

El valor del dado es la cantidad de objetos que superan ambos filtros.

![Procesamiento del dado 1](Assets/resultados/ejercicio_1bc/05_dado_1.png)

*Figura 11. Dado 1: recorte, umbral de Otsu, componentes conectadas (9 objetos) y puntos de la cara superior detectados (5). Se descartan los tres puntos alargados de la cara lateral.*

![Procesamiento del dado 2](Assets/resultados/ejercicio_1bc/06_dado_2.png)

*Figura 12. Dado 2: el objeto grande de la izquierda corresponde a la sombra de la cara lateral y se descarta por área y por factor de forma; quedan 3 puntos.*

### 5. Resultados del punto 1.c

| Dado | Valor de la cara superior |
|---|---|
| 1 | 5 |
| 2 | 3 |
| **Suma** | **8** |

![Resultado final del problema 1](Assets/resultados/ejercicio_1bc/07_resultado_final.png)

*Figura 13. Resultado final del problema 1: monedas clasificadas y valor de cada dado.*

## Conclusiones del problema 1

El factor de forma es suficiente para distinguir monedas de dados porque solo depende de la geometría y no del tamaño ni del color; la diferencia entre ambos grupos es clara en esta imagen. Una vez separadas, las monedas se clasifican correctamente agrupando sus áreas con K-means, ya que los tres tipos tienen diámetros distintos y todas están a la misma distancia de la cámara. Para los dados, la combinación de umbralado de Otsu, componentes conectadas y los filtros de área y factor de forma permite descartar los puntos de las caras laterales y las sombras, y obtener el valor correcto de ambos.

La clasificación con K-means evita fijar umbrales de área: si cambian la distancia de la cámara o la resolución, los clusters se reubican solos, siempre que haya monedas de los tres tipos en la imagen. El umbral del factor de forma no depende de la escala, pero los filtros de área de los puntos de los dados, igual que los del punto 1.a, se ajustaron a esta imagen. Si hubiera monedas de igual tamaño y distinto valor, sería necesario agregar un descriptor de color (por ejemplo, el tono en HSV).

## Punto 2.a: detección y segmentación de la placa patente

El script `ejercicio_2/deteccion_2a.py` procesa las doce imágenes `img01.png` a `img12.png` (640 × 360 píxeles). Para cada una guarda en `Assets/resultados/ejercicio_2a/` una figura con todas las etapas y el recorte de la placa, e informa por consola los descriptores de cada candidato.

### Problema y dificultades

Todas las patentes son del formato con fondo negro, caracteres blancos y marco claro. Ocupan una parte pequeña de la imagen (entre 43 y 100 píxeles de ancho), algunas están inclinadas por la perspectiva y una (img12) está en sombra. La escena contiene muchas otras estructuras claras y con bordes marcados: parrillas, cromados, ópticas, logos y adoquines. Por eso la placa no se busca en un solo paso: primero se generan regiones candidatas y después se valida cada una con descriptores.

### 1. Realce de detalles claros: top-hat y umbral

Se aplica a la imagen en grises una transformación top-hat con un elemento rectangular de 9 × 9: la imagen menos su apertura. El resultado conserva los detalles claros más chicos que el elemento, como los caracteres (trazos de 2 a 3 píxeles) y el marco de la placa, y elimina las zonas claras extensas, como la carrocería. Sobre el top-hat se aplica un umbral global con el método de Otsu.
### 2. Formación de las regiones candidatas

Los caracteres y el marco quedan como trazos separados. Se los une en un bloque con tres operaciones morfológicas de la unidad 6:

- **Clausura 7 × 3** (página 17): une caracteres vecinos separados por pocos píxeles.
- **Rellenado de huecos por reconstrucción** (página 29): el marcador vale 255 − f en el borde de la imagen y 0 en el resto; g = [R_fc(fm)]^c completa el interior de la placa.
- **Apertura 11 × 7** (página 16): elimina las estructuras más finas que el elemento, como cromados, bordes del paragolpes y reflejos, y conserva los bloques compactos.

Cada región resultante cuyo rectángulo base tiene un área entre 400 y 8000 píxeles² es un candidato. En las doce imágenes se obtienen entre 1 y 11 candidatos (75 en total).

![Etapas de la detección en img05](Assets/resultados/ejercicio_2a/img05_etapas.png)

*Figura 14. Etapas de la detección en img05: top-hat, umbral, clausura, rellenado, apertura, candidatos (rojo: rechazados; verde: aceptado) y placa segmentada.*

### 3. Validación de los candidatos

Se descartan los candidatos que no cumplen alguna de estas tres condiciones:

| Descriptor | Definición | Condición | Justificación |
|---|---|---|---|
| Alargamiento | Ancho / alto del rectángulo base | Entre 1.4 y 3.0 | La placa mide 294 × 129 mm (2.3); se toleran perspectiva y marco |
| μ0 | Media de la clase oscura de Otsu en el interior del candidato | ≤ 63 | El fondo de la placa es negro |
| Caracteres | Componentes conectadas con alto / ancho entre 1.5 y 3.0 (`material/info_patentes.md`) y alto ≥ 40 % del interior | ≥ 2 | La placa contiene texto |

El interior se obtiene descartando un 8 % del ancho y un 15 % del alto en cada lado, para no incluir el marco claro. Antes de contar los caracteres se aplica una apertura de 2 × 2 que corta los enlaces finos que en algunas placas unen los caracteres con el marco, como en img11.

Los tres criterios se complementan. Los candidatos con alargamiento adecuado y fondo oscuro que no son placas tienen 0 caracteres; los dos candidatos que no son placas y tienen 2 o más componentes con forma de caracter (en img05 e img09) se descartan por alargamiento, porque son regiones más altas que anchas. Las placas tienen μ0 entre 25.8 y 57.6; entre los candidatos con alargamiento adecuado, el rechazado por fondo con menor μ0 vale 69.2 (img09).

Si hubiera más de un candidato aceptado, se elegiría el de más caracteres; en las doce imágenes se acepta uno solo. Como la apertura redondea las esquinas del bloque, el recorte final agrega un margen del 10 % del ancho y del 15 % del alto en cada lado, sin salir de la imagen.

![Etapas de la detección en img11](Assets/resultados/ejercicio_2a/img11_etapas.png)

*Figura 15. Etapas de la detección en img11: la placa está inclinada y sus caracteres tocan el marco; la apertura de 2 × 2 permite contar 2 caracteres y aceptarla.*

### 4. Resultados del punto 2.a

| Imagen | Candidatos | Alargamiento | μ0 | Caracteres | Placa (x, y, ancho × alto) |
|---|---|---|---|---|---|
| img01 | 11 | 1.64 | 48.1 | 4 | 329, 123, 86 × 58 |
| img02 | 10 | 1.94 | 43.6 | 4 | 316, 187, 80 × 44 |
| img03 | 7 | 1.90 | 46.9 | 6 | 227, 169, 94 × 53 |
| img04 | 5 | 1.62 | 37.8 | 4 | 308, 167, 92 × 61 |
| img05 | 9 | 1.55 | 42.7 | 5 | 246, 103, 92 × 63 |
| img06 | 4 | 2.38 | 26.2 | 4 | 273, 172, 120 × 54 |
| img07 | 2 | 2.33 | 32.3 | 4 | 250, 156, 75 × 35 |
| img08 | 3 | 2.00 | 57.6 | 4 | 180, 195, 86 × 46 |
| img09 | 10 | 2.28 | 25.8 | 4 | 355, 222, 98 × 46 |
| img10 | 1 | 2.35 | 33.3 | 5 | 288, 246, 87 × 41 |
| img11 | 9 | 2.00 | 46.8 | 2 | 249, 198, 80 × 43 |
| img12 | 4 | 2.26 | 39.2 | 2 | 326, 189, 51 × 25 |

Los descriptores corresponden al candidato aceptado; la última columna, al recorte final con margen. La placa se detecta y se segmenta en las **12 imágenes**.

![Placas segmentadas](Assets/resultados/ejercicio_2a/resumen_placas.png)

*Figura 16. Placa segmentada en cada una de las doce imágenes.*

### Conclusiones del punto 2.a

El top-hat resulta adecuado para este problema porque la placa se caracteriza por detalles claros y pequeños (caracteres y marco) sobre un fondo oscuro, independientemente del color del vehículo. Las operaciones morfológicas posteriores convierten esos trazos en bloques compactos, y los descriptores permiten distinguir la placa del resto de las estructuras: su forma (alargamiento), su fondo negro (μ0) y la presencia de caracteres (componentes conectadas).

Los tamaños de los elementos estructurantes y los umbrales se ajustaron a estas imágenes, donde todas las placas tienen una escala similar. El método supone el formato de fondo negro con caracteres blancos: una patente del formato Mercosur, de fondo blanco, no se detectaría sin invertir la imagen antes del top-hat y el criterio de μ0. En img12, con la placa en sombra, el bloque detectado abarca solo la zona de los caracteres; el margen del recorte permite recuperar la placa completa.

## Punto 2.b: segmentación de los caracteres de la placa

El script `ejercicio_2/segmentacion_2b.py` toma los doce recortes generados en el punto anterior (`Assets/resultados/ejercicio_2a/img01_placa.png` a `img12_placa.png`). Para cada placa guarda en `Assets/resultados/ejercicio_2b/` una figura con las etapas intermedias y los caracteres ordenados (`imgXX_caracteres.png`), junto con cada carácter binarizado de forma individual (`imgXX_char_1.png` a `imgXX_char_6.png`), e informa por consola las coordenadas, dimensiones y relación de aspecto de cada componente segmentada.

### Problema y dificultades

Aunque las placas ya están recortadas, segmentar sus seis caracteres presenta cuatro dificultades concretas derivadas de la resolución y la captura:

* **Baja resolución y cercanía con el marco:** los recortes miden entre 51 × 25 y 120 × 54 píxeles (tabla del punto 2.a). En placas chicas como `img01` (86 × 58 píxeles), la separación entre los caracteres y el marco blanco inferior es de apenas 1 píxel, por lo que una binarización global tiende a fusionarlos en una única componente.
* **Caracteres en los extremos:** en placas ajustadas como `img12`, las letras laterales (`B` y `7`) rozan los bordes del recorte interior; una eliminación ingenua de componentes conectadas al borde borra caracteres válidos.
* **Inclinación y restos del marco:** la perspectiva hace que el primer y el último carácter queden a distinta altura vertical (como en `img03`), mientras que fragmentos de la leyenda superior (*ARGENTINA*) o líneas del marco inferior pueden quedar sueltos tras binarizar.
* **Caracteres contiguos unidos:** por la baja resolución original o el trazo grueso de ciertos dígitos, dos caracteres vecinos pueden quedar unidos horizontalmente en una sola componente (como el par `22` en `img10`).

### 1\. Reescalado y recorte interior

Antes de umbralizar, se aplica un reescalado bicúbico de factor 3× sobre cada placa recortada. Este aumento de resolución preserva los espacios finos entre trazos y evita que la limpieza morfológica posterior erosione letras delgadas. Luego se descarta un margen exterior fijo (6 % del ancho y 12 % del alto a cada lado) para remover la mayor parte del marco claro de la patente y se convierte el interior a escala de grises.

### 2\. Umbralado adaptativo y limpieza morfológica

En las primeras pruebas se evaluaron dos alternativas globales: Otsu directo y top-hat seguido de Otsu. Ambas resultaron sensibles al brillo desigual del marco y fusionaban caracteres con el borde en placas como `img01`, `img03`, `img08`, `img10` y `img11`.

Para evitar esa fusión se adoptó un pipeline local en tres pasos:

* **Umbralado adaptativo gaussiano** calcula un umbral por vecindad con tamaño de bloque impar proporcional a la altura del recorte (`round(0.35 × h) | 1`) y constante `C = -15`. Al depender del entorno inmediato de cada píxel, separa los trazos blancos del fondo negro sin que el marco claro arrastre el umbral de los caracteres vecinos.
* **Apertura 2 × 2** elimina ruido puntual aislado y corta puentes finos de 1 píxel que pudieran quedar entre letras o con el borde.
* **Limpieza selectiva de bordes:** inspecciona únicamente las componentes que tocan el perímetro del recorte interior y las elimina solo si su geometría corresponde a un fragmento de marco o ruido (ancho &gt; 30 % o &lt; 3 % del recorte, alto &gt; 80 % o &lt; 18 %, o relación alto/ancho fuera de `[0.85, 5.0]`), conservando caracteres reales que rozan los límites laterales o inferiores, como en `img12`.

### 3\. Etiquetado, filtrado geométrico y separación de pares pegados

Sobre la imagen binaria limpia se aplica etiquetado de componentes conectadas con 8-conectividad para preservar trazos diagonales continuos. Cada componente se evalúa con los siguientes criterios:

| Descriptor / Criterio  | Definición                                  | Condición                             | Justificación                                                             |
| ---------------------- | ------------------------------------------- | ------------------------------------- | ------------------------------------------------------------------------- |
| Área mínima            | Píxeles de la componente                    | ≥ max(30, 0.0025 × área interior)     | Descarta manchas o ruido residual                                         |
| Altura relativa        | Alto de la caja / alto del recorte interior | Entre 0.22 y 0.75                     | Filtra fragmentos pequeños de la leyenda superior y barras del marco      |
| Solidez                | Área de la componente / área de su caja     | ≥ 0.25                                | Descarta líneas delgadas o trazos en L del marco                          |
| Relación de aspecto    | Alto / ancho de la caja                     | Entre 1.1 y 4.5 (caracter individual) | Abarca desde caracteres anchos (`M`, `W`) hasta angostos (`1`, `I`)       |
| Consistencia de altura | Alto respecto a la mediana de candidatos    | Entre 0.72 × mediana y 1.30 × mediana | Elimina restos del marco más bajos o altos que la tipografía              |
| Alineación vertical    | Distancia del centroide `y` a la mediana    | ≤ 0.30 × alto del recorte interior    | Descarta ruido superior/inferior tolerando la inclinación por perspectiva |

Cuando una componente cumple los criterios de área, altura y solidez pero presenta una relación de aspecto entre `0.50` y `1.1`, se la trata como un par de caracteres pegados horizontalmente. Si su altura y alineación vertical coinciden con la mediana de los caracteres individuales de esa placa, se busca el mínimo de la proyección vertical (suma por columnas) en el tercio central de la caja (`35 %` a `65 %` del ancho) y se divide en dos caracteres separados. Finalmente, todas las cajas válidas se ordenan de izquierda a derecha según su coordenada `x`.

![Etapas de la segmentación de caracteres en img03](Assets/resultados/ejercicio_2b/img03_caracteres.png)

*Figura 17\. Segmentación de caracteres en img03: umbralado adaptativo, limpieza selectiva, etiquetas y los 6 caracteres ordenados pese a la inclinación diagonal de la placa.*

### 4\. Resultados del punto 2.b

Con esta configuración se logra segmentar correctamente los **6 caracteres en las 12 placas** (72 caracteres individuales extraídos y ordenados de izquierda a derecha).

En particular, los casos críticos quedan resueltos sin comprometer al resto del conjunto:

* En `img01`, el reescalado 3× y el umbralado adaptativo impiden que la `B`, el `8` y el `1` se fusionen con el marco inferior.
* En `img03`, el margen de tolerancia vertical (`0.30 × h`) junto con el rango estricto de altura consistente (`0.72` a `1.30` de la mediana) conservan el `4` extremo en una placa inclinada y descartan los restos del marco inferior.
* En `img10`, la detección de pares pegados y el corte por mínimo de proyección vertical separan correctamente los dos dígitos `2` finales (`322`).
* En `img12`, la limpieza selectiva por geometría evita borrar los caracteres laterales (`B` y `7`) que rozan el borde del recorte.

![Segmentación de caracteres en img10](Assets/resultados/ejercicio_2b/img10_caracteres.png)

*Figura 18\. Segmentación de caracteres en img10: separación del par `22` y recorte individual de los 6 caracteres.*

### Conclusiones del punto 2.b

El pasaje de un umbralado global (Otsu) a un umbralado adaptativo gaussiano combinado con reescalado bicúbico 3× resultó clave para trabajar sobre placas de baja resolución: al calcular el umbral en vecindades locales, se evita que el marco claro contamine la binarización de las letras cercanas. Asimismo, la combinación de descriptores geométricos (área, solidez, relación de aspecto, consistencia de altura y alineación vertical) permite descartar restos del marco y de la leyenda superior sin recurrir a reglas rígidas de posición fija.

Como limitación, el algoritmo asume que la placa ya fue recortada con un margen acotado (como el provisto por el punto 2.a) y que los caracteres mantienen contraste claro sobre fondo oscuro. El resultado deja cada símbolo aislado en formato binario y ordenado de izquierda a derecha, listo para alimentar una etapa posterior de reconocimiento óptico de caracteres (OCR) o clasificación por descriptores de forma.
