import io
import os

import requests
import streamlit as st
from PIL import Image, ImageDraw, ImageOps

API = os.getenv('API_URL', 'https://localhost:8443').rstrip('/')
HEADERS = {'X-API-Key': os.environ['API_KEY']}
VERIFY = os.getenv('API_CA', 'true')
VERIFY = True if VERIFY.lower() == 'true' else VERIFY


def llamada(metodo, ruta, **kwargs):
    respuesta = requests.request(
        metodo, API + ruta, headers=HEADERS, timeout=75, verify=VERIFY, **kwargs
    )
    if not respuesta.ok:
        try:
            detalle = respuesta.json().get('detail', respuesta.reason)
        except ValueError:
            detalle = respuesta.reason
        raise ValueError(f'API {respuesta.status_code}: {detalle}')
    return respuesta.json()


def marcar(datos, resultado):
    imagen = ImageOps.exif_transpose(Image.open(io.BytesIO(datos))).convert('RGB')
    dibujo = ImageDraw.Draw(imagen)
    for grupo, color in [('faltas', '#dc2626'), ('dudosas', '#eab308')]:
        for palabra in resultado.get(grupo, []):
            caja = palabra['caja']
            dibujo.rectangle(
                (caja['x'], caja['y'], caja['x'] + caja['ancho'], caja['y'] + caja['alto']),
                outline=color, width=max(3, imagen.width // 300)
            )
    return imagen


def mostrar_resultado(datos, resultado):
    avisos = {'APROBAR': st.success, 'CORREGIR': st.error, 'REVISION_MANUAL': st.warning}
    decision = resultado['decision']
    avisos[decision](decision + ' · ' + resultado['motivo_decision'])

    resumen = resultado['resumen']
    a, b, c, d = st.columns(4)
    a.metric('Palabras revisadas', resumen['palabras_revisadas'])
    b.metric('Faltas', resumen['faltas'])
    c.metric('Dudosas', resumen['dudosas'])
    d.metric('Latencia API', f"{resultado['latencia_ms']} ms")

    izquierda, derecha = st.columns(2)
    izquierda.image(marcar(datos, resultado), caption='Rojo: falta · Amarillo: dudosa')
    with derecha:
        st.subheader('Palabras marcadas')
        filas = []
        for grupo, estado in [('faltas', 'Falta'), ('dudosas', 'Dudosa')]:
            for palabra in resultado.get(grupo, []):
                filas.append({
                    'Estado': estado,
                    'Palabra': palabra['palabra'],
                    'Sugerencias': ', '.join(palabra.get('sugerencias', [])),
                    'Motivo': palabra['motivo']
                })
        if filas:
            st.dataframe(filas, hide_index=True, use_container_width=True)
        else:
            st.info('No hay palabras marcadas.')
        st.text_area('Texto detectado', resultado['texto_detectado'], disabled=True)
    st.caption('La decisión es una recomendación. Una persona conserva la responsabilidad editorial.')


st.set_page_config(page_title='Revisor de piezas gráficas', layout='wide')
st.title('Revisión ortográfica de piezas gráficas')
st.caption('Dirección de Comunicaciones · Apoyo a la publicación de afiches y banners')

revision, seguimiento = st.tabs(['Revisar imagen', 'Historial y métricas'])
with revision:
    archivo = st.file_uploader('Seleccione PNG o JPEG (máximo 5 MB)', type=['png', 'jpg', 'jpeg'])
    if archivo:
        datos = archivo.getvalue()
        if st.button('Analizar imagen', type='primary'):
            st.session_state.pop('revision', None)
            try:
                with st.spinner('Analizando texto...'):
                    resultado = llamada('POST', '/v1/revisiones', files={
                        'archivo': (archivo.name, datos, archivo.type)
                    })
                st.session_state['revision'] = (datos, resultado)
            except (requests.RequestException, ValueError) as error:
                st.error(str(error))

        guardada = st.session_state.get('revision')
        if guardada and guardada[0] == datos:
            mostrar_resultado(datos, guardada[1])
        else:
            try:
                st.image(datos, caption='Vista previa', width=500)
            except Exception:
                st.warning('No se pudo mostrar la vista previa.')

with seguimiento:
    st.caption('Datos en memoria de una réplica. No representan el total global si se escala.')
    if st.button('Actualizar historial y métricas'):
        try:
            metricas = llamada('GET', '/v1/metricas')
            historial = llamada('GET', '/v1/revisiones')
            columnas = st.columns(3)
            for columna, p in zip(columnas, ['p50', 'p95', 'p99']):
                columna.metric(p, f"{metricas['latencia_ms'][p]} ms")
            st.write(f"Revisiones exitosas: {metricas['revisiones_exitosas']} · Errores de modelo: {metricas['errores_modelo']}")
            decisiones = metricas['decisiones']
            if decisiones:
                st.bar_chart({'decision': list(decisiones), 'cantidad': list(decisiones.values())},
                             x='decision', y='cantidad')
            if historial:
                st.dataframe(historial, hide_index=True, use_container_width=True)
            else:
                st.info('Aún no hay revisiones.')
        except (requests.RequestException, ValueError) as error:
            st.error(str(error))
