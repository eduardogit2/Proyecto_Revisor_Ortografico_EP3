import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def main():
    # El verificador agota el rate limit. Empezamos con el contador limpio.
    print('Reiniciando la API (se limpia el historial en memoria).', flush=True)
    subprocess.run(['docker', 'compose', 'restart', 'api'], cwd=RAIZ, check=True)
    subprocess.run(['docker', 'compose', 'up', '-d', '--no-deps', '--wait', 'api'], cwd=RAIZ, check=True)

    destino = RAIZ / 'resultados' / 'contrato_docker.txt'
    comando = ['docker', 'compose', 'run', '--rm', 'pruebas', 'sh', '-c',
               'python verificar_contrato.py --url https://gateway --clave "$API_KEY" --limite "$LIMITE_POR_MINUTO"']
    with destino.open('w', encoding='utf-8') as archivo:
        proceso = subprocess.run(comando, cwd=RAIZ, stdout=archivo, stderr=subprocess.STDOUT)
    print(destino.read_text(encoding='utf-8'))
    return proceso.returncode


if __name__ == '__main__':
    sys.exit(main())
