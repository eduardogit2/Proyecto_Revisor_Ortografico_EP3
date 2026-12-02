"""Experimento: compara umbral OCR original (0) y 60, sin alterar el modelo entregado."""
import json
import sys
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from comun import cargar_etiquetas, ocr_de_todas, calcular_metricas
from app.modelo import RevisorOrtografico

RAIZ=Path(__file__).resolve().parents[1]
rev=RevisorOrtografico.cargar(RAIZ/'modelo')
filas=cargar_etiquetas(RAIZ/'datos','test')
ocr=ocr_de_todas(filas, RAIZ/'datos',psm=rev.params['psm'],idioma=rev.params['idioma_ocr'])
original=rev.params['conf_ocr_min']
salida={'particion':'test','nota':'Experimento exploratorio; confirmar en un conjunto nuevo antes de adoptar el cambio.','variantes':{}}
for umbral in [original,60]:
    rev.params['conf_ocr_min']=umbral
    metricas=calcular_metricas(rev,filas,ocr,con_sugerencias=True)
    decisiones=Counter()
    errores=[]
    for f in filas:
        r=rev.revisar_palabras(ocr[f['archivo']])
        decisiones[r['decision']]+=1
        if (r['decision']!='APROBAR') != (f['tiene_faltas']=='1'):
            errores.append({'archivo':f['archivo'],'etiqueta':f['tiene_faltas'],'decision':r['decision'], 'texto_detectado':r['texto_detectado'],'faltas':r['faltas']})
    salida['variantes'][str(umbral)]={'metricas':metricas,'decisiones':dict(decisiones),'errores_imagen':errores}
(RAIZ/'resultados'/'comparacion_ocr.json').write_text(json.dumps(salida,ensure_ascii=False,indent=2),encoding='utf-8')
for k,v in salida['variantes'].items():
    print(k,v['metricas']['todas'],v['decisiones'])
