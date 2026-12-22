from pathlib import Path
import sys
root=Path(sys.argv[1])
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
def change(a,b):
 global s
 assert s.count(a)==1,(a[:160],s.count(a))
 s=s.replace(a,b,1)
# Keep history storage separate from the live renderer and list hierarchy.
# The V86 onIsPlayingChanged callback performed a full group/catalog refresh
# while the decoder began rendering. Never refresh a catalogue from that callback.
start=s.index('  // Refresh history when visible, but never tear down the preview/player.')
end=s.index(' String completedSeriesKey(',start)
s=s[:start]+r''' }
 final Handler liveHistoryHandler=new Handler(Looper.getMainLooper());
 ExoPlayer recordedLivePlayer;
 void queueLiveHistory(final ExoPlayer source,final Channel channel){
  if(source==null||channel==null||recordedLivePlayer==source)return;
  // Media3 calls its state listeners on its application looper. Return from the
  // callback first; do not replace PlayerView or invalidate its RecyclerView.
  liveHistoryHandler.postDelayed(()->{
   if(isFinishing()||isDestroyed()||player!=source||recordedLivePlayer==source)return;
   try{
    if(source.getPlaybackState()!=Player.STATE_READY||!source.getPlayWhenReady())return;
    rememberLive(channel);recordedLivePlayer=source;
   }catch(RuntimeException error){
    android.util.Log.w("IPTV","Unable to record channel history",error.getClass().getSimpleName().equals("Never")?error:null);
   }catch(OutOfMemoryError lowMemory){
    // History is optional; keep the playing stream alive on low-RAM TVs.
    android.util.Log.w("IPTV","History recording skipped due to low memory");
   }
  },250);
 }
''' +s[end:]
# Use the V85 preview state callback, adding only a deferred history operation.
change('preview.setPlayer(player);observeLivePlayback(player,c);player.addListener','preview.setPlayer(player);final ExoPlayer tunedPlayer=player;player.addListener')
change('if(state==Player.STATE_READY)previewTitle.setText(c.name+" • LIVE");','if(state==Player.STATE_READY){previewTitle.setText(c.name+" • LIVE");queueLiveHistory(tunedPlayer,c);}')
# The existing full screen state listener can enqueue the same safe operation.
change('if("Live TV".equals(c.type))observeLivePlayback(player,c);else observeVodPlayback(player,c);player.addListener(new Player.Listener(){public void onPlayerError',
'''final ExoPlayer tunedPlayer=player;boolean live="Live TV".equals(c.type);if(!live)observeVodPlayback(player,c);player.addListener(new Player.Listener(){public void onPlaybackStateChanged(int state){if(live&&state==Player.STATE_READY)queueLiveHistory(tunedPlayer,c);}public void onPlayerError''')
# Restore V85 expand/collapse behaviour. History list is sorted the next time
# Channels history is opened; no catalogue invalidation when switching surfaces.
change('setContentView(root);tvFocusChannel(selectedPreview);tvGuideRequest(selectedPreview);tvGroups();if("Channels history".equals(chosenGroup))tvRows();',
       'setContentView(root);tvFocusChannel(selectedPreview);tvGuideRequest(selectedPreview);')
# Refresh history counts only during explicit navigation, never tuning.
change('chosenGroup=tvGroupNames.get(pos);tvCategoryAdapter.notifyDataSetChanged();tvRows();','chosenGroup=tvGroupNames.get(pos);tvCategoryAdapter.notifyDataSetChanged();tvRows();if("Channels history".equals(chosenGroup))tvGroups();')
# Prevent old async list results from rebuilding the library while a preview is
# connected. On the next user-driven category change normal catalogue fallback
# can retry the selection. This also protects old V85 async queries.
change('void catalogFallback(){if(isFinishing()||isDestroyed()||dashboard||playing||settingsPage||movieDetail!=null||seriesDetail!=null)return;catalogReadyId="";if(!restoringCache)buildLibrary();}',
'''void catalogFallback(){
  if(isFinishing()||isDestroyed()||dashboard||playing||expanded||settingsPage||movieDetail!=null||seriesDetail!=null)return;
  catalogReadyId="";
  if(!restoringCache){
   // Do not replace the view hosting an active live decoder.
   if("Live TV".equals(tab)&&player!=null&&selectedPreview!=null){
    return;
   }
   buildLibrary();
  }
 }''')
# Guard delayed history operations across tune, account switch and destruction.
change('startedVodPlayer=null;getWindow().getDecorView().setSystemUiVisibility(0);','startedVodPlayer=null;recordedLivePlayer=null;liveHistoryHandler.removeCallbacksAndMessages(null);getWindow().getDecorView().setSystemUiVisibility(0);')
# Legacy migration must never block Live TV or the startup UI. Run it only
# when needed by the Series library, then scan cheap hashes off the UI thread.
change('startupLibraryOpen=false;migrateSeriesHistory();if(playing||expanded','startupLibraryOpen=false;if(playing||expanded')
change('if(catalogUsable()&&!dashboard){if("Series".equals(tab)){refreshGroups();render();}return;}','if(catalogUsable()&&!dashboard){if("Series".equals(tab))migrateSeriesHistory();return;}')
change('void buildLibrary(){if(!restoringCache)migrateSeriesHistory();resetCatalogViews();','void buildLibrary(){if(!restoringCache&&"Series".equals(tab))migrateSeriesHistory();resetCatalogViews();')
change('channels=result;active=o;migrateSeriesHistory();android.content.SharedPreferences.Editor ed=','channels=result;active=o;android.content.SharedPreferences.Editor ed=')
start=s.index(' void migrateSeriesHistory(){')
end=s.index(' void rememberSeriesStart(',start)
s=s[:start]+r''' String migratingSeriesAccount="";
 void migrateSeriesHistory(){
  if(active==null||channels.isEmpty()||catalogMetadataWorker.isShutdown())return;
  final JSONObject account=active;final String identity=categoryAccountId(),server=base,marker="series_history_migrated_v86_"+identity;
  if(prefs.getBoolean(marker,false)||identity.equals(migratingSeriesAccount))return;
  // Snapshot references only; the catalog is never hashed on the UI thread.
  final ArrayList<Channel> rows;
  try{rows=new ArrayList<>(channels);}catch(OutOfMemoryError lowMemory){return;}
  migratingSeriesAccount=identity;
  catalogMetadataWorker.execute(()->{
   final HashMap<String,String> matches=new HashMap<>();boolean hasSeries=false,ok=false;
   try{
    for(Channel c:rows){
     if(Thread.currentThread().isInterrupted())return;
     if(!"Series".equals(c.type)||!c.url.isEmpty())continue;
     hasSeries=true;
     String pointer="series_last_"+PlaylistCache.hash(identity+"|"+c.id+"|"+c.name);
     if(!prefs.getBoolean("series_completed_v86_"+pointer,false)&&!prefs.getString(pointer,"").isEmpty())matches.put("series:"+server+":"+c.id,pointer);
    }
    ok=hasSeries;
   }catch(RuntimeException|OutOfMemoryError ignored){}
   finally{
    final boolean complete=ok;
    runOnUiThread(()->{
     if(identity.equals(migratingSeriesAccount))migratingSeriesAccount="";
     if(!complete||isFinishing()||isDestroyed()||active!=account)return;
     try{
      boolean changed=false;
      for(Map.Entry<String,String> match:matches.entrySet())if(!prefs.getBoolean("series_completed_v86_"+match.getValue(),false)&&!prefs.getString(match.getValue(),"").isEmpty())changed|=recent.add(match.getKey());
      android.content.SharedPreferences.Editor e=prefs.edit().putBoolean(marker,true);
      if(changed)e.putStringSet("recent",new HashSet<>(recent));
      e.apply();
      if(changed&&!dashboard&&!playing&&!expanded&&!settingsPage&&seriesDetail==null&&movieDetail==null&&"Series".equals(tab)){refreshGroups();render();}
     }catch(RuntimeException|OutOfMemoryError ignored){}
    });
   }
  });
 }
''' + s[end:]
# If a user explicitly returns to Channels history after tuning, index rows
# are ordered by the saved MRU exactly as in V86, no player mutation needed.
# Do not include sensitive playlist URLs in crash logs.
s=s.replace('android.util.Log.w("IPTV","Unable to record channel history",error.getClass().getSimpleName().equals("Never")?error:null);','android.util.Log.w("IPTV","Unable to record channel history: "+error.getClass().getSimpleName());')
# Memory-safe playback; old V85 line 925 is the full-screen HUD clock.
change('setupCrashDiagnostics();installFullFrameFocus();','setupCrashDiagnostics();configurePlaybackMemory();installFullFrameFocus();')
memory=r"""
 boolean memoryPressureV87=false;
 Boolean memoryConstrainedDevice;
 boolean memoryConstrainedPlayback(){
  if(memoryConstrainedDevice==null)memoryConstrainedDevice=limitedVideoDevice()||prefs.getString("runtime_crash_details","").startsWith("java.lang.OutOfMemoryError");
  return memoryPressureV87||memoryConstrainedDevice;
 }
 void configurePlaybackMemory(){
  if(memoryConstrainedPlayback()||isTelevision()){
   try{com.bumptech.glide.Glide.get(this).setMemoryCategory(com.bumptech.glide.MemoryCategory.LOW);}catch(RuntimeException|OutOfMemoryError ignored){}
  }
 }
 void trimArtworkMemory(){
  try{logos.evictAll();}catch(RuntimeException|OutOfMemoryError ignored){}
  try{com.bumptech.glide.Glide.get(this).clearMemory();}catch(RuntimeException|OutOfMemoryError ignored){}
 }
 @Override public void onTrimMemory(int level){
  super.onTrimMemory(level);
  if(level==android.content.ComponentCallbacks2.TRIM_MEMORY_RUNNING_LOW||level==android.content.ComponentCallbacks2.TRIM_MEMORY_RUNNING_CRITICAL||level>=android.content.ComponentCallbacks2.TRIM_MEMORY_MODERATE){memoryPressureV87=true;trimArtworkMemory();}
 }
 @Override public void onLowMemory(){
  super.onLowMemory();memoryPressureV87=true;trimArtworkMemory();
 }
 void preparePlaybackMemory(){
  if(memoryConstrainedPlayback()||isTelevision())trimArtworkMemory();
 }
"""
change(' boolean limitedVideoDevice(){',memory+'\n boolean limitedVideoDevice(){')
# Keep source quality and adaptive-quality settings. The cap is for the
# compressed stream buffer, not the native hardware decoder allocation.
change('androidx.media3.exoplayer.DefaultLoadControl playbackBuffer(){int profile=prefs.getInt("buffer_profile",0);return new androidx.media3.exoplayer.DefaultLoadControl.Builder().setBufferDurationsMs(profile==1?5000:profile==2?30000:15000,profile==1?20000:profile==2?60000:50000,profile==1?750:1500,profile==2?5000:3000).build();}',
"""androidx.media3.exoplayer.DefaultLoadControl playbackBuffer(){
  int profile=prefs.getInt("buffer_profile",0);
  boolean low=memoryConstrainedPlayback(),tv=isTelevision();
  int min=profile==1?2500:profile==2?7000:4000;
  int max=profile==1?8000:profile==2?20000:12000;
  int targetMiB=low?(profile==2?20:12):tv?(profile==2?32:24):(profile==2?48:32);
  if(multiActive)targetMiB=Math.min(targetMiB,8);
  return new androidx.media3.exoplayer.DefaultLoadControl.Builder()
   .setBufferDurationsMs(min,max,profile==1?500:750,profile==2?2000:1250)
   .setTargetBufferBytes(targetMiB*1024*1024)
   .setPrioritizeTimeOverSizeThresholds(false).build();
 }""")
# Do not allocate the optional GPU frame processor after a memory crash.
change('if(cap<=0||multiActive)return;boolean low=limitedVideoDevice();','if(cap<=0||multiActive||memoryConstrainedPlayback())return;boolean low=limitedVideoDevice();')
# Bound artwork decoding: a tiny logo must never decode a giant original image.
change('int)Math.min(24*1024*1024,Runtime.getRuntime().maxMemory()/8)','int)Math.min(6*1024*1024,Runtime.getRuntime().maxMemory()/24)')
change('if(image.getScaleType()==ImageView.ScaleType.CENTER_CROP)request=request.centerCrop();else request=request.fitCenter();request.into(image);',
'''boolean small="Live TV".equals(tab)||memoryConstrainedPlayback();
  int max=small?256:512;
  android.view.ViewGroup.LayoutParams size=image.getLayoutParams();
  int w=size!=null&&size.width>0?Math.min(max,size.width):max;
  int h=size!=null&&size.height>0?Math.min(max,size.height):max;
  request=request.override(Math.max(1,w),Math.max(1,h));
  if(small)request=request.skipMemoryCache(true);
  if(image.getScaleType()==ImageView.ScaleType.CENTER_CROP)request=request.centerCrop();else request=request.fitCenter();request.into(image);''')
# Drop old Dashboard/overlay view references. Detach player from SurfaceView
# before release; collapsePreview still holds the local source reference.
change('startupLibraryOpen=restoringCache;stopDashboardAnimation();tvCategoryView=null;', 'startupLibraryOpen=restoringCache;stopDashboardAnimation();dashboardLiveFocus=null;dashboardFilms.clear();weatherArt=null;weatherLabel=null;tvCategoryView=null;')
change('overlay=null;overlayControls=null;screenLocked=false;','overlay=null;overlayControls=null;audioBadge=null;elapsed=null;total=null;gestureLabel=null;view=null;autoSizeView=null;lastHudSecond=-1;lastHudDuration=Long.MIN_VALUE;lastHudAudio=null;hudMemoryRetries=0;screenLocked=false;')
change('savePlaybackPosition();clearOverlay();expanded=false;selectedPreview=null;if(player!=null){player.release();player=null;}','savePlaybackPosition();if(preview!=null&&preview.getPlayer()!=null)preview.setPlayer(null);if(view!=null&&view.getPlayer()!=null)view.setPlayer(null);clearOverlay();expanded=false;selectedPreview=null;if(player!=null){player.release();player=null;}')
change('tvGuideGeneration++;release();playing=false;dashboard=true;settingsPage=false;root=column();','tvGuideGeneration++;release();preview=null;previewHost=null;previewTitle=null;guideInfo=null;tvCategorySearch=null;search=null;groups=null;list=null;channelScroll=null;categoryList=null;tvItems.clear();playing=false;dashboard=true;settingsPage=false;root=column();')
# Do not allocate String.format/relayout text every half second unnecessarily.
# Keep progress and auto-next running even with the controls hidden.
start=s.index(' final Runnable clockTick=new Runnable()')
end=s.index(' void skipTime(',start)
s=s[:start]+r"""
 long lastHudSecond=-1,lastHudDuration=Long.MIN_VALUE;
 String lastHudAudio;
 int hudMemoryRetries=0;
 final Runnable clockTick=new Runnable(){public void run(){
  if(overlay==null)return;
  try{
   if(player!=null&&timeline!=null){
    if(overlayControls!=null&&overlayControls.getVisibility()==View.VISIBLE){
     long duration=player.getDuration(),pos=player.getCurrentPosition();
     boolean seek=duration>0&&player.isCurrentMediaItemSeekable();
     if(timeline.isEnabled()!=seek)timeline.setEnabled(seek);
     if(!draggingTime){
      int progress=duration>0?(int)Math.min(1000,pos*1000/duration):0;
      if(timeline.getProgress()!=progress)timeline.setProgress(progress);
      long second=Math.max(0,pos/1000);if(second!=lastHudSecond){lastHudSecond=second;elapsed.setText(timeLabel(pos));}
     }
     long ds=duration>0?duration/1000:-1;
     if(ds!=lastHudDuration){lastHudDuration=ds;total.setText(duration>0?timeLabel(duration):"LIVE");}
     if(audioBadge!=null){String label=audioFormatLabel(player.getAudioFormat());String badge=label.startsWith("Dolby")?(prefs.getBoolean("dolby_native",false)?"Dolby ON · ":"Dolby OFF · ")+label:"";
      if(!badge.equals(lastHudAudio)){lastHudAudio=badge;audioBadge.setText(badge);}
     }
     if(playToggle!=null){boolean now=player.isPlaying();if(!Boolean.valueOf(now).equals(playToggle.getTag())){playToggle.setImageResource(now?R.drawable.hud_pause:R.drawable.hud_play);playToggle.setContentDescription(now?"Pause":"Play");playToggle.setTag(now);}}
    }
    if(playing&&player.isPlaying()&&android.os.SystemClock.elapsedRealtime()-lastProgressSave>=10000){lastProgressSave=android.os.SystemClock.elapsedRealtime();savePlaybackPosition();}
   }
   tickNextEpisode();
   if(overlay!=null)overlayHandler.postDelayed(this,memoryConstrainedPlayback()?750:500);
  }catch(OutOfMemoryError lowMemory){
   memoryPressureV87=true;trimArtworkMemory();
   if(overlay!=null&&hudMemoryRetries++==0)overlayHandler.postDelayed(this,2000);
  }
 }};
 String twoDigits(long x){return x<10?"0"+x:Long.toString(x);}
 String timeLabel(long ms){long t=Math.max(0,ms/1000);return twoDigits(t/3600)+":"+twoDigits(t/60%60)+":"+twoDigits(t%60);}
""" +s[end:]
change('player=createPlayer();preview.setPlayer(player);final ExoPlayer tunedPlayer=player;','preparePlaybackMemory();try{player=createPlayer();}catch(OutOfMemoryError lowMemory){memoryPressureV87=true;trimArtworkMemory();previewTitle.setText("Low memory • Try channel again");return;}preview.setPlayer(player);final ExoPlayer tunedPlayer=player;')
change('fullLayout(c);player=createPlayer();view.setPlayer(player);','fullLayout(c);preparePlaybackMemory();try{player=createPlayer();}catch(OutOfMemoryError lowMemory){memoryPressureV87=true;trimArtworkMemory();Toast.makeText(this,"Low memory. Return and try again.",Toast.LENGTH_LONG).show();return;}view.setPlayer(player);')
p.write_text(s)
# The old hash converted 32 bytes through String.format each call, creating
# many formatter objects. Keep identical SHA-256 keys with a zero-format loop.
j=p.parent/'PlaylistCache.java';t=j.read_text()
a='StringBuilder s=new StringBuilder();for(byte x:b)s.append(String.format(java.util.Locale.US,"%02x",x&255));return s.toString();'
b='final char[] hex="0123456789abcdef".toCharArray();char[] out=new char[b.length*2];for(int i=0;i<b.length;i++){int v=b[i]&255;out[2*i]=hex[v>>>4];out[2*i+1]=hex[v&15];}return new String(out);'
assert t.count(a)==1
j.write_text(t.replace(a,b))
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 86; versionName '86.0'" in t
g.write_text(t.replace("versionCode 86; versionName '86.0'","versionCode 87; versionName '87.0'"))
(root/'V87-NOTES.txt').write_text('Playback stability: never rebuild live catalogue or player views from the history listener. Queue successful playback recording after the player reaches READY; refresh history when reopened. Keep the preview, wide-fill and V86 Series features. Run legacy series migration in background on demand. Preserve all preferences, account and cache key formats; optimize SHA-256 hex conversion. OOM diagnostic confirmed; bound media buffer bytes, avoid GPU enhancement when memory-constrained, resize artwork, detach old surfaces, reduce HUD allocations. Device playback retest required.\n')
