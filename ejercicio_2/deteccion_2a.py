"""Detección y segmentación automática de la placa patente del TP2, ejercicio 2.a."""
from pathlib import Path

import cv2
import matplotlib
import numpy as np

matplotlib.use('Agg')  # Guarda las figuras sin abrir ventanas.
import matplotlib.pyplot as plt

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / 'Assets' / 'resultados' / 'ejercicio_2a'

# Parámetros ajustados a las imágenes provistas (640 x 360 píxeles).
ALARGAMIENTO = (1.4, 3.0)      # Ancho / alto de la placa (294 x 129 mm: 2.3).
UMBRAL_MU0 = 63                # Media máxima de la clase oscura: el fondo de la placa es negro.
ASPECTO_CARACTER = (1.5, 3.0)  # Alto / ancho de un caracter (material/info_patentes.md).
MIN_CARACTERES = 2


def rect(ancho, alto):
    return cv2.getStructuringElement(cv2.MORPH_RECT, (ancho, alto))


def rellenar_huecos(binaria):
    # Unidad 6, página 29: g = [R_fc(fm)]^c, con el marcador fm igual a 255 - f en el borde y 0 adentro.
    complemento = 255 - binaria
    marcador = np.zeros_like(binaria)
    marcador[[0, -1], :], marcador[:, [0, -1]] = complemento[[0, -1], :], complemento[:, [0, -1]]
    while True:  # Reconstrucción: dilatar el marcador sin salir de la máscara hasta que no cambie.
        siguiente = cv2.min(cv2.dilate(marcador, rect(3, 3)), complemento)
        if np.array_equal(siguiente, marcador):
            return 255 - marcador
        marcador = siguiente


def descriptores(gris, x, y, w, h):
    """Alargamiento, media de la clase oscura y cantidad de caracteres del candidato."""
    # Se mide en el interior del candidato para dejar afuera el marco claro de la placa.
    interior = gris[y + round(h * .15):y + h - round(h * .15), x + round(w * .08):x + w - round(w * .08)]
    # Unidad 3, página 57: Otsu separa caracteres (clase clara) y fondo (clase oscura, media mu0).
    umbral, binaria = cv2.threshold(interior, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    # Unidad 6, página 16: la apertura corta los enlaces finos entre los caracteres y el marco.
    binaria = cv2.morphologyEx(binaria, cv2.MORPH_OPEN, rect(2, 2))
    # Unidad 3, páginas 15 a 19: componentes conectadas con forma de caracter.
    _, _, stats, _ = cv2.connectedComponentsWithStats(binaria, connectivity=8)
    caracteres = sum(1 for _, _, cw, ch, _ in stats[1:]
                     if ch >= 0.4 * interior.shape[0] and ASPECTO_CARACTER[0] <= ch / cw <= ASPECTO_CARACTER[1])
    # Unidad 7, página 22: alargamiento, cociente entre los lados del rectángulo base.
    return w / h, interior[interior <= umbral].mean(), caracteres


def detectar_placa(imagen):
    """Devuelve las etapas intermedias, los candidatos y la caja de la placa (o None)."""
    gris = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY)
    # Unidad 6, página 36, y unidad 3, página 58: top-hat (detalles claros más chicos que el
    # elemento: caracteres y marco) y umbral de Otsu sobre el resultado.
    tophat = cv2.morphologyEx(gris, cv2.MORPH_TOPHAT, rect(9, 9))
    _, binaria = cv2.threshold(tophat, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    clausura = cv2.morphologyEx(binaria, cv2.MORPH_CLOSE, rect(7, 3))   # U6 p17: une caracteres.
    rellena = rellenar_huecos(clausura)
    apertura = cv2.morphologyEx(rellena, cv2.MORPH_OPEN, rect(11, 7))   # U6 p16: borra líneas finas.

    candidatos = []
    for contorno in cv2.findContours(apertura, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
        x, y, w, h = cv2.boundingRect(contorno)  # Unidad 7, página 19: rectángulo base.
        if 400 <= w * h <= 8000:
            alargamiento, mu0, caracteres = descriptores(gris, x, y, w, h)
            es_placa = (ALARGAMIENTO[0] <= alargamiento <= ALARGAMIENTO[1]
                        and mu0 <= UMBRAL_MU0 and caracteres >= MIN_CARACTERES)
            candidatos.append(((x, y, w, h), alargamiento, mu0, caracteres, es_placa))
    aceptados = [c for c in candidatos if c[4]]
    placa = max(aceptados, key=lambda c: c[3])[0] if aceptados else None

    anotada, resultado = imagen.copy(), imagen.copy()
    for (x, y, w, h), *_, es_placa in candidatos:
        cv2.rectangle(anotada, (x, y), (x + w, y + h), (0, 200, 0) if es_placa else (0, 0, 255), 1)
    if placa:  # La apertura redondea las esquinas: se agrega un margen de 10 % y 15 %.
        x, y, w, h = placa
        dx, dy = round(w * .10), round(h * .15)
        x0, y0 = max(0, x - dx), max(0, y - dy)
        x1, y1 = min(gris.shape[1], x + w + dx), min(gris.shape[0], y + h + dy)
        placa = x, y, w, h = x0, y0, x1 - x0, y1 - y0
        cv2.rectangle(resultado, (x, y), (x + w, y + h), (0, 200, 0), 2)
    etapas = {'Escala de grises': gris, 'Top-hat 9x9': tophat, 'Umbral de Otsu': binaria,
              'Clausura 7x3': clausura, 'Relleno de huecos': rellena, 'Apertura 11x7': apertura,
              'Candidatos (verde: aceptado)': anotada, 'Placa detectada': resultado}
    return etapas, candidatos, placa


def mostrar(eje, titulo, imagen):
    eje.axis('off')
    eje.set_title(titulo)
    if imagen is None:
        eje.text(0.5, 0.5, 'No detectada', ha='center')
    elif imagen.ndim == 2:
        eje.imshow(imagen, cmap='gray', vmin=0, vmax=255)
    else:
        eje.imshow(cv2.cvtColor(imagen, cv2.COLOR_BGR2RGB))


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    rutas = sorted((RAIZ / 'Assets').glob('img[0-9][0-9].png'))
    recortes = []
    for ruta in rutas:
        # imdecode/imencode admiten rutas con tildes en Windows (cv2.imread no).
        imagen = cv2.imdecode(np.fromfile(str(ruta), dtype=np.uint8), cv2.IMREAD_COLOR)
        etapas, candidatos, placa = detectar_placa(imagen)
        print(f'\n{ruta.name}: {len(candidatos)} candidatos')
        for (x, y, w, h), alargamiento, mu0, caracteres, es_placa in candidatos:
            print(f'  ({x:3d}, {y:3d}) {w:3d} x {h:2d} | alargamiento {alargamiento:.2f} | '
                  f'mu0 {mu0:5.1f} | caracteres {caracteres} | {"PLACA" if es_placa else "rechazado"}')
        recorte = None
        if placa:
            x, y, w, h = placa
            recorte = imagen[y:y + h, x:x + w]
            cv2.imencode('.png', recorte)[1].tofile(str(SALIDA / f'{ruta.stem}_placa.png'))
            print(f'  Placa en x={x}, y={y}, tamaño {w} x {h} píxeles.')
        recortes.append((ruta.stem, recorte))

        fig, ejes = plt.subplots(3, 3, figsize=(15, 9.5))
        for eje, (titulo, etapa) in zip(ejes.flat, [*etapas.items(), ('Placa segmentada', recorte)]):
            mostrar(eje, titulo, etapa)
        fig.suptitle(f'{ruta.name}: detección de la placa')
        fig.tight_layout()
        fig.savefig(SALIDA / f'{ruta.stem}_etapas.png', dpi=100)
        plt.close(fig)

    fig, ejes = plt.subplots(3, 4, figsize=(12, 6))
    for eje, (nombre, recorte) in zip(ejes.flat, recortes):
        mostrar(eje, nombre, recorte)
    fig.tight_layout()
    fig.savefig(SALIDA / 'resumen_placas.png', dpi=100)
    plt.close(fig)
    detectadas = sum(r is not None for _, r in recortes)
    print(f'\nPlacas detectadas: {detectadas} de {len(recortes)}. Resultados en {SALIDA}')


if __name__ == '__main__':
    main()