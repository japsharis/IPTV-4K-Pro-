from pathlib import Path
import sys,re
root=Path(sys.argv[1]);p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java';s=p.read_text()
def change(a,b):
 global s
 assert s.count(a)==1,a[:160]
 s=s.replace(a,b,1)
# Remove both experimental dubbing implementations completely from the app.
# Historical source and prior releases remain untouched.
change('"Audio enhancement","AI Offline Voice-over (free beta)"};','"Audio enhancement","Dolby Vision"};')
change('()->audioEnhancementMenu(),()->offlineDubbingMenu()};','()->audioEnhancementMenu(),()->dolbyVisionMenu()};')
change('panel.addView(button("AI Offline Voice-over (free beta)",()->offlineDubbingMenu()));','panel.addView(button("Dolby Vision",()->dolbyVisionMenu()));')
change('offlineDubRenderers().setExtensionRendererMode(','new androidx.media3.exoplayer.DefaultRenderersFactory(this).setExtensionRendererMode(')
change('final ExoPlayer p=createPlayerBase();if(createdOfflineTap!=null){offlineTaps.put(p,createdOfflineTap);createdOfflineTap=null;}','final ExoPlayer p=createPlayerBase();applyDolbyVisionPreference(p);')
change(' void release(){stopOfflineDub();',' void release(){')
change('@Override protected void onStop(){stopOfflineDub();','@Override protected void onStop(){')
change('stopOfflineDub();dubWorker.shutdownNow();','')
change('void savePlaybackPosition(){if(dubBusy()&&fullChannel!=null){long pos=originalDubPosition();prefs.edit().putLong(resumeKey(fullChannel),pos<5000||dubOriginalDuration-pos<15000?0:pos).apply();return;}','void savePlaybackPosition(){')
change('savePlaybackPosition();cancelDubSession();clearOverlay();','savePlaybackPosition();clearOverlay();')
change('void tickNextEpisode(){if(dubBusy())return;','void tickNextEpisode(){')
change('if(overlay==null)return;dubTick();if(player!=null&&timeline!=null){','if(overlay==null)return;if(player!=null&&timeline!=null){')
change('if(recoverOfflinePlayback(e))return;if(dubBusy()){restoreOriginalDub("AI stream interrupted. Original audio restored.");return;}','')
a=s.index(' final ExecutorService dubWorker=');b=s.index(' String installedVersionLabel(){',a)
s=s[:a]+s[b:]
assert not re.search(r'\b(?:LocalDub|offlineDub|offlineTaps|dubWorker|dubBusy|dubTick|cancelDubSession|aiDubbingMenuV81|recoverOfflinePlayback)\b',s)
j=p.parent/'LocalDub.java'
if j.exists():j.unlink()

# Assign initial remote/mouse keyboard focus to the actual Live TV card.
# Never auto-start the channel list or move the physical mouse pointer.
a=s.index(' void dashboard(){');b=s.index('\n String status(',a)
d=s[a:b]
assert d.count('cards.addView(tile,lp);')==1
d=d.replace('cards.addView(tile,lp);','cards.addView(tile,lp);if(i==0){dashboardLiveFocus=open;open.setFocusable(true);open.setFocusableInTouchMode(true);focusLiveDashboard(open);}',1)
s=s[:a]+d+s[b:]
change('@Override protected void onStart(){super.onStart();','@Override protected void onStart(){super.onStart();if(dashboard&&dashboardLiveFocus!=null)focusLiveDashboard(dashboardLiveFocus);')

# Dolby Vision is a native decoder/display capability, not an SDR filter.
# Prefer it only when the connected display and decoder both advertise support.
# The compatibility mode prefers ordinary tracks, never disables video when
# the source offers only a Dolby Vision track. Manual track choices remain valid.
change('boolean hdr=f!=null&&f.colorInfo!=null&&(f.colorInfo.colorTransfer==C.COLOR_TRANSFER_ST2084||f.colorInfo.colorTransfer==C.COLOR_TRANSFER_HLG);','boolean hdr=isDolbyVisionFormat(f)||(f!=null&&f.colorInfo!=null&&(f.colorInfo.colorTransfer==C.COLOR_TRANSFER_ST2084||f.colorInfo.colorTransfer==C.COLOR_TRANSFER_HLG));')
helpers=r'''
 View dashboardLiveFocus;
 void focusLiveDashboard(View target){
  if(target==null)return;
  target.post(()->{if(!dashboard||settingsPage||playing||isFinishing()||isDestroyed()||dashboardLiveFocus!=target||!target.isAttachedToWindow())return;
   target.requestFocus();if(target.hasFocus())applyFullFrame(target,true,cardFocusAccent(0));
  });
 }
 static final String DV_MIME="video/dolby-vision";
 Boolean cachedDolbyVisionDecoder;
 boolean dolbyVisionDisplay(){
  if(android.os.Build.VERSION.SDK_INT<24)return false;
  try{android.view.Display display=getWindowManager().getDefaultDisplay();if(display==null)return false;android.view.Display.HdrCapabilities caps=display.getHdrCapabilities();if(caps==null)return false;for(int type:caps.getSupportedHdrTypes())if(type==android.view.Display.HdrCapabilities.HDR_TYPE_DOLBY_VISION)return true;}catch(RuntimeException ignored){}
  return false;
 }
 boolean dolbyVisionDecoder(){
  if(cachedDolbyVisionDecoder!=null)return cachedDolbyVisionDecoder;
  boolean supported=false;
  try{for(android.media.MediaCodecInfo codec:new android.media.MediaCodecList(android.media.MediaCodecList.ALL_CODECS).getCodecInfos()){
   if(codec.isEncoder())continue;for(String type:codec.getSupportedTypes())if(DV_MIME.equalsIgnoreCase(type)){supported=true;break;}if(supported)break;
  }}catch(RuntimeException ignored){}
  cachedDolbyVisionDecoder=supported;return supported;
 }
 boolean isDolbyVisionFormat(Format f){
  if(f==null)return false;if(DV_MIME.equalsIgnoreCase(f.sampleMimeType))return true;
  String codecs=f.codecs;if(codecs==null)return false;
  for(String c:codecs.toLowerCase(Locale.ROOT).split(",")){String v=c.trim();if(v.startsWith("dvhe.")||v.startsWith("dvh1.")||v.startsWith("dvav.")||v.startsWith("dva1.")||v.startsWith("dav1."))return true;}return false;
 }
 void applyDolbyVisionPreference(ExoPlayer p){
  if(p==null)return;
  boolean prefer=prefs.getBoolean("dolby_vision_preferred",true)&&dolbyVisionDisplay()&&dolbyVisionDecoder();
  String[] mime=prefer?new String[]{DV_MIME}:new String[]{"video/hevc","video/avc","video/av01","video/x-vnd.on2.vp9"};
  p.setTrackSelectionParameters(p.getTrackSelectionParameters().buildUpon().setPreferredVideoMimeTypes(mime).build());
 }
 String currentVisionTrack(){
  if(player==null||player.getVideoFormat()==null)return "No video selected";
  Format f=player.getVideoFormat();
  if(isDolbyVisionFormat(f))return "Dolby Vision source track";
  if(f.colorInfo!=null){if(f.colorInfo.colorTransfer==C.COLOR_TRANSFER_ST2084)return "PQ HDR source track";if(f.colorInfo.colorTransfer==C.COLOR_TRANSFER_HLG)return "HLG HDR source track";}
  return "Standard video source track";
 }
 void dolbyVisionMenu(){
  LinearLayout panel=column();panel.setPadding(dp(16),dp(8),dp(16),dp(8));
  Switch toggle=new Switch(this);toggle.setText("Prefer Dolby Vision");toggle.setChecked(prefs.getBoolean("dolby_vision_preferred",true));panel.addView(toggle);
  panel.addView(text("Display support: "+(dolbyVisionDisplay()?"Detected":"Not reported"),14));
  panel.addView(text("Dolby Vision decoder: "+(dolbyVisionDecoder()?"Detected":"Not reported"),14));
  panel.addView(text("Current video: "+currentVisionTrack(),14));
  panel.addView(text("ON prefers Dolby Vision when available and supported by this device. OFF prefers compatible non-Dolby Vision tracks when supplied. If only a Dolby Vision track exists, playback depends on the available decoder and base layer. This is not SDR-to-Dolby Vision conversion. Dolby Vision and HDR bypass video enhancement. Manual video track selections are retained; use Automatic to apply the preference.",12));
  new AlertDialog.Builder(this).setTitle("Dolby Vision · HDR video").setView(panel).setPositiveButton("Save",(d,w)->{
   prefs.edit().putBoolean("dolby_vision_preferred",toggle.isChecked()).apply();if(player!=null)applyDolbyVisionPreference(player);
   Toast.makeText(this,toggle.isChecked()?"Dolby Vision preference saved":"Compatibility preference saved",Toast.LENGTH_SHORT).show();
  }).setNegativeButton("Cancel",null).show();
 }
'''
change(' String installedVersionLabel(){',helpers+'\n String installedVersionLabel(){')
p.write_text(s)
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 84; versionName '84.0'" in t
t=t.replace("versionCode 84; versionName '84.0'","versionCode 85; versionName '85.0'")
t,n=re.subn(r"(?m)^dependencies \{ implementation 'com\.github\.k2-fsa\.sherpa-onnx:sherpa-onnx:v1\.13\.5'; implementation 'com\.google\.mlkit:translate:17\.0\.3' \}\s*$","",t,count=1)
assert n==1,'remove AI dependency block'
g.write_text(t)
settings=root/'settings.gradle';t=settings.read_text()
t,n=re.subn(r"; maven \{ url 'https://jitpack\.io'; content \{ includeGroupByRegex '[^']+' \} \}","",t,count=1)
assert n==1,'remove AI dependency repository'
settings.write_text(t)
manifest=root/'app/src/main/AndroidManifest.xml';t=manifest.read_text()
t=t.replace('<intent><action android:name="android.intent.action.TTS_SERVICE"/></intent>','').replace('<queries></queries>','')
manifest.write_text(t)
(root/'V85-NOTES.txt').write_text('Default Live TV focus on dashboard creation/opening, no automatic playback or physical mouse movement. Native Dolby Vision preference and device capability reporting in general and player settings; compatible non-DV tracks preferred in OFF mode, preserve manual selection; HDR/DV bypass GPU enhancement. Requires compatible source, decoder and display, not a Dolby Vision certification or SDR conversion. Experimental cloud/offline AI dubbing controls, processing code, dependencies and TTS query removed. Previous releases and signing retained. Physical playback validation required.\n')
