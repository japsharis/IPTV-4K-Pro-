from pathlib import Path
import sys
root=Path(sys.argv[1]);p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
def change(a,b):
 global s
 assert s.count(a)==1,a[:150]
 s=s.replace(a,b,1)
s=s.replace('AI Dubbing (prepared video)','AI Live Dubbing (beta)')
a=s.index(' void aiDubbingMenuV81(){');b=s.index(' String installedVersionLabel(){',a)
s=s[:a]+r'''
 final ExecutorService dubWorker=Executors.newFixedThreadPool(2);
 volatile int dubGeneration=0;
 boolean dubPending=false,dubActive=false;
 long dubOriginPosition=0,dubOriginalDuration=0;
 String dubSession="",dubServer="",dubToken="";
 MediaItem dubOriginalItem;
 AlertDialog dubProgress;
 final String[] dubLanguages={"Tamil","English","Hindi","Malayalam","Telugu","Kannada","Bengali","Marathi","Gujarati","Punjabi"};
 final String[] dubCodes={"ta-IN","en-IN","hi-IN","ml-IN","te-IN","kn-IN","bn-IN","mr-IN","gu-IN","pa-IN"};
 boolean dubBusy(){return dubPending||dubActive;}
 JSONObject dubConfig(){try{return new JSONObject(SecureAccounts.read(getSharedPreferences("dub_config_v82",0)));}catch(Exception e){return new JSONObject();}}
 String dubOrigin(String raw)throws Exception{
  java.net.URI uri=new java.net.URI(raw.trim());
  if(!"https".equalsIgnoreCase(uri.getScheme())||uri.getHost()==null||uri.getUserInfo()!=null||uri.getRawQuery()!=null||uri.getRawFragment()!=null||!(uri.getPath().isEmpty()||"/".equals(uri.getPath())))throw new IllegalArgumentException();
  return "https://"+uri.getRawAuthority();
 }
 void configureDub(){
  JSONObject old=dubConfig();LinearLayout form=column();form.setPadding(dp(14),dp(8),dp(14),dp(8));
  form.addView(text("One-time private AI server setup. No movie URL is required. Your server must run the V82 dubbing service and use trusted HTTPS.",13));
  EditText server=new EditText(this);server.setSingleLine(true);server.setHint("Private AI server HTTPS address");server.setText(old.optString("server",""));form.addView(server);
  EditText token=new EditText(this);token.setSingleLine(true);token.setInputType(129);token.setHint("Private server access token");token.setText(old.optString("token",""));form.addView(token);
  AlertDialog d=new AlertDialog.Builder(this).setTitle("AI server setup").setView(form).setNegativeButton("Cancel",null).setPositiveButton("Save",null).create();
  d.setOnShowListener(v->d.getButton(-1).setOnClickListener(w->{try{String host=dubOrigin(server.getText().toString()),secret=token.getText().toString().trim();if(secret.length()<32){token.setError("Use at least 32 characters");return;}JSONObject config=new JSONObject();config.put("server",host);config.put("token",secret);SecureAccounts.write(getSharedPreferences("dub_config_v82",0),config.toString());d.dismiss();aiDubbingMenuV81();}catch(Exception e){server.setError("Enter a valid HTTPS origin and save again");}}));d.show();
 }
 void aiDubbingMenuV81(){
  if(dubBusy()){new AlertDialog.Builder(this).setTitle("AI Live Dubbing").setMessage(dubPending?"Preparing translated sections…":"AI stream active. Return to the original audio at the current movie position.").setPositiveButton("Original audio",(d,w)->restoreOriginalDub("Original audio restored")).setNegativeButton("Continue",null).show();return;}
  JSONObject config=dubConfig();
  if(config.optString("server").isEmpty()||config.optString("token").isEmpty()){configureDub();return;}
  if(player==null||!playing||fullChannel==null||!("Movies".equals(fullChannel.type)||"Series".equals(fullChannel.type))||!player.isCurrentMediaItemSeekable()||player.getDuration()<=0){
   new AlertDialog.Builder(this).setTitle("AI Live Dubbing · beta").setMessage("Start a movie or episode, then open this option in player settings. Live TV, protected streams and non-seekable media are not supported by this beta.").setPositiveButton("OK",null).setNeutralButton("Server setup",(d,w)->configureDub()).show();return;}
  LinearLayout form=column();form.setPadding(dp(14),dp(8),dp(14),dp(8));
  form.addView(text("Current video: "+fullChannel.name,15));form.addView(text("Translate upcoming scenes automatically. Natural colloquial speech, original voice reference and background audio separation. Initial buffering and pauses may be required.",13));
  Spinner languages=new Spinner(this);ArrayAdapter<String> adapter=new ArrayAdapter<>(this,android.R.layout.simple_spinner_dropdown_item,dubLanguages);languages.setAdapter(adapter);int selected=0;for(int i=0;i<dubCodes.length;i++)if(dubCodes[i].equals(prefs.getString("dub_language","ta-IN")))selected=i;languages.setSelection(selected);form.addView(languages);
  CheckBox consent=new CheckBox(this);consent.setText("I have permission to process this media and reproduce the voices. Send the current stream address to my private AI server and speech clips to the AI provider.");form.addView(consent);
  AlertDialog dialog=new AlertDialog.Builder(this).setTitle("AI Live Dubbing · buffered beta").setView(form).setNegativeButton("Cancel",null).setNeutralButton("Server setup",(d,w)->configureDub()).setPositiveButton("Start dubbing",null).create();
  dialog.setOnShowListener(d->dialog.getButton(-1).setOnClickListener(v->{if(!consent.isChecked()){consent.setError("Confirm permission");return;}String lang=dubCodes[languages.getSelectedItemPosition()];prefs.edit().putString("dub_language",lang).apply();dialog.dismiss();if(trackDrawer!=null)closeTracks();startDubV82(config,lang);}));dialog.show();
 }
 JSONObject dubRequest(String host,String token,String method,String route,JSONObject body)throws Exception{
  java.net.HttpURLConnection c=(java.net.HttpURLConnection)new java.net.URL(host+route).openConnection();c.setInstanceFollowRedirects(false);c.setConnectTimeout(10000);c.setReadTimeout(15000);c.setRequestMethod(method);c.setRequestProperty("Authorization","Bearer "+token);c.setRequestProperty("Accept","application/json");
  try{if(body!=null){c.setDoOutput(true);c.setRequestProperty("Content-Type","application/json");try(java.io.OutputStream out=c.getOutputStream()){out.write(body.toString().getBytes(java.nio.charset.StandardCharsets.UTF_8));}}
   int status=c.getResponseCode();if(status<200||status>=300)throw new java.io.IOException("AI server HTTP "+status);
   try(java.io.InputStream in=c.getInputStream();java.io.ByteArrayOutputStream out=new java.io.ByteArrayOutputStream()){byte[] buf=new byte[4096];int n;while((n=in.read(buf))!=-1){out.write(buf,0,n);if(out.size()>65536)throw new java.io.IOException("Response too large");}return new JSONObject(out.toString("UTF-8"));}
  }finally{c.disconnect();}
 }
 void startDubV82(JSONObject config,String target){
  if(player==null||!playing||dubBusy()||fullChannel==null)return;
  final ExoPlayer p=player;final MediaItem item=p.getCurrentMediaItem();if(item==null||item.localConfiguration==null)return;
  final String source=item.localConfiguration.uri.toString();
  if(!source.startsWith("https://")&&!source.startsWith("http://")){Toast.makeText(this,"Only authorized network movies are supported",Toast.LENGTH_LONG).show();return;}
  final String host=config.optString("server"),token=config.optString("token");
  try{dubOrigin(host);}catch(Exception e){configureDub();return;}
  dubOriginalItem=item;dubOriginPosition=p.getCurrentPosition();dubOriginalDuration=p.getDuration();dubPending=true;dubActive=false;dubServer=host;dubToken=token;dubSession="";
  final int generation=++dubGeneration;final long position=dubOriginPosition,duration=dubOriginalDuration;
  // Stop the original network read while the private server prepares scenes.
  p.pause();p.stop();
  dubProgress=new AlertDialog.Builder(this).setTitle("Preparing AI dubbing").setMessage("Separating audio and translating the first sections…").setNegativeButton("Cancel",(d,w)->restoreOriginalDub("Dubbing cancelled")).create();
  dubProgress.setCancelable(false);dubProgress.show();
  dubWorker.execute(()->{String sid="";try{
   JSONObject body=new JSONObject();body.put("source",source);body.put("position_ms",position);body.put("duration_ms",duration);body.put("target",target);body.put("authorized",true);
   sid=dubRequest(host,token,"POST","/v1/session",body).getString("id");if(!sid.matches("[A-Za-z0-9_-]{40,64}"))throw new java.io.IOException("Invalid session");
   final String id=sid;runOnUiThread(()->{if(dubGeneration==generation&&dubBusy())dubSession=id;});
   long deadline=android.os.SystemClock.elapsedRealtime()+240000;boolean started=false;
   while(dubGeneration==generation&&!Thread.currentThread().isInterrupted()){
    JSONObject state=dubRequest(host,token,"GET","/v1/session/"+id,null);if(!state.optString("error","").isEmpty())throw new java.io.IOException("Dubbing processing failed");
    if(!started&&state.optBoolean("ready")){
     started=true;runOnUiThread(()->{if(dubGeneration!=generation||player!=p||!dubPending||isFinishing()||isDestroyed())return;
      dubPending=false;dubActive=true;if(dubProgress!=null){dubProgress.dismiss();dubProgress=null;}
      MediaItem stream=new MediaItem.Builder().setUri(host+"/media/"+id+"/index.m3u8").setMimeType("application/x-mpegURL").build();p.setMediaItem(stream,0);p.prepare();p.play();Toast.makeText(this,"AI dubbing stream · buffered beta",Toast.LENGTH_SHORT).show();
     });
    }else if(!started){if(android.os.SystemClock.elapsedRealtime()>deadline)throw new java.io.IOException("Preparation timed out");final int count=state.optInt("segments",0);runOnUiThread(()->{if(dubGeneration==generation&&dubProgress!=null)dubProgress.setMessage("Preparing translated sections: "+count+"\nYou can cancel and return to original audio.");});}
    if(started&&state.optBoolean("done"))break;
    Thread.sleep(2000);
   }
  }catch(Exception e){runOnUiThread(()->{if(dubGeneration==generation&&dubBusy())restoreOriginalDub("AI dubbing unavailable. Original audio restored.");});}
  finally{if(dubGeneration!=generation&&!sid.isEmpty())try{dubRequest(host,token,"DELETE","/v1/session/"+sid,null);}catch(Exception ignored){}}
  });
 }
 long originalDubPosition(){if(!dubActive||player==null)return dubOriginPosition;return Math.min(dubOriginalDuration,Math.max(0,dubOriginPosition+player.getCurrentPosition()));}
 void cancelDubSession(){
  if(!dubBusy()&&dubSession.isEmpty())return;
  dubGeneration++;String id=dubSession,host=dubServer,token=dubToken;dubSession="";dubPending=false;dubActive=false;dubOriginalItem=null;
  if(dubProgress!=null){dubProgress.dismiss();dubProgress=null;}
  if(!id.isEmpty()&&!dubWorker.isShutdown())dubWorker.execute(()->{try{dubRequest(host,token,"DELETE","/v1/session/"+id,null);}catch(Exception ignored){}});
 }
 void restoreOriginalDub(String message){
  if(!dubBusy())return;MediaItem original=dubOriginalItem;long position=originalDubPosition();cancelDubSession();
  if(player!=null&&original!=null){player.setMediaItem(original,position);player.prepare();player.play();}
  if(!isFinishing()&&!isDestroyed())Toast.makeText(this,message,Toast.LENGTH_LONG).show();
 }
 void dubTick(){if(dubActive&&player!=null&&player.getPlaybackState()==Player.STATE_ENDED)restoreOriginalDub("AI buffer ended. Continuing original audio.");}
'''+s[b:]
# Keep original movie resume positions and navigation, not the temporary
# HLS timeline. Suppress the series countdown on a growing HLS manifest.
change('void savePlaybackPosition(){','void savePlaybackPosition(){if(dubBusy()&&fullChannel!=null){long pos=originalDubPosition();prefs.edit().putLong(resumeKey(fullChannel),pos<5000||dubOriginalDuration-pos<15000?0:pos).apply();return;}')
change('savePlaybackPosition();clearOverlay();','savePlaybackPosition();cancelDubSession();clearOverlay();')
change('void tickNextEpisode(){','void tickNextEpisode(){if(dubBusy())return;')
change('if(overlay==null)return;if(player!=null&&timeline!=null){','if(overlay==null)return;dubTick();if(player!=null&&timeline!=null){')
# Existing playback error handler must not display a second retry dialog
# for temporary dubbing stream errors.
# Both the live preview and full-screen handlers use retryLive. Only change
# full playback, not the unrelated preview handler.
a=s.index(' void playNow(Channel c)');b=s.index('\n',a)
line=s[a:b]
assert 'if(recoverEnhancement(player,e)||retryLive(c,e,player))return;' in line,'full player error anchor'
line=line.replace('if(recoverEnhancement(player,e)||retryLive(c,e,player))return;','if(dubBusy()){restoreOriginalDub("AI stream interrupted. Original audio restored.");return;}if(recoverEnhancement(player,e)||retryLive(c,e,player))return;',1)
s=s[:a]+line+s[b:]
change('if(appUpdater!=null)appUpdater.close();','dubWorker.shutdownNow();if(appUpdater!=null)appUpdater.close();')
p.write_text(s)
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 81; versionName '81.0'" in t;g.write_text(t.replace("versionCode 81; versionName '81.0'","versionCode 82; versionName '82.0'"))
(root/'V82-NOTES.txt').write_text('Buffered AI VOD dubbing beta, automatic current media source/position, no manual movie URL. Private HTTPS backend configured once, consent per start, encrypted server settings, cancel/restore original, actual scene-by-scene processing in ai-dubbing/live_server.py. Server requires AI key, approved progressive media origins, FFmpeg and Demucs. Not zero latency; live TV, DRM, HLS input unsupported. Voice/style/music quality and device tests pending. Existing signing retained.\n')
