from pathlib import Path
import sys,re
root=Path(sys.argv[1])
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
def change(a,b):
 global s
 assert s.count(a)==1,a[:150]
 s=s.replace(a,b,1)

# Add a foreground outline, independent of the existing art/background. Use a
# global focus listener so normal buttons, dashboard cards and recycled
# poster cards receive the same full-frame treatment without replacing click
# listeners or the existing text/icon highlight.
change('setupCrashDiagnostics();try{accounts=', 'setupCrashDiagnostics();installFullFrameFocus();try{accounts=')
a=s.index(' void tvRowColors(');b=s.index('\n',a)
old=s[a:b]
assert 'tvRowColors(g.getChildAt(i),focus)' in old
s=s[:a]+''' void tvRowColors(View row,boolean focus){applyFullFrame(row,focus,focusAccent());tvRowText(row,focus);}
'''+old.replace('void tvRowColors(', 'void tvRowText(',1).replace('tvRowColors(g.getChildAt(i),focus)','tvRowText(g.getChildAt(i),focus)')+s[b:]
# Preserve full frame after asynchronous pages, row recycling and layout.
change('tvChannelAdapter.notifyDataSetChanged();if(offset==0&&tvChannelView.hasFocus()', 'tvChannelAdapter.notifyDataSetChanged();tvChannelView.post(()->tvPaintFocus(tvChannelView));if(offset==0&&tvChannelView.hasFocus()')
change('h.title.setTextColor(h.row.hasFocus()?focusAccent():Color.WHITE);','h.title.setTextColor(h.row.hasFocus()?focusAccent():Color.WHITE);applyFullFrame(h.row,h.row.hasFocus(),focusAccent());')
change('void onViewRecycled(CatalogHolder h){if(!isDestroyed())','void onViewRecycled(CatalogHolder h){applyFullFrame(h.row,false,focusAccent());if(!isDestroyed())')
# The main grid's unique neon card colors also drive the selected frame.
change('paintFocusColor(v,focused?cardFocusAccent(i):Color.WHITE,focused));','{paintFocusColor(v,focused?cardFocusAccent(i):Color.WHITE,focused);applyFullFrame(v,focused,cardFocusAccent(i));});')
change('paintFocusColor(open,open.hasFocus()?cardFocusAccent(i):Color.WHITE,open.hasFocus());','{paintFocusColor(open,open.hasFocus()?cardFocusAccent(i):Color.WHITE,open.hasFocus());applyFullFrame(open,open.hasFocus(),cardFocusAccent(i));}')
# Preserve specific card colors when the global listener also runs.
change('open.setOnFocusChangeListener((v,focused)->{paintFocusColor','fullFrameAccents.put(open,cardFocusAccent(i));open.setOnFocusChangeListener((v,focused)->{paintFocusColor')
helpers=r'''
 final java.util.WeakHashMap<View,android.graphics.drawable.Drawable> previousFocusForegrounds=new java.util.WeakHashMap<>();
 final java.util.WeakHashMap<View,Integer> fullFrameAccents=new java.util.WeakHashMap<>();
 void installFullFrameFocus(){
  final View decor=getWindow().getDecorView();
  decor.getViewTreeObserver().addOnGlobalFocusChangeListener((before,after)->{
   if(before!=null)applyFullFrame(before,false,focusAccent());
   if(after==null)return;
   if(after instanceof ListView){ListView l=(ListView)after;l.post(()->{if(l==tvEpisodeList)paintEpisodeFocus(l);else if(l==tvChannelView||l==tvCategoryView)tvPaintFocus(l);});return;}
   if(after instanceof PlayerView||after instanceof android.widget.EditText||after instanceof android.widget.SeekBar||after instanceof android.view.ViewGroup&&!after.isClickable())return;
   if(after.isClickable()||after instanceof android.widget.Button||after instanceof android.widget.Spinner){Integer accent=fullFrameAccents.get(after);applyFullFrame(after,true,accent==null?focusAccent():accent);}
  });
 }
 void applyFullFrame(View target,boolean selected,int accent){
  if(target==null)return;
  if(selected){
   android.graphics.drawable.Drawable now=target.getForeground();if(now instanceof FullFocusFrame){FullFocusFrame frame=(FullFocusFrame)now;if(frame.accent==accent)return;}
   if(!previousFocusForegrounds.containsKey(target))previousFocusForegrounds.put(target,now);
   target.setForeground(new FullFocusFrame(accent,dp(1),dp(6)));
  }else if(previousFocusForegrounds.containsKey(target)){android.graphics.drawable.Drawable old=previousFocusForegrounds.remove(target);if(target.getForeground() instanceof FullFocusFrame)target.setForeground(old);}
 }
 static final class FullFocusFrame extends android.graphics.drawable.Drawable{
  final int accent;final float unit,radius;final android.graphics.Paint paint=new android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG);
  FullFocusFrame(int color,float unit,float radius){accent=color;this.unit=Math.max(1,unit);this.radius=radius;}
  @Override public void draw(android.graphics.Canvas c){
   android.graphics.Rect b=getBounds();float inset=3.5f*unit;if(b.width()<=2*inset||b.height()<=2*inset)return;
   android.graphics.RectF r=new android.graphics.RectF(b.left+inset,b.top+inset,b.right-inset,b.bottom-inset);
   paint.setStyle(android.graphics.Paint.Style.STROKE);paint.setStrokeWidth(7*unit);paint.setColor(0xb9001426);c.drawRoundRect(r,radius,radius,paint);
   paint.setStrokeWidth(5*unit);paint.setColor(accent);paint.setAlpha(135);c.drawRoundRect(r,radius,radius,paint);
   paint.setStrokeWidth(3*unit);paint.setColor(accent);c.drawRoundRect(r,radius,radius,paint);
   paint.setStrokeWidth(unit);paint.setColor(android.graphics.Color.WHITE);c.drawRoundRect(r,radius,radius,paint);
  }
  @Override public void setAlpha(int alpha){}
  @Override public void setColorFilter(android.graphics.ColorFilter filter){}
  @Override public int getOpacity(){return android.graphics.PixelFormat.TRANSLUCENT;}
 }
'''
change(' String installedVersionLabel(){',helpers+'\n String installedVersionLabel(){')

# Auto-next: trigger at 40 seconds remaining, count five seconds of active
# foreground playback, and then switch. Buffering/pause do not consume time.
change('boolean nextEpisodeCancelled,nextEpisodeArmed,nextEpisodeSwitching,episodeActivityStarted;', 'boolean nextEpisodeCancelled,nextEpisodeArmed,nextEpisodeSwitching,episodeActivityStarted;\n long nextCountdownElapsed=0,nextCountdownTick=0,nextCountdownPosition=-1; Button nextPlayButton,nextCancelButton;')
change('void clearOverlay(){nextEpisodeBanner=null;', 'void clearOverlay(){resetNextCountdown();nextPlayButton=null;nextCancelButton=null;nextEpisodeBanner=null;')
change('nextSeriesEpisode=null;nextEpisodeCancelled=false;nextEpisodeArmed=false;nextEpisodeSwitching=false;\n  if(!seriesPlayback', 'resetNextCountdown();nextSeriesEpisode=null;nextEpisodeCancelled=false;nextEpisodeArmed=false;nextEpisodeSwitching=false;\n  if(!seriesPlayback')
change('episodeActivityStarted=false;if(nextEpisodeBanner!=null)', 'episodeActivityStarted=false;nextCountdownTick=0;if(nextEpisodeBanner!=null)')
change('Button now=button("Play now",()->advanceEpisode());', 'Button now=button("Play now",()->advanceEpisode());nextPlayButton=now;')
change('Button cancel=button("Cancel",()->{nextEpisodeCancelled=true;nextEpisodeArmed=false;if(nextEpisodeBanner!=null)nextEpisodeBanner.setVisibility(View.GONE);if(playToggle!=null&&overlayControls!=null&&overlayControls.getVisibility()==View.VISIBLE)playToggle.requestFocus();});','Button cancel=button("Cancel",()->cancelNextEpisode());nextCancelButton=cancel;')
change('nextEpisodeBanner.setBackground(tvBorder(0xe5091e32,themeColor(0xff00d8f5),1));','nextEpisodeBanner.setBackground(tvBorder(0xf0091e32,focusAccent(),2));')
change('@Override public void onBackPressed(){if(isTelevision()', '@Override public void onBackPressed(){if(playing&&nextEpisodeBanner!=null&&nextEpisodeBanner.getVisibility()==View.VISIBLE){cancelNextEpisode();return;}if(isTelevision()')
a=s.index(' void tickNextEpisode(){');b=s.index(' void advanceEpisode(){',a)
s=s[:a]+r''' void resetNextCountdown(){nextCountdownElapsed=0;nextCountdownTick=0;nextCountdownPosition=-1;nextEpisodeArmed=false;}
 void cancelNextEpisode(){
  nextEpisodeCancelled=true;resetNextCountdown();
  if(nextEpisodeBanner!=null)nextEpisodeBanner.setVisibility(View.GONE);
  if(playToggle!=null&&overlayControls!=null&&overlayControls.getVisibility()==View.VISIBLE)playToggle.requestFocus();else if(view!=null)view.requestFocus();
 }
 void tickNextEpisode(){
  if(nextEpisodeBanner==null||nextSeriesEpisode==null||player==null||!playing||nextEpisodeSwitching||nextEpisodeCancelled)return;
  if(!episodeActivityStarted||!hasWindowFocus()||screenLocked||trackDrawer!=null){nextCountdownTick=0;nextEpisodeBanner.setVisibility(View.GONE);return;}
  long duration=player.getDuration(),position=player.getCurrentPosition();if(duration<=0||duration==C.TIME_UNSET){resetNextCountdown();nextEpisodeBanner.setVisibility(View.GONE);return;}
  long remaining=duration-position;
  if(remaining>40000){resetNextCountdown();nextEpisodeBanner.setVisibility(View.GONE);return;}
  // Very short clips and seeks directly to the end should not trigger a
  // premature skip. A normal ending still advances if a countdown was armed.
  if(player.getPlaybackState()==Player.STATE_ENDED){if(nextEpisodeArmed||duration<=40000)advanceEpisode();return;}
  if(duration<=40000||remaining<=0)return;
  long now=android.os.SystemClock.elapsedRealtime();boolean running=player.isPlaying();
  if(!nextEpisodeArmed){if(!running)return;nextEpisodeArmed=true;nextCountdownElapsed=0;nextCountdownTick=now;nextCountdownPosition=position;}
  else{
   if(nextCountdownPosition>=0&&Math.abs(position-nextCountdownPosition)>10000){nextCountdownElapsed=0;nextCountdownTick=0;}
   if(running&&nextCountdownTick>0)nextCountdownElapsed+=Math.min(1000,Math.max(0,now-nextCountdownTick));
   nextCountdownTick=running?now:0;nextCountdownPosition=position;
  }
  if(nextCountdownElapsed>=5000){advanceEpisode();return;}
  int seconds=(int)Math.max(1,(5000-nextCountdownElapsed+999)/1000);
  nextEpisodeText.setText("Next episode in "+seconds+"s\nS"+nextSeriesEpisode.season+" • E"+nextSeriesEpisode.number+(running?"":" • Paused"));
  boolean newlyVisible=nextEpisodeBanner.getVisibility()!=View.VISIBLE;nextEpisodeBanner.setVisibility(View.VISIBLE);
  if(newlyVisible&&isTelevision()&&nextCancelButton!=null)nextCancelButton.requestFocus();
 }
'''+s[b:]
p.write_text(s)
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 72; versionName '72.0'" in t;g.write_text(t.replace("versionCode 72; versionName '72.0'","versionCode 73; versionName '73.0'"))
(root/'V73-NOTES.txt').write_text('Full neon foreground frame on selected dashboard cards, library cards, TV category/channel/episode rows, and focused buttons, preserving artwork and existing color highlighting. Auto-next opens at 40 seconds remaining and advances after five seconds of active playback (skips approximately 35 seconds), Play now/Cancel and Back cancellation, pauses countdown during buffering or pause, next season supported. Short clips do not skip prematurely. Existing indexed catalog and signing retained. Actual TV testing required.\n')
