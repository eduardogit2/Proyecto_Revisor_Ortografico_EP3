"""Mide memoria de lectura antes/después: archivo mayor al límite permitido.
La versión antes es una implementación de referencia ingenua, no un despliegue anterior.
"""
import json
import tempfile
import time
import tracemalloc
from pathlib import Path
from statistics import median
from app.api import MAX_BYTES


def medir(f, acotada):
    muestras=[]
    for _ in range(7):
        f.seek(0)
        tracemalloc.start()
        t=time.perf_counter()
        datos=f.read(MAX_BYTES+1) if acotada else f.read()
        rechazada=len(datos)>MAX_BYTES
        ms=(time.perf_counter()-t)*1000
        _,pico=tracemalloc.get_traced_memory()
        tracemalloc.stop()
        assert rechazada
        muestras.append((ms,pico))
        del datos
    return {'mediana_ms':round(median(x[0] for x in muestras),3), 'pico_memoria_mib':round(median(x[1] for x in muestras)/1024**2,3)}

with tempfile.TemporaryFile() as f:
    for _ in range(7):
        f.write(b'x'*1024**2)
    f.flush()
    a,b=medir(f,False),medir(f,True)
resultado={'archivo_mib':7,'repeticiones':7,'antes_lectura_completa':a,'despues_lectura_acotada':b,
           'reduccion_memoria_pct':round(100*(1-b['pico_memoria_mib']/a['pico_memoria_mib']),2),
           'alcance':'Solo asignaciones Python de la lectura; no incluye multipart, gateway ni OCR.'}
(Path(__file__).resolve().parents[1]/'resultados'/'mejora_validacion.json').write_text(json.dumps(resultado,indent=2),encoding='utf-8')
print(json.dumps(resultado,indent=2))
