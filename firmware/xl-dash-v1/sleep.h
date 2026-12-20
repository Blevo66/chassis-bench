// =====================================================================
//  XL125R dash v1: SLEEP + SHAKE TO WAKE (there's no power button)
//
//  What it does:
//   - Bike power (5 V from the box) goes away -> dash runs on its LiPo, saves the
//     odometer, and after SLEEP_AFTER_S goes to deep sleep (screen and backlight off).
//   - Shake or knock the bike (or the dash) -> it wakes and shows the dash for
//     SHAKE_AWAKE_S, then sleeps again. Any button or touch keeps it awake longer.
//   - Bike power comes back -> it wakes and runs as normal. Starting the engine
//     shakes the bike, so that wakes it straight away; it also checks every
//     SLEEP_POLL_S as a backup.
//   - Optional: asleep for POWER_OFF_AFTER_H hours -> the power chip switches
//     everything off (saves the LiPo). Then only bike power (or the PWR button on the
//     board) brings it back. Off by default until tested: see config.h.
//
//   - Hold MODE for SHUTDOWN_HOLD_MS -> shuts down even with power plugged in (screen off,
//     the power chip keeps charging the LiPo on its own). It stays off while that power
//     stays plugged in. A shake wakes it for SHAKE_AWAKE_S (press any button then to keep
//     it on properly). Pressing reset, power-cycling the board (unplug power AND LiPo, or
//     the PWR button) also turns it on. Just unplugging USB/bike power for under ~35 s
//     isn't seen while it's on the LiPo (it only checks every SLEEP_POLL_S).
//
//  Hardware (from Waveshare's schematic, read as a netlist, so not 100% certain):
//   motion sensor QMI8658 at I2C 0x6B, its INT1 pin -> ESP32 GPIO0.
//   If INT1 isn't really on GPIO0, shake to wake won't work but everything else does.
// =====================================================================
#pragma once

#if defined(ARDUINO_ARCH_ESP32) && SLEEP_ENABLE
#include <esp_sleep.h>

#define IMU_ADDR 0x6B
#define AXP_ADDR 0x34
#define IMU_INT_PIN GPIO_NUM_0

RTC_DATA_ATTR static uint32_t sleptS = 0;     // seconds asleep without bike power (survives deep sleep)
RTC_DATA_ATTR static bool manualOff = false; // shut down with MODE: stay off while power stays plugged in
static bool wokeByShake = false;
static uint32_t lastActivityMs = 0, powerLostMs = 0;
static bool imuOk = false;

// ---- QMI8658 motion sensor (register map from Lewis He's SensorLib, checked on paper only)
static bool imuCommand(uint8_t cmd) {            // CTRL9 command + handshake
  if (!i2cWrite(IMU_ADDR, 0x0A, cmd)) return false;
  uint32_t t0 = millis();
  while (true) { int s = i2cRead(IMU_ADDR, 0x2D); if (s >= 0 && (s & 0x80)) break; if (millis() - t0 > 100) return false; delay(1); }
  i2cWrite(IMU_ADDR, 0x0A, 0x00);                  // ack
  t0 = millis();
  while (true) { int s = i2cRead(IMU_ADDR, 0x2D); if (s >= 0 && !(s & 0x80)) break; if (millis() - t0 > 100) return false; delay(1); }
  return true;
}
static void imuReset() {                         // back to power-on state (INT pins released)
  i2cWrite(IMU_ADDR, 0x60, 0xB0);
  delay(20);
}
static bool imuFind() {
  imuOk = i2cRead(IMU_ADDR, 0x00) == 0x05;         // WHO_AM_I
  return imuOk;
}
// Wake-on-motion: INT1 starts HIGH and flips each time movement over the threshold is seen.
static bool imuWakeOnMotion() {
  if (!imuOk) return false;
  imuReset();
  i2cWrite(IMU_ADDR, 0x08, 0x00);                  // CTRL7: sensors off while configuring
  i2cWrite(IMU_ADDR, 0x03, (2 << 4) | 12);         // CTRL2: +-8 g, low-power 128 Hz (gyro off)
  i2cWrite(IMU_ADDR, 0x0B, SHAKE_THRESHOLD_MG);    // CAL1_L: threshold, 1 mg per step
  i2cWrite(IMU_ADDR, 0x0C, (0x02 << 6) | 0x20);    // CAL1_H: INT1, starts high, ignore first 32 samples
  if (!imuCommand(0x08)) return false;             // CTRL_CMD_WRITE_WOM_SETTING
  i2cWrite(IMU_ADDR, 0x08, 0x01);                  // CTRL7: accelerometer on
  int c1 = i2cRead(IMU_ADDR, 0x02);
  if (c1 < 0) return false;
  i2cWrite(IMU_ADDR, 0x02, c1 | 0x08);             // CTRL1: INT1 output enable
  delay(300);                                      // let it settle past the blanking time
  i2cRead(IMU_ADDR, 0x2F);                         // read STATUS1 (clears any old event)
  return true;
}

static bool bikePowerOn() {
  int st = i2cRead(AXP_ADDR, 0x00);                // AXP2101 status 1, bit 5 = VBUS good (XPowersLib map)
  return st >= 0 && (st & 0x20);
}
static void axpPowerOff() {
  int v = i2cRead(AXP_ADDR, 0x10);                 // common config, bit 0 = soft power off (XPowersLib map)
  if (v >= 0) i2cWrite(AXP_ADDR, 0x10, v | 0x01);
  delay(500);
}

static void allOutputsOff() {
  for (int i = 0; i < 8; i++) {
    float d = OUT_ACTIVE_HIGH ? 0.0f : 1.0f;
#if OUTPUTS_VIA_PCA9685
    pcaSet(i, d);
#else
    if (PIN_OUT[i] < 0) continue;
    if (i == O_TAIL || i == O_AUX) ledcWrite(PIN_OUT[i], (uint32_t)(d * 255.0f));
    else digitalWrite(PIN_OUT[i], d > 0.5f ? HIGH : LOW);
#endif
  }
}

[[noreturn]] static void goToSleep(bool quick) {
  esp_sleep_disable_wakeup_source(ESP_SLEEP_WAKEUP_ALL);
  if (!quick) {
    Serial.println(manualOff ? "Shut down (MODE held): screen off, still charging" : "No bike power: going to sleep (shake to wake)");
    saveTrips();
    allOutputsOff();
    digitalWrite(PIN_BL, LOW);
    lcd->displayOff();
#if GPS_RX_PIN >= 0
    Serial1.end();
#endif
  }
  if (POWER_OFF_AFTER_H > 0 && sleptS >= (uint32_t)POWER_OFF_AFTER_H * 3600UL) {
    Serial.println("Asleep too long: power chip off");
    axpPowerOff();
  }
  if (SHAKE_WAKE && imuWakeOnMotion()) {
    pinMode(IMU_INT_PIN, INPUT);
    int lvl = digitalRead(IMU_INT_PIN);            // wake on the pin flipping from where it is now
    esp_sleep_enable_ext0_wakeup(IMU_INT_PIN, lvl ? 0 : 1);
  }
  esp_sleep_enable_timer_wakeup((uint64_t)SLEEP_POLL_S * 1000000ULL);
  Serial.flush();
  esp_deep_sleep_start();
}

// Call first thing in setup. A timer wake with no bike power goes straight back to
// sleep without starting the screen, so the backup check costs very little.
static void sleepEarlyCheck() {
  esp_sleep_wakeup_cause_t why = esp_sleep_get_wakeup_cause();
  Wire.begin(PIN_SDA, PIN_SCL);
  Wire.setClock(I2C_HZ);
  imuFind();
  if (why == ESP_SLEEP_WAKEUP_TIMER) {
    if (!bikePowerOn()) { manualOff = false; sleptS += SLEEP_POLL_S; goToSleep(true); }   // unplugged: next power-up wakes it
    if (manualOff) goToSleep(true);                // shut down with MODE and still plugged in: stay off
  }
  wokeByShake = (why == ESP_SLEEP_WAKEUP_EXT0);
  if (!wokeByShake) manualOff = false;             // reset button / power-up / upload = a proper switch-on
  sleptS = 0;
  if (imuOk) imuReset();                           // put INT1 back to normal (GPIO0 is also the BOOT pin)
  lastActivityMs = millis();
  if (wokeByShake) Serial.println("Woken by a shake");
}

// Call every loop (real mode). 'touched' = a touch or swipe this loop.
static void sleepTick(bool touched) {
  uint32_t now = millis();
  if (touched || S.btn) lastActivityMs = now;
  if (shutdownReq) { shutdownReq = false; manualOff = true; goToSleep(false); }
  if (manualOff && S.btn) { manualOff = false; wokeByShake = false; Serial.println("Button pressed: back on"); }
  if (S.supplyOn && !manualOff) { powerLostMs = 0; wokeByShake = false; return; }
  if (powerLostMs == 0) powerLostMs = now;
  uint32_t idleMs = now - lastActivityMs;
  bool sleepNow = wokeByShake ? idleMs > SHAKE_AWAKE_S * 1000UL
                              : (now - powerLostMs > SLEEP_AFTER_S * 1000UL && idleMs > SHAKE_AWAKE_S * 1000UL);
  if (sleepNow) goToSleep(false);
}

#else
static void sleepEarlyCheck() {}
static void sleepTick(bool) { if (shutdownReq) { shutdownReq = false; Serial.println("Shut down needs SLEEP_ENABLE 1 in config.h"); } }
#endif
