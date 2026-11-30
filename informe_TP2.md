# Trabajo práctico 2

## Informe parcial: problema 1

**Universidad Nacional de Rosario**  
Facultad de Ciencias Exactas, Ingeniería y Agrimensura  
Tecnicatura Universitaria en Inteligencia Artificial  
Procesamiento de Imágenes I · 2026

**Grupo 10:** Tomas Colombo, Franco Cerana, Juan manuel Ayala y Manuel Ibarbia.

## Alcance

Se presenta la resolución completa del problema 1: la segmentación automática de las monedas y los dados de la imagen provista (punto 1.a), la clasificación y el conteo de las monedas (punto 1.b) y la determinación del valor de la cara superior de cada dado (punto 1.c). El problema de patentes queda pendiente.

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
