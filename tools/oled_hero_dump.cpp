// Renders the Dash Detector's V4 summary page (uiStatus page 0) with the firmware's own oledui/oled code and writes
// the 1024-byte SSD1306 buffer to stdout. Sample values follow statusInput() in main.cpp on a Heltec V4.
#include <stdio.h>
#include <Arduino.h>
uint32_t simMs = 0;
#include "v4/oled.h"
#include "v4/oledui.h"
int main(int argc, char** argv) {
    StatusIn s{};
    s.fw = argc > 1 ? argv[1] : "2.55";
    s.phone = true; s.total = 14; s.alerts = 1;
    s.mesh = 0;                       // V4 has TD_HAS_MESH; no Meshtastic node wired: offline, no icon
    s.battPct = uiBattPct(4180);      // V4 has TD_BAT_ADC; a charged cell
    s.lastKind = "AirTag Teal Otter"; s.lastDetail = "owner not nearby"; s.lastSignal = "Close";
    s.lastAgoS = 120; s.lastAlert = true;
    s.recentName[0] = "AirTag Teal Otter"; s.recentSig[0] = "Close"; s.recentAlert[0] = true;
    s.id = "TD-A435"; s.upS = 5400; s.lora = 1;
    uiStatus(s, 0);
    fwrite(oledBuffer(), 1, 1024, stdout);
    return 0;
}
