"""Ejecutar desde la raíz: python scripts/carga.py. Requiere Docker Desktop activo."""
import csv
import json
import os
import subprocess
import time
from pathlib import Path

RAIZ=Path(__file__).resolve().parents[1]
os.chdir(RAIZ)
resultados=RAIZ/'resultados'
env={**os.environ,'LIMITE_POR_MINUTO':'100000'}


def run(args, entorno=env, archivo=None):
    if archivo:
        with open(archivo,'w',encoding='utf-8') as f: subprocess.run(args,env=entorno,stdout=f,stderr=subprocess.STDOUT,check=True)
    else: subprocess.run(args,env=entorno,check=True)


def compose(*args, **kw): run(['docker','compose',*args],**kw)

filas=[]
try:
    for n in (1,2,3):
        print(f'--- Carga con {n} réplicas de API y modelo ---',flush=True)
        compose('up','-d','--wait','--force-recreate','--scale',f'modelo={n}','--scale',f'api={n}')
        # Mismo número de usuarios, duración y tasa de aparición para las 3 configuraciones.
        pref=f'resultados/carga_{n}'
        cmd=['docker','compose','run','--rm','pruebas','locust','-f','pruebas/locustfile.py','--host','https://gateway','--headless','-u','6','-r','2','-t','60s','--stop-timeout','75','--csv',pref,'--exit-code-on-error','0']
        with open(resultados/f'carga_{n}_log.txt','w',encoding='utf-8') as log, open(resultados/f'carga_{n}_recursos.txt','w',encoding='utf-8') as recursos:
            p=subprocess.Popen(cmd,env=env,stdout=log,stderr=subprocess.STDOUT)
            while p.poll() is None:
                subprocess.run(['docker','stats','--no-stream','--format','{{.Name}} | CPU {{.CPUPerc}} | RAM {{.MemUsage}}'],stdout=recursos,stderr=subprocess.STDOUT,env=env)
                recursos.flush(); time.sleep(8)
            if p.returncode: raise RuntimeError(f'Locust terminó con {p.returncode}; revisar el log.')
        with open(RAIZ/(pref+'_stats.csv'),newline='',encoding='utf-8') as f:
            r=next(x for x in csv.DictReader(f) if x['Name']=='Aggregated')
        total=int(r['Request Count']); fallas=int(r['Failure Count'])
        filas.append({'replicas':n,'p50_ms':r['50%'],'p95_ms':r['95%'],'p99_ms':r['99%'],'req_s':r['Requests/s'],'errores_pct':round(100*fallas/max(total,1),2),'solicitudes':total})
        (resultados/'resumen_carga.json').write_text(json.dumps(filas,indent=2),encoding='utf-8')
        print(filas[-1])
finally:
    # Restaura una réplica y el límite normal definido en .env, incluso si la carga falla.
    normal=os.environ.copy(); normal.pop('LIMITE_POR_MINUTO',None)
    compose('up','-d','--wait','--force-recreate','--scale','modelo=1','--scale','api=1',entorno=normal)
