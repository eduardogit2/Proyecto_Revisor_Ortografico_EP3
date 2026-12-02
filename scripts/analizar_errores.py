"""Audita las 60 imágenes de test con el modelo original; no modifica el modelo."""
import csv
import json
from collections import Counter
from pathlib import Path
import sys

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from entrenamiento.comun import cargar_etiquetas, ocr_de_todas, emparejar
from app.modelo import RevisorOrtografico, extraer_palabra, distancia_edicion


def main():
    revisor = RevisorOrtografico.cargar(RAIZ / 'modelo')
    filas = cargar_etiquetas(RAIZ / 'datos', 'test')
    ocr = ocr_de_todas(filas, RAIZ / 'datos', revisor.params['psm'], revisor.params['idioma_ocr'])
    casos = []
    totales = Counter()
    for fila in filas:
        nombre = fila['archivo']
        tokens = ocr[nombre]
        r = revisor.revisar_palabras(tokens)
        reales = [w.lower() for w in fila['palabras_con_falta'].split('|') if w]
        correctas = [w for w in fila['palabras_correctas'].split('|') if w]
        correcciones = dict(zip(reales, correctas))
        marcadas = [f['palabra'].lower() for f in r['faltas']]
        pares = emparejar(marcadas, reales)
        faltan = list(reales)
        sobran = list(marcadas)
        for m, v in pares:
            faltan.remove(v)
            sobran.remove(m)
        totales.update({'VP_palabra': len(pares), 'FN_palabra': len(faltan), 'FP_palabra': len(sobran)})
        real_pos = fila['tiene_faltas'] == '1'
        pred_pos = r['decision'] != 'APROBAR'
        tipo = 'VP' if real_pos and pred_pos else 'FN' if real_pos else 'FP' if pred_pos else 'VN'
        totales['imagen_' + tipo] += 1
        if faltan or sobran or tipo in ('FP', 'FN'):
            detalle = []
            for w in faltan:
                candidatos = []
                for t in tokens:
                    base = extraer_palabra(t.texto)
                    if base and (distancia_edicion(base, w) <= 1 or base.lower() == correcciones.get(w, '').lower()):
                        evaluacion = revisor.evaluar_palabra(t)
                        candidatos.append({'token_ocr': t.texto, 'confianza': t.conf,
                                          'estado': evaluacion['estado'] if evaluacion else 'no_revisable'})
                detalle.append({'falta_real': w, 'correccion': correcciones.get(w, ''),
                                'tokens_ocr_cercanos': candidatos})
            casos.append({'archivo': nombre, 'dificultad': fila['dificultad'], 'texto_etiquetado': fila['texto'],
                          'texto_ocr': r['texto_detectado'], 'decision': r['decision'], 'clasificacion_imagen': tipo,
                          'faltas_reales': reales, 'faltas_omitidas': detalle, 'marcas_sin_correspondencia': sobran,
                          'faltas_detectadas': r['faltas'], 'dudosas': r['dudosas']})
    resultado = {'modelo': revisor.meta.get('version'), 'particion': 'test', 'imagenes': len(filas),
                 'totales': dict(totales), 'casos': casos,
                 'nota': 'Se usa el emparejamiento del evaluador original (distancia de edición <= 1). Los tokens cercanos son pistas, no prueban la causa de una omisión.'}
    destino = RAIZ / 'resultados' / 'analisis_errores.json'
    destino.parent.mkdir(exist_ok=True)
    destino.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding='utf-8')
    with (destino.parent / 'analisis_errores.csv').open('w', newline='', encoding='utf-8-sig') as f:
        wr = csv.writer(f, delimiter=';')
        wr.writerow(['archivo','dificultad','clasificacion_imagen','decision','faltas_reales','omitidas','marcas_sin_correspondencia','texto_ocr'])
        for c in casos:
            wr.writerow([c['archivo'],c['dificultad'],c['clasificacion_imagen'],c['decision'], '|'.join(c['faltas_reales']), '|'.join(x['falta_real'] for x in c['faltas_omitidas']), '|'.join(c['marcas_sin_correspondencia']),c['texto_ocr']])
    print('Totales:', dict(totales))
    for c in casos:
        print(c['archivo'], c['decision'], 'omitidas:', [x['falta_real'] for x in c['faltas_omitidas']], 'marcas adicionales:', c['marcas_sin_correspondencia'])
    print('Evidencias guardadas en resultados/analisis_errores.json y .csv')

if __name__ == '__main__':
    main()
