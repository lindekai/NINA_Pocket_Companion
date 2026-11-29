/*
 N.I.N.A. Pocket Companion 0.3 - READ ONLY
 Copyright (c) 2026 Kai Linde - MIT License, see LICENSE.
 Target: classic LilyGO TTGO T-Display ESP32, portrait 135x240 ST7789.
 Arduino IDE / Adafruit ST7735 and ST7789 Library / Adafruit GFX / ArduinoJson 7.
 All HTTP traffic consists solely of GET requests to N.I.N.A. Advanced API.
 No remote control commands are included.
*/
#include <WiFi.h>
#include <HTTPClient.h>
#include <WiFiClient.h>
#include <ArduinoJson.h>
#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h>
#include <SPI.h>
#include <Preferences.h>
#include <lwip/sockets.h>
#include <time.h>
#include <math.h>
#include <esp_sleep.h>
#include <driver/gpio.h>
#include "companion_logic.h"

// Display languages; pick one with NINA_LANGUAGE below (or in secrets.h).
enum Language { LANG_DE, LANG_EN };
// Display text in both languages, chosen at compile time.
#define TR(de,en) (LANGUAGE==LANG_EN?(en):(de))

// ------------------ CONFIGURE HERE ------------------
// WiFi credentials and observatory location live in secrets.h (not in git),
// see secrets_example.h.
#if __has_include("secrets.h")
#include "secrets.h"
#endif
#ifndef SECRET_WIFI_SSID
// Placeholders only - put your real values into secrets.h, never here (this file is public).
#warning "secrets.h not found: copy secrets_example.h to secrets.h and fill in your WiFi"
#define SECRET_WIFI_SSID "YOUR_WIFI_SSID"
#define SECRET_WIFI_PASS "YOUR_WIFI_PASSWORD"
#endif
#ifndef SECRET_SITE_LAT
#define SECRET_SITE_LAT NAN
#define SECRET_SITE_LON NAN
#endif
const char *WIFI_SSID = SECRET_WIFI_SSID;
const char *WIFI_PASS = SECRET_WIFI_PASS;
// N.I.N.A. PC LAN IP, not localhost. Empty = auto-discover on the local /24 network.
const char *NINA_HOST = "";
const uint16_t NINA_PORT = 1888;
// Observatory coordinates for the altitude plot (east longitude positive), from secrets.h.
const double SITE_LAT_DEG = SECRET_SITE_LAT;
const double SITE_LON_DEG = SECRET_SITE_LON;
// Display language: LANG_EN or LANG_DE. A #define NINA_LANGUAGE in secrets.h wins,
// so a personal choice doesn't have to change this file.
#ifndef NINA_LANGUAGE
#define NINA_LANGUAGE LANG_EN
#endif
const Language LANGUAGE = NINA_LANGUAGE;
const bool DEMO_MODE = false;   // Set true to test screens without N.I.N.A.
const uint32_t POLL_MS = 8000;
// Display: switch off after this many minutes without a key press (0 = always on).
// The first key press only wakes the display.
const uint8_t DISPLAY_TIMEOUT_MIN = 5;
const uint32_t POLL_MS_DISPLAY_OFF = 30000; // slower polling while the display is off
// Deep sleep after this many minutes without a key press (0 = never), also during a
// session. Holding the right key for 5 s sends it to sleep at any time and wakes it again.
const uint8_t DEEP_SLEEP_MIN = 10;
const bool WAKE_ON_EVENTS = true;           // wake on sequence end, connection loss, low battery
const bool BATTERY_MONITOR = true;          // LiPo voltage via the board's divider on GPIO34
// Backlight PWM values (0-255) for the 5 brightness levels; a long press on the
// left key steps through the levels of the active mode. Both keys toggle night mode.
const uint8_t BRIGHTNESS_DAY[5]   = {20, 50, 100, 170, 255};
const uint8_t BRIGHTNESS_NIGHT[5] = {1, 3, 6, 12, 24};  // night mode: red on black
const uint8_t DEFAULT_LEVEL_DAY = 5, DEFAULT_LEVEL_NIGHT = 2;
// ----------------------------------------------------

#define TFT_CS 5
#define TFT_DC 16
#define TFT_RST 23
#define TFT_SCLK 18
#define TFT_MOSI 19
#define TFT_BL 4
#define BTN_NEXT 0   // lower left (BOOT), avoid pressing during reset
#define BTN_PAGE 35  // lower right, pull-up located on board
#define ADC_EN 14    // enables the battery voltage divider
#define ADC_BAT 34   // battery voltage / 2
#define W 135
#define H 240

Adafruit_ST7789 tft(TFT_CS, TFT_DC, TFT_RST);
// Pages are drawn into an off-screen canvas and pushed in one go (no flicker).
// Falls back to drawing directly on the TFT if the 64 KB buffer can't be allocated.
GFXcanvas16 *canvas=nullptr;
Adafruit_GFX *gfx=&tft;
const uint16_t BG=0x0006, PANEL=0x084D, CYAN=0x07FF, GREEN=0x07E0,
               YELLOW=0xFFE0, WHITE=0xFFFF, GRAY=0xA514, RED=0xF800, BLUE=0x241F;
enum Page { HOME, SYSTEM, SESSION, CAMERA, GUIDING, FILTER, OBJECT, ALTITUDE, ABOUT, PAGE_COUNT };
Page page = HOME;
uint32_t lastPoll=0, lastDraw=0, lastWiFiTry=0;
uint8_t navCursor=0;
bool dirty=true;
bool displayOn=true;
uint32_t lastActivity=0;
uint8_t lostPolls=0;
// Battery: smoothed voltage in mV, -1 = no reading yet
float batMv=-1;
int batPct=-1;
bool batUsb=false, batLowWarned=false;
// Night mode and brightness levels (1-5), stored in Preferences.
bool nightMode=false;
uint8_t briDay=DEFAULT_LEVEL_DAY, briNight=DEFAULT_LEVEL_NIGHT;
uint32_t overlayUntil=0; // brightness bar in the footer until this millis(), 0 = off
uint8_t sleepCount=0;    // seconds left while the right key is held for deep sleep, 0 = off
// Declared here: the Arduino IDE generates no prototypes for functions with default arguments.
void wakeDisplay(int target=-1);

struct Telemetry {
 bool api=false, camera=false, mount=false, guider=false, wheel=false, focuser=false;
 bool running=false, hasRunning=false, parked=false, hasParked=false;
 bool hasTemp=false, hasTargetTemp=false, hasRms=false, hasAlt=false, hasAz=false;
 bool hasRaDec=false, hasExposure=false, hasProgress=false;
 bool stale=false; // last known values kept while N.I.N.A./WiFi is unreachable
 bool finished=false, hasCoolerPower=false;
 double coolerPower=0;
 double temp=0, targetTemp=0, rms=0, alt=0, az=0, raHours=0, decDeg=0;
 int completed=-1, total=-1;
 double exposureSec=0;
 String filter="--", target="--", step="--", cameraName="--", guideState="--";
 String message=TR("Keine Daten","No data");
} data;
// Scratch state while walking the sequence tree (declared here so the
// prototypes generated by the Arduino IDE can see it).
struct SeqScan {
 bool running=false, expRunning=false;
 String target, nextTarget, lastTarget, step;
 JsonVariantConst exposure, exposureParent;
};

// The display font has no UTF-8: transliterate German umlauts, replace other non-ASCII with '?'.
String toDisplayText(const char *in) {
 String out;
 for(const unsigned char *p=(const unsigned char*)in; *p; p++) {
  if(*p<0x80) {out+=(char)*p; continue;}
  if(*p==0xC3 && p[1]) {
   const char *rep=nullptr;
   switch(p[1]) {
    case 0xA4: rep="ae"; break; case 0xB6: rep="oe"; break; case 0xBC: rep="ue"; break;
    case 0x84: rep="Ae"; break; case 0x96: rep="Oe"; break; case 0x9C: rep="Ue"; break;
    case 0x9F: rep="ss"; break;
   }
   if(rep) {out+=rep; p++; continue;}
  }
  out+='?';
  while((p[1]&0xC0)==0x80) p++; // skip UTF-8 continuation bytes
 }
 return out;
}
String getString(JsonVariantConst v, const char* key, const String &fallback="") {
 JsonVariantConst f=v[key];
 if(f.isNull()) return fallback;
 if(f.is<const char*>()) return toDisplayText(f.as<const char*>());
 return fallback;
}
bool getNumber(JsonVariantConst v, const char *key, double &out) {
 JsonVariantConst f=v[key];
 if(f.isNull()) return false;
 if(f.is<double>() || f.is<float>() || f.is<int>() || f.is<long>()) { out=f.as<double>(); return isfinite(out); }
 return false;
}
bool getBoolean(JsonVariantConst v, const char *key, bool &out) {
 JsonVariantConst f=v[key]; if(f.isNull()) return false;
 if(f.is<bool>()) {out=f.as<bool>(); return true;}
 return false;
}
// Advanced API usually wraps payload in Response; tolerate both shapes.
JsonVariantConst payload(JsonDocument &doc) {
 JsonVariantConst root=doc.as<JsonVariantConst>();
 JsonVariantConst r=root["Response"];
 if(!r.isNull()) return r;
 return root;
}
// Returns the HTTP status (200 = parsed OK), a negative value on transport errors,
// or 0 if the body was not valid JSON.
int httpGetJson(const String &host, const String &endpoint, JsonDocument &doc) {
 WiFiClient client;
 HTTPClient http;
 String url="http://"+host+":"+String(NINA_PORT)+"/v2/api/"+endpoint;
 http.setConnectTimeout(1500);
 http.setTimeout(1800);
 http.useHTTP10(true); // no chunked transfer encoding, so getStream() is plain JSON
 if(!http.begin(client,url)) return -1;
 int code=http.GET(); // ONLY HTTP method used in entire application
 if(code!=200) {http.end(); return code;}
 // sequence/state is a deeply nested tree; the default limit of 10 levels is too low
 DeserializationError err=deserializeJson(doc,http.getStream(),DeserializationOption::NestingLimit(40));
 http.end();
 return err?0:200;
}
String ninaHost=NINA_HOST; // active host; filled by discovery when NINA_HOST is empty
bool autoHost() { return strlen(NINA_HOST)==0; }
// Set on a transport error (host down, refused, timeout); skips the remaining
// requests of the current poll so the buttons stay responsive.
bool ninaDown=false;
bool apiGet(const String &endpoint, JsonDocument &doc) {
 if(WiFi.status()!=WL_CONNECTED || DEMO_MODE || ninaDown || !ninaHost.length()) return false;
 int code=httpGetJson(ninaHost,endpoint,doc);
 if(code<0) ninaDown=true;
 return code==200;
}

// ---------- Auto-discovery ----------
// Probes NINA_PORT on every address of the own /24 network with non-blocking TCP
// connects (a batch per loop() pass), then confirms open ports with a read-only GET.
const int SCAN_BATCH=8;              // parallel sockets (lwIP allows ~16 in total)
const uint32_t SCAN_WAIT_MS=250;     // per batch; LAN hosts answer within a few ms
const uint32_t RESCAN_MS=60000;      // minimum pause between two scans
const uint8_t RESCAN_AFTER_FAILS=3;  // failed polls before the known host is re-searched
Preferences prefs;
bool scanning=false;
uint32_t scanBase=0, lastScanStart=0;
uint16_t scanNext=1;
uint8_t scanOwn=0, failedPolls=0;
bool pollNow=false;

bool isNina(const String &host) {
 JsonDocument doc;
 if(httpGetJson(host,"version",doc)==200 && doc["Success"].is<bool>() && doc["Success"].as<bool>()) return true;
 doc.clear();
 return httpGetJson(host,"equipment/camera/info",doc)==200 && doc["Success"].is<bool>();
}
void startScan() {
 IPAddress ip=WiFi.localIP();
 scanBase=((uint32_t)ip[0]<<24)|((uint32_t)ip[1]<<16)|((uint32_t)ip[2]<<8);
 scanOwn=ip[3]; scanNext=1; scanning=true; lastScanStart=millis(); dirty=true;
}
void foundNina(const String &host) {
 scanning=false; failedPolls=0;
 if(host!=ninaHost){ninaHost=host;prefs.putString("host",host);}
 pollNow=true; dirty=true;
}
void scanStep() {
 int fds[SCAN_BATCH]; uint8_t hosts[SCAN_BATCH]; int n=0;
 while(n<SCAN_BATCH && scanNext<=254){
  uint8_t h=scanNext;
  if(h==scanOwn){scanNext++;continue;}
  int s=socket(AF_INET,SOCK_STREAM,0);
  if(s<0) break; // out of sockets: try remaining hosts in the next pass
  scanNext++;
  fcntl(s,F_SETFL,fcntl(s,F_GETFL,0)|O_NONBLOCK);
  sockaddr_in a={}; a.sin_family=AF_INET; a.sin_port=htons(NINA_PORT);
  a.sin_addr.s_addr=htonl(scanBase|h);
  connect(s,(sockaddr*)&a,sizeof(a));
  fds[n]=s; hosts[n]=h; n++;
 }
 bool open[SCAN_BATCH]={}, done[SCAN_BATCH]={};
 uint32_t t0=millis();
 int pending=n;
 while(pending>0 && millis()-t0<SCAN_WAIT_MS){
  fd_set wr; FD_ZERO(&wr); int maxfd=-1;
  for(int i=0;i<n;i++) if(!done[i]){FD_SET(fds[i],&wr); if(fds[i]>maxfd) maxfd=fds[i];}
  uint32_t left=SCAN_WAIT_MS-(millis()-t0);
  timeval tv={0,(long)left*1000};
  if(select(maxfd+1,nullptr,&wr,nullptr,&tv)<=0) break;
  for(int i=0;i<n;i++) if(!done[i] && FD_ISSET(fds[i],&wr)){
   int err=0; socklen_t len=sizeof(err);
   getsockopt(fds[i],SOL_SOCKET,SO_ERROR,&err,&len);
   open[i]=(err==0); done[i]=true; pending--;
  }
 }
 for(int i=0;i<n;i++) close(fds[i]);
 for(int i=0;i<n;i++) if(open[i]){
  String host=IPAddress(scanBase>>24,(scanBase>>16)&0xFF,(scanBase>>8)&0xFF,hosts[i]).toString();
  if(isNina(host)){foundNina(host);return;}
 }
 if(scanNext>254) scanning=false;
 if(page==HOME||page==ABOUT) dirty=true; // progress display
}
int scanPercent(){ return (scanNext-1)*100/254; }
void parseCamera(JsonVariantConst v) {
 bool b;
 if(getBoolean(v,"Connected",b)) data.camera=b;
 data.cameraName=getString(v,"Name",data.cameraName);
 data.hasTemp=getNumber(v,"Temperature",data.temp) || getNumber(v,"CCDTemperature",data.temp);
 data.hasTargetTemp=getNumber(v,"TargetTemp",data.targetTemp) || getNumber(v,"TemperatureSetPoint",data.targetTemp);
 bool cooler=false;
 if(getBoolean(v,"CoolerOn",cooler) && cooler) data.hasCoolerPower=getNumber(v,"CoolerPower",data.coolerPower);
}
void parseMount(JsonVariantConst v) {
 bool b;
 if(getBoolean(v,"Connected",b)) data.mount=b;
 if(getBoolean(v,"AtPark",b) || getBoolean(v,"Parked",b)) {data.parked=b;data.hasParked=true;}
 data.hasAlt=getNumber(v,"Altitude",data.alt);
 data.hasAz=getNumber(v,"Azimuth",data.az);
 double ra=0, dec=0;
 // API versions may supply numeric RA/Dec or nested coordinate objects.
 bool r=getNumber(v,"RightAscension",ra);
 bool d=getNumber(v,"Declination",dec);
 if(!r) r=getNumber(v["Coordinates"],"RA",ra);
 if(!d) d=getNumber(v["Coordinates"],"Dec",dec);
 if(r && d && ra>=0 && ra<=24 && dec>=-90 && dec<=90) {
   data.raHours=ra; data.decDeg=dec; data.hasRaDec=true;
 }
}
void parseGuider(JsonVariantConst v) {
 bool b;
 if(getBoolean(v,"Connected",b)) data.guider=b;
 data.hasRms=getNumber(v["RMSError"]["Total"],"Arcseconds",data.rms)
             || getNumber(v,"RMSTotal",data.rms) || getNumber(v,"RMS",data.rms);
 data.guideState=getString(v,"State",data.guideState);
 // PHD2 reports 0 while not guiding - that is "no value", not a perfect RMS
 if(data.hasRms && data.rms<=0 && data.guideState!="Guiding") data.hasRms=false;
}
void parseFilter(JsonVariantConst v) {
 bool b; if(getBoolean(v,"Connected",b)) data.wheel=b;
 data.filter=getString(v,"SelectedFilter",data.filter);
 if(data.filter=="--") data.filter=getString(v["SelectedFilter"],"Name",data.filter);
 if(data.filter=="--") data.filter=getString(v["Filter"],"Name",data.filter);
}
// Advanced API v2 returns the sequence as a tree:
// [ {GlobalTriggers}, Start area, Target area, End area ], each node with
// Status (CREATED/RUNNING/FINISHED/...), Name, Items, Conditions and Iterations.
void scanSequence(JsonVariantConst node, JsonVariantConst parent, bool inRunTarget, SeqScan &s) {
 if(node.is<JsonArrayConst>()) {
  for(JsonVariantConst c : node.as<JsonArrayConst>()) scanSequence(c,parent,inRunTarget,s);
  return;
 }
 if(!node.is<JsonObjectConst>()) return;
 String st=getString(node,"Status","");
 bool run=st=="RUNNING";
 if(run) s.running=true;
 if(!node["Target"].isNull()) {
  String name=getString(node["Target"],"TargetName","");
  if(name.length()) s.lastTarget=name;
  if(run) {s.target=name; inRunTarget=true;}
  else if(st=="CREATED" && !s.nextTarget.length()) s.nextTarget=name;
 }
 JsonVariantConst items=node["Items"];
 if(items.isNull()) {
  // leaf instruction: first running one is the current step
  if(run && !s.step.length()) s.step=getString(node,"Name","");
  bool isExposure=!node["ExposureTime"].isNull();
  if(isExposure && inRunTarget && st!="FINISHED" && !s.expRunning && (run || s.exposure.isNull())) {
   s.exposure=node; s.exposureParent=parent; s.expRunning=run;
  }
  return;
 }
 scanSequence(items,node,inRunTarget,s);
}
void parseSequence(JsonVariantConst v) {
 if(v.is<JsonArrayConst>()) {
  SeqScan s;
  scanSequence(v,JsonVariantConst(),false,s);
  bool allDone=true, anyArea=false;
  for(JsonVariantConst area : v.as<JsonArrayConst>()) {
   String st=getString(area,"Status","");
   if(!st.length()) continue;
   anyArea=true;
   if(st!="FINISHED" && st!="SKIPPED" && st!="DISABLED") allDone=false;
  }
  data.hasRunning=anyArea; data.running=s.running; data.finished=anyArea&&allDone;
  if(s.target.length()) data.target=s.target;
  else if(s.nextTarget.length()) data.target=s.nextTarget;
  else if(s.lastTarget.length()) data.target=s.lastTarget;
  if(s.step.length()) data.step=s.step;
  if(!s.exposure.isNull()) {
   double n;
   if(getNumber(s.exposure,"ExposureTime",n)) {data.exposureSec=n;data.hasExposure=true;}
   // frames: loop condition of the container holding the exposure
   JsonVariantConst conds=s.exposureParent["Conditions"];
   if(conds.is<JsonArrayConst>()) for(JsonVariantConst c : conds.as<JsonArrayConst>()) {
    double total, done;
    if(!getNumber(c,"Iterations",total)) continue;
    data.total=(int)total;
    if(getNumber(c,"CompletedIterations",done) || getNumber(s.exposureParent,"Iterations",done)) data.completed=(int)done;
    break;
   }
  }
  return;
 }
 // older/flat response shapes
 bool b;
 if(getBoolean(v,"IsRunning",b) || getBoolean(v,"Running",b)) {
   data.running=b; data.hasRunning=true;
 }
 String state=getString(v,"State","");
 if(state.length()) {
  String low=state;low.toLowerCase();
  data.running=low=="running" || low=="executing"; data.hasRunning=true;
 }
 data.target=getString(v,"TargetName",data.target);
 data.step=getString(v,"Name",data.step);
 double n;
 if(getNumber(v,"CompletedExposures",n)) data.completed=(int)n;
 if(getNumber(v,"TotalExposures",n)) data.total=(int)n;
 if(getNumber(v,"ExposureTime",n)) {data.exposureSec=n;data.hasExposure=true;}
}
void demoData(){
 data.api=true;data.camera=data.mount=data.guider=data.wheel=data.focuser=true;
 data.running=true;data.hasRunning=true;data.hasParked=true;data.parked=false;
 data.hasTemp=data.hasTargetTemp=data.hasRms=data.hasAlt=data.hasAz=data.hasRaDec=true;
 data.temp=-9.8;data.targetTemp=-10;data.rms=0.52;
 data.alt=62.3;data.az=314.8;data.raHours=23.345;data.decDeg=61.216;
 data.filter="Ha 7nm";data.target="NGC 7635";data.step=TR("Belichtung","Exposure");
 data.hasCoolerPower=true;data.coolerPower=48;data.guideState="Guiding";
 data.cameraName="ToupTek";data.completed=42;data.total=120;data.exposureSec=300;data.hasExposure=true;
 data.message=TR("DEMO - keine Live-Daten","DEMO - no live data");
}
void fetchAll() {
 ninaDown=false;
 JsonDocument doc;
 if(apiGet("equipment/camera/info",doc)){data.api=true;parseCamera(payload(doc));}
 doc.clear();
 if(apiGet("equipment/mount/info",doc)){data.api=true;parseMount(payload(doc));}
 doc.clear();
 if(apiGet("equipment/guider/info",doc)){data.api=true;parseGuider(payload(doc));}
 doc.clear();
 if(apiGet("equipment/filterwheel/info",doc)){data.api=true;parseFilter(payload(doc));}
 doc.clear();
 if(apiGet("equipment/focuser/info",doc)){
   data.api=true;bool b;if(getBoolean(payload(doc),"Connected",b))data.focuser=b;
 }
 doc.clear();
 if(apiGet("sequence/state",doc)){data.api=true;parseSequence(payload(doc));}
}
void pollNina() {
 if(DEMO_MODE){data=Telemetry();demoData();dirty=true;return;}
 Telemetry prev=data;
 data=Telemetry();
 bool wifi=WiFi.status()==WL_CONNECTED;
 if(wifi) fetchAll();
 if(data.api){
  data.message=TR("N.I.N.A. verbunden","N.I.N.A. connected");
  failedPolls=0;lostPolls=0;
  // sequence just ended (or was stopped)
  if(WAKE_ON_EVENTS&&prev.running&&data.hasRunning&&!data.running)wakeDisplay(SESSION);
 }else{
  // connection lost for two polls in a row
  if(prev.api||prev.stale){if(lostPolls<255)lostPolls++;}
  if(WAKE_ON_EVENTS&&lostPolls==2)wakeDisplay(SYSTEM);
  // Keep the last known values instead of blanking the screen; footer marks them as ALT.
  if(prev.api||prev.stale){data=prev;data.stale=true;}
  data.api=false;
  data.message=wifi?TR("N.I.N.A. nicht erreichbar","N.I.N.A. unreachable"):TR("WLAN offline","WiFi offline");
  // In auto mode the N.I.N.A. PC may have received a new DHCP address: search again.
  if(wifi&&autoHost()){
   if(failedPolls<255)failedPolls++;
   bool due=!ninaHost.length()||failedPolls>=RESCAN_AFTER_FAILS;
   if(due&&!scanning&&(lastScanStart==0||millis()-lastScanStart>=RESCAN_MS))startScan();
  }
 }
 dirty=true;
}
void textAt(int x,int y,String s,uint16_t color=WHITE,uint8_t size=1,uint16_t bg=BG) {
 gfx->setTextColor(color,bg);gfx->setTextSize(size);gfx->setCursor(x,y);gfx->print(s);
}
void line(int y){gfx->drawFastHLine(5,y,125,0x19CA);}
String cut(String s,int maxLen){if((int)s.length()>maxLen)return s.substring(0,maxLen-2)+"..";return s;}
String yesNo(bool value){return value?"OK":TR("AUS","OFF");}
// Layout uses the built-in 6x8 font: size 1 for labels/hints, size 2 (12x16) for values.
// A size-2 line holds 10 characters inside the 6 px margins.
const char DEG=(char)247; // degree sign in the classic GFX font
void header(String title) {
 gfx->fillScreen(BG);
 gfx->fillRect(0,0,W,23,PANEL);
 textAt(5,4,cut(title,8),CYAN,2,PANEL);
 drawBatteryIcon(103,8);
 gfx->fillCircle(126,11,3,WiFi.status()==WL_CONNECTED?GREEN:RED);
 line(24);
}
bool overlayActive(){return overlayUntil&&(int32_t)(overlayUntil-millis())>0;}
void footer(const String &left=TR("WEITER","NEXT"),const String &right="MENU") {
 line(216);
 if(sleepCount){textAt(6,224,String(TR("AUS IN ","OFF IN "))+String(sleepCount)+" S",YELLOW);return;}
 if(overlayActive()){
  textAt(6,224,TR("HELL","BRT"),GRAY);
  for(int i=0;i<5;i++){
   int x=36+i*12;
   if(i<activeLevel())gfx->fillRect(x,224,9,8,WHITE);else gfx->drawRect(x,224,9,8,GRAY);
  }
  return;
 }
 textAt(6,224,left,GRAY);textAt(77,224,right,GRAY);
 if(data.stale)textAt(51,224,TR("ALT","OLD"),YELLOW);
}
// Label (small) above a value: large if it fits (10 chars), otherwise small (21 chars).
void kv(int y,const String &label,const String &value,uint16_t c=WHITE){
 textAt(6,y,cut(label,20),GRAY);
 if(value.length()<=10)textAt(6,y+11,value,c,2);
 else textAt(6,y+15,cut(value,21),c);
 line(y+30);
}
// Label (small) on the left, large value right-aligned.
void row(int y,String label,String val,uint16_t c=WHITE){
 val=cut(val,6);
 textAt(6,y+5,cut(label,12),GRAY);textAt(129-12*val.length(),y+1,val,c,2);line(y+19);
}
void drawHome(){
 header("N.I.N.A.");
 const char* names[]={"System","Session",TR("Kamera","Camera"),"Guiding","Filter",
  TR("Objekt","Object"),TR("Hoehe","Altitude"),"Info"};
 for(int i=0;i<8;i++){
  int y=29+i*20;
  bool sel=i==navCursor;
  if(sel)gfx->fillRoundRect(3,y-2,129,19,4,PANEL);
  textAt(10,y,names[i],sel?YELLOW:WHITE,2,sel?PANEL:BG);
 }
 if(DEMO_MODE)textAt(6,195,TR("DEMO MODUS","DEMO MODE"),YELLOW);
 else if(scanning&&!data.api)textAt(6,195,String(TR("SUCHE N.I.N.A. ","FINDING N.I.N.A. "))+String(scanPercent())+"%",YELLOW);
 else textAt(6,195,data.api?"N.I.N.A. ONLINE":"N.I.N.A. OFFLINE",data.api?GREEN:RED);
 footer(TR("WEITER","NEXT"),TR("OEFFNEN","OPEN"));
}
void drawSystem(){
 header("SYSTEM");
 textAt(6,30,data.api?"ONLINE":"OFFLINE",data.api?GREEN:RED,2);
 textAt(6,50,!data.hasRunning?TR("Session: unbekannt","Session: unknown"):(data.running?TR("Session: AKTIV","Session: ACTIVE"):TR("Keine aktive Session","No active session")),YELLOW);
 line(63);
 row(66,TR("Kamera","Camera"),yesNo(data.camera),data.camera?GREEN:GRAY);
 row(87,TR("Montierung","Mount"),!data.mount?TR("AUS","OFF"):(data.hasParked&&data.parked?"PARK":"OK"));
 row(108,"Guiding",yesNo(data.guider),data.guider?GREEN:GRAY);
 row(129,TR("Filterrad","Filter wheel"),yesNo(data.wheel),data.wheel?GREEN:GRAY);
 row(150,TR("Fokussierer","Focuser"),yesNo(data.focuser),data.focuser?GREEN:GRAY);
 row(171,"Filter",data.filter,CYAN);
 row(192,"Temp",data.hasTemp?String(data.temp,1)+DEG:"--",CYAN);
 footer();
}
void drawSession(){
 header("SESSION");
 textAt(6,30,!data.hasRunning?TR("UNBEKANNT","UNKNOWN"):(data.running?TR("AKTIV","ACTIVE"):(data.finished?TR("BEENDET","FINISHED"):TR("INAKTIV","IDLE"))),data.running?GREEN:YELLOW,2);
 kv(52,TR("Objekt","Target"),data.target,CYAN);
 kv(85,TR("Schritt","Step"),data.step);
 String frames=(data.completed>=0?String(data.completed):"--")+"/"+(data.total>=0?String(data.total):"--");
 kv(118,"Frames",frames);
 kv(151,TR("Belichtung","Exposure"),data.hasExposure?String(data.exposureSec,0)+" s":"--");
 footer();
}
void drawCamera(){
 header(TR("KAMERA","CAMERA"));
 textAt(6,30,cut(data.cameraName,21),CYAN);
 kv(44,TR("Verbindung","Connection"),yesNo(data.camera),data.camera?GREEN:GRAY);
 kv(77,TR("Ist-Temperatur","Temperature"),data.hasTemp?String(data.temp,1)+DEG+"C":"--",CYAN);
 kv(110,TR("Soll-Temperatur","Target temp"),data.hasTargetTemp?String(data.targetTemp,1)+DEG+"C":"--");
 kv(143,TR("Kuehlleistung","Cooler power"),data.hasCoolerPower?String(data.coolerPower,0)+" %":TR("AUS","OFF"),data.hasCoolerPower?WHITE:GRAY);
 footer();
}
void drawGuiding(){
 header("GUIDING");
 kv(32,"Guider",yesNo(data.guider),data.guider?GREEN:GRAY);
 kv(65,"Status",data.guideState,data.guideState=="Guiding"?GREEN:YELLOW);
 kv(98,TR("RMS gesamt","Total RMS"),data.hasRms?String(data.rms,2)+"\"":"--",data.hasRms?GREEN:GRAY);
 textAt(6,143,TR("Nur N.I.N.A. Daten","N.I.N.A. data only"),GRAY);
 footer();
}
void drawFilter(){
 header("FILTER");
 kv(32,TR("Verbindung","Connection"),yesNo(data.wheel),data.wheel?GREEN:GRAY);
 kv(65,TR("Aktiver Filter","Active filter"),data.filter,CYAN);
 textAt(6,110,TR("Nur Anzeige","Display only"),GRAY);
 footer();
}
void drawObject(){
 header(TR("OBJEKT","OBJECT"));
 kv(30,TR("Ziel","Target"),data.target,CYAN);
 kv(63,TR("Hoehe (Montierung)","Altitude (mount)"),data.hasAlt?String(data.alt,1)+DEG:"--");
 kv(96,TR("Azimut","Azimuth"),data.hasAz?String(data.az,1)+DEG:"--");
 kv(129,"RA",data.hasRaDec?String(data.raHours,2)+" h":"--");
 kv(162,"Dec",data.hasRaDec?String(data.decDeg,1)+DEG:"--");
 footer();
}
// GMST and object altitude, using coordinates from current mount pointing.
// Display never claims a scheduled N.I.N.A. meridian flip.
double jdFromUnix(time_t u){return ((double)u)/86400.0+2440587.5;}
double norm360(double d){d=fmod(d,360.0);return d<0?d+360.0:d;}
double hourAngleDeg(time_t u,double raHours){
 double jd=jdFromUnix(u),t=(jd-2451545.0)/36525.0;
 double gmst=280.46061837+360.98564736629*(jd-2451545.0)+0.000387933*t*t-t*t*t/38710000.0;
 double ha=norm360(gmst+SITE_LON_DEG-raHours*15.0);
 return ha>180.0?ha-360.0:ha;
}
double altitudeAt(time_t u,double raHours,double decDeg){
 const double rad=PI/180.0;
 double ha=hourAngleDeg(u,raHours)*rad,lat=SITE_LAT_DEG*rad,dec=decDeg*rad;
 double v=sin(lat)*sin(dec)+cos(lat)*cos(dec)*cos(ha);
 return asin(constrain(v,-1.0,1.0))/rad;
}
void drawAltitude(){
 header(TR("HOEHE","ALTITUDE"));
 textAt(6,28,cut(data.target,10),CYAN,2);
 bool siteOK=isfinite(SITE_LAT_DEG)&&isfinite(SITE_LON_DEG)&&fabs(SITE_LAT_DEG)<=90&&fabs(SITE_LON_DEG)<=180;
 time_t now=time(nullptr);
 if(!siteOK){
  textAt(6,56,TR("Standort","Location"),YELLOW,2);textAt(6,74,TR("fehlt","missing"),YELLOW,2);
  textAt(6,100,"SECRET_SITE_LAT /",WHITE);
  textAt(6,113,"SECRET_SITE_LON",WHITE);
  textAt(6,130,TR("in secrets.h setzen.","set in secrets.h."),GRAY);
  footer();return;
 }
 if(!data.hasRaDec||now<1700000000){
  textAt(6,56,!data.hasRaDec?"RA/Dec":TR("Zeit nicht","Time not"),YELLOW,2);
  textAt(6,74,!data.hasRaDec?TR("fehlen","missing"):TR("synchron","synced"),YELLOW,2);
  textAt(6,100,TR("Kein erfundener","No made-up"),GRAY);
  textAt(6,113,TR("Hoehenverlauf.","altitude curve."),GRAY);
  footer();return;
 }
 double currentAlt=altitudeAt(now,data.raHours,data.decDeg);
 textAt(6,46,String(currentAlt,1)+DEG,GREEN,2);textAt(76,51,TR("aktuell","now"),GRAY);
 const int x0=18,x1=130,y0=76,y1=184;
 gfx->drawLine(x0,y0,x0,y1,GRAY);gfx->drawLine(x0,y1,x1,y1,GRAY);
 for(int a=0;a<=90;a+=30){
  int y=y1-(a*(y1-y0))/90;
  gfx->drawFastHLine(x0,y,x1-x0,0x18E3);
  textAt(0,y-4,String(a),GRAY);
 }
 // Center on current time: -4 to +4 hours; each point ~4.3 min.
 time_t start=now-4*3600;
 int oldX=-1,oldY=-1,transitX=-1;
 double previousHA=0;
 for(int px=x0;px<=x1;px++){
  time_t t=start+(time_t)((px-x0)*8.0*3600.0/(x1-x0));
  double alt=altitudeAt(t,data.raHours,data.decDeg);
  int yy=y1-constrain((int)round(alt),0,90)*(y1-y0)/90;
  if(oldX>=0)gfx->drawLine(oldX,oldY,px,yy,CYAN);
  double ha=hourAngleDeg(t,data.raHours);
  if(oldX>=0&&previousHA<0&&ha>=0)transitX=px;
  previousHA=ha;oldX=px;oldY=yy;
 }
 if(transitX>=0){
  for(int y=y0;y<=y1;y+=5)gfx->drawLine(transitX,y,transitX,y+2,YELLOW);
  textAt(constrain(transitX-9,x0,W-18),67,"MER",YELLOW);
 }
 int currX=(x0+x1)/2;
 int currY=y1-constrain((int)round(currentAlt),0,90)*(y1-y0)/90;
 gfx->fillCircle(currX,currY,3,GREEN);
 gfx->drawFastVLine(currX,y0,y1-y0,GREEN);
 textAt(7,193,"-4h",GRAY);if(LANGUAGE==LANG_EN)textAt(66,193,"NOW",GREEN);else textAt(60,193,"JETZT",GREEN);textAt(108,193,"+4h",GRAY);
 textAt(5,205,TR("MER=Transit,kein Flip","MER=transit, no flip"),YELLOW);
 footer();
}
String minutesText(uint8_t m){return m?String(m)+" min":String(TR("nie","never"));}
void drawAbout(){
 header("INFO");
 textAt(6,30,"N.I.N.A. POCKET v0.3",CYAN);
 textAt(6,43,DEMO_MODE?"DEMO":"LIVE",DEMO_MODE?YELLOW:GREEN);
 textAt(42,43,"READ-ONLY",GREEN);
 kv(58,TR("Akku","Battery"),batteryText(),BATTERY_MONITOR&&batPct>=0?batteryColor():GRAY);
 textAt(6,95,"WiFi:",GRAY);
 textAt(6,107,WiFi.status()==WL_CONNECTED?WiFi.localIP().toString():"offline");
 textAt(6,125,autoHost()?"N.I.N.A. PC (auto):":"N.I.N.A. PC:",GRAY);
 if(scanning)textAt(6,137,String(TR("Suche... ","Searching... "))+String(scanPercent())+"%",YELLOW);
 else textAt(6,137,ninaHost.length()?ninaHost:String(TR("nicht gefunden","not found")),ninaHost.length()?WHITE:RED);
 textAt(6,149,"Port: "+String(NINA_PORT));
 textAt(6,167,TR("Display aus / Schlaf:","Display off / sleep:"),GRAY);
 textAt(6,179,minutesText(DISPLAY_TIMEOUT_MIN)+" / "+minutesText(DEEP_SLEEP_MIN));
 textAt(6,194,TR("Hell:","Brt:"),GRAY);
 textAt(42,194,String(TR("Tag ","Day "))+String(briDay)+TR(" Nacht "," Night ")+String(briNight));
 textAt(6,204,TR("Nachtmodus:","Night mode:"),GRAY);
 textAt(78,204,nightMode?TR("an","on"):TR("aus","off"));
 footer();
}
// ---------- Battery ----------
// Typical LiPo open-circuit curve (mV -> %), interpolated linearly.
const uint16_t BAT_CURVE[][2]={{4200,100},{4100,90},{4000,79},{3900,66},{3800,52},{3750,42},
 {3700,32},{3650,22},{3600,13},{3500,6},{3400,2},{3300,0}};
int batteryPercent(float mv){
 const int n=sizeof(BAT_CURVE)/sizeof(BAT_CURVE[0]);
 if(mv>=BAT_CURVE[0][0])return 100;
 for(int i=1;i<n;i++) if(mv>=BAT_CURVE[i][0]){
  float hi=BAT_CURVE[i-1][0],lo=BAT_CURVE[i][0];
  return (int)round(BAT_CURVE[i][1]+(mv-lo)*(BAT_CURVE[i-1][1]-BAT_CURVE[i][1])/(hi-lo));
 }
 return 0;
}
void readBattery(){
 if(!BATTERY_MONITOR)return;
 uint32_t sum=0;
 for(int i=0;i<8;i++)sum+=analogReadMilliVolts(ADC_BAT);
 float mv=sum/8.0f*2.0f; // 100k/100k divider on the board
 batMv=batMv<0?mv:batMv*0.8f+mv*0.2f;
 bool usb=batMv>4350; // above a full cell: USB is connected (charging or no battery)
 int pct=batteryPercent(batMv);
 if(usb!=batUsb||pct!=batPct)dirty=true;
 batUsb=usb;batPct=pct;
 if(!batUsb&&batPct<=10&&!batLowWarned){batLowWarned=true;wakeDisplay(ABOUT);}
 if(batUsb||batPct>=15)batLowWarned=false;
}
uint16_t batteryColor(){ return batUsb?CYAN:(batPct>40?GREEN:(batPct>15?YELLOW:RED)); }
void drawBatteryIcon(int x,int y){
 if(!BATTERY_MONITOR||batPct<0)return;
 uint16_t c=batteryColor();
 gfx->drawRect(x,y,14,8,WHITE);gfx->fillRect(x+14,y+2,2,4,WHITE);
 int w=batUsb?10:max(1,(batPct*10+50)/100);
 gfx->fillRect(x+2,y+2,w,4,c);
}
String batteryText(){
 if(!BATTERY_MONITOR||batPct<0)return "--";
 if(batUsb)return "USB";
 return String(batMv/1000.0f,2)+"V "+String(batPct)+"%";
}
// ---------- Display power ----------
uint8_t activeLevel(){return nightMode?briNight:briDay;}
void applyBacklight(){
 const uint8_t *table=nightMode?BRIGHTNESS_NIGHT:BRIGHTNESS_DAY;
 analogWrite(TFT_BL,displayOn?table[activeLevel()-1]:0);
}
void loadSettings(){
 nightMode=prefs.getBool("night",false);
 briDay=validLevel(prefs.getUChar("briDay",DEFAULT_LEVEL_DAY),DEFAULT_LEVEL_DAY);
 briNight=validLevel(prefs.getUChar("briNight",DEFAULT_LEVEL_NIGHT),DEFAULT_LEVEL_NIGHT);
}
void sleepDisplay(){
 if(!displayOn)return;
 displayOn=false;
 applyBacklight();
 tft.enableSleep(true);
}
// Wakes the display. When it was off and an event caused the wake-up, jump to `target`.
void wakeDisplay(int target){
 lastActivity=millis();
 if(displayOn)return;
 if(target>=0)page=(Page)target;
 tft.enableSleep(false);
 delay(120); // ST7789 needs 120 ms after SLPOUT
 displayOn=true;
 render();
 applyBacklight();
}
void render(){
 switch(page){
 case HOME:drawHome();break;case SYSTEM:drawSystem();break;case SESSION:drawSession();break;
 case CAMERA:drawCamera();break;case GUIDING:drawGuiding();break;case FILTER:drawFilter();break;
 case OBJECT:drawObject();break;case ALTITUDE:drawAltitude();break;case ABOUT:drawAbout();break;
 default:break;
 }
 present();
 dirty=false;lastDraw=millis();
}
// Pushes the canvas to the display (nothing to do when drawing directly on the TFT).
void present(){
 if(!canvas)return;
 uint16_t *buf=canvas->getBuffer();
 // Every page redraws the whole canvas, so it can be converted in place.
 if(nightMode)for(uint32_t i=0;i<(uint32_t)W*H;i++)buf[i]=nightPixel(buf[i]);
 tft.drawRGBBitmap(0,0,buf,W,H);
}
// ---------- Deep sleep ----------
// Only the right key (GPIO35, an RTC pin with the board's pull-up) wakes the ESP32;
// setup() then starts only if the key stays held for SLEEP_HOLD_MS.
void deepSleep(){
 if(WiFi.getMode()!=WIFI_OFF){WiFi.disconnect(true);WiFi.mode(WIFI_OFF);}
 // keep backlight and battery divider off while asleep
 pinMode(TFT_BL,OUTPUT);digitalWrite(TFT_BL,LOW);
 pinMode(ADC_EN,OUTPUT);digitalWrite(ADC_EN,LOW);
 gpio_hold_en((gpio_num_t)TFT_BL);gpio_hold_en((gpio_num_t)ADC_EN);
 gpio_deep_sleep_hold_en();
 esp_sleep_enable_ext0_wakeup((gpio_num_t)BTN_PAGE,0);
 esp_deep_sleep_start();
}
// byKey: the right key is still held - say so and wait for its release,
// otherwise it would wake the ESP32 again right away.
void sleepNow(bool byKey){
 if(byKey&&displayOn){
  gfx->fillScreen(BG);
  textAt(6,80,TR("SCHLAFEN","SLEEPING"),CYAN,2);
  textAt(6,105,TR("Taste loslassen","Release the key"),WHITE);
  textAt(6,130,TR("Einschalten:","To switch on:"),GRAY);
  textAt(6,142,TR("rechte Taste 5 s","hold the right"),GRAY);
  textAt(6,154,TR("gedrueckt halten","key for 5 s"),GRAY);
  present();
 }
 if(byKey){while(digitalRead(BTN_PAGE)==LOW)delay(10);delay(100);}
 analogWrite(TFT_BL,0);
 tft.enableSleep(true);
 deepSleep();
}
// Woken by the right key: true once it has been held for SLEEP_HOLD_MS since the
// wake-up, false as soon as it is released (a knock in the pocket). Display stays dark.
bool keyHeldAfterWake(){
 pinMode(BTN_PAGE,INPUT);
 uint32_t released=0;
 while(millis()<SLEEP_HOLD_MS){
  if(digitalRead(BTN_PAGE)==LOW)released=0;
  else if(!released)released=millis()|1;
  else if(millis()-released>50)return false;
  delay(10);
 }
 return true;
}
void shortPress(bool nextButton){
 if(page==HOME){
  if(nextButton)navCursor=(navCursor+1)%8;
  else page=(Page)(navCursor+1);
 }else{
  if(nextButton)page=(Page)((page==ABOUT)?SYSTEM:((int)page+1));
  else page=HOME;
 }
 dirty=true;
}
void toggleNightMode(){
 nightMode=!nightMode;
 prefs.putBool("night",nightMode);
 applyBacklight();dirty=true;
}
void stepBrightness(){
 uint8_t &level=nightMode?briNight:briDay;
 level=nextLevel(level);
 prefs.putUChar(nightMode?"briNight":"briDay",level);
 applyBacklight();
 overlayUntil=millis()+1500;if(!overlayUntil)overlayUntil=1;
 dirty=true;
}
void handleKeys(){
 static Debounce nextKey,pageKey;
 static GestureDetector gestures;
 uint32_t now=millis();
 bool next=nextKey.update(digitalRead(BTN_NEXT)==LOW,now);
 bool pg=pageKey.update(digitalRead(BTN_PAGE)==LOW,now);
 Gesture g=gestures.update(next,pg,now,displayOn);
 uint8_t count=sleepCountdown(gestures.sleepHeld(now));
 if(count!=sleepCount){sleepCount=count;dirty=true;}
 if(g==G_LONG_PAGE){sleepNow(true);return;}
 if(g==G_NONE)return;
 if(g==G_WAKE){wakeDisplay();return;} // first press only wakes the display
 lastActivity=now;
 switch(g){
 case G_SHORT_NEXT:shortPress(true);break;
 case G_SHORT_PAGE:shortPress(false);break;
 case G_BOTH:toggleNightMode();break;
 case G_LONG_NEXT:stepBrightness();break;
 default:break;
 }
}
void setup(){
 Serial.begin(115200);
 bool woken=esp_sleep_get_wakeup_cause()==ESP_SLEEP_WAKEUP_EXT0;
 if(woken&&!keyHeldAfterWake())deepSleep(); // back to sleep, the pins are still held
 gpio_deep_sleep_hold_dis();gpio_hold_dis((gpio_num_t)TFT_BL);gpio_hold_dis((gpio_num_t)ADC_EN);
 prefs.begin("nina",false);
 loadSettings();
 pinMode(TFT_BL,OUTPUT);applyBacklight();
 pinMode(BTN_NEXT,INPUT_PULLUP);
 pinMode(BTN_PAGE,INPUT); // GPIO35 has no internal pull-up
 if(BATTERY_MONITOR){pinMode(ADC_EN,OUTPUT);digitalWrite(ADC_EN,HIGH);readBattery();}
 SPI.begin(TFT_SCLK,-1,TFT_MOSI,TFT_CS);
 tft.init(135,240);tft.setRotation(2);tft.invertDisplay(true); // portrait, USB-C at the bottom
 // Allocate before WiFi starts, while the heap is still unfragmented.
 canvas=new GFXcanvas16(W,H);
 if(!canvas->getBuffer()){delete canvas;canvas=nullptr;}
 tft.fillScreen(BG);textAt(6,30,"N.I.N.A. POCKET",CYAN,1);
 textAt(6,55,TR("Start...","Starting..."),GRAY);
 // the start screen is the signal to let go of the key that woke the companion
 while(woken&&digitalRead(BTN_PAGE)==LOW)delay(10);
 if(!DEMO_MODE){
  WiFi.mode(WIFI_STA);WiFi.begin(WIFI_SSID,WIFI_PASS);
  configTime(0,0,"pool.ntp.org","time.google.com"); // UTC internally
  textAt(6,75,TR("WLAN verbinden...","Connecting WiFi..."),GRAY);
  // Wait up to 10 s so the first poll doesn't immediately report "WLAN offline".
  uint32_t t0=millis();
  while(WiFi.status()!=WL_CONNECTED&&millis()-t0<10000)delay(100);
  if(autoHost()){
   // Try the address found last time first; scan only if it no longer answers.
   String saved=prefs.getString("host","");
   if(saved.length()&&WiFi.status()==WL_CONNECTED){
    textAt(6,95,String(TR("Pruefe ","Trying "))+saved,GRAY);
    if(isNina(saved))ninaHost=saved;
   }
   if(!ninaHost.length()&&WiFi.status()==WL_CONNECTED)startScan();
  }
 }
 if(canvas)gfx=canvas;
 pollNina();render();lastPoll=millis();lastActivity=millis();
}
void loop(){
 handleKeys();
 if(!DEMO_MODE&&WiFi.status()!=WL_CONNECTED&&millis()-lastWiFiTry>15000){
  lastWiFiTry=millis();WiFi.reconnect();
 }
 // Poll right away when WiFi (re)connects instead of waiting for the next interval.
 static bool wifiWas=WiFi.status()==WL_CONNECTED;
 bool wifiNow=WiFi.status()==WL_CONNECTED;
 bool wifiUp=wifiNow&&!wifiWas;wifiWas=wifiNow;
 if(scanning&&wifiNow)scanStep();
 uint32_t pollMs=displayOn?POLL_MS:POLL_MS_DISPLAY_OFF;
 if(pollNow||wifiUp||millis()-lastPoll>=pollMs){pollNow=false;lastPoll=millis();pollNina();}
 static uint32_t lastBat=0;
 if(BATTERY_MONITOR&&millis()-lastBat>=2000){lastBat=millis();readBattery();}
 if(displayOn&&DISPLAY_TIMEOUT_MIN&&millis()-lastActivity>=DISPLAY_TIMEOUT_MIN*60000UL)sleepDisplay();
 if(DEEP_SLEEP_MIN&&millis()-lastActivity>=DEEP_SLEEP_MIN*60000UL)sleepNow(false);
 if(overlayUntil&&!overlayActive()){overlayUntil=0;dirty=true;} // hide the brightness bar
 if(displayOn&&(dirty||(page==ALTITUDE&&millis()-lastDraw>30000)))render();
 delay(15);
}
