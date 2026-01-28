#include <AccelStepper.h>

const char* SSID = "Capar";
const char* PASSWORD = "15691569Em*";
const char* SERVER_IP = "10.34.163.25";
const uint16_t SERVER_PORT = 8080;

bool IsConnected = false;
String Incoming_Buffer = "";

#define PI 3.14159
const int BASE_STEPS_PER_REV = 25;
const int MICROSTEPS = 8;
const int STEPS_PER_REV = BASE_STEPS_PER_REV * MICROSTEPS;

const float WHEEL_DIAMETER = 7.0;
const float WHEEL_BASE = 24.95;

#define RIGHT_STEP_PIN 2
#define RIGHT_DIR_PIN 5
#define LEFT_STEP_PIN 3
#define LEFT_DIR_PIN 6
#define ENABLE_PIN 8

AccelStepper Left_Motor(AccelStepper::DRIVER, LEFT_STEP_PIN, LEFT_DIR_PIN);
AccelStepper Right_Motor(AccelStepper::DRIVER, RIGHT_STEP_PIN, RIGHT_DIR_PIN);

bool INVERT_LEFT_DIR = true;
bool INVERT_RIGHT_DIR = false;

float wheel_circumference = WHEEL_DIAMETER * PI;
float steps_per_cm = STEPS_PER_REV / wheel_circumference;

#define IR_LEFT_PIN A3
#define IR_CENTER_PIN A4
#define IR_RIGHT_PIN A5
#define DIST_THRESHOLD 850

int ir_left = 0;
int ir_center = 0;
int ir_right = 0;

bool Path_Mode_Active = false;
bool Is_Moving = false;

#define QUEUE_SIZE 10
String Command_Queue[QUEUE_SIZE];
int Queue_Head = 0;
int Queue_Tail = 0;
int Queue_Count = 0;

// Progress tracking for partial step completion
long Current_Left_Target = 0;
long Current_Right_Target = 0;
long Completed_Left_Steps = 0;
long Completed_Right_Steps = 0;
float Partial_Progress_Percent = 0.0;

unsigned long Last_IPD_Time = 0;
const unsigned long HEARTBEAT_INTERVAL = 15000;

// ------------------- Motion Functions ------------------- //
void moveBothWithObstacleDetection(long leftSteps, long rightSteps) {
  Left_Motor.setCurrentPosition(0);
  Right_Motor.setCurrentPosition(0);

  Left_Motor.moveTo(leftSteps);
  Right_Motor.moveTo(rightSteps);

  Current_Left_Target = leftSteps;
  Current_Right_Target = rightSteps;
  Completed_Left_Steps = 0;
  Completed_Right_Steps = 0;

  Is_Moving = true;

  while (Left_Motor.distanceToGo() != 0 || Right_Motor.distanceToGo() != 0) {
    if (checkSensors()) {
      // Store exact position where obstacle was detected
      Completed_Left_Steps = Left_Motor.currentPosition();
      Completed_Right_Steps = Right_Motor.currentPosition();

      // Calculate completion percentage
      float left_progress = abs((float)Completed_Left_Steps / (float)Current_Left_Target);
      float right_progress = abs((float)Completed_Right_Steps / (float)Current_Right_Target);
      Partial_Progress_Percent = ((left_progress + right_progress) / 2.0) * 100.0;

      stopRover();

      if (Path_Mode_Active) {
        // Send obstacle detection with progress percentage
        String msg = "OBJ_WAIT:" + String(Partial_Progress_Percent, 1);
        send_data(msg);
        delay(5000);

        if (checkSensors()) {
          // Object still there - need to return
          msg = "OBJ_BLOCKED:" + String(Partial_Progress_Percent, 1);
          send_data(msg);
          Is_Moving = false;
          return;  // Server will handle turn and return path
        } else {
          // Object cleared - continue with remaining distance
          send_data("OBJ_CLEAR");
          long remaining_left = Current_Left_Target - Completed_Left_Steps;
          long remaining_right = Current_Right_Target - Completed_Right_Steps;
          Left_Motor.setCurrentPosition(0);
          Right_Motor.setCurrentPosition(0);
          Left_Motor.moveTo(remaining_left);
          Right_Motor.moveTo(remaining_right);
        }
      } else {
        send_data("OBJ");
        Is_Moving = false;
        return;
      }
    }
    Left_Motor.run();
    Right_Motor.run();
  }

  Is_Moving = false;
  Partial_Progress_Percent = 0.0;

  if (Path_Mode_Active) {
    send_data("OK");
  } else {
    send_data("READY");
  }
}

void moveBothWithoutObstacleDetection(long leftSteps, long rightSteps) {
  Left_Motor.setCurrentPosition(0);
  Right_Motor.setCurrentPosition(0);

  Left_Motor.moveTo(leftSteps);
  Right_Motor.moveTo(rightSteps);

  while (Left_Motor.distanceToGo() != 0 || Right_Motor.distanceToGo() != 0) {
    Left_Motor.run();
    Right_Motor.run();
  }
}

void goForward(float cm) {
  long steps = (long)(cm * steps_per_cm);
  moveBothWithObstacleDetection(steps, steps);
}

void goBackward(float cm) {
  long steps = (long)(cm * steps_per_cm);
  moveBothWithObstacleDetection(-steps, -steps);
}

void rotateLeft(float angle_deg) {
  float arc = (PI * WHEEL_BASE * angle_deg) / 360.0;
  long steps = (long)(arc * steps_per_cm);
  moveBothWithObstacleDetection(-steps, steps);
}

void rotateRight(float angle_deg) {
  float arc = (PI * WHEEL_BASE * angle_deg) / 360.0;
  long steps = (long)(arc * steps_per_cm);
  moveBothWithObstacleDetection(steps, -steps);
}

void turn180() {
  long steps = (long)((PI * WHEEL_BASE * 180.0) / 360.0 * steps_per_cm);
  moveBothWithoutObstacleDetection(steps, -steps);
}

void stopRover() {
  Left_Motor.stop();
  Right_Motor.stop();
  Is_Moving = false;
}

bool checkSensors() {
  ir_left = analogRead(IR_LEFT_PIN);
  ir_center = analogRead(IR_CENTER_PIN);
  ir_right = analogRead(IR_RIGHT_PIN);

  if (ir_left < DIST_THRESHOLD || ir_center < DIST_THRESHOLD || ir_right < DIST_THRESHOLD) {
    return true;
  }
  return false;
}

// ------------------- ESP Communication ------------------- //
bool send_command(String cmd, const char* ack, unsigned long timeout = 1000) {
  Serial.println(cmd);
  unsigned long start = millis();
  while (millis() - start < timeout) {
    if (Serial.available()) {
      String resp = Serial.readStringUntil('\n');
      if (resp.indexOf(ack) != -1) {
        return true;
      }
    }
  }
  return false;
}

bool send_data(String data) {
  if (!IsConnected) {
    return false;
  }

  String sendCmd = "AT+CIPSEND=" + String(data.length() + 1);
  Serial.println(sendCmd);

  unsigned long start = millis();
  bool prompt_found = false;
  while (millis() - start < 2000) {
    if (Serial.available()) {
      char c = Serial.read();
      if (c == '>') {
        prompt_found = true;
        break;
      }
    }
  }

  if (!prompt_found) {
    IsConnected = false;
    return false;
  }

  Serial.println(data);

  start = millis();
  while (millis() - start < 3000) {
    if (Serial.available()) {
      String resp = Serial.readStringUntil('\n');
      if (resp.indexOf("SEND OK") != -1) {
        return true;
      }
    }
  }

  IsConnected = false;
  return false;
}

void check_incoming() {
  while (Serial.available()) {
    char c = Serial.read();
    Incoming_Buffer += c;

    if (c == '\n') {
      processBuffer();
      Incoming_Buffer = "";
    }
  }

  if (Incoming_Buffer.indexOf("CLOSED") != -1 || Incoming_Buffer.indexOf("WIFI DISCONNECT") != -1) {
    Serial.println("Connection closed, reconnecting...");
    IsConnected = false;
    Incoming_Buffer = "";
    init_ESP();
  }
}

void processBuffer() {
  int ipdIndex = Incoming_Buffer.indexOf("+IPD");

  if (ipdIndex != -1) {
    int colonIndex = Incoming_Buffer.indexOf(':', ipdIndex);
    if (colonIndex != -1) {
      String payload = Incoming_Buffer.substring(colonIndex + 1);
      payload.trim();

      if (payload.length() > 0 &&
          !payload.startsWith("AT") &&
          !payload.startsWith("OK") &&
          !payload.startsWith("SEND OK") &&
          !payload.startsWith("ERROR") &&
          !payload.startsWith("CONNECT")) {

        Last_IPD_Time = millis();
        enqueue_command(payload);
      }
    }
  }
}

bool enqueue_command(String cmd) {
  if (Queue_Count < QUEUE_SIZE) {
    Command_Queue[Queue_Tail] = cmd;
    Queue_Tail = (Queue_Tail + 1) % QUEUE_SIZE;
    Queue_Count++;
    return true;
  }
  return false;
}

String dequeue_command() {
  if (Queue_Count > 0) {
    String cmd = Command_Queue[Queue_Head];
    Queue_Head = (Queue_Head + 1) % QUEUE_SIZE;
    Queue_Count--;
    return cmd;
  }
  return "";
}

void execute_command() {
  if (Is_Moving) {
    return;
  }

  if (Queue_Count == 0) {
    return;
  }

  String cmd = dequeue_command();
  cmd.trim();

  if (cmd.length() == 0) return;

  if (cmd == "P") {
    Path_Mode_Active = true;
    send_data("READY");
    return;
  }

  if (cmd == "X") {
    stopRover();
    Path_Mode_Active = false;
    Queue_Head = 0;
    Queue_Tail = 0;
    Queue_Count = 0;
    Partial_Progress_Percent = 0.0;
    send_data("READY");
    return;
  }

  if (cmd == "S") {
    if (checkSensors()) {
      send_data("OBJ");
    } else {
      send_data("READY");
    }
    return;
  }

  if (cmd == "T") {
    turn180();
    send_data("OK");
    return;
  }

  if (cmd.indexOf('-') != -1) {
    char command_type = cmd.charAt(0);
    int dash_pos = cmd.indexOf('-');
    float value = cmd.substring(dash_pos + 1).toFloat();

    switch (command_type) {
      case 'F':
        goForward(value);
        break;
      case 'B':
        goBackward(value);
        break;
      case 'L':
        rotateLeft(value);
        break;
      case 'R':
        rotateRight(value);
        break;
      default:
        break;
    }
  }
}

void reconnect_ESP() {
  IsConnected = false;
  delay(1000);

  send_command("AT+RST", "ready", 5000);
  delay(3000);

  while (!send_command("AT+CWJAP=\"" + String(SSID) + "\",\"" + String(PASSWORD) + "\"", "OK", 15000)) {
    delay(5000);
  }

  delay(2000);

  while (!send_command("AT+CIPSTART=\"TCP\",\"" + String(SERVER_IP) + "\"," + String(SERVER_PORT), "OK", 10000)) {
    delay(5000);
  }

  IsConnected = true;
  send_data("READY");
  Last_IPD_Time = millis();
}

void init_ESP() {
  delay(1000);

  send_command("AT+RST", "ready", 5000);
  delay(3000);

  while (!send_command("AT+CWJAP=\"" + String(SSID) + "\",\"" + String(PASSWORD) + "\"", "OK", 15000)) {
    delay(5000);
  }

  delay(2000);

  while (!send_command("AT+CIPSTART=\"TCP\",\"" + String(SERVER_IP) + "\"," + String(SERVER_PORT), "OK", 10000)) {
    delay(5000);
  }

  IsConnected = true;
  send_data("READY");
  Last_IPD_Time = millis();
}

void setup() {
  Serial.begin(115200);

  pinMode(ENABLE_PIN, OUTPUT);
  digitalWrite(ENABLE_PIN, LOW);

  pinMode(IR_LEFT_PIN, INPUT);
  pinMode(IR_CENTER_PIN, INPUT);
  pinMode(IR_RIGHT_PIN, INPUT);

  Left_Motor.setPinsInverted(INVERT_LEFT_DIR, false, false);
  Right_Motor.setPinsInverted(INVERT_RIGHT_DIR, false, false);

  Left_Motor.setMaxSpeed(1000);
  Left_Motor.setAcceleration(500);
  Right_Motor.setMaxSpeed(1000);
  Right_Motor.setAcceleration(500);

  init_ESP();
}

void loop() {
  delay(50);

  check_incoming();

  if (IsConnected && !Is_Moving) {
    unsigned long now = millis();
    if (now - Last_IPD_Time > HEARTBEAT_INTERVAL) {
      if (!send_data("ONLINE")) {
        init_ESP();
      } else {
        Last_IPD_Time = now;
      }
    }
  }

  if (!Is_Moving) {
    execute_command();
  }
}