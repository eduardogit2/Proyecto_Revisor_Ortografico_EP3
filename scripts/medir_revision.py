"""Piloto de revisión humana: dos revisores, diez imágenes, sin instalar dependencias."""
import argparse
import csv
import json
import math
import os
from pathlib import Path
from statistics import median, mean
from time import perf_counter
import webbrowser

RAIZ = Path(__file__).resolve().parents[1]
RESULTADOS = RAIZ / 'resultados'
# Dos grupos equivalentes en presencia de faltas y variedad de dificultad.
GRUPO_1 = ['img_006.png','img_031.png','img_047.png','img_023.png','img_046.png']
GRUPO_2 = ['img_022.png','img_071.png','img_079.png','img_037.png','img_125.png']
DECISIONES = {'1':'APROBAR','2':'CORREGIR','3':'REVISION_MANUAL'}
CAMPOS = ['revisor','archivo','metodo','segundos','decision','observacion']


def plan(revisor):
    # Cada revisor ve cada pieza una sola vez; ambos métodos aparecen para cada pieza.
    if revisor == 'A':
        return [(a,'manual') for a in GRUPO_1] + [(a,'asistido') for a in GRUPO_2]
    return [(a,'asistido') for a in GRUPO_1] + [(a,'manual') for a in GRUPO_2]


def leer(path):
    if not path.exists(): return []
    with path.open(newline='',encoding='utf-8-sig') as f:
        return list(csv.DictReader(f, delimiter=';'))


def mostrar(p):
    if os.name == 'nt': os.startfile(str(p))
    else: webbrowser.open(p.resolve().as_uri())


def medir(revisor):
    RESULTADOS.mkdir(exist_ok=True)
    destino = RESULTADOS / f'revision_{revisor}.csv'
    anteriores = leer(destino)
    terminadas = {r['archivo'] for r in anteriores}
    print('Revisor', revisor, '|',len(terminadas),'de 10 ya guardadas.')
    print('No consulte etiquetas ni resultados previos. Manual: sin IA. Asistido: use dashboard y compruebe visualmente la pieza. En ambos casos, decida si puede publicarse.')
    print('El cronómetro incluye abrir/cargar, revisar y decidir; no incluye registrar el código de decisión.')
    for archivo, metodo in plan(revisor):
        if archivo in terminadas: continue
        imagen = RAIZ / 'datos' / 'imagenes' / archivo
        if not imagen.is_file(): raise FileNotFoundError(imagen)
        print('\n',archivo,'|',metodo.upper())
        if metodo=='asistido':
            print('Abra el dashboard y tenga lista la carpeta de imágenes, sin cargar ni analizar todavía.')
            webbrowser.open('http://localhost:8501')
        input('ENTER cuando esté listo para iniciar el cronómetro. ')
        inicio = perf_counter()
        if metodo=='manual': mostrar(imagen)
        else: print('Cargue ahora:', imagen)
        input('Revise la pieza. Cuando haya tomado la decisión final, vuelva a esta terminal y pulse ENTER. ')
        segundos = round(perf_counter()-inicio, 2)
        while True:
            eleccion = input('Decisión: 1=APROBAR, 2=CORREGIR, 3=REVISION_MANUAL: ').strip()
            if eleccion in DECISIONES: break
        observacion = input('Observación (opcional): ').strip()
        nuevo = not destino.exists()
        # UTF-8 sin BOM para evitar marcas dentro de archivos al agregar filas.
        with destino.open('a',newline='',encoding='utf-8') as f:
            wr = csv.DictWriter(f,fieldnames=CAMPOS,delimiter=';')
            if nuevo: wr.writeheader()
            wr.writerow(dict(revisor=revisor,archivo=archivo,metodo=metodo,segundos=segundos,decision=DECISIONES[eleccion],observacion=observacion))
        print(f'Guardado: {segundos:.2f} s. Puede cerrar el programa y continuar luego.')
    print('Revisor terminado:',destino)


def resumir():
    with (RAIZ/'datos'/'etiquetas.csv').open(newline='',encoding='utf-8-sig') as f:
        etiquetas = {r['archivo']:r for r in csv.DictReader(f)}
    datos = []
    for revisor in ('A','B'):
        filas = leer(RESULTADOS/f'revision_{revisor}.csv')
        esperado = set(plan(revisor))
        obtenido = {(r['archivo'],r['metodo']) for r in filas}
        if len(filas)!=10 or obtenido!=esperado or any(r['revisor']!=revisor for r in filas):
            raise SystemExit(f'Faltan registros o hay duplicados en revision_{revisor}.csv. Deben ser 10 filas del plan.')
        datos.extend(filas)
    resumen = {}
    for metodo in ('manual','asistido'):
        filas = [r for r in datos if r['metodo']==metodo]
        tiempos = [float(r['segundos']) for r in filas]
        if any(not math.isfinite(t) or t<=0 for t in tiempos): raise SystemExit('Tiempo inválido.')
        if any(r['decision'] not in DECISIONES.values() for r in filas): raise SystemExit('Decisión inválida.')
        fn = sum(r['decision']=='APROBAR' and etiquetas[r['archivo']]['tiene_faltas']=='1' for r in filas)
        fp = sum(r['decision']!='APROBAR' and etiquetas[r['archivo']]['tiene_faltas']=='0' for r in filas)
        positivos = sum(etiquetas[r['archivo']]['tiene_faltas']=='1' for r in filas)
        resumen[metodo] = {'piezas':len(filas),'mediana_s':round(median(tiempos),2),'promedio_s':round(mean(tiempos),2),
                           'falsas_aprobaciones':fn,'piezas_con_faltas':positivos,'derivaciones_o_correcciones_innecesarias':fp,
                           'accuracy_decision_binaria_pct':round(100*(len(filas)-fn-fp)/len(filas),2),
                           'revision_manual':sum(r['decision']=='REVISION_MANUAL' for r in filas)}
    m,a=resumen['manual'],resumen['asistido']
    ahorro = round(100*(m['mediana_s']-a['mediana_s'])/m['mediana_s'],2)
    salida={'diseno':'Piloto cruzado: 2 revisores, 10 piezas por método, mismas piezas, orden invertido; cada revisor ve cada imagen una vez.',
            **resumen,'ahorro_mediana_pct':ahorro,'meta_20_pct_sin_mas_falsas_aprobaciones':ahorro>=20 and a['falsas_aprobaciones']<=m['falsas_aprobaciones'],
            'limitacion':'Muestra pequeña y sintética, tiempo incluye interacción con la herramienta. No demuestra ahorro generalizable en la institución.'}
    (RESULTADOS/'mejora_proceso_empresarial.json').write_text(json.dumps(salida,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(salida,ensure_ascii=False,indent=2))
    print('Guardado en resultados/mejora_proceso_empresarial.json')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('accion',choices=['A','B','resumen'])
    a=p.parse_args().accion
    resumir() if a=='resumen' else medir(a)
