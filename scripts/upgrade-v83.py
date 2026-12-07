from pathlib import Path
import sys
root=Path(sys.argv[1]);scripts=Path(__file__).resolve().parent
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java';s=p.read_text()
def change(a,b):
 global s
 assert s.count(a)==1,a[:160]
 s=s.replace(a,b,1)

# Keep the existing playback factory and insert a per-player decoded-audio tap.
# No second stream connection, microphone permission or cloud credentials.
change('new androidx.media3.exoplayer.DefaultRenderersFactory(this).setExtensionRendererMode(', 'offlineDubRenderers().setExtensionRendererMode(')
change('final ExoPlayer p=createPlayerBase();','final ExoPlayer p=createPlayerBase();if(createdOfflineTap!=null){offlineTaps.put(p,createdOfflineTap);createdOfflineTap=null;}')
# The free option is the only visible dubbing entry. Keep the private cloud
# implementation in source for future development, not in the current menu.
s=s.replace('"AI Live Dubbing (beta)"','"AI Offline Voice-over (free beta)"')
change('()->audioEnhancementMenu(),()->aiDubbingMenuV81()};','()->audioEnhancementMenu(),()->offlineDubbingMenu()};')
change('panel.addView(button("AI Offline Voice-over (free beta)",()->aiDubbingMenuV81()));','panel.addView(button("AI Offline Voice-over (free beta)",()->offlineDubbingMenu()));')
change(' void release(){',' void release(){stopOfflineDub();')
change('@Override protected void onStop(){','@Override protected void onStop(){stopOfflineDub();')
change('dubWorker.shutdownNow();','stopOfflineDub();dubWorker.shutdownNow();')
helpers=r'''
 LocalDub offlineDub;
 LocalDub.Tap createdOfflineTap;
 final java.util.WeakHashMap<ExoPlayer,LocalDub.Tap> offlineTaps=new java.util.WeakHashMap<>();
 androidx.media3.exoplayer.DefaultRenderersFactory offlineDubRenderers(){createdOfflineTap=new LocalDub.Tap();return new LocalDub.Renderers(this,createdOfflineTap);}
 void stopOfflineDub(){if(offlineDub!=null){LocalDub old=offlineDub;offlineDub=null;old.stop();}}
 void offlineDubbingMenu(){
  if(offlineDub!=null&&!offlineDub.isClosed()){new AlertDialog.Builder(this).setTitle("Offline AI voice-over").setMessage("Return to normal movie audio?").setPositiveButton("Original audio",(d,w)->stopOfflineDub()).setNegativeButton("Continue",null).show();return;}
  if(player==null||!playing||fullChannel==null||(!"Movies".equals(fullChannel.type)&&!"Series".equals(fullChannel.type))){new AlertDialog.Builder(this).setTitle("Free offline AI voice-over").setMessage("Start a movie or episode, then choose this option in player settings. A one-time speech and translation model download and an installed offline voice are required.").setPositiveButton("OK",null).show();return;}
  LocalDub.Tap tap=offlineTaps.get(player);
  if(tap==null){Toast.makeText(this,"Reopen the video and try again.",Toast.LENGTH_LONG).show();return;}
  if(android.os.Build.VERSION.SDK_INT<28){Toast.makeText(this,"Offline AI requires Android 9 or newer.",Toast.LENGTH_LONG).show();return;}
  if(prefs.getBoolean("dolby_native",false)){new AlertDialog.Builder(this).setTitle("Decoded audio required").setMessage("Turn off native Dolby mode in player settings and reopen this movie. Offline AI needs decoded PCM rather than passthrough audio.").setPositiveButton("OK",null).show();return;}
  LinearLayout box=column();box.setPadding(dp(14),dp(6),dp(14),dp(6));
  box.addView(text("Current movie · "+fullChannel.name,15));
  box.addView(text("No paid API or AI server. Movie speech is recognized locally, translated and spoken using an installed offline voice. The first run downloads roughly 100 MB of speech models plus the language pack. The original audio is quieter while the translated voice speaks; music and speech are not isolated. Voice cloning and exact lip sync are unavailable. Slow devices may skip sections.",13));
  String[] languages={"Tamil","English","Hindi","Telugu","Kannada","Malayalam","Arabic","French","Spanish"};
  String[] codes={"ta","en","hi","te","kn","ml","ar","fr","es"};
  // Restrict the list to languages supported by the installed translator.
  java.util.ArrayList<String> choices=new java.util.ArrayList<>(),available=new java.util.ArrayList<>();
  for(int i=0;i<codes.length;i++){if(com.google.mlkit.nl.translate.TranslateLanguage.fromLanguageTag(codes[i])!=null){choices.add(languages[i]);available.add(codes[i]);}}
  Spinner target=new Spinner(this);ArrayAdapter<String> ad=new ArrayAdapter<>(this,android.R.layout.simple_spinner_dropdown_item,choices);target.setAdapter(ad);target.setSelection(Math.max(0,available.indexOf(prefs.getString("offline_dub_language","ta"))));box.addView(target);
  new AlertDialog.Builder(this).setTitle("JAPZ Offline AI · experimental").setView(box).setNegativeButton("Cancel",null).setPositiveButton("Start free AI",(d,w)->{
   if(player==null||!playing||offlineDub!=null)return;
   String code=available.get(target.getSelectedItemPosition());prefs.edit().putString("offline_dub_language",code).apply();if(trackDrawer!=null)closeTracks();
   offlineDub=new LocalDub(this,player,tap,code,()->{if(offlineDub!=null&&offlineDub.isClosed())offlineDub=null;});offlineDub.start();
  }).show();
 }
'''
change(' String installedVersionLabel(){',helpers+'\n String installedVersionLabel(){')
p.write_text(s)
(p.parent/'LocalDub.java').write_text((scripts/'LocalDub.java').read_text())
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 82; versionName '82.0'" in t
g.write_text(t.replace("versionCode 82; versionName '82.0'","versionCode 83; versionName '83.0'")+"\ndependencies { implementation 'com.github.k2-fsa.sherpa-onnx:sherpa-onnx:v1.13.5'; implementation 'com.google.mlkit:translate:17.0.3' }\n")
settings=root/'settings.gradle';t=settings.read_text()
assert 'repositories { google(); mavenCentral() }' in t
settings.write_text(t.replace('repositories { google(); mavenCentral() }',"repositories { google(); mavenCentral(); maven { url 'https://jitpack.io'; content { includeGroupByRegex 'com\\\\.github\\\\.k2-fsa.*' } } }"))
manifest=root/'app/src/main/AndroidManifest.xml';t=manifest.read_text()
if 'android.intent.action.TTS_SERVICE' not in t:
 if '<queries>' in t:t=t.replace('<queries>','<queries><intent><action android:name="android.intent.action.TTS_SERVICE"/></intent>',1)
 else:t=t.replace('<application','<queries><intent><action android:name="android.intent.action.TTS_SERVICE"/></intent></queries><application',1)
manifest.write_text(t)
(root/'V83-NOTES.txt').write_text('Experimental free offline movie voice-over. Per-player decoded PCM tap, multilingual Whisper tiny speech-to-English recognition, ML Kit translation, installed offline TTS, original soundtrack ducking during synthesized speech. No paid API, server URL, token, microphone, or uploaded movie. First-use model downloads required. Not voice cloning, stem separation or synchronized dubbing; skips sections on slow devices. Existing cloud code not exposed in the player menu. Device testing required. Existing signing and other features retained.\n')
