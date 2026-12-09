// SPDX-License-Identifier: Apache-2.0
// Identification des capteurs ToF ST VL53 — lecture seule, aucune écriture.
// Répond à la question que les annonces laissent en suspens : la carte sérigraphiée
// « VL53L0/1XV2 » porte-t-elle un VL53L0X ou un VL53L1X ?
//
// Câblage : VIN -> 3V3, GND -> GND, SDA -> GPIO4, SCL -> GPIO5.
// Un seul capteur à la fois : ils sortent tous d'usine à l'adresse 0x29.
// Sortie : moniteur série 115200.
//
// Le test repose sur une différence de forme autant que de valeur : le L0X adresse ses
// registres sur 8 bits, le L1X sur 16 bits. On essaie les deux et un seul répond.
//   VL53L0X : registre 8 bits  0xC0   -> 0xEE
//   VL53L1X : registre 16 bits 0x010F -> 0xEA 0xCC (model id + module type)
#include <Arduino.h>
#include <Wire.h>

#ifndef PIN_SDA
#define PIN_SDA 4
#endif
#ifndef PIN_SCL
#define PIN_SCL 5
#endif

static const uint8_t ADDR = 0x29;  // adresse d'usine de toute la famille VL53

// Lecture d'un octet à registre 8 bits (convention VL53L0X).
static bool read8(uint8_t reg, uint8_t &val) {
  Wire.beginTransmission(ADDR);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom((int)ADDR, 1) != 1) return false;
  val = Wire.read();
  return true;
}

// Lecture de n octets à registre 16 bits (convention VL53L1X / L5CX / L8CX).
static bool read16(uint16_t reg, uint8_t *buf, size_t n) {
  Wire.beginTransmission(ADDR);
  Wire.write((uint8_t)(reg >> 8));
  Wire.write((uint8_t)(reg & 0xFF));
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom((int)ADDR, (int)n) != (int)n) return false;
  for (size_t i = 0; i < n; i++) buf[i] = Wire.read();
  return true;
}

static void scanBus() {
  Serial.println("Balayage du bus I2C :");
  int found = 0;
  for (uint8_t a = 1; a < 127; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) {
      Serial.printf("  adresse 0x%02X\n", a);
      found++;
    }
  }
  if (found == 0) Serial.println("  aucun peripherique. Verifier VIN, GND, SDA, SCL.");
}

static void identify() {
  uint8_t v = 0, b[2] = {0, 0};

  if (read8(0xC0, v) && v == 0xEE) {
    Serial.println(">>> VL53L0X (registre 8 bits 0xC0 = 0xEE)");
    Serial.println("    portee ~2 m, immunite ambiante faible.");
    Serial.println("    Convient au poste 'marche et seuil' vers le bas. Pas au relief avant.");
    return;
  }

  if (read16(0x010F, b, 2) && b[0] == 0xEA) {
    Serial.printf(">>> VL53L1X (registre 16 bits 0x010F = 0x%02X 0x%02X)\n", b[0], b[1]);
    Serial.println("    portee jusqu'a 4 m, une seule zone avec region d'interet deplacable.");
    Serial.println("    Convient au poste 'marche et seuil'. Pas de grille 8x8.");
    return;
  }

  // Les multizones (L5CX, L7CX, L8CX) partagent la convention 16 bits mais pas ce registre :
  // leur identification passe par le pilote ST, apres televersement du micrologiciel de ~84 ko.
  Serial.println(">>> Puce non reconnue par ce test.");
  Serial.printf("    reg8 0xC0 = 0x%02X | reg16 0x010F = 0x%02X 0x%02X\n", v, b[0], b[1]);
  Serial.println("    Si la carte est annoncee multizone (L5CX/L7CX/L8CX), c'est attendu :");
  Serial.println("    ces puces s'identifient via le pilote ST, micrologiciel televerse d'abord.");
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Wire.begin(PIN_SDA, PIN_SCL, 100000);
  Serial.println();
  Serial.println("=== Identification VL53 (lecture seule) ===");
  Serial.printf("SDA=GPIO%d  SCL=GPIO%d  adresse testee 0x%02X\n", PIN_SDA, PIN_SCL, ADDR);
  scanBus();
  identify();
  Serial.println("Tapez une touche pour relancer (utile pour enchainer les capteurs du lot).");
}

void loop() {
  if (Serial.available()) {
    while (Serial.available()) Serial.read();
    Serial.println();
    scanBus();
    identify();
  }
  delay(50);
}
