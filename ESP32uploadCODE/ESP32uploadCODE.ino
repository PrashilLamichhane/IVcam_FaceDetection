// Built-in LED pin (usually GPIO2 on ESP32)
#define LED_PIN 2

void setup() {
  // Initialize serial communication
  Serial.begin(115200);
  
  // Initialize LED pin
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);
  
  Serial.println("ESP32 Face Detection LED Control Ready!");
  Serial.println("Waiting for commands from computer...");
}

void loop() {
  // Check if data is available on serial port
  if (Serial.available() > 0) {
    // Read the incoming byte
    char command = Serial.read();
    
    // Control LED based on command
    if (command == '1') {
      digitalWrite(LED_PIN, HIGH);
      Serial.println("LED ON - Face detected!");
    } 
    else if (command == '0') {
      digitalWrite(LED_PIN, LOW);
      Serial.println("LED OFF - No face");
    }
    
    // Clear any remaining data in buffer
    while (Serial.available() > 0) {
      Serial.read();
    }
  }
}