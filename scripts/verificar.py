"""Ejecuta verificador original desde el contenedor de pruebas y guarda su salida."""
import subprocess
from pathlib import Path
import sys
RAIZ=Path(__file__).resolve().parents[1]
# El shell expande las variables dentro del contenedor: no se imprime la clave.
cmd=['docker','compose','run','--rm','pruebas','sh','-c','python verificar_contrato.py --url https://gateway --clave "$API_KEY" --limite "$LIMITE_POR_MINUTO"']
with open(RAIZ/'resultados'/'contrato_docker.txt','w',encoding='utf-8') as f:
    p=subprocess.run(cmd,cwd=RAIZ,stdout=f,stderr=subprocess.STDOUT)
print((RAIZ/'resultados'/'contrato_docker.txt').read_text(encoding='utf-8'))
sys.exit(p.returncode)
