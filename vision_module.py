import cv2
import time
import config

# Carga del clasificador preentrenado de Haar Cascade
xml_caras = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
clasificador_rostros = cv2.CascadeClassifier(xml_caras)

# Variables globales para control de tiempo (time-gating) y persistencia visual en GUI
ultimo_procesamiento = 0.0
ultima_deteccion = None  # Almacena (x, y, w, h, texto_pantalla, color_texto, centro_x)
ultimo_comando = 'S'

def escanear_camaras_disponibles(limite=5):
    camaras_disponibles = []
    for i in range(limite):
        temp_cap = cv2.VideoCapture(i)
        if temp_cap.isOpened():
            camaras_disponibles.append(i)
            temp_cap.release()
    return camaras_disponibles

def inicializar_camara(indice_camara):
    cap = cv2.VideoCapture(indice_camara)
    if not cap.isOpened():
        camaras = escanear_camaras_disponibles()
        if len(camaras) > 0:
            cap = cv2.VideoCapture(camaras[0])
    return cap

def procesar_frame_para_control(frame):
    global ultimo_procesamiento, ultima_deteccion, ultimo_comando
    
    if frame is None:
        return None, 'S'
        
    alto, ancho, _ = frame.shape
    
    # Zonas de giro (40% - 60%)
    limite_izq = int(ancho * 0.40)
    limite_der = int(ancho * 0.60)
    
    # Dibujar líneas divisorias de zonas siempre
    cv2.line(frame, (limite_izq, 0), (limite_izq, alto), (255, 255, 255), 1)
    cv2.line(frame, (limite_der, 0), (limite_der, alto), (255, 255, 255), 1)
    
    ahora = time.time()
    
    if ahora - ultimo_procesamiento >= 1.0:
        ultimo_procesamiento = ahora
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        # Operación costosa: detección de rostros
        rostros = clasificador_rostros.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(60, 60))
        
        if len(rostros) > 0:
            (x, y, w, h) = rostros[0]
            centro_x = x + (w // 2)
            
            # --- LÓGICA DE CONTROL AJUSTADA ---
            if centro_x < limite_izq:
                ultimo_comando = 'L'
                texto_pantalla = "Giro: Izquierda (L)"
                color_texto = (0, 255, 255)
            elif centro_x > limite_der:
                ultimo_comando = 'R'
                texto_pantalla = "Giro: Derecha (R)"
                color_texto = (0, 255, 255)
            else:
                # Zona Central: Evaluación de distancia
                if w < 200:
                    ultimo_comando = 'B'
                    texto_pantalla = "Distancia: Retroceder (B)"
                    color_texto = (255, 0, 0)
                elif w > 240:
                    ultimo_comando = 'F'
                    texto_pantalla = "Distancia: Avanzar (F)"
                    color_texto = (0, 255, 0)
                else:
                    ultimo_comando = 'S'
                    texto_pantalla = "Estado: Estable (S)"
                    color_texto = (255, 255, 255)
            
            ultima_deteccion = (x, y, w, h, texto_pantalla, color_texto, centro_x)
        else:
            ultimo_comando = 'S'
            ultima_deteccion = None
            
        comando_retornar = ultimo_comando
    else:
        # Se retorna None para no enviar ningún comando serial si está dentro de la ventana de 1.0s
        comando_retornar = None
        
    # Dibujar la información visual para mantener la fluidez de la interfaz
    if ultima_deteccion is not None:
        (x, y, w, h, texto_pantalla, color_texto, centro_x) = ultima_deteccion
        cv2.rectangle(frame, (x, y), (x + w, y + h), (255, 255, 0), 2)
        cv2.circle(frame, (centro_x, y + (h // 2)), 5, (0, 0, 255), -1)
        cv2.putText(frame, texto_pantalla, (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color_texto, 2)
    else:
        cv2.putText(frame, "Sin deteccion - Parado (S)", (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        
    return frame, comando_retornar

if __name__ == "__main__":
    captura = inicializar_camara(config.IRIUN_CAMERA_INDEX)
    if captura is not None:
        while True:
            ret, frame = captura.read()
            if not ret: break
            frame, cmd = procesar_frame_para_control(frame)
            cv2.imshow("Control Robotico - Final", frame)
            if cv2.waitKey(1) & 0xFF == ord('q'): break
        captura.release()
        cv2.destroyAllWindows()