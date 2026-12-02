import os,sys,threading,time,subprocess
from pathlib import Path
import uvicorn,requests
from fastapi import FastAPI,Request
from app.api import crear_app
from pruebas.test_api import simulado
modelo=FastAPI()
@modelo.post('/invocations')
async def invocar(r:Request): return simulado(await r.body(),r.headers.get('content-type'))
api=crear_app('test-local',60,'http://127.0.0.1:18080')
servers=[]
for obj,port in [(modelo,18080),(api,18000)]:
    s=uvicorn.Server(uvicorn.Config(obj,host='127.0.0.1',port=port,log_level='warning')); servers.append(s); threading.Thread(target=s.run,daemon=True).start()
for _ in range(50):
    if all(s.started for s in servers):break
    time.sleep(.1)
try:
    r=subprocess.run([sys.executable,'verificar_contrato.py','--url','http://127.0.0.1:18000','--clave','test-local','--limite','60'],capture_output=True,text=True,timeout=30)
    print(r.stdout,r.stderr); Path('resultados/contrato_local_simulado.txt').write_text('API real HTTP; servidor de modelo simulado. No prueba OCR ni Docker.\n'+r.stdout,encoding='utf-8');sys.exit(r.returncode)
finally:
    for s in servers:s.should_exit=True
