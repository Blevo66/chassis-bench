// =====================================================================
//  XL125R dash v1: SETTINGS and PIN MAP. Start here.
//  Board: Waveshare ESP32-S3-Touch-LCD-3.5 + 8-ch opto MOSFET board + GPS
//  + Waveshare MCP23017 board in the left controller.
// =====================================================================
#pragma once

// ---- Demo or real -----------------------------------------------------
// 0 = REAL: buttons, outputs, GPS speed, RPM input, brake input.
// 1 = DEMO: the fake ride from the demo sketch (buttons still show on the Test page).
#define DEMO_MODE 0

// ---- Screen -------------------------------------------------------------
#define SPI_HZ 40000000          // 40 MHz is known good; 80 MHz may work
#define SCREEN_ROTATION 1        // 3 if upside down
#define TOUCH_SWAP_XY 1          // touch mapping (guess): flip TOUCH_FLIP_X if swipes go backwards
#define TOUCH_FLIP_X 0
#define TOUCH_FLIP_Y 1
#define NEEDLE_EASE_S 0.10f      // needle catch-up time, seconds
#define SPEED_EASE_S 0.18f
#define GHOST_TRAIL 1            // faded needles behind the real one
#define RETRO_STRIPES 0          // tricolour stripes in the background
#define STRIPE_ALPHA 150         // 0-255, strength of the big diagonal stripes

// ---- I2C bus (Waveshare fixed: SDA 8, SCL 7). The left controller hangs off it too.
#define I2C_HZ 100000            // 100 kHz for the ~1 m cable to the left controller

// ---- Left controller: MCP23017, buttons pull its pins to earth -----------
// The firmware searches 0x21-0x27 for it (0x20 is taken by the screen board's own chip).
// Which MCP pin (PA0..PA7) each button is on. Swap numbers here if a button does the wrong job.
#define BTN_IND_L  0   // PA0
#define BTN_IND_R  1   // PA1
#define BTN_HORN   2   // PA2
#define BTN_LIGHTS 3   // PA3
#define BTN_MODE   4   // PA4
static const uint32_t HOLD_MS     = 700;   // long press
static const uint32_t DEBOUNCE_MS = 25;
static const uint32_t PASS_FLASH_MS = 400;  // LIGHTS tap: how long the high beam flashes
static const uint32_t LIGHTS_OFF_MS = 3000; // LIGHTS hold this long: headlight on (low) / off
static const uint32_t TRIP_RESET_MS = 3000; // MODE hold this long on the TRIP page: reset trip A
static const uint32_t SHUTDOWN_HOLD_MS = 6000; // MODE hold this long = SHUT DOWN (screen off, LiPo still charges).
                                              // Wakes: shake (then press any button to stay on), reset, or power unplugged for 35 s+ then back.

// ---- Wi-Fi firmware updates (see ota.h) ------------------------------------------
// Hold MODE (or a finger on the screen) for ~2 s while switching on = UPDATE MODE.
// Wi-Fi is ONLY on in update mode; riding, it stays off.
// Needs Tools > Partition Scheme > "16M Flash (3MB APP/9.9MB FATFS)" (has OTA space).
#define OTA_ENABLE 1
#define OTA_SSID "XL-DASH"
#define OTA_PASSWORD "changeme125"   // 8+ characters. Change it: this file is in a public repo.
static const uint32_t OTA_HOLD_MS = 2000;

// ---- Sleep + shake to wake (see sleep.h) ------------------------------------------
// No bike power -> runs on the LiPo, then sleeps. Shake the bike to wake it and see the dash.
#define SLEEP_ENABLE 1   // 0 = never sleeps: stays on (on the LiPo) until it goes flat
#define SHAKE_WAKE 1     // 0 = sleeps, but only bike power wakes it (no shake to wake)
static const uint32_t SLEEP_AFTER_S  = 60;    // bike power gone this long -> sleep
static const uint32_t SHAKE_AWAKE_S  = 30;    // woken by a shake: stays on this long (buttons/touch restart it)
static const uint8_t  SHAKE_THRESHOLD_MG = 200; // how hard a shake wakes it, 1-255 mg (guess: raise if it wakes in the wind)
static const uint32_t SLEEP_POLL_S   = 30;    // backup check for bike power while asleep
static const uint32_t POWER_OFF_AFTER_H = 0;  // asleep this many hours -> everything off (saves the LiPo).
                                              // 0 = never. Test it on the bench first: after power-off only
                                              // bike power or the board's PWR button turns it back on (guess).

// Boot: wait up to this long for the serial monitor so the startup messages aren't lost (0 = don't wait).
#define BOOT_SERIAL_WAIT_MS 3000

// ---- Outputs ------------------------------------------------------------------
// Which chip in the dumb box drives the MOSFET board's IN1..IN8:
// 2 = a 2nd MCP23017 board (same as the left controller's). On/off only, NO dimming:
//     tail is full on, DRL is full on. Port A pins PA0..PA7 -> IN1..IN8.
//     Address pads: bridge A1 only -> 0x25 (OUT_MCP_ADDR). NOT 0x27 (that's the controller).
//     Brake sensing: wire the brake opto to the BRAKE LIGHT wire only (not the tail).
// 1 = a PCA9685 board: dims the tail (TAIL_DUTY) and DRL. Address 0x40 (all pads open).
// 0 = straight from the screen's GPIO pins in PIN_OUT below (needs 8 spare pins + 8 more wires).
#define OUTPUT_CHIP 2
#define OUT_MCP_ADDR 0x25
#define PCA9685_ADDR 0x40
#define OUTPUTS_VIA_PCA9685 (OUTPUT_CHIP != 0)   // (internal: "outputs via an I2C chip")
// GPIO -> MOSFET board IN1..IN8 (only used when OUTPUTS_VIA_PCA9685 is 0; jumpers on H: HIGH = on)
//                               OUT1 OUT2 OUT3 OUT4 OUT5 OUT6 OUT7 OUT8
static const int PIN_OUT[8]  = {  38,  39,  40,  41,  42,  45,  46,  47 };
static const bool OUT_ACTIVE_HIGH = true;
enum OutIdx { O_IND_L = 0, O_IND_R, O_LOW, O_HIGH, O_HORN, O_USB, O_AUX, O_TAIL };
static const char *OUT_NAME[8] = {"IND L", "IND R", "LOW", "HIGH", "HORN", "USB", "DRL", "TAIL"};
static const bool LOW_WITH_HIGH   = true;    // keep low beam on with high (twin lamps)
static const uint32_t FLASH_PERIOD_MS = 667; // ~1.5 Hz indicators
static const int   TAIL_PWM_HZ = 1000;       // guess; slow MOSFET boards may want 200-500
static const float DRL_DIM_DUTY = 0.20f;     // DRL brightness while the headlight is on (sidelight). Full when it's off
static const float TAIL_DUTY   = 0.20f;      // tail brightness 0..1 (guess). Keep < 0.6 for brake sensing

// ---- Inputs ---------------------------------------------------------------
static const int PIN_RPM   = 21;   // HT-lead pickup, through its filter
static const int PIN_BRAKE = 48;   // opto across the rear lamp: LOW = brake on
static const float SPARKS_PER_REV   = 1.0f;   // guess: single-cylinder CDI fires every rev
static const uint32_t RPM_LOCKOUT_US = 3000;  // ignore pulses closer than this
static const uint32_t RPM_TIMEOUT_MS = 500;   // no pulse this long = engine stopped

// ---- GPS (UART). GPS TX -> IO17, GPS RX -> IO18. Joel's: 9600 baud, works.
#define GPS_RX_PIN 17
#define GPS_TX_PIN 18
#define GPS_BAUD 9600
static const float GPS_STILL_MPH = 1.5f;      // below this shows 0 (kills GPS drift when stopped)

// ---- Dial, shift light, gearing (placeholders until measured) ----------------
static const float RPM_MAX = 11000;
static const float RPM_AMBER = 7000;
static const float RPM_SHIFT = 9500;
static const float GEAR_RPM_PER_MPH[6] = {0, 450, 300, 225, 180, 150};
