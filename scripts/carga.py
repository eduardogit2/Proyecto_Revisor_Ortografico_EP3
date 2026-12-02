import csv
import json
import os
import subprocess
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
RESULTADOS = RAIZ / 'resultados'
ENTORNO_CARGA = {**os.environ, 'LIMITE_POR_MINUTO': '100000'}


def escalar(replicas, entorno):
    subprocess.run([
        'docker', 'compose', 'up', '-d', '--wait', '--force-recreate',
        '--scale', f'modelo={replicas}', '--scale', f'api={replicas}'
    ], cwd=RAIZ, env=entorno, check=True)


def medir(replicas):
    prefijo = f'resultados/carga_{replicas}'
    comando = [
        'docker', 'compose', 'run', '--rm', 'pruebas', 'locust',
        '-f', 'pruebas/locustfile.py', '--host', 'https://gateway',
        '--headless', '-u', '6', '-r', '2', '-t', '60s',
        '--stop-timeout', '75', '--csv', prefijo, '--exit-code-on-error', '0'
    ]
    with (RAIZ / (prefijo + '_log.txt')).open('w', encoding='utf-8') as log, \
         (RAIZ / (prefijo + '_recursos.txt')).open('w', encoding='utf-8') as recursos:
        proceso = subprocess.Popen(comando, cwd=RAIZ, env=ENTORNO_CARGA,
                                   stdout=log, stderr=subprocess.STDOUT)
        while proceso.poll() is None:
            subprocess.run([
                'docker', 'stats', '--no-stream', '--format',
                '{{.Name}} | CPU {{.CPUPerc}} | RAM {{.MemUsage}}'
            ], cwd=RAIZ, stdout=recursos, stderr=subprocess.STDOUT, env=ENTORNO_CARGA)
            recursos.flush()
            time.sleep(8)
        if proceso.returncode:
            raise RuntimeError(f'Locust termino con codigo {proceso.returncode}. Revisar el log.')

    with (RAIZ / (prefijo + '_stats.csv')).open(newline='', encoding='utf-8') as archivo:
        fila = next(x for x in csv.DictReader(archivo) if x['Name'] == 'Aggregated')
    total = int(fila['Request Count'])
    fallas = int(fila['Failure Count'])
    return {
        'replicas': replicas,
        'p50_ms': fila['50%'],
        'p95_ms': fila['95%'],
        'p99_ms': fila['99%'],
        'req_s': fila['Requests/s'],
        'errores_pct': round(100 * fallas / max(total, 1), 2),
        'solicitudes': total
    }


def main():
    filas = []
    try:
        for replicas in (1, 2, 3):
            print(f'Prueba con {replicas} replicas', flush=True)
            escalar(replicas, ENTORNO_CARGA)
            filas.append(medir(replicas))
            (RESULTADOS / 'resumen_carga.json').write_text(json.dumps(filas, indent=2), encoding='utf-8')
            print(filas[-1])
    finally:
        # Volver a una replica con el limite definido en .env.
        normal = os.environ.copy()
        normal.pop('LIMITE_POR_MINUTO', None)
        escalar(1, normal)


if __name__ == '__main__':
    main()
