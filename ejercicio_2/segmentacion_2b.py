"""Segmentación automática de caracteres de la patente (TP2, ejercicio 2.b)."""
from pathlib import Path
import cv2
import matplotlib
import numpy as np
matplotlib.use('Agg')  # Guarda las figuras sin abrir ventanas.
import matplotlib.pyplot as plt

RAIZ = Path(__file__).resolve().parents[1]
ENTRADA = RAIZ / 'Assets' / 'resultados' / 'ejercicio_2a'
SALIDA = RAIZ / 'Assets' / 'resultados' / 'ejercicio_2b'

# Parámetros geométricos para filtrar componentes que corresponden a caracteres.
ESCALA_UPSAMPLE = 3              # Mejora la resolución antes de binarizar para no perder trazos finos.
ASPECTO_CARACTER = (1.1, 4.5)    # Alto / ancho (incluye '1'/'I' y 'W'/'M').
ALTURA_RELATIVA = (0.22, 0.75)   # Fracción de la altura del recorte interior.
SOLIDEZ_MINIMA = 0.25            # Descarta fragmentos muy finos del marco (area / (cw * ch)).


def rect(ancho, alto):
    return cv2.getStructuringElement(cv2.MORPH_RECT, (ancho, alto))


def limpiar_bordes_selectivo(binaria):
    """Elimina restos del marco que tocan los bordes sin borrar caracteres válidos."""
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(binaria, connectivity=8)
    h, w = binaria.shape
    limpia = binaria.copy()
    for i in range(1, num_labels):
        cx, cy, cw, ch, _ = stats[i]
        toca_borde = cx <= 1 or cy <= 1 or (cx + cw) >= (w - 1) or (cy + ch) >= (h - 1)
        if not toca_borde:
            continue
        aspecto = ch / max(1, cw)
        # Solo se elimina si tiene geometría de marco o ruido de borde, no de carácter.
        es_marco_o_ruido = (
            cw > 0.30 * w
            or ch > 0.80 * h
            or cw < 0.03 * w
            or ch < 0.18 * h
            or aspecto < 0.85
            or aspecto > 5.0
        )
        if es_marco_o_ruido:
            limpia[labels == i] = 0
    return limpia


def segmentar_caracteres(placa_bgr):
    """Segmenta los caracteres de una placa recortada y devuelve etapas, cajas y recortes."""
    # 1. Reescalado bicúbico para preservar la separación entre caracteres y marco.
    placa_up = cv2.resize(
        placa_bgr, None, fx=ESCALA_UPSAMPLE, fy=ESCALA_UPSAMPLE, interpolation=cv2.INTER_CUBIC
    )
    h_up, w_up = placa_up.shape[:2]

    # 2. Recorte interior para quitar la zona exterior del marco.
    dx, dy = round(w_up * 0.06), round(h_up * 0.12)
    interior_bgr = placa_up[dy:h_up - dy, dx:w_up - dx]
    gris = cv2.cvtColor(interior_bgr, cv2.COLOR_BGR2GRAY)
    h_int, w_int = gris.shape

    # Umbralado adaptativo gaussiano.
    bloque = max(15, round(h_int * 0.35) | 1)
    binaria = cv2.adaptiveThreshold(
        gris, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, bloque, -15
    )

    # Apertura 2x2 para eliminar ruido puntual y cortar puentes finos.
    abierta = cv2.morphologyEx(binaria, cv2.MORPH_OPEN, rect(2, 2))

    # 5. Limpieza selectiva de componentes del marco pegadas a los bordes.
    limpia = limpiar_bordes_selectivo(abierta)

    # 6. Etiquetado de componentes conectadas (8-vecinos).
    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(
        limpia, connectivity=8, ltype=cv2.CV_32S
    )

    area_minima = max(30, round(0.0025 * h_int * w_int))
    candidatos = []
    pares_pegados = []

    for i in range(1, num_labels):
        cx, cy, cw, ch, area = stats[i]
        aspecto = ch / cw if cw > 0 else 0
        solidez = area / (cw * ch) if cw * ch > 0 else 0
        if area >= area_minima and ALTURA_RELATIVA[0] * h_int <= ch <= ALTURA_RELATIVA[1] * h_int and solidez >= SOLIDEZ_MINIMA:
            if ASPECTO_CARACTER[0] <= aspecto <= ASPECTO_CARACTER[1]:
                candidatos.append((cx, cy, cw, ch, centroids[i], limpia[cy:cy + ch, cx:cx + cw]))
            elif 0.50 <= aspecto < ASPECTO_CARACTER[0]:
                pares_pegados.append((cx, cy, cw, ch, centroids[i]))

    # Filtro de consistencia de altura y alineación vertical (centroide y).
    if len(candidatos) >= 2:
        altura_mediana = np.median([c[3] for c in candidatos])
        cy_mediana = np.median([c[4][1] for c in candidatos])
        cajas = [
            c for c in candidatos
            if 0.72 * altura_mediana <= c[3] <= 1.30 * altura_mediana
            and abs(c[4][1] - cy_mediana) <= 0.30 * h_int
        ]
        # Dividir pares pegados usando el mínimo de proyección vertical en la zona central.
        for cx, cy, cw, ch, centroide in pares_pegados:
            if (
                0.72 * altura_mediana <= ch <= 1.30 * altura_mediana
                and abs(centroide[1] - cy_mediana) <= 0.30 * h_int
            ):
                sub = limpia[cy:cy + ch, cx:cx + cw]
                col_sum = sub.sum(axis=0)
                ini, fin = round(cw * 0.35), round(cw * 0.65)
                corte_x = ini + int(np.argmin(col_sum[ini:fin]))
                cajas.append((cx, cy, corte_x, ch, np.array([cx + corte_x / 2, centroide[1]]), sub[:, :corte_x]))
                cajas.append((cx + corte_x, cy, cw - corte_x, ch, np.array([cx + corte_x + (cw - corte_x) / 2, centroide[1]]), sub[:, corte_x:]))
    else:
        cajas = candidatos

    # 7. Ordenar de izquierda a derecha según coordenada x.
    cajas.sort(key=lambda c: c[0])

    # Dibujar cajas delimitadoras y centroides sobre la placa interior.
    anotada = interior_bgr.copy()
    caracteres_recortados = []
    for cx, cy, cw, ch, centroide, recorte_char in cajas:
        cv2.rectangle(anotada, (cx, cy), (cx + cw, cy + ch), (0, 255, 0), 2)
        cv2.circle(anotada, tuple(np.int32(centroide)), 3, (0, 0, 255), -1)
        caracteres_recortados.append(recorte_char)

    # Mapa de color para visualizar las etiquetas.
    etiquetas_color = cv2.applyColorMap(
        np.uint8(255 / max(1, num_labels) * labels), cv2.COLORMAP_JET
    )

    etapas = {
        'Placa interior (3x)': gris,
        f'Adaptativo (b={bloque})': binaria,
        'Apertura + Sin bordes': limpia,
        'Componentes (etiquetas)': etiquetas_color,
        'Caracteres detectados': anotada,
    }
    return etapas, cajas, caracteres_recortados


def mostrar(eje, titulo, imagen):
    eje.axis('off')
    eje.set_title(titulo, fontsize=10)
    if imagen is None:
        eje.text(0.5, 0.5, 'Sin datos', ha='center')
    elif imagen.ndim == 2:
        eje.imshow(imagen, cmap='gray', vmin=0, vmax=255)
    else:
        eje.imshow(cv2.cvtColor(imagen, cv2.COLOR_BGR2RGB))


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    rutas = sorted(ENTRADA.glob('*_placa.png'))

    if not rutas:
        print(f'No se encontraron placas en {ENTRADA}. Ejecutá primero el 2.a.')
        return

    for ruta in rutas:
        placa_bgr = cv2.imdecode(
            np.fromfile(str(ruta), dtype=np.uint8), cv2.IMREAD_COLOR
        )
        etapas, cajas, caracteres = segmentar_caracteres(placa_bgr)

        nombre_base = ruta.stem.replace('_placa', '')
        print(f'\n{nombre_base}: {len(caracteres)} caracteres segmentados')
        for idx, (cx, cy, cw, ch, _, _) in enumerate(cajas, start=1):
            print(
                f'  Caracter {idx}: x={cx:3d}, y={cy:2d}, {cw:2d}x{ch:2d} | '
                f'aspecto {ch / cw:.2f}'
            )
            cv2.imencode('.png', caracteres[idx - 1])[1].tofile(
                str(SALIDA / f'{nombre_base}_char_{idx}.png')
            )

        # Figura resumen: arriba las etapas, abajo los caracteres individuales ordenados.
        n_chars = max(1, len(caracteres))
        fig = plt.figure(figsize=(14, 6))
        gs = fig.add_gridspec(2, max(5, n_chars))

        for col, (titulo, img_etapa) in enumerate(etapas.items()):
            ax = fig.add_subplot(gs[0, col])
            mostrar(ax, titulo, img_etapa)

        for col, char_img in enumerate(caracteres):
            ax = fig.add_subplot(gs[1, col])
            mostrar(ax, f'Char {col + 1}', char_img)

        fig.suptitle(
            f'{nombre_base}: segmentación de caracteres ({len(caracteres)} detectados)'
        )
        fig.tight_layout()
        fig.savefig(SALIDA / f'{nombre_base}_caracteres.png', dpi=120)
        plt.close(fig)

    print(f'\nResultados guardados en {SALIDA}')


if __name__ == '__main__':
    main()
