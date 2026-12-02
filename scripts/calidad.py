"""Pruebas reales y reevaluación del OCR. Ejecutar con una réplica y límite normal."""
from pathlib import Path
import subprocess
import sys
R=Path(__file__).resolve().parents[1]

def ejecutar(nombre,*args):
    with open(R/'resultados'/nombre,'w',encoding='utf-8') as f:
        p=subprocess.run(['docker','compose','run','--rm',*args],cwd=R,stdout=f,stderr=subprocess.STDOUT)
    print((R/'resultados'/nombre).read_text(encoding='utf-8'))
    return p.returncode

codigos=[ejecutar('pytest_docker.txt','-e','URL_INTEGRACION=https://gateway','pruebas','pytest','pruebas','-v'),
         ejecutar('evaluacion_docker.txt','pruebas','python','entrenamiento/evaluar.py','--salida','resultados/evaluacion_repetida.json'),
         ejecutar('comparacion_ocr.txt','pruebas','python','entrenamiento/comparar_mejora.py')]
sys.exit(int(any(codigos)))
