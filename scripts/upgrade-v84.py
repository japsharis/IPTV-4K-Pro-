from pathlib import Path
import sys
root=Path(sys.argv[1]);p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java';s=p.read_text()
def change(a,b):
 global s
 assert s.count(a)==1,a[:160]
 s=s.replace(a,b,1)
# Restore the original renderer for every normal playback path.
# A single-use flag is set only by Start free AI on a movie/episode.
change('androidx.media3.exoplayer.DefaultRenderersFactory offlineDubRenderers(){createdOfflineTap=new LocalDub.Tap();return new LocalDub.Renderers(this,createdOfflineTap);}', '''boolean requestOfflineRenderer=false;
 androidx.media3.exoplayer.DefaultRenderersFactory offlineDubRenderers(){
  createdOfflineTap=null;boolean useAI=requestOfflineRenderer;requestOfflineRenderer=false;
  if(!useAI)return new androidx.media3.exoplayer.DefaultRenderersFactory(this);
  createdOfflineTap=new LocalDub.Tap();return new LocalDub.Renderers(this,createdOfflineTap);
 }''')
change('if(offlineDub!=null&&!offlineDub.isClosed()){new AlertDialog.Builder(this).setTitle("Offline AI voice-over").setMessage("Return to normal movie audio?").setPositiveButton("Original audio",(d,w)->stopOfflineDub())','if(offlineDub!=null&&!offlineDub.isClosed()){new AlertDialog.Builder(this).setTitle("Offline AI voice-over").setMessage("Return to normal movie audio?").setPositiveButton("Original audio",(d,w)->restartStandardAfterAI())')
change('  LocalDub.Tap tap=offlineTaps.get(player);\n  if(tap==null){Toast.makeText(this,"Reopen the video and try again.",Toast.LENGTH_LONG).show();return;}','  final ExoPlayer selectedPlayer=player;final Channel selectedMovie=fullChannel;')
change('if(player==null||!playing||offlineDub!=null)return;\n   String code=available.get(target.getSelectedItemPosition());prefs.edit().putString("offline_dub_language",code).apply();if(trackDrawer!=null)closeTracks();\n   offlineDub=new LocalDub(this,player,tap,code,()->{if(offlineDub!=null&&offlineDub.isClosed())offlineDub=null;});offlineDub.start();','''if(player!=selectedPlayer||fullChannel!=selectedMovie||!playing||offlineDub!=null)return;
   String code=available.get(target.getSelectedItemPosition());prefs.edit().putString("offline_dub_language",code).apply();if(trackDrawer!=null)closeTracks();
   long position=Math.max(0,player.getCurrentPosition());boolean wasPlaying=player.getPlayWhenReady();
   try{
    if(offlineTaps.get(player)==null){requestOfflineRenderer=true;try{playNow(selectedMovie);}finally{requestOfflineRenderer=false;}if(player!=null){player.seekTo(position);player.setPlayWhenReady(wasPlaying);}}
    if(player==null)return;LocalDub.Tap tap=offlineTaps.get(player);
    if(tap==null)throw new IllegalStateException("AI renderer unavailable");
    offlineDub=new LocalDub(this,player,tap,code,()->{if(offlineDub!=null&&offlineDub.isClosed())offlineDub=null;});offlineDub.start();
   }catch(RuntimeException|LinkageError e){restartStandardAfterAI();Toast.makeText(this,"Offline AI unavailable. Normal audio restored.",Toast.LENGTH_LONG).show();}''')
change(' String installedVersionLabel(){',''' void restartStandardAfterAI(){
  stopOfflineDub();requestOfflineRenderer=false;if(!playing||player==null||fullChannel==null||offlineTaps.get(player)==null)return;
  Channel movie=fullChannel;long position=Math.max(0,player.getCurrentPosition());boolean wasPlaying=player.getPlayWhenReady();playNow(movie);if(player!=null){player.seekTo(position);player.setPlayWhenReady(wasPlaying);}
 }
 boolean recoverOfflinePlayback(PlaybackException error){
  final ExoPlayer failed=player;if(failed==null||offlineTaps.get(failed)==null)return false;
  // Post the replacement outside Media3's error callback. Do not retry the
  // experimental renderer; normal playback retains its existing retry path.
  runOnUiThread(()->{if(player!=failed||!playing||isFinishing()||isDestroyed())return;restartStandardAfterAI();if(player!=null)player.play();Toast.makeText(this,"AI audio unavailable · standard playback restored",Toast.LENGTH_LONG).show();});
  return true;
 }
 String installedVersionLabel(){''')
# Add fallback before the other full-player recovery methods.
change('if(dubBusy()){restoreOriginalDub("AI stream interrupted. Original audio restored.");return;}if(recoverEnhancement(player,e)||retryLive(c,e,player))return;','if(recoverOfflinePlayback(e))return;if(dubBusy()){restoreOriginalDub("AI stream interrupted. Original audio restored.");return;}if(recoverEnhancement(player,e)||retryLive(c,e,player))return;')
# A runtime check can also originate from the optional GPU video pipeline;
# allow the existing single recovery attempt for that case, only if active.
change('if(!code.contains("VIDEO_FRAME_PROCESSING")&&!code.contains("VIDEO_FRAME_PROCESSOR"))return false;','if(!code.contains("VIDEO_FRAME_PROCESSING")&&!code.contains("VIDEO_FRAME_PROCESSOR")&&!code.equals("ERROR_CODE_FAILED_RUNTIME_CHECK"))return false;')
p.write_text(s)
# Use Media3's own pass-through tee, avoiding custom output-buffer handling.
j=p.parent/'LocalDub.java';t=j.read_text()
t=t.replace('new AudioProcessor[]{tap}','new AudioProcessor[]{new androidx.media3.exoplayer.audio.TeeAudioProcessor(tap)}')
a=t.index(' static final class Tap extends BaseAudioProcessor {');b=t.index('\n private final Activity activity;',a)
t=t[:a]+r''' static final class Tap implements androidx.media3.exoplayer.audio.TeeAudioProcessor.AudioBufferSink {
  private volatile LocalDub owner;
  private LocalDub lastOwner;
  private final float[] samples=new float[SIZE];
  private int used=0,phase=0,lastEpoch=-1,frames=0,sampleRate=0,channels=0,encoding=0;
  private float sum=0;
  void attach(LocalDub dub){owner=dub;}
  void detach(LocalDub dub){if(owner==dub)owner=null;}
  private void resetSamples(){used=0;phase=0;frames=0;sum=0;}
  @Override public void flush(int rate,int count,int format){sampleRate=rate;channels=count;encoding=format;resetSamples();}
  @Override public void handleBuffer(ByteBuffer buffer){
   LocalDub d=owner;
   if(d==null||!d.accept||encoding!=C.ENCODING_PCM_16BIT||channels<=0||sampleRate<RATE){resetSamples();lastOwner=null;return;}
   if(d!=lastOwner||lastEpoch!=d.epoch){resetSamples();lastOwner=d;lastEpoch=d.epoch;}
   ByteBuffer read=buffer.duplicate().order(ByteOrder.LITTLE_ENDIAN);d.lastPcm=SystemClock.elapsedRealtime();
   while(read.remaining()>=2*channels){
    float mono=0;for(int i=0;i<channels;i++)mono+=read.getShort()/32768f;
    sum+=mono/channels;frames++;phase+=RATE;
    if(phase>=sampleRate){phase-=sampleRate;samples[used++]=sum/frames;frames=0;sum=0;if(used==SIZE){d.submit(samples);used=0;}}
   }
  }
 }
'''+t[b:]
j.write_text(t)
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 83; versionName '83.0'" in t;g.write_text(t.replace("versionCode 83; versionName '83.0'","versionCode 84; versionName '84.0'"))
(root/'V84-NOTES.txt').write_text('Restore V82 standard renderer for all normal playback; instantiate the experimental offline AI PCM processor only after explicit Start free AI. Use Media3 TeeAudioProcessor for read-only capture; one fallback to standard playback on AI renderer errors, preserving movie and position. Allow existing GPU enhancement recovery on runtime check errors only when enhancement active. Free AI remains experimental. Actual device cause and playback require testing. Previous signing unchanged.\n')
