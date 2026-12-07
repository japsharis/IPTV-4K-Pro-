package com.iptv4kpro.player;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.speech.tts.Voice;
import android.widget.Toast;
import androidx.media3.common.C;
import androidx.media3.common.Player;
import androidx.media3.common.audio.AudioProcessor;
import androidx.media3.common.audio.BaseAudioProcessor;
import androidx.media3.exoplayer.ExoPlayer;
import androidx.media3.exoplayer.DefaultRenderersFactory;
import androidx.media3.exoplayer.audio.AudioSink;
import androidx.media3.exoplayer.audio.DefaultAudioSink;
import com.k2fsa.sherpa.onnx.*;
import com.google.mlkit.nl.translate.*;
import com.google.mlkit.common.model.DownloadConditions;
import com.google.android.gms.tasks.Tasks;
import java.io.*;
import java.net.*;
import java.nio.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicBoolean;

/** Local speech-over-audio experiment. No microphone, media URL or remote AI service. */
final class LocalDub {
 static final int RATE=16000, SIZE=RATE*6;
 // Official Sherpa model conversion, fixed revision, fetched only on opt-in.
 static final String BASE="https://huggingface.co/csukuangfj/sherpa-onnx-whisper-tiny/resolve/1693fb7d529810efb22c411f7362bd5963e95cc4/";
 static final String[] FILES={"tiny-encoder.int8.onnx","tiny-decoder.int8.onnx","tiny-tokens.txt"};
 static final long[] CAPS={30L*1024*1024,150L*1024*1024,3L*1024*1024};

 static final class Renderers extends DefaultRenderersFactory {
  private final Tap tap;
  Renderers(Context c,Tap t){super(c);tap=t;}
  @Override protected AudioSink buildAudioSink(Context c,boolean floatOutput,boolean playbackParams){
   return new DefaultAudioSink.Builder(c).setEnableFloatOutput(false).setEnableAudioTrackPlaybackParams(playbackParams).setAudioProcessors(new AudioProcessor[]{tap}).build();
  }
 }
 static final class Tap extends BaseAudioProcessor {
  private volatile LocalDub owner;
  private LocalDub lastOwner;
  private final float[] samples=new float[SIZE];
  private int used=0,phase=0,lastEpoch=-1,frames=0;
  private float sum=0;
  void attach(LocalDub dub){owner=dub;}
  void detach(LocalDub dub){if(owner==dub)owner=null;}
  @Override protected AudioFormat onConfigure(AudioFormat f){return f.encoding==C.ENCODING_PCM_16BIT?f:AudioFormat.NOT_SET;}
  @Override protected void onFlush(){used=0;phase=0;frames=0;sum=0;}
  @Override public void queueInput(ByteBuffer input){
   ByteBuffer output=replaceOutputBuffer(input.remaining());LocalDub d=owner;
   if(d!=null&&d.accept&&inputAudioFormat.channelCount>0&&inputAudioFormat.sampleRate>=RATE){
    if(d!=lastOwner||lastEpoch!=d.epoch){used=0;phase=0;frames=0;sum=0;lastOwner=d;lastEpoch=d.epoch;}
    ByteBuffer read=input.duplicate().order(ByteOrder.LITTLE_ENDIAN);int channels=inputAudioFormat.channelCount;
    d.lastPcm=SystemClock.elapsedRealtime();
    while(read.remaining()>=2*channels){
     float mono=0;for(int i=0;i<channels;i++)mono+=read.getShort()/32768f;
     sum+=mono/channels;frames++;phase+=RATE;
     if(phase>=inputAudioFormat.sampleRate){phase-=inputAudioFormat.sampleRate;samples[used++]=sum/frames;frames=0;sum=0;
      if(used==SIZE){d.submit(samples);used=0;}
     }
    }
   }else{used=0;phase=0;frames=0;sum=0;lastOwner=null;}
   output.put(input);output.flip();
  }
 }

 private final Activity activity;
 private final ExoPlayer player;
 private final Tap tap;
 private final String target;
 private final Handler main=new Handler(Looper.getMainLooper());
 private final ExecutorService worker=Executors.newSingleThreadExecutor();
 private final AtomicBoolean processing=new AtomicBoolean(false);
 private final Runnable onClosed;
 private OfflineRecognizer recognizer;
 private Translator translator;
 private TextToSpeech tts;
 private AlertDialog progress;
 private volatile boolean closed=false;
 volatile boolean accept=false;
 volatile int epoch=0;
 volatile long lastPcm=0;
 private boolean ready=false, speaking=false;
 private float previousVolume=1;
 private String currentUtterance="";
 private String previousText="";
 private final Runnable watchdog=new Runnable(){public void run(){if(closed)return;if(ready&&player.isPlaying()&&SystemClock.elapsedRealtime()-lastPcm>20000){fail("No decoded audio available. Turn off native Dolby/passthrough and reopen the video.");return;}main.postDelayed(this,5000);}};

 LocalDub(Activity a,ExoPlayer p,Tap t,String lang,Runnable end){activity=a;player=p;tap=t;target=lang;onClosed=end;}
 boolean isClosed(){return closed;}
 private boolean alive(){return !closed&&!activity.isFinishing()&&!activity.isDestroyed();}
 private void ui(Runnable task){main.post(()->{if(alive())task.run();});}
 private void note(String msg){if(progress!=null)progress.setMessage(msg);}
 void start(){
  progress=new AlertDialog.Builder(activity).setTitle("Offline AI voice-over").setMessage("Preparing free local speech and translation models…").setNegativeButton("Cancel",(d,w)->stop()).create();progress.setCancelable(false);progress.show();
  worker.execute(()->{try{
   File folder=new File(activity.getFilesDir(),"offline-dub-whisper-v83");if(!folder.isDirectory()&&!folder.mkdirs())throw new IOException();
   for(int i=0;i<FILES.length;i++){final String name=FILES[i];ui(()->note("Preparing speech model: "+name));fetch(folder,i);}
   if(closed)return;
   // Android AAR exposes Kotlin data classes with default constructors and
   // setters, not the standalone JVM Java builder API.
   OfflineWhisperModelConfig whisper=new OfflineWhisperModelConfig();
   whisper.setEncoder(new File(folder,FILES[0]).getPath());
   whisper.setDecoder(new File(folder,FILES[1]).getPath());
   whisper.setLanguage("");
   whisper.setTask("translate");
   OfflineModelConfig model=new OfflineModelConfig();
   model.setWhisper(whisper);
   model.setTokens(new File(folder,FILES[2]).getPath());
   model.setNumThreads(2);
   model.setDebug(false);
   model.setModelType("whisper");
   OfflineRecognizerConfig config=new OfflineRecognizerConfig();
   config.setModelConfig(model);
   config.setDecodingMethod("greedy_search");
   recognizer=new OfflineRecognizer(null,config);
   if(!"en".equals(target)){
    ui(()->note("Downloading offline translation language pack…"));
    translator=Translation.getClient(new TranslatorOptions.Builder().setSourceLanguage("en").setTargetLanguage(target).build());
    Tasks.await(translator.downloadModelIfNeeded(new DownloadConditions.Builder().build()),15,TimeUnit.MINUTES);
   }
   ui(()->initVoice());
  }catch(Exception|LinkageError e){ui(()->fail("Offline models could not be initialized. Check storage, internet for first download, and device compatibility."));}});
 }
 private void fetch(File folder,int i)throws Exception{
  File file=new File(folder,FILES[i]);File part=new File(folder,FILES[i]+".part");
  if(file.isFile()&&file.length()>100&&file.length()<=CAPS[i])return;
  if(closed)throw new InterruptedException();
  if(folder.getUsableSpace()<CAPS[i]+64L*1024*1024)throw new IOException("storage");
  URL url=new URL(BASE+FILES[i]);HttpURLConnection c=(HttpURLConnection)url.openConnection();c.setConnectTimeout(20000);c.setReadTimeout(30000);c.setInstanceFollowRedirects(true);
  try{
   if(c.getResponseCode()!=200||!"https".equals(c.getURL().getProtocol()))throw new IOException("model download");
   long size=c.getContentLengthLong();if(size>CAPS[i])throw new IOException("oversize");
   try(InputStream in=c.getInputStream();FileOutputStream out=new FileOutputStream(part)){
    byte[] buf=new byte[65536];int n;long count=0,last=0;
    while((n=in.read(buf))!=-1){if(closed)throw new InterruptedException();count+=n;if(count>CAPS[i])throw new IOException("oversize");out.write(buf,0,n);if(count-last>=4L*1024*1024){last=count;final long mb=count/1048576;ui(()->note("Downloading "+FILES[i]+" · "+mb+" MB"));}}
    if(count<100||(size>=0&&size!=count))throw new IOException("incomplete");out.getFD().sync();
   }
   if(!part.renameTo(file))throw new IOException("save model");
  }finally{c.disconnect();part.delete();}
 }
 private void initVoice(){
  note("Checking installed offline voice…");
  tts=new TextToSpeech(activity,status->main.post(()->{
   if(!alive())return;
   if(status!=TextToSpeech.SUCCESS||tts==null){fail("Offline text-to-speech engine is unavailable.");return;}
   Voice best=null;try{Set<Voice> voices=tts.getVoices();if(voices!=null)for(Voice v:voices){if(v==null||v.isNetworkConnectionRequired()||!target.equals(v.getLocale().getLanguage())||v.getFeatures()!=null&&v.getFeatures().contains("notInstalled"))continue;if(best==null||v.getQuality()>best.getQuality())best=v;}}
   catch(RuntimeException ignored){}
   if(best==null||tts.setVoice(best)!=TextToSpeech.SUCCESS){fail("No installed offline "+target+" voice. Download that language in Android Text-to-speech settings first.");return;}
   tts.setSpeechRate(1.08f);tts.setAudioAttributes(new android.media.AudioAttributes.Builder().setUsage(android.media.AudioAttributes.USAGE_MEDIA).setContentType(android.media.AudioAttributes.CONTENT_TYPE_SPEECH).build());
   tts.setOnUtteranceProgressListener(new UtteranceProgressListener(){
    @Override public void onStart(String id){}
    @Override public void onDone(String id){ui(()->finishSpeech(id));}
    @Override public void onError(String id){ui(()->finishSpeech(id));}
    @Override public void onStop(String id,boolean interrupted){ui(()->finishSpeech(id));}
   });
   ready=true;lastPcm=SystemClock.elapsedRealtime();accept=player.isPlaying();tap.attach(this);player.addListener(listener);
   if(progress!=null){progress.dismiss();progress=null;}
   Toast.makeText(activity,"Offline voice-over enabled · translated speech may lag",Toast.LENGTH_LONG).show();main.postDelayed(watchdog,5000);
  }));
 }
 private final Player.Listener listener=new Player.Listener(){
  @Override public void onIsPlayingChanged(boolean playing){accept=ready&&playing&&!closed;if(!playing){epoch++;stopSpeech();}else lastPcm=SystemClock.elapsedRealtime();}
  @Override public void onPositionDiscontinuity(Player.PositionInfo old,Player.PositionInfo now,int reason){epoch++;previousText="";stopSpeech();}
  @Override public void onPlaybackStateChanged(int state){if(state==Player.STATE_ENDED)stop();}
  @Override public void onPlayerError(androidx.media3.common.PlaybackException error){stop();}
 };
 // Called by the renderer; never block playback or enqueue unbounded work.
 void submit(float[] data){
  if(closed||!accept||!processing.compareAndSet(false,true))return;
  final int generation=epoch;final long at=SystemClock.elapsedRealtime();final float[] copy=data.clone();
  try{worker.execute(()->{try{
   double power=0;for(float s:copy)power+=s*s;if(power/copy.length<0.00004||closed||generation!=epoch)return;
   OfflineStream stream=recognizer.createStream();String speech;try{stream.acceptWaveform(copy,RATE);recognizer.decode(stream);speech=recognizer.getResult(stream).getText().trim();}finally{stream.release();}
   if(speech.isEmpty()||speech.length()>1000||closed||generation!=epoch)return;
   String translated=translator==null?speech:Tasks.await(translator.translate(speech),12,TimeUnit.SECONDS);
   ui(()->{if(generation!=epoch||!accept||SystemClock.elapsedRealtime()-at>20000||speaking)return;String words=translated.trim();if(words.isEmpty()||words.equals(previousText))return;previousText=words;speak(words);});
  }catch(Exception|LinkageError e){ui(()->fail("Offline speech processing failed; original audio restored."));}
  finally{processing.set(false);}});}catch(RejectedExecutionException e){processing.set(false);}
 }
 private void speak(String words){
  if(tts==null||!player.isPlaying())return;
  previousVolume=player.getVolume();speaking=true;player.setVolume(previousVolume*.28f);currentUtterance=UUID.randomUUID().toString();String id=currentUtterance;
  if(tts.speak(words,TextToSpeech.QUEUE_FLUSH,new Bundle(),id)!=TextToSpeech.SUCCESS){finishSpeech(id);return;}
  main.postDelayed(()->{if(speaking&&id.equals(currentUtterance))stopSpeech();},12000);
 }
 private void finishSpeech(String id){if(speaking&&id.equals(currentUtterance)){speaking=false;currentUtterance="";player.setVolume(previousVolume);}}
 private void stopSpeech(){String id=currentUtterance;if(tts!=null)tts.stop();finishSpeech(id);}
 private void fail(String message){stop();if(!activity.isFinishing()&&!activity.isDestroyed())Toast.makeText(activity,message,Toast.LENGTH_LONG).show();}
 void stop(){
  if(closed)return;closed=true;accept=false;epoch++;tap.detach(this);main.removeCallbacks(watchdog);player.removeListener(listener);stopSpeech();if(tts!=null){tts.shutdown();tts=null;}if(progress!=null){progress.dismiss();progress=null;}
  worker.execute(()->{if(translator!=null)translator.close();if(recognizer!=null)recognizer.release();});worker.shutdown();onClosed.run();
 }
}
