# Trabajo práctico 2 - Procesamiento de Imágenes I

**TUIA · UNR · 2026 · Grupo 10**  
Tomas Colombo, Franco Cerana, Juan manuel Ayala y Manuel Ibarbia.

## Estado del trabajo

Está resuelto el **problema 1** completo: segmentación automática de monedas y dados de `Assets/monedas.jpg` (1.a), clasificación y conteo de monedas (1.b) y valor de la cara superior de cada dado (1.c). Del problema 2 está resuelto el punto 2.a (detección y segmentación de la placa patente en `Assets/img01.png` a `img12.png`); el punto 2.b está pendiente. El informe en Markdown es parcial y deberá ampliarse a medida que se desarrollen los demás puntos; antes de la entrega debe exportarse a PDF.

## Requisitos

- Python 3.12 (probado con 3.12.10).
- NumPy 1.26.4 y OpenCV Python Headless 4.10.0.84 para la segmentación.
- Matplotlib 3.9.2 para los gráficos de los puntos 1.b y 1.c.

En PowerShell, desde la raíz del repositorio, crear el entorno **fuera** de este para mantener la restricción de formatos de la entrega:

```powershell
python -m venv ../entorno_tp2
../entorno_tp2/Scripts/python -m pip install numpy==1.26.4 opencv-python-headless==4.10.0.84 matplotlib==3.9.2
```

En Linux/macOS reemplazar `../entorno_tp2/Scripts/python` por `../entorno_tp2/bin/python`. Los programas no requieren interfaz gráfica: guardan todas las etapas como PNG y muestran información de la ejecución en la consola.

## Ejecutar el ejercicio 1.a

```powershell
../entorno_tp2/Scripts/python ejercicio_1/segmentacion_1a.py
```

La entrada predeterminada es `Assets/monedas.jpg`. La salida se guarda en `Assets/resultados/ejercicio_1a/`: original redimensionada, grises suavizada, bordes Canny, cierre morfológico, máscara binaria y regiones numeradas. Para elegir otros archivos:

```powershell
../entorno_tp2/Scripts/python ejercicio_1/segmentacion_1a.py --imagen ruta/imagen.jpg --salida ruta/resultados
```

Los parámetros se ajustaron a la imagen suministrada; otra imagen puede requerir cambios. La máscara usa envolventes convexas aproximadas y no clasifica objetos. Para el archivo provisto se detectan 19 regiones (17 monedas y 2 dados según inspección visual); los números identifican regiones, no valores.

## Ejecutar los ejercicios 1.b y 1.c

```powershell
../entorno_tp2/Scripts/python ejercicio_1/clasificacion_1bc.py
```

Utiliza la función `segmentar` del punto 1.a sin modificarla. La entrada predeterminada es `Assets/monedas.jpg` y la salida se guarda en `Assets/resultados/ejercicio_1bc/`: factor de forma de cada región, separación entre monedas y dados, áreas agrupadas con K-means, monedas clasificadas, etapas de cada dado y resultado final. Por consola se informan los descriptores de cada región y de cada objeto de los dados. Para elegir otros archivos:

```powershell
../entorno_tp2/Scripts/python ejercicio_1/clasificacion_1bc.py --imagen ruta/imagen.jpg --salida ruta/resultados
```

Resumen del procedimiento:

- **1.b:** separa monedas de dados con el factor de forma (Fp = Área / Perímetro²; umbral 0.075) y agrupa las áreas de las monedas con K-means (K = 3). Resultado: 9 monedas de 10 centavos, 5 de 1 peso y 3 de 50 centavos.
- **1.c:** en cada dado umbraliza con Otsu, etiqueta con componentes conectadas y conserva los puntos de la cara superior filtrando por área (150 a 400 píxeles²) y factor de forma (> 0.06). Resultado: dados con 5 y 3.

Los umbrales del factor de forma y de los puntos de los dados se ajustaron a la imagen suministrada, en la escala de trabajo de 1200 píxeles.

## Ejecutar el ejercicio 2.a

```powershell
../entorno_tp2/Scripts/python ejercicio_2/deteccion_2a.py
```

Procesa las doce imágenes `Assets/img01.png` a `Assets/img12.png` y guarda en `Assets/resultados/ejercicio_2a/`, para cada una, la figura con las etapas (`imgXX_etapas.png`) y la placa segmentada (`imgXX_placa.png`), y además una grilla con las doce placas (`resumen_placas.png`). Por consola se informan los descriptores de cada candidato y si fue aceptado como placa.

Resumen del procedimiento:

- **Candidatos:** top-hat 9 × 9 para conservar los detalles claros pequeños (caracteres y marco de la placa), umbral de Otsu, clausura 7 × 3, rellenado de huecos por reconstrucción morfológica y apertura 11 × 7; cada región restante con área de rectángulo base entre 400 y 8000 píxeles² es un candidato.
- **Validación:** alargamiento (ancho / alto) entre 1.4 y 3.0, media de la clase oscura de Otsu (fondo de la placa) menor o igual a 63 y al menos 2 componentes conectadas con forma de caracter (alto / ancho entre 1.5 y 3.0). Resultado: placa detectada en las 12 imágenes.

Los parámetros se ajustaron a las imágenes suministradas (640 × 360 píxeles) y suponen el formato de patente con fondo negro y caracteres blancos.

## Informe

El informe parcial se edita en `informe_TP2.md` y utiliza las imágenes de `Assets/resultados/ejercicio_1a/`, `Assets/resultados/ejercicio_1bc/` y `Assets/resultados/ejercicio_2a/`. Al completar el trabajo, exportarlo a PDF y verificar que las imágenes se visualicen correctamente. El PDF es obligatorio para la entrega.

## Ejecutar el ejercicio 2.b

&gt; **Prerrequisito:** haber ejecutado previamente `ejercicio_2/deteccion_2a.py` para generar las placas recortadas en `Assets/resultados/ejercicio_2a/`.

```
../entorno_tp2/Scripts/python ejercicio_2/segmentacion_2b.py

```

Procesa las placas detectadas (`Assets/resultados/ejercicio_2a/imgXX_placa.png`) y guarda en `Assets/resultados/ejercicio_2b/`, para cada una, la figura con las etapas y los caracteres ordenados (`imgXX_caracteres.png`) y cada carácter recortado individualmente (`imgXX_char_1.png`, etc.). Por consola se informa la cantidad de caracteres segmentados junto con sus coordenadas, tamaño y relación de aspecto.

Resumen del procedimiento:

* **Preprocesamiento:** reescalado bicúbico 3 × para preservar los espacios finos, recorte interior (6 % horizontal, 12 % vertical), umbralado adaptativo gaussiano, apertura 2 × 2 y limpieza selectiva de restos del marco en los bordes.
* **Segmentación y filtrado:** etiquetado de componentes conectadas (8-vecinos), filtrado por área mínima, altura relativa (0.22 a 0.75), solidez (≥ 0.25), relación de aspecto (1.1 a 4.5), consistencia de altura respecto a la mediana (0.72 a 1.30) y alineación vertical; separación de pares pegados por mínimo de proyección vertical y ordenamiento de izquierda a derecha. Resultado: los 6 caracteres segmentados en las 12 imágenes.

## Informe

El informe parcial se edita en `informe_TP2.md` y utiliza las imágenes de `Assets/resultados/ejercicio_1a/`, `Assets/resultados/ejercicio_1bc/`, `Assets/resultados/ejercicio_2a/` y `Assets/resultados/ejercicio_2b/`. Al completar el trabajo, exportarlo a PDF y verificar que las imágenes se visualicen correctamente. El PDF es obligatorio para la entrega.


## Organización y continuidad

* `ejercicio_1/segmentacion_1a.py`: punto 1.a. La función `segmentar` devuelve imágenes intermedias y contornos en la escala de trabajo.
* `ejercicio_1/clasificacion_1bc.py`: puntos 1.b y 1.c, a partir de los contornos de `segmentar`.
* `ejercicio_2/deteccion_2a.py`: punto 2.a. La función `detectar_placa` devuelve las etapas intermedias, los candidatos con sus descriptores y la caja de la placa.
* `ejercicio_2/segmentacion_2b.py`: punto 2.b. La función `segmentar_caracteres` devuelve las etapas intermedias, las cajas delimitadoras y los caracteres recortados.
* `Assets/resultados/ejercicio_1a/`, `Assets/resultados/ejercicio_1bc/`, `Assets/resultados/ejercicio_2a/` y `Assets/resultados/ejercicio_2b/`: resultados reproducibles e imágenes incluidas en el informe.
* `Assets/monedas.jpg`, `Assets/img01.png` a `Assets/img12.png`: imágenes provistas para los problemas 1 y 2.
* `material/`: apuntes suministrados, conservados en Markdown para cumplir los formatos de entrega.
* `Assets/TUIA_PDI_TP2_2026_C2 (1).pdf`: enunciado original; `informe_TP2.md`: informe parcial editable.
* `documentacion.md`: decisiones de implementación y continuidad.

La entrega solo admite `.jpg`, `.png`, `.py`, `.pdf` y `.md`. Mantener entornos, cachés y archivos temporales fuera del repositorio; verificar los archivos agregados antes de publicar. No se incluyen notebooks ni archivos de dependencias `.txt`.
