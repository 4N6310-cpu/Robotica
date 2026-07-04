# test_serial.py
# Script de prueba rápida de comunicación serial entre el PC y el Arduino UNO.
# Permite validar que los comandos básicos 'C' (Cerrar) y 'S' (Abrir) 
# operen correctamente los servomotores antes de correr el sistema completo.

import serial
import time
import config

def realizar_prueba_serial():
    print("==================================================")
    print("      PRUEBA DE COMUNICACIÓN DIRECTA SERIAL       ")
    print("==================================================")
    
    puerto = config.SERIAL_PORT
    baudios = config.BAUDRATE
    
    print(f"Intentando abrir el puerto: {puerto} a {baudios} baudios...")
    
    try:
        # Inicializar la conexión serial
        # Definimos un timeout de 2 segundos para las operaciones de lectura/escritura
        arduino = serial.Serial(port=puerto, baudrate=baudios, timeout=2)
        
        # IMPORTANTE: Arduino se reinicia al abrir la conexión serial por DTR.
        # Esperamos 2 segundos para dar tiempo a que cargue el firmware.
        print("Puerto abierto. Esperando 2 segundos para el reinicio de Arduino...")
        time.sleep(2)
        
        # Leer cualquier mensaje de inicio enviado por Arduino (si existe en el buffer)
        if arduino.in_waiting > 0:
            mensaje_inicio = arduino.readline().decode('utf-8', errors='ignore').strip()
            print(f"Respuesta de Arduino: \"{mensaje_inicio}\"")
            
        print("\n--- Iniciando Envío de Comandos de Prueba ---")
        
        # 1. Enviar comando 'C' (Cerrar pinza)
        print("Enviando carácter 'C' (Cerrar pinza)...")
        arduino.write(b'C')
        
        # Esperar respuesta de confirmación de Arduino y mostrarla
        time.sleep(0.5)
        if arduino.in_waiting > 0:
            respuesta = arduino.readline().decode('utf-8', errors='ignore').strip()
            print(f"Respuesta de Arduino: \"{respuesta}\"")
            
        # Esperar 1 segundo tal como se solicita en las instrucciones
        print("Esperando 1 segundo...")
        time.sleep(1.0)
        
        # 2. Enviar comando 'S' (Abrir pinza / detener)
        print("Enviando carácter 'S' (Abrir pinza y detener)...")
        arduino.write(b'S')
        
        # Esperar respuesta de confirmación de Arduino y mostrarla
        time.sleep(0.5)
        if arduino.in_waiting > 0:
            respuesta = arduino.readline().decode('utf-8', errors='ignore').strip()
            print(f"Respuesta de Arduino: \"{respuesta}\"")
            
        print("\n--- Prueba Finalizada ---")
        
    except serial.SerialException as e:
        print(f"\nError de comunicación Serial: No se pudo abrir o comunicar en el puerto '{puerto}'.")
        print(f"Detalle del error: {e}")
        print("Por favor, asegúrate de que:")
        print("  1. El Arduino está conectado físicamente a la PC por cable USB.")
        print("  2. El puerto COM definido en 'config.py' es el correcto.")
        print("  3. Ningún otro programa (como el Monitor Serie de Arduino IDE) está ocupando el puerto.")
        
    except Exception as e:
        print(f"\nOcurrió un error inesperado durante la prueba: {e}")
        
    finally:
        # Garantizar el cierre ordenado de la conexión serial
        if 'arduino' in locals() and arduino.is_open:
            arduino.close()
            print("Conexión serial cerrada de forma limpia.")

if __name__ == "__main__":
    realizar_prueba_serial()
