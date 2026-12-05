from pathlib import Path
import sys,re
root=Path(sys.argv[1]); scripts=Path(__file__).resolve().parent
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
def change(a,b):
    global s
    assert s.count(a)==1,a[:140]
    s=s.replace(a,b,1)
def method(name,body):
    global s
    s,n=re.subn(r'(?m)^ void '+name+r'\([^\n]*\n',lambda m:body+'\n',s)
    assert n==1,name

# Explicit saved Dolby switch. OFF keeps ordinary decoding rather than muting
# audio encoded as Dolby. ON requests native surround and supported passthrough.
method('dolbyMenu',r''' void dolbyMenu(){LinearLayout content=column();content.setPadding(dp(16),dp(8),dp(16),dp(8));Switch toggle=new Switch(this);toggle.setText("Dolby / Atmos");toggle.setChecked(prefs.getBoolean("dolby_native",false));content.addView(toggle);TextView state=text(toggle.isChecked()?"ON · Native surround preferred":"OFF · Standard compatibility audio",15);content.addView(state);toggle.setOnCheckedChangeListener((v,on)->state.setText(on?"ON · Native surround preferred":"OFF · Standard compatibility audio"));content.addView(text("Current track: "+(player==null?"No stream playing":audioFormatLabel(player.getAudioFormat())),13));content.addView(text("Atmos output requires a compatible stream, device and sound system. OFF keeps audio decoding available. Reopen the video to apply the selected mode.",12));new AlertDialog.Builder(this).setTitle("Dolby audio").setView(content).setPositiveButton("Save",(d,w)->{prefs.edit().putBoolean("dolby_native",toggle.isChecked()).apply();Toast.makeText(this,"Dolby "+(toggle.isChecked()?"ON":"OFF")+(player!=null?" · Reopen stream to apply":""),Toast.LENGTH_LONG).show();}).setNegativeButton("Cancel",null).show();}''')
# Prefer FFmpeg when Dolby is disabled, otherwise use native priority.
change('boolean preferSoftwareAudio(){return !prefs.getBoolean("dolby_native",false)&&prefs.getBoolean("software_audio",true);}', 'boolean preferSoftwareAudio(){return !prefs.getBoolean("dolby_native",false)&&prefs.getBoolean("software_audio",true);}')
# Existing codec settings and fallback remain available; expose the mode in the player.
change('label.startsWith("Dolby")?label:""','label.startsWith("Dolby")?(prefs.getBoolean("dolby_native",false)?"Dolby ON · ":"Dolby OFF · ")+label:""')
# Replace full-screen Cast action, retaining the current player and position.
a=s.index('addHudIcon(top,R.drawable.hud_cast,"Cast",')
b=s.index('addHudIcon(top,R.drawable.hud_settings',a)
s=s[:a]+'''addHudIcon(top,R.drawable.hud_cast,"Cast",()->{if(c!=null)showDirectCast(c);});'''+s[b:]
change(' void release(){',' void release(){if(directCast!=null)directCast.close();')
helpers=r'''
 DirectCast directCast;
 void showDirectCast(Channel c){if(player==null||c==null)return;if(directCast==null)directCast=new DirectCast(this);final ExoPlayer current=player;String url=c.url;MediaItem item=current.getCurrentMediaItem();if(item!=null&&item.localConfiguration!=null)url=item.localConfiguration.uri.toString();directCast.show(url,c.name,"Live TV".equals(c.type),current.getCurrentPosition(),()->{if(player==current)current.pause();});}
 final java.util.Set<ExoPlayer> enhancementActive=java.util.Collections.newSetFromMap(new java.util.WeakHashMap<ExoPlayer,Boolean>());
 final java.util.Set<ExoPlayer> enhancementDisabled=java.util.Collections.newSetFromMap(new java.util.WeakHashMap<ExoPlayer,Boolean>());
 // Mild spatial detail filter with normalized 1D weights; no AI claims.
 static final class DetailFilter extends androidx.media3.effect.SeparableConvolution {
   private final androidx.media3.effect.ConvolutionFunction1D kernel=new androidx.media3.effect.ConvolutionFunction1D(){
     public float domainStart(){return -2f;}
     public float domainEnd(){return 2f;}
     public float value(float x){return 1.24f*tent(x)-.12f*tent(x-1)-.12f*tent(x+1);}
     private float tent(float x){return Math.max(0f,1f-Math.abs(x));}
   };
   @Override public androidx.media3.effect.ConvolutionFunction1D getConvolution(long timeUs){return kernel;}
 }
 boolean limitedVideoDevice(){android.app.ActivityManager m=(android.app.ActivityManager)getSystemService(ACTIVITY_SERVICE);return m==null||m.isLowRamDevice()||m.getMemoryClass()<192;}
 boolean recoverEnhancement(ExoPlayer p,PlaybackException e){if(p==null||!enhancementActive.contains(p)||enhancementDisabled.contains(p))return false;String code=e.getErrorCodeName();if(!code.contains("VIDEO_FRAME_PROCESSING")&&!code.contains("VIDEO_FRAME_PROCESSOR"))return false;enhancementDisabled.add(p);enhancementActive.remove(p);try{p.setVideoEffects(java.util.Collections.emptyList());p.prepare();Toast.makeText(this,"Video enhancement unavailable · Original playback restored",Toast.LENGTH_LONG).show();return true;}catch(RuntimeException ignored){return false;}}
'''
change(' int enhancementHeight(){',helpers+'\n int enhancementHeight(){')
# Prefer the source format's dimensions over the enhanced output dimensions.
method('configureEnhancement',r''' void configureEnhancement(ExoPlayer p){int cap=enhancementHeight();if(cap<=0||multiActive)return;boolean low=limitedVideoDevice();if(low)cap=Math.min(cap,1080);final int limit=cap;p.addListener(new Player.Listener(){String last="";public void onVideoSizeChanged(VideoSize size){if(enhancementDisabled.contains(p))return;Format f=p.getVideoFormat();int width=f!=null&&f.width>0?f.width:size.width,height=f!=null&&f.height>0?f.height:size.height;if(width<=0||height<=0)return;boolean hdr=f!=null&&f.colorInfo!=null&&(f.colorInfo.colorTransfer==C.COLOR_TRANSFER_ST2084||f.colorInfo.colorTransfer==C.COLOR_TRANSFER_HLG);int target=Math.min(limit,Math.max(height,height*3));if(width>height)target=Math.min(target,(int)(3840L*height/width));if(hdr||height>=target||height>=1080)target=0;String key=width+"x"+height+"->"+target;if(key.equals(last))return;last=key;try{ArrayList<Effect> effects=new ArrayList<>();if(target>0){int outWidth=Math.max(2,(int)Math.round(width*(double)target/height));if(!low&&height<=720)effects.add(new DetailFilter());if(!low)effects.add(androidx.media3.effect.LanczosResample.scaleToFit(outWidth,target));effects.add(androidx.media3.effect.Presentation.createForHeight(target));enhancementActive.add(p);}else enhancementActive.remove(p);p.setVideoEffects(effects);}catch(RuntimeException|LinkageError error){enhancementDisabled.add(p);enhancementActive.remove(p);try{p.setVideoEffects(java.util.Collections.emptyList());}catch(RuntimeException ignored){}}}});}''')
# Actual automatic target is constrained by source, display and GPU/memory budget.
# Native high-resolution/HDR material is not needlessly processed.
method('enhancementMenu',r''' void enhancementMenu(){int[] values={0,-1,1080,1440,2160};String[] labels={"Off · Original video","Auto Clear · Match display","HD / Full HD · 1080p max","QHD · 1440p max","Ultra HD · 2160p max"};int selected=1;for(int i=0;i<values.length;i++)if(values[i]==prefs.getInt("enhance_height",-1))selected=i;new AlertDialog.Builder(this).setTitle("Automatic video enhancement").setSingleChoiceItems(labels,selected,(d,i)->{prefs.edit().putInt("enhance_height",values[i]).apply();d.dismiss();Toast.makeText(this,"Reopen video to apply enhancement",Toast.LENGTH_LONG).show();}).setNegativeButton("Cancel",null).show();}''')
assert s.count('if(retryLive(c,e,player))return;')>=2
s=s.replace('if(retryLive(c,e,player))return;','if(recoverEnhancement(player,e)||retryLive(c,e,player))return;')
# Use explicit common Effect type, independent of existing wildcard imports.
s=s.replace('ArrayList<Effect> effects=new ArrayList<>();','ArrayList<androidx.media3.common.Effect> effects=new ArrayList<>();')
p.write_text(s)
(p.parent/'DirectCast.java').write_text((scripts/'DirectCast.java').read_text())
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 63; versionName '63.0'" in t;g.write_text(t.replace("versionCode 63; versionName '63.0'","versionCode 64; versionName '64.0'"))
(root/'V64-NOTES.txt').write_text('Explicit Dolby ON/OFF preference (standard decoding remains available), direct in-player Cast receiver list and auto-load after connection. Auto Clear GPU enhancement: source-size detection, mild detail filter and Lanczos resampling, display/low-memory limits, HDR and multiscreen bypass and video-frame-processing error fallback. Not neural super-resolution. Runtime device validation required.\n')
