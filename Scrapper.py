from playwright.sync_api import sync_playwright
import json
import re

URL = "https://vismet.cr2.cl/"

# Lista de fechas para el scrapping
fechas = [
    "16/06/2025",
    "12/06/2025",
    "13/06/2024",
    "21/06/2024",
    "04/07/2020"

]


# Lista de códigos de las estaciones que se encunetran en la R.M
codigos_validos = {
    "330162", "AG736", "330118", "AG688", "AG740", "330021", "330077", "330114", "330020", "330019", "AG373", "AG730", "AG162", "330122", "330112", "AG42", "330071", "AG46", "AG285", "AG43", "AG221", "330160", "AG738"
}

# Estructura para almacenar los resultados
resultado_final = {}

# Función para procesar las respuestas de las solicitudes realizadas por el navegador
def procesar_response(json_data, fecha_actual):
    for entry in json_data:
        station = entry["station"]
        national = station["nationalCode"]

        # ignorar estaciones que no se necesitan (no están en la lista)
        if national not in codigos_validos:
            continue

        # Se agrega a los resultados las estaciones que todavían no se hayan agregado
        if national not in resultado_final:
            resultado_final[national] = {
                "latitud": station["latitude"],
                "longitud": station["longitude"],
                "altura": station["altitude"],
                "resultados": {}  # fechas con valores de lluvia para las 24 horas (00:00-23:00)
            }

        # Se inicializa la lista vacía si no existe la fecha
        if fecha_actual not in resultado_final[national]["resultados"]:
            resultado_final[national]["resultados"][fecha_actual] = []

        # Se guarda el valor en orden de llegada
        valor = entry.get("aggregatedValue", None)
        resultado_final[national]["resultados"][fecha_actual].append(valor)


# Automatización del proceso de interactuar con la página para generar las solicitudes desde el navegador
with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    page = browser.new_page()

    # Capturar las respuestas
    def handle_response(response):
        url = response.url
        if "/api/measure/" in url:
            try:
                data = response.json()

                procesar_response(data, fecha_global)

            except:
                pass

    page.on("response", handle_response)

    # Se ingresa al sitio
    page.goto(URL, wait_until="networkidle")

    # Input de fecha
    fecha_input = page.locator("input[placeholder='Select a date']")

    # Selector de hora
    hora_select = page.locator(".time-input select")

    # Input de rango de horas
    horas_input = page.locator("input[type=number]")

    # Botón “Ver resultados”
    boton = page.locator("button.verresultados")

    # Se realiza el procedimiento para las fechas designadas
    for fecha_global in fechas:
        #print(f"Procesando fecha {fecha_global}...")

        # Se selecciona la fecha
        fecha_input.click()
        fecha_input.fill(fecha_global)
        fecha_input.press("Enter")

        # Por cada hora del día (0–23 horas)
        for hora in range(24):
            hora_global = str(hora*60) # La hora en el html tiene valores multiplos de 60: 60, 120, 180, 240.....

            #print(f"   → Hora {hora_global}:00")

            # Esperar a que el dropdown de hora se repueble después de cambiar fecha
            hora_select = page.locator(".time-input select")

            # Se selecciona la hora
            hora_select.select_option(hora_global)

            # Se mantiene el rango de horas siempre 1
            horas_input.fill("1")

            # Click en el boton para ver resultados
            boton.click()

            page.wait_for_timeout(2500)  # esperar respuestas

    browser.close()

#Función para gurdar los resultados en un json
def dump_vismet(filename, data):
    with open(filename, "w", encoding="utf-8") as f:

        text = json.dumps(data, ensure_ascii=False, indent=4)

        text = re.sub(r'\[\s*([0-9.,\snull]+?)\s*\]', lambda m: "[" + ",".join(x.strip() for x in m.group(1).split(",")) + "]", text)

        f.write(text)

dump_vismet("datos_vismet.json", resultado_final)

print("\n Proceso completo.")