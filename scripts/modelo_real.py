"""Hito 1: comprueba el modelo real en Docker y guarda respuestas de inferencia."""
import json
from pathlib import Path
import subprocess
import sys

RAIZ = Path(__file__).resolve().parents[1]

def main():
    if '--dentro' not in sys.argv:
        return subprocess.run(['docker','compose','run','--rm','pruebas','python','scripts/modelo_real.py','--dentro'],cwd=RAIZ).returncode
    import requests
    url = 'http://modelo:8080'
    ping = requests.get(url+'/ping',timeout=10)
    ping.raise_for_status()
    resultados = {'ping':ping.json(),'inferencias':[]}
    for nombre in ('img_006.png','img_013.png','img_143.png'):
        datos = (RAIZ/'datos'/'imagenes'/nombre).read_bytes()
        r = requests.post(url+'/invocations',data=datos,headers={'Content-Type':'image/png'},timeout=75)
        r.raise_for_status()
        respuesta = r.json()
        if respuesta.get('decision') not in ('APROBAR','CORREGIR','REVISION_MANUAL'):
            raise RuntimeError('Respuesta inesperada del modelo: '+str(respuesta))
        resultados['inferencias'].append({'archivo':nombre,'respuesta':respuesta})
        print(nombre, respuesta['decision'], respuesta.get('motivo_decision',''))
    destino = RAIZ/'resultados'/'inferencias_modelo_real.json'
    destino.write_text(json.dumps(resultados,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Evidencia guardada:',destino)
    return 0

if __name__ == '__main__':
    sys.exit(main())
