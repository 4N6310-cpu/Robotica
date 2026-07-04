# vision_module.py
# Módulo que utiliza OpenCV para capturar el flujo de video (desde una URL de
# 'IP Webcam' o cámara local) y aplicar lógica de visión artificial para el control del robot.

import cv2
import time
import config

# Carga del clasificador preentrenado de Haar Cascade para detección de rostros.
# Este archivo XML está incluido por defecto en la instalación de OpenCV.
xml_caras = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
clasificador_rostros = cv2.CascadeClassifier(xml_caras)

def escanear_camaras_disponibles(limite=5):
    """
    Escanea los índices de cámara en el rango de 0 hasta el límite especificado
    para identificar los dispositivos de video disponibles en el sistema.
    :param limite: int, número máximo de puertos de cámara a probar.
    :return: list, índices de las cámaras que se abrieron correctamente.
    """
    camaras_disponibles = []
    for i in range(limite):
        temp_cap = cv2.VideoCapture(i)
        if temp_cap.isOpened():
            camaras_disponibles.append(i)
            temp_cap.release()
    return camaras_disponibles

def inicializar_camara(indice_camara):
    """
    Inicializa la captura de video usando un índice de dispositivo. 
    Si el índice falla, escanea y utiliza la primera cámara alternativa disponible.
    :param indice_camara: int, índice de la cámara (ej: config.IRIUN_CAMERA_INDEX).
    :return: cv2.VideoCapture, objeto de captura de video.
    """
    print(f"Visión: Intentando conectar a la cámara (Índice {indice_camara})...")
    cap = cv2.VideoCapture(indice_camara)
    
    if not cap.isOpened():
        print(f"Visión: No se pudo abrir la cámara en el índice {indice_camara}.")
        print("Visión: Iniciando escaneo de dispositivos de video conectados...")
        camaras = escanear_camaras_disponibles()
        
        if len(camaras) > 0:
            indice_alternativo = camaras[0]
            print(f"Visión: Cámaras detectadas en el sistema: {camaras}.")
            print(f"Visión: Conectando automáticamente al primer dispositivo disponible (Índice {indice_alternativo}).")
            cap = cv2.VideoCapture(indice_alternativo)
        else:
            print("Error [Visión]: No se detectaron cámaras web activas en el sistema.")
            return None
            
    if cap.isOpened():
        print("Visión: Cámara inicializada con éxito.")
        return cap
    return None

def procesar_frame_para_control(frame):
    """
    Procesa un frame de video usando Haar Cascades para detectar rostros y determinar comandos.
    
    Lógica de Visión Artificial:
    - Si se detecta un rostro en el tercio izquierdo de la imagen: Envía comando 'L' (Izquierda) para rotar base.
    - Si se detecta en el tercio derecho: Envía comando 'R' (Derecha).
    - Si se detecta en el centro: Envía comando 'F' (Adelante) para simular acercamiento.
    - Si no se detecta ningún rostro: Envía comando 'S' (Detener) por seguridad.
    
    :param frame: ndarray, el frame original capturado de la cámara.
    :return: (frame_procesado, comando), el frame con dibujos anotados y la orden de control ('L', 'R', 'F', 'S').
    """
    if frame is None:
        return None, 'S'
        
    # Obtener dimensiones de la imagen
    alto, ancho, _ = frame.shape
    limite_izq = ancho // 3
    limite_der = (ancho // 3) * 2
    
    # Convertir el frame a escala de grises (requisito para el clasificador de rostros)
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    
    # Detectar rostros en el frame
    rostros = clasificador_rostros.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(60, 60) # Ajuste para evitar falsos positivos
    )
    
    comando_detectado = 'S' # Por defecto, si no hay rostros detectados, el robot se detiene
    
    # Dibujar líneas guía para los tercios de la pantalla
    cv2.line(frame, (limite_izq, 0), (limite_izq, alto), (255, 255, 255), 1)
    cv2.line(frame, (limite_der, 0), (limite_der, alto), (255, 255, 255), 1)
    
    # Si se detecta al menos un rostro, procesamos el primero detectado
    if len(rostros) > 0:
        (x, y, w, h) = rostros[0]
        
        # Calcular el punto central del rostro detectado
        centro_x = x + (w // 2)
        centro_y = y + (h // 2)
        
        # Dibujar un rectángulo alrededor del rostro (color cian)
        cv2.rectangle(frame, (x, y), (x + w, y + h), (255, 255, 0), 2)
        # Dibujar el centro del rostro (punto rojo)
        cv2.circle(frame, (centro_x, centro_y), 5, (0, 0, 255), -1)
        
        # Clasificar la orden según la región donde está el rostro
        if centro_x < limite_izq:
            comando_detectado = 'L' # Izquierda
            texto_pantalla = "Comando: Izquierda (L)"
            color_texto = (0, 255, 255) # Amarillo
        elif centro_x > limite_der:
            comando_detectado = 'R' # Derecha
            texto_pantalla = "Comando: Derecha (R)"
            color_texto = (0, 255, 255) # Amarillo
        else:
            comando_detectado = 'F' # Adelante (Acercamiento)
            texto_pantalla = "Comando: Adelante (F)"
            color_texto = (0, 255, 0) # Verde
            
        # Escribir la detección en pantalla
        cv2.putText(frame, texto_pantalla, (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color_texto, 2)
    else:
        # Si no hay rostros en pantalla
        cv2.putText(frame, "Sin deteccion - Comando: Detener (S)", (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        
    return frame, comando_detectado

# Bloque de prueba autónomo
if __name__ == "__main__":
    print("Probando el módulo de visión artificial en una ventana local...")
    
    # Intentar inicializar con la configuración local de Iriun
    captura = inicializar_camara(config.IRIUN_CAMERA_INDEX)
    
    if captura is not None:
        print("Presiona la tecla 'q' en la ventana de video para salir de la prueba.")
        while True:
            ret, frame = captura.read()
            if not ret:
                print("Error al leer el frame de la cámara. Saliendo...")
                break
                
            # Procesar el frame
            frame_procesado, cmd = procesar_frame_para_control(frame)
            
            # Mostrar instrucciones adicionales en la ventana
            cv2.putText(frame_procesado, f"Comando serial generado: '{cmd}'", (20, frame_procesado.shape[0] - 20),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            # Mostrar la ventana interactiva
            cv2.imshow("Prueba de Vision - Antigravity Robot", frame_procesado)
            
            # Salir si se presiona la tecla 'q'
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
                
        # Liberar recursos al finalizar
        captura.release()
        cv2.destroyAllWindows()
        print("Prueba de visión finalizada.")
    else:
        print("No se pudo iniciar el flujo de video de prueba.")
