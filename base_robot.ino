/*
 * base_robot.ino
 * Código de control para un brazo robótico de 4 grados de libertad (GDL).
 * Controla 4 servomotores a través de comandos recibidos por el puerto serial.
 *
 * Conexión de Servos sugerida:
 * - Servo Base: Controla el giro horizontal del brazo. Conectado al Pin 9.
 * - Servo Hombro: Controla el alcance frontal (adelante/atrás). Conectado al
 * Pin 10.
 * - Servo Codo: Controla la altura (subir/bajar). Conectado al Pin 11.
 * - Servo Pinza (Grip): Controla la apertura/cierre de la pinza. Conectado al
 * Pin 6.
 *
 * Comandos seriales soportados (caracteres individuales):
 * - 'F' : Mover hombro hacia adelante (Extender)
 * - 'B' : Mover hombro hacia atrás (Retraer)
 * - 'L' : Girar base a la izquierda
 * - 'R' : Girar base a la derecha
 * - 'C' : Alternar estado de la pinza (Abrir / Cerrar)
 * - 'X' : Subir codo
 * - 'T' : Bajar codo
 * - 'S' : Detener todos los movimientos activos
 */

#include <Servo.h>

// Definición de pines para los servomotores
const int PIN_BASE = 9;
const int PIN_HOMBRO = 10;
const int PIN_CODO = 11;
const int PIN_PINZA = 6;

// Objetos Servo
Servo servoBase;
Servo servoHombro;
Servo servoCodo;
Servo servoPinza;

// Ángulos y posiciones iniciales/límites
int anguloBase = 90;   // Rango: 0 a 180
int anguloHombro = 90; // Rango: 30 a 130
int anguloCodo = 90;   // Rango: 30 a 130
int anguloPinza =
    10; // Pinza abierta por defecto (Rango: 10 abierto, 90 cerrado)

// Límites de seguridad para proteger los servomotores
const int LIMITE_MIN_BASE = 0;
const int LIMITE_MAX_BASE = 180;
const int LIMITE_MIN_HOMBRO = 30;
const int LIMITE_MAX_HOMBRO = 130;
const int LIMITE_MIN_CODO = 30;
const int LIMITE_MAX_CODO = 130;
const int LIMITE_PINZA_ABIERTA = 10;
const int LIMITE_PINZA_CERRADA = 90;

// Variables de estado
char comandoActivo = 'S';  // 'S' significa Detenido (Stop)
bool pinzaCerrada = false; // Estado de la pinza
unsigned long ultimoPaso =
    0; // Para controlar la velocidad de movimiento sin bloquear con delay()
const int velocidadMovimiento =
    20; // Tiempo en milisegundos entre cada paso de servo (menor = más rápido)

void setup() {
  // Inicialización de la comunicación serial a 9600 baudios (definido en
  // config.py)
  Serial.begin(9600);

  // Conectar servos a sus respectivos pines
  servoBase.attach(PIN_BASE);
  servoHombro.attach(PIN_HOMBRO);
  servoCodo.attach(PIN_CODO);
  servoPinza.attach(PIN_PINZA);

  // Mover servos a sus posiciones iniciales por defecto
  servoBase.write(anguloBase);
  servoHombro.write(constrain(anguloHombro, 30, 130));
  servoCodo.write(constrain(anguloCodo, 30, 130));
  servoPinza.write(anguloPinza);

  Serial.println("Arduino: Sistema de control de brazo robótico listo.");
}

void loop() {
  // 1. Lectura del puerto serial para nuevos comandos
  if (Serial.available() > 0) {
    char caracterRecibido = Serial.read();

    // Ignorar caracteres de salto de línea o retorno de carro
    if (caracterRecibido != '\n' && caracterRecibido != '\r') {
      procesarNuevoComando(caracterRecibido);
    }
  }

  // 2. Ejecutar movimiento suave según el comando activo
  if (millis() - ultimoPaso >= velocidadMovimiento) {
    ultimoPaso = millis();
    ejecutarMovimiento();
  }
}

void procesarNuevoComando(char cmd) {
  // Filtrar comandos válidos
  if (cmd == 'F' || cmd == 'B' || cmd == 'L' || cmd == 'R' || cmd == 'X' ||
      cmd == 'T' || cmd == 'S') {
    comandoActivo = cmd;
    Serial.print("Arduino: Recibido comando ");
    Serial.println(comandoActivo);
  } else if (cmd == 'C') {
    // La pinza es una acción de tipo interruptor (alterna entre abierta y
    // cerrada)
    pinzaCerrada = !pinzaCerrada;
    if (pinzaCerrada) {
      anguloPinza = LIMITE_PINZA_CERRADA;
      Serial.println("Arduino: Cerrando pinza.");
    } else {
      anguloPinza = LIMITE_PINZA_ABIERTA;
      Serial.println("Arduino: Abriendo pinza.");
    }
    servoPinza.write(anguloPinza);
  } else {
    Serial.print("Arduino: Comando no reconocido: ");
    Serial.println(cmd);
  }
}

void ejecutarMovimiento() {
  switch (comandoActivo) {
  case 'F': // Adelante (extender hombro)
    if (anguloHombro < LIMITE_MAX_HOMBRO) {
      anguloHombro++;
      servoHombro.write(constrain(anguloHombro, 30, 130));
    }
    break;

  case 'B': // Atrás (retraer hombro)
    if (anguloHombro > LIMITE_MIN_HOMBRO) {
      anguloHombro--;
      servoHombro.write(constrain(anguloHombro, 30, 130));
    }
    break;

  case 'L': // Izquierda (girar base a la izquierda)
    if (anguloBase < LIMITE_MAX_BASE) {
      anguloBase++;
      servoBase.write(anguloBase);
    }
    break;

  case 'R': // Derecha (girar base a la derecha)
    if (anguloBase > LIMITE_MIN_BASE) {
      anguloBase--;
      servoBase.write(anguloBase);
    }
    break;

  case 'X': // Subir codo
    if (anguloCodo < LIMITE_MAX_CODO) {
      anguloCodo++;
      servoCodo.write(constrain(anguloCodo, 30, 130));
    }
    break;

  case 'T': // Bajar codo
    if (anguloCodo > LIMITE_MIN_CODO) {
      anguloCodo--;
      servoCodo.write(constrain(anguloCodo, 30, 130));
    }
    break;

  case 'S': // Detener (no hacer nada, mantener posición actual)
  default:
    break;
  }
}
