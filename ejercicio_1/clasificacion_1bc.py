"""Clasificación de monedas (1.b) y valor de los dados (1.c) del TP2, ejercicio 1."""
import argparse
from pathlib import Path

import cv2
import matplotlib
import numpy as np

# Guardamos las figuras sin necesitar una ventana gráfica abierta.
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from segmentacion_1a import guardar, segmentar

RAIZ = Path(__file__).resolve().parents[1]

# Unidad 7, página 21: factor de forma (compacidad) Fp = A / P^2.
# Círculo: 1 / (4 pi) = 0.0796; cuadrado: 1 / 16 = 0.0625.
UMBRAL_FP = 0.075
# Script PDI_U5_ejemplo_kmeans.py: tres grupos de área, uno por tipo de moneda.
TIPOS = ['10 centavos', '1 peso', '50 centavos']
COLORES = {'10 centavos': (255, 0, 0), '1 peso': (0, 0, 255), '50 centavos': (0, 170, 0)}   # BGR
COLOR_DADO = (0, 220, 255)
COLOR_MONEDA = (255, 0, 255)
# Puntos de la cara superior del dado, en la escala de trabajo de 1200 px.
AREA_PUNTO = (150, 400)
UMBRAL_FP_PUNTO = 0.06


def factor_forma(contorno):
    # Unidad 7, página 21: compacidad, independiente del tamaño de la región.
    perimetro = cv2.arcLength(contorno, True)
    return cv2.contourArea(contorno) / perimetro**2 if perimetro > 0 else 0.0


def descriptores(contornos):
    """Área y factor de forma de cada región del punto 1.a."""
    # Unidad 7, página 18: descriptores geométricos (área y perímetro).
    areas = np.array([cv2.contourArea(c) for c in contornos])
    factores = np.array([factor_forma(c) for c in contornos])
    return areas, factores


def clasificar_monedas(areas):
    """Agrupa las áreas en tres clusters y devuelve el tipo de cada moneda y los centros."""
    # Script PDI_U5_ejemplo_kmeans.py: K-means con OpenCV sobre una matriz float32 de N x 1.
    datos = np.float32(areas).reshape(-1, 1)
    criterio = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
    cv2.setRNGSeed(0)                                    # Centros iniciales reproducibles.
    _, etiquetas, centros = cv2.kmeans(datos, len(TIPOS), None, criterio, 10, cv2.KMEANS_RANDOM_CENTERS)
    centros = centros.flatten()
    # Los clusters salen en orden arbitrario: el de menor centro corresponde a la moneda más chica.
    orden = np.argsort(centros)
    tipo_cluster = {cluster: TIPOS[i] for i, cluster in enumerate(orden)}
    return [tipo_cluster[e] for e in etiquetas.flatten()], centros[orden]


def puntos_dado(gris, contorno):
    """Cuenta los puntos de la cara superior de un dado y devuelve las etapas intermedias."""
    mascara = np.zeros(gris.shape, dtype=np.uint8)
    cv2.drawContours(mascara, [contorno], -1, 255, cv2.FILLED)
    # Unidad 6, página 12: la erosión quita el borde entre el dado y el fondo.
    mascara = cv2.erode(mascara, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    x, y, w, h = cv2.boundingRect(contorno)
    recorte = gris[y:y + h, x:x + w]
    # Unidad 3, página 57: Otsu separa los puntos oscuros de la cara blanca (puntos en 255).
    umbral, binaria = cv2.threshold(recorte, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    binaria = cv2.bitwise_and(binaria, mascara[y:y + h, x:x + w])
    # Unidad 3, página 15: etiquetado de componentes conectados.
    n, etiquetas, _, centroides = cv2.connectedComponentsWithStats(binaria, connectivity=8)
    objetos = []
    for i in range(1, n):
        contornos, _ = cv2.findContours(np.uint8(etiquetas == i) * 255, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        area = cv2.contourArea(contornos[0])
        fp = factor_forma(contornos[0])
        # Los puntos de las caras laterales se ven como elipses chicas y alargadas: área y Fp bajos.
        es_punto = AREA_PUNTO[0] < area < AREA_PUNTO[1] and fp > UMBRAL_FP_PUNTO
        objetos.append({'area': area, 'fp': fp, 'punto': es_punto, 'centroide': centroides[i]})
    return {'caja': (x, y, w, h), 'umbral': umbral, 'binaria': binaria,
            'etiquetas': etiquetas, 'objetos': objetos,
            'valor': sum(o['punto'] for o in objetos)}


def figura_factor_forma(factores, es_moneda, ruta):
    regiones = np.arange(1, len(factores) + 1)
    figura, eje = plt.subplots(figsize=(9, 5.5))
    eje.plot(regiones[es_moneda], factores[es_moneda], 'o', label='Monedas')
    eje.plot(regiones[~es_moneda], factores[~es_moneda], 's', label='Dados')
    eje.axhline(1 / (4 * np.pi), color='g', linestyle='--', label='Círculo: 1/(4π)')
    eje.axhline(UMBRAL_FP, color='r', label=f'Umbral: {UMBRAL_FP}')
    eje.set_xlabel('Región'), eje.set_ylabel('Fp = Área / Perímetro²')
    eje.set_title('Factor de forma de cada región')
    eje.legend()
    figura.tight_layout()
    figura.savefig(ruta, dpi=110)
    plt.close(figura)
    print(f'  Imagen guardada: {ruta}')


def figura_areas(idx_monedas, areas, tipos, centros, ruta):
    figura, eje = plt.subplots(figsize=(9, 5.5))
    for tipo, centro in zip(TIPOS, centros):
        regiones = [i + 1 for i, t in zip(idx_monedas, tipos) if t == tipo]
        eje.plot(regiones, areas[np.array(regiones) - 1], 'o', label=f'{tipo} ({len(regiones)})')
        eje.axhline(centro, linestyle='--', color='gray')
    eje.set_xlabel('Región'), eje.set_ylabel('Área [píxeles²]')
    eje.set_title('K-means sobre las áreas de las monedas (línea punteada: centros)')
    eje.legend()
    figura.tight_layout()
    figura.savefig(ruta, dpi=110)
    plt.close(figura)
    print(f'  Imagen guardada: {ruta}')


def figura_dado(original, dado, numero, ruta):
    x, y, w, h = dado['caja']
    recorte = cv2.cvtColor(original[y:y + h, x:x + w], cv2.COLOR_BGR2RGB)
    seleccion = recorte.copy()
    for o in dado['objetos']:
        if o['punto']:
            cv2.circle(seleccion, tuple(np.int32(o['centroide'])), 10, (0, 255, 0), 2)
    n_objetos = len(dado['objetos'])
    figura, ejes = plt.subplots(2, 2, figsize=(8, 8))
    paneles = [(recorte, 'Recorte del dado', None),
               (dado['binaria'], f"Umbral de Otsu ({dado['umbral']:.0f}) y máscara", 'gray'),
               (dado['etiquetas'], f'Componentes conectadas ({n_objetos})', 'nipy_spectral'),
               (seleccion, f"Puntos de la cara superior: {dado['valor']}", None)]
    for eje, (imagen, titulo, mapa) in zip(ejes.flatten(), paneles):
        eje.imshow(imagen, cmap=mapa)
        eje.set_title(titulo)
        eje.axis('off')
    figura.suptitle(f'Dado {numero}')
    figura.tight_layout()
    figura.savefig(ruta, dpi=110)
    plt.close(figura)
    print(f'  Imagen guardada: {ruta}')


def anotar_separacion(original, contornos, es_moneda):
    """Dibuja cada región según la separación por factor de forma: moneda o dado."""
    anotada = original.copy()
    for i, contorno in enumerate(contornos):
        color, texto = (COLOR_MONEDA, 'Moneda') if es_moneda[i] else (COLOR_DADO, 'Dado')
        cv2.drawContours(anotada, [contorno], -1, color, 2)
        x, y, _, _ = cv2.boundingRect(contorno)
        cv2.putText(anotada, f'{texto} (Fp={factor_forma(contorno):.3f})', (x, max(15, y - 5)),
                    cv2.FONT_HERSHEY_SIMPLEX, .5, color, 2, cv2.LINE_AA)
    return anotada


def anotar(original, contornos, tipos_moneda, valores_dados):
    """Dibuja el tipo de cada moneda y, si se indican, el valor de cada dado."""
    anotada = original.copy()
    for i, tipo in tipos_moneda.items():
        cv2.drawContours(anotada, contornos, i, COLORES[tipo], 2)
        x, y, _, _ = cv2.boundingRect(contornos[i])
        cv2.putText(anotada, tipo, (x, max(15, y - 5)), cv2.FONT_HERSHEY_SIMPLEX, .5, COLORES[tipo], 2, cv2.LINE_AA)
    for i, valor in valores_dados.items():
        cv2.drawContours(anotada, contornos, i, COLOR_DADO, 2)
        x, y, _, h = cv2.boundingRect(contornos[i])
        texto = 'Dado' if valor is None else f'Dado: {valor}'
        cv2.putText(anotada, texto, (x, y + h + 18), cv2.FONT_HERSHEY_SIMPLEX, .6, COLOR_DADO, 2, cv2.LINE_AA)
    return anotada


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--imagen', type=Path, default=RAIZ / 'Assets' / 'monedas.jpg')
    parser.add_argument('--salida', type=Path, default=RAIZ / 'Assets' / 'resultados' / 'ejercicio_1bc')
    args = parser.parse_args()
    if not args.imagen.is_file():
        parser.error(f'No existe la imagen: {args.imagen}')
    imagen = cv2.imdecode(np.fromfile(str(args.imagen), dtype=np.uint8), cv2.IMREAD_COLOR)
    if imagen is None:
        parser.error(f'No se pudo leer la imagen: {args.imagen}')
    args.salida.mkdir(parents=True, exist_ok=True)

    # Punto 1.a: se reutilizan las regiones de segmentar() sin modificarla.
    etapas, contornos = segmentar(imagen)
    original = etapas['01_original']
    gris = cv2.cvtColor(original, cv2.COLOR_BGR2GRAY)
    print(f'Entrada: {args.imagen}')
    print(f'Regiones del punto 1.a: {len(contornos)}')

    # --- Punto 1.b -----------------------------------------------------------
    print('\nPunto 1.b: clasificación de monedas')
    areas, factores = descriptores(contornos)
    print('  Región |   Área   |   Fp')
    for i, (area, fp) in enumerate(zip(areas, factores), 1):
        print(f'    {i:2d}   | {area:8.1f} | {fp:.4f}')

    es_moneda = factores > UMBRAL_FP
    idx_monedas = np.where(es_moneda)[0]
    idx_dados = np.where(~es_moneda)[0]
    print(f'  Umbral de factor de forma: {UMBRAL_FP} -> monedas: {len(idx_monedas)}, dados: {len(idx_dados)}')
    figura_factor_forma(factores, es_moneda, args.salida / '01_factor_forma.png')
    guardar(args.salida / '02_monedas_y_dados.png', anotar_separacion(original, contornos, es_moneda))

    tipos, centros = clasificar_monedas(areas[idx_monedas])
    print(f'  Centros de K-means (área): {np.round(centros, 1)}')
    figura_areas(idx_monedas, areas, tipos, centros, args.salida / '03_areas_monedas.png')

    tipos_moneda = dict(zip(idx_monedas, tipos))
    guardar(args.salida / '04_clasificacion_monedas.png',
            anotar(original, contornos, tipos_moneda, {i: None for i in idx_dados}))
    print('  Conteo de monedas:')
    for tipo in TIPOS:
        print(f'    {tipo:12s}: {tipos.count(tipo)}')
    print(f'    {"Total":12s}: {len(tipos)}')

    # --- Punto 1.c -----------------------------------------------------------
    print('\nPunto 1.c: valor de la cara superior de los dados')
    print(f'  Filtros de los puntos: área entre {AREA_PUNTO[0]} y {AREA_PUNTO[1]}, Fp > {UMBRAL_FP_PUNTO}')
    valores_dados = {}
    for numero, i in enumerate(idx_dados, 1):
        dado = puntos_dado(gris, contornos[i])
        print(f"  Dado {numero} (región {i + 1}): umbral de Otsu = {dado['umbral']:.0f}")
        for j, o in enumerate(dado['objetos'], 1):
            estado = 'punto' if o['punto'] else 'descartado'
            print(f"    Objeto {j:2d}: área = {o['area']:6.1f} | Fp = {o['fp']:.4f} -> {estado}")
        print(f"  Dado {numero}: valor = {dado['valor']}")
        valores_dados[i] = dado['valor']
        figura_dado(original, dado, numero, args.salida / f'{4 + numero:02d}_dado_{numero}.png')

    guardar(args.salida / '07_resultado_final.png', anotar(original, contornos, tipos_moneda, valores_dados))
    print(f'\nResumen: {len(tipos)} monedas ({", ".join(f"{tipos.count(t)} de {t}" for t in TIPOS)}); '
          f'dados: {list(valores_dados.values())}, suma = {sum(valores_dados.values())}.')


if __name__ == '__main__':
    main()
