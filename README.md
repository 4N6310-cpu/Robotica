# Sistema de Control Modular de Brazo Robótico (Voz + Visión + Gemini AI)

Este proyecto implementa una arquitectura modular en Python y Arduino para controlar un brazo robótico de 4 grados de libertad (GDL) mediante el uso concurrente de visión artificial (OpenCV) y control de voz inteligente integrado con la API de Google Gemini.

---

## 📂 Estructura del Proyecto

El proyecto está organizado en los siguientes archivos modulares:

1. **[base_robot.ino](file:///c:/Users/USUARIO/Desktop/Robotica/base_robot.ino)**:
   - Código fuente para Arduino UNO.
   - Controla 4 servomotores (Base, Hombro, Codo, Pinza) a través de señales PWM.
   - Escucha el puerto Serial y ejecuta movimientos de acuerdo con comandos de caracteres únicos.
2. **[config.py](file:///c:/Users/USUARIO/Desktop/Robotica/config.py)**:
   - Archivo de configuración global.
   - Define el puerto COM del Arduino, el Baudrate, el índice de la cámara local y el nombre de micrófono de Iriun Webcam, y la clave de la API de Google Gemini.
3. **[vision_module.py](file:///c:/Users/USUARIO/Desktop/Robotica/vision_module.py)**:
   - Módulo de procesamiento de video con OpenCV.
   - Captura video de Iriun Webcam mediante un índice de dispositivo. Incluye escaneo automático de cámaras de respaldo.
   - Utiliza **Haar Cascades** para detectar el rostro del usuario y generar comandos de dirección en tiempo real según su posición.
4. **[voice_module.py](file:///c:/Users/USUARIO/Desktop/Robotica/voice_module.py)**:
   - Módulo de captura y reconocimiento de voz.
   - Utiliza la librería `SpeechRecognition` para buscar el dispositivo de audio local de Iriun Webcam por su nombre de driver y transcribir de voz a texto en español.
5. **[ai_module.py](file:///c:/Users/USUARIO/Desktop/Robotica/ai_module.py)**:
   - Módulo de IA que integra el SDK de `google-generativeai` (modelo Gemini 1.5 Flash).
   - Traduce frases de lenguaje natural libre ("mueve la pinza", "gira un poco a la izquierda") a uno de los comandos específicos que el robot entiende.
6. **[main.py](file:///c:/Users/USUARIO/Desktop/Robotica/main.py)**:
   - El orquestador principal.
   - Ejecuta de forma concurrente el hilo de reconocimiento de voz y el de visión artificial.
   - Envía los comandos al Arduino a través del puerto serial de manera segura mediante cerrojos de exclusión mutua (`threading.Lock`).

---

## 🛠️ Instalación de Dependencias

Antes de ejecutar el sistema, instala las librerías necesarias de Python. Ejecuta el siguiente comando en tu terminal de comandos de Windows (CMD o PowerShell):

```bash
pip install pyserial opencv-python speechrecognition google-generativeai pyaudio
```

> [!NOTE]
> **Instalación de PyAudio en Windows**:
> Si `pip install pyaudio` devuelve un error, se debe a que la compilación directa requiere herramientas de C++. Puedes solucionarlo instalando el archivo ejecutable binario premontado (wheel) ejecutando:
> ```bash
> pip install pipwin
> pipwin install pyaudio
> ```
> O descargando el `.whl` adecuado para tu versión de Python desde repositorios comunitarios de wheels de Python para Windows.

---

## ⚙️ Configuración y Puesta en Marcha

### 1. Arduino UNO
1. Conecta tu placa Arduino UNO a tu ordenador mediante USB.
2. Abre el software Arduino IDE.
3. Carga el archivo `base_robot.ino` en el IDE.
4. Conecta los servomotores a los pines indicados en el archivo:
   - **Pin 9**: Servo Base (Giro horizontal)
   - **Pin 10**: Servo Hombro (Adelante/Atrás)
   - **Pin 11**: Servo Codo (Arriba/Abajo)
   - **Pin 6**: Servo Pinza (Abrir/Cerrar)
5. Selecciona la placa *Arduino Uno* y el puerto COM correcto, e instala/carga el código en la placa.

### 2. Configuración en Python (`config.py`)
Abre [config.py](file:///c:/Users/USUARIO/Desktop/Robotica/config.py) en un editor de texto y configura:
* `SERIAL_PORT`: El puerto COM asignado a tu Arduino (ej. `'COM3'`).
* `IRIUN_CAMERA_INDEX`: El índice numérico que Windows asigna a la cámara de Iriun Webcam (comúnmente `1` si tienes una webcam integrada en el índice `0`).
* `IRIUN_AUDIO_NAME`: El nombre de driver de audio que crea la app de Iriun (por defecto `'Iriun Webcam Audio'`).
* `GEMINI_API_KEY`: Tu clave de API personal de Google Gemini. Puedes obtener una de manera gratuita en [Google AI Studio](https://aistudio.google.com/). Alternativamente, puedes definirla como variable de entorno llamada `GEMINI_API_KEY`.

---

## 🚀 Ejecución del Sistema

Una vez configurado todo, ejecuta el script principal:

```bash
python main.py
```

### 🎮 Cómo Funciona el Control en Tiempo Real:

1. **Modo Simulación**: Si no tienes un Arduino conectado físicamente, el script lo detectará y se iniciará automáticamente en **Modo Simulación**, imprimiendo los comandos que enviaría en la terminal de la consola.
2. **Control por Visión (Rastreo Facial)**:
   - Se abrirá una ventana de video de OpenCV mostrando la cámara.
   - Coloca tu rostro frente a la cámara. El sistema dibujará un recuadro sobre tu rostro.
   - Si mueves tu rostro al **tercio izquierdo** de la pantalla, se enviará el comando **'L'** (Girar a la izquierda).
   - Si mueves tu rostro al **tercio derecho**, se enviará el comando **'R'** (Girar a la derecha).
   - Si te mantienes en el **centro**, enviará el comando **'F'** (Mover hacia adelante).
   - Si sales del plano de la cámara (sin detección), enviará **'S'** (Detener) por seguridad.
3. **Control de Voz Prioritario (Gemini)**:
   - En paralelo, el sistema escucha tu voz a través del micrófono virtual 'Iriun Webcam Audio'.
   - Cuando dices algo, el sistema detiene temporalmente la visión durante **3 segundos** para dar prioridad a tu comando de voz.
   - Puedes decir cosas como: *"cierra la mano"*, *"gira a la derecha por favor"*, *"baja el codo"*, *"detén todo"*.
   - Gemini interpretará tu intención en español y enviará el comando serial correspondiente ('C', 'R', 'T', 'S', etc.).
4. **Salir**: Presiona la tecla **'q'** dentro de la ventana de video de OpenCV para apagar el sistema y liberar todos los recursos de forma segura.
