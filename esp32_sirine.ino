/*
 * ESP32 Sirine Pemicu Alarm untuk CCTV AI (Part 3)
 * Sambungkan relay/buzzer aktif ke PIN 23.
 */
#include <WiFi.h>
#include <WebServer.h>

const char* WIFI_SSID = "NAMA_WIFI_RUMAH";
const char* WIFI_PASS = "PASSWORD_WIFI_RUMAH";
const int SIRINE_PIN = 23;

WebServer server(80);
unsigned long alarmUntil = 0;

void handleAlarm() {
  if (server.arg("on") == "1") {
    digitalWrite(SIRINE_PIN, HIGH);
    alarmUntil = millis() + 5000; // Bunyi 5 detik
    server.send(200, "text/plain", "ALARM_ON");
  } else {
    digitalWrite(SIRINE_PIN, LOW);
    server.send(200, "text/plain", "ALARM_OFF");
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(SIRINE_PIN, OUTPUT);
  digitalWrite(SIRINE_PIN, LOW);

  WiFi.begin(WIFI_SSID, WIFI_PASS);
  while (WiFi.status() != WL_CONNECTED) {
    delay(400);
    Serial.print(".");
  }
  Serial.println("\nIP ESP32: " + WiFi.localIP().toString());

  server.on("/alarm", handleAlarm);
  server.begin();
}

void loop() {
  server.handleClient();
  if (alarmUntil > 0 && millis() > alarmUntil) {
    digitalWrite(SIRINE_PIN, LOW);
    alarmUntil = 0;
  }
}
