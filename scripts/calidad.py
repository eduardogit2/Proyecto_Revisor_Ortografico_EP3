import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def ejecutar(nombre, *args):
    destino = RAIZ / 'resultados' / nombre
    with destino.open('w', encoding='utf-8') as archivo:
        proceso = subprocess.run(['docker', 'compose', 'run', '--rm', *args],
                                 cwd=RAIZ, stdout=archivo, stderr=subprocess.STDOUT)
    print(destino.read_text(encoding='utf-8'))
    return proceso.returncode


def main():
    # Evita que las pruebas anteriores provoquen errores 429 en la integración.
    print('Reiniciando la API (se limpia el historial en memoria).', flush=True)
    subprocess.run(['docker', 'compose', 'restart', 'api'], cwd=RAIZ, check=True)
    subprocess.run(['docker', 'compose', 'up', '-d', '--no-deps', '--wait', 'api'], cwd=RAIZ, check=True)

    pruebas = ejecutar('pytest_docker.txt', '-e', 'URL_INTEGRACION=https://gateway',
                       'pruebas', 'pytest', 'pruebas', '-v')
    evaluacion = ejecutar('evaluacion_docker.txt', 'pruebas', 'python', 'entrenamiento/evaluar.py',
                          '--salida', 'resultados/evaluacion_repetida.json')
    comparacion = ejecutar('comparacion_ocr.txt', 'pruebas', 'python', 'entrenamiento/comparar_mejora.py')
    return int(any([pruebas, evaluacion, comparacion]))


if __name__ == '__main__':
    sys.exit(main())
