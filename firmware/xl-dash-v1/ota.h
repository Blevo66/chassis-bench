// =====================================================================
//  XL125R dash v1: UPDATE MODE (new firmware over Wi-Fi, no USB cable)
//
//  How to use:
//   1. Hold MODE (or keep a finger on the screen) while switching the dash on.
//      Keep holding ~2 s until the yellow UPDATE MODE screen appears.
//   2. On your phone or laptop, join the Wi-Fi network OTA_SSID (password OTA_PASSWORD).
//   3. EITHER browser: go to http://192.168.4.1 , pick the .bin file, press Update.
//        (Arduino IDE: Sketch > Export Compiled Binary makes the .bin in the sketch's build folder.)
//      OR Arduino IDE: Tools > Port > network port "xl-dash", then Upload as normal.
//   4. It restarts into the new firmware by itself. To leave without updating: switch off and on.
//
//  Safety: outputs stay OFF the whole time. An upload that fails or is cut off is
//  thrown away and the old firmware keeps running. If new firmware is so broken that
//  update mode itself doesn't work, use the USB-C port.
//  Needs a partition scheme with OTA space: Tools > Partition Scheme > "16M Flash (3MB APP/9.9MB FATFS)".
// =====================================================================
#pragma once

#if defined(ARDUINO_ARCH_ESP32) && OTA_ENABLE
#include <WiFi.h>
#include <WebServer.h>
#include <ArduinoOTA.h>
#include <Update.h>

static WebServer *otaSrv = nullptr;
static uint32_t otaLastShownKB = 0;

static void otaScreen(const char *l1, const char *l2 = "", const char *l3 = "", const char *l4 = "", const char *l5 = "") {
  lcd->fillScreen(0x0000);
  lcd->setTextColor(0xFFE0);           // yellow
  lcd->setTextSize(3);
  lcd->setCursor(14, 14);
  lcd->println("UPDATE MODE");
  lcd->setTextColor(0xFFFF);
  lcd->setTextSize(2);
  const char *ls[5] = {l1, l2, l3, l4, l5};
  int y = 66;
  for (int i = 0; i < 5; i++) { lcd->setCursor(14, y); lcd->print(ls[i]); y += 32; }
}
static void otaBar(int pct) {
  if (pct < 0) pct = 0;
  if (pct > 100) pct = 100;
  lcd->fillRect(14, 250, 452, 26, 0x4208);
  lcd->fillRect(14, 250, 452 * pct / 100, 26, 0x07E0);
}

static const char OTA_PAGE[] =
  "<!doctype html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'>"
  "<title>XL dash update</title><style>body{font-family:sans-serif;margin:24px;max-width:480px}"
  "button{font-size:18px;padding:10px 18px;margin-top:16px}</style></head><body>"
  "<h2>XL125R dash: firmware update</h2>"
  "<p>Pick the <b>.bin</b> file (Arduino IDE: Sketch &gt; Export Compiled Binary), then press Update. "
  "Takes about a minute. Don't switch the bike off.</p>"
  "<form method='POST' action='/update' enctype='multipart/form-data'>"
  "<input type='file' name='fw' accept='.bin'><br><button>Update</button></form></body></html>";

[[noreturn]] static void otaRun() {
  WiFi.mode(WIFI_AP);
  WiFi.softAP(OTA_SSID, OTA_PASSWORD);
  delay(300);
  String ip = WiFi.softAPIP().toString();
  char l2[48], l3[48], l4[48];
  snprintf(l2, sizeof l2, "Wi-Fi: %s", OTA_SSID);
  snprintf(l3, sizeof l3, "Password: %s", OTA_PASSWORD);
  snprintf(l4, sizeof l4, "Browser: http://%s", ip.c_str());
  otaScreen("Join the dash's Wi-Fi, then:", l2, l3, l4, "or Arduino IDE port: xl-dash");
  Serial.printf("UPDATE MODE: Wi-Fi %s, http://%s\n", OTA_SSID, ip.c_str());

  // ---- browser upload
  otaSrv = new WebServer(80);
  otaSrv->on("/", HTTP_GET, []() { otaSrv->send(200, "text/html", OTA_PAGE); });
  otaSrv->on("/update", HTTP_POST,
    []() {                                           // after the upload has finished
      bool ok = !Update.hasError();
      otaSrv->send(200, "text/plain", ok ? "OK. Dash is restarting into the new firmware."
                                         : "FAILED. Old firmware kept. Switch off and on to ride.");
      delay(800);
      if (ok) ESP.restart();
    },
    []() {                                           // called for each chunk of the file
      HTTPUpload &u = otaSrv->upload();
      if (u.status == UPLOAD_FILE_START) {
        otaScreen("Receiving firmware (browser)...", u.filename.c_str(), "Outputs are off.", "Don't switch off.");
        otaLastShownKB = 0;
        if (!Update.begin(UPDATE_SIZE_UNKNOWN)) Update.printError(Serial);
      } else if (u.status == UPLOAD_FILE_WRITE) {
        if (Update.write(u.buf, u.currentSize) != u.currentSize) Update.printError(Serial);
        uint32_t kb = u.totalSize / 1024;
        if (kb >= otaLastShownKB + 64) {             // redraw every 64 KB, not every chunk
          otaLastShownKB = kb;
          char s[32]; snprintf(s, sizeof s, "%lu KB received   ", (unsigned long)kb);
          lcd->fillRect(14, 290, 452, 20, 0x0000);
          lcd->setCursor(14, 290); lcd->print(s);
        }
      } else if (u.status == UPLOAD_FILE_END) {
        if (Update.end(true)) otaScreen("Done. Restarting...");
        else { Update.printError(Serial); otaScreen("Upload FAILED.", "Old firmware kept.", "Switch off and on to ride,", "or try the upload again."); }
      } else if (u.status == UPLOAD_FILE_ABORTED) {
        Update.abort();
        otaScreen("Upload cut off.", "Old firmware kept.", "Try again, or switch off and on.");
      }
    });
  otaSrv->begin();

  // ---- Arduino IDE upload (network port)
  ArduinoOTA.setHostname("xl-dash");
  ArduinoOTA.setPassword(OTA_PASSWORD);
  ArduinoOTA.onStart([]() { otaScreen("Receiving firmware (IDE)...", "Outputs are off.", "Don't switch off."); otaBar(0); });
  ArduinoOTA.onProgress([](unsigned int done, unsigned int total) {
    static int lastPct = -1;
    int pct = total ? (int)(100ULL * done / total) : 0;
    if (pct != lastPct) { lastPct = pct; otaBar(pct); }
  });
  ArduinoOTA.onEnd([]() { otaScreen("Done. Restarting..."); });
  ArduinoOTA.onError([](ota_error_t e) {
    char s[32]; snprintf(s, sizeof s, "Error code %d", (int)e);
    otaScreen("Upload FAILED.", "Old firmware kept.", s, "Try again, or switch off and on.");
  });
  ArduinoOTA.begin();

  while (true) {
    otaSrv->handleClient();
    ArduinoOTA.handle();
    delay(2);
  }
}

// Called once at power-up, after the screen, button chip and output chip are set up
// (so every output is already off). Returns straight away unless MODE or the screen is held.
static void otaCheckAtBoot() {
  auto held = []() {
    bool h = false;
    if (S.mcpAddr >= 0) { int v = i2cRead(S.mcpAddr, 0x12); if (v >= 0 && !(v & (1 << BTN_MODE))) h = true; }
    int16_t x, y;
    if (touchOk && readTouch(x, y)) h = true;
    return h;
  };
  if (!held()) return;
  lcd->fillScreen(0x0000);
  lcd->setTextColor(0xFFE0); lcd->setTextSize(2);
  lcd->setCursor(14, 140); lcd->print("Keep holding for UPDATE MODE...");
  uint32_t t0 = millis();
  while (millis() - t0 < OTA_HOLD_MS) {
    if (!held()) { lcd->fillScreen(0x0000); return; }   // let go early: start the dash as normal
    delay(20);
  }
  otaRun();
}

#else
static void otaCheckAtBoot() {}
#endif
