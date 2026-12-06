from pathlib import Path
import sys,re
root=Path(sys.argv[1])
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
def change(a,b):
 global s
 assert s.count(a)==1,a[:150]
 s=s.replace(a,b,1)
def method(name,body):
 global s
 s,n=re.subn(r'(?m)^ void '+name+r'\([^\n]*\n',lambda m:body+'\n',s)
 assert n==1,name

# Automatic sizing becomes the new default even on existing installations.
# Manual Fit, Fill, Zoom, Width and Height still cycle directly.
change('int[] ratioModes={0,3,4,1,2};','int[] ratioModes={-1,0,3,4,1,2};')
change('String[] ratioLabels={"Fit","Fill","Zoom","Width","Height"};','String[] ratioLabels={"Auto Fit","Fit","Fill","Zoom","Width","Height"};')
change('int mode=prefs.getInt("screen_size",0);','int mode=prefs.getInt("screen_size_v75",-1);')
change('prefs.edit().putInt("screen_size",ratioModes[next]).apply();','prefs.edit().putInt("screen_size_v75",ratioModes[next]).apply();')
method('applySize',''' void applySize(){PlayerView target=view;if(target==null)return;if(autoSizeView!=target){autoSizeView=target;target.addOnLayoutChangeListener((v,l,t,r,b,ol,ot,or,ob)->{if(view==target&&(r-l!=or-ol||b-t!=ob-ot)&&ratioModes[ratioIndex()]==-1)applyAutoSize(target);});}int mode=ratioModes[ratioIndex()];if(mode==-1)applyAutoSize(target);else if(target.getResizeMode()!=mode)target.setResizeMode(mode);}''')
# Use the common player factory for every playback path, before prepare().
# The original factory retains its codec, audio, buffer and enhancement options.
s,n=re.subn(r'(?m)^(\s*)ExoPlayer createPlayer\(\)\s*\{',r'\1ExoPlayer createPlayerBase(){',s)
assert n==1,'createPlayer factory'
helpers=r'''
 PlayerView autoSizeView;
 void applyAutoSize(PlayerView target){
  if(target==null||target!=view)return;
  int mode=androidx.media3.ui.AspectRatioFrameLayout.RESIZE_MODE_FIT;
  if(player!=null&&target.getWidth()>0&&target.getHeight()>0){
   VideoSize video=player.getVideoSize();
   if(video.width>0&&video.height>0){
    double aspect=(double)video.width*Math.max(.01,video.pixelWidthHeightRatio)/video.height;
    double screen=(double)target.getWidth()/target.getHeight();
    // Fill the screen proportionally when source and screen have similar
    // orientations. Preserve the complete picture for mismatched orientations
    // or extreme ratios rather than severely cropping or stretching it.
    double retained=Math.min(aspect/screen,screen/aspect);
    if((aspect>=1)==(screen>=1)&&retained>=.72)mode=androidx.media3.ui.AspectRatioFrameLayout.RESIZE_MODE_ZOOM;
   }
  }
  if(target.getResizeMode()!=mode)target.setResizeMode(mode);
 }
 boolean tamilLanguage(String value){
  if(value==null)return false;
  String x=value.trim().toLowerCase(Locale.ROOT).replace('_','-');
  return x.equals("ta")||x.equals("tam")||x.startsWith("ta-")||x.startsWith("tam-")||x.equals("tamil")||x.contains("தமிழ்");
 }
 boolean tamilLabel(String value){return value!=null&&(tamilLanguage(value)||java.util.regex.Pattern.compile("(?i)(?:^|[^a-z])(?:tamil|tam|ta)(?:$|[^a-z])").matcher(value).find());}
 ExoPlayer createPlayer(){
  final ExoPlayer p=createPlayerBase();
  p.setTrackSelectionParameters(p.getTrackSelectionParameters().buildUpon().setPreferredAudioLanguages("ta","tam").build());
  p.addListener(new Player.Listener(){
   boolean initialAudioChecked=false;
   @Override public void onVideoSizeChanged(VideoSize size){if(player==p&&view!=null&&(playing||expanded)&&ratioModes[ratioIndex()]==-1)applyAutoSize(view);}
   @Override public void onTracksChanged(androidx.media3.common.Tracks tracks){
    if(initialAudioChecked)return;
    androidx.media3.common.Tracks.Group best=null;int bestIndex=-1,bestRank=0;boolean audioFound=false,selectedTamil=false;
    for(androidx.media3.common.Tracks.Group g:tracks.getGroups()){
     if(g.getType()!=C.TRACK_TYPE_AUDIO)continue;
     for(int i=0;i<g.length;i++){
      if(!g.isTrackSupported(i))continue;
      audioFound=true;Format f=g.getTrackFormat(i);
      int rank=tamilLanguage(f.language)?2:tamilLabel(f.label)?1:0;
      if(rank>0&&g.isTrackSelected(i))selectedTamil=true;
      if(rank>bestRank){best=g;bestIndex=i;bestRank=rank;}
     }
    }
    if(!audioFound)return;
    initialAudioChecked=true;
    // Media3 language preferences handle standard tags. Explicitly select
    // label-only Tamil when necessary; never overwrite an existing user choice.
    if(selectedTamil||best==null)return;
    for(androidx.media3.common.TrackSelectionOverride override:p.getTrackSelectionParameters().overrides.values())if(override.getType()==C.TRACK_TYPE_AUDIO)return;
    p.setTrackSelectionParameters(p.getTrackSelectionParameters().buildUpon().setOverrideForType(new androidx.media3.common.TrackSelectionOverride(best.getMediaTrackGroup(),java.util.Collections.singletonList(bestIndex))).build());
   }
  });
  return p;
 }
'''
change(' String installedVersionLabel(){',helpers+'\n String installedVersionLabel(){')
# A larger two-line clock, date and weather area without consuming the whole
# dashboard on smaller phones. Existing live weather icon and updates retained.
method('addDashboardInfo',r''' void addDashboardInfo(){
  LinearLayout info=new LinearLayout(this);info.setGravity(Gravity.CENTER_VERTICAL);info.setOrientation(LinearLayout.HORIZONTAL);info.setPadding(dp(4),dp(2),dp(4),dp(4));
  boolean wide=landscape()||isTelevision();boolean compact=getResources().getConfiguration().screenWidthDp<360;
  LinearLayout dates=column();dates.setGravity(Gravity.CENTER_VERTICAL);info.addView(dates,new LinearLayout.LayoutParams(0,-2,1));
  TextClock clock=new TextClock(this);clock.setFormat12Hour("hh:mm a");clock.setFormat24Hour("HH:mm");clock.setTextColor(Color.WHITE);clock.setTextSize(wide?32:compact?23:27);clock.setTypeface(null,android.graphics.Typeface.BOLD);clock.setSingleLine(true);dates.addView(clock,new LinearLayout.LayoutParams(-1,-2));
  TextClock date=new TextClock(this);date.setFormat12Hour(wide?"EEEE, dd MMM yyyy":"EEE, dd MMM yyyy");date.setFormat24Hour(wide?"EEEE, dd MMM yyyy":"EEE, dd MMM yyyy");date.setTextSize(wide?18:compact?12:14);date.setTextColor(themeColor(0xffc9efff));date.setMaxLines(2);dates.addView(date);
  LinearLayout weather=new LinearLayout(this);weather.setGravity(Gravity.CENTER_VERTICAL);weather.setPadding(dp(4),dp(2),dp(2),dp(2));
  ImageView art=new ImageView(this);weatherArt=new DashboardArt.Weather();weatherArt.set(prefs.getInt("weather_code",-1),prefs.getBoolean("weather_day",true));art.setImageDrawable(weatherArt);weather.addView(art,new LinearLayout.LayoutParams(dp(wide?82:compact?45:56),dp(wide?70:compact?42:50)));
  String display=prefs.getString("weather_display","Weather • Set city");if(prefs.getLong("weather_stamp",0)>0&&System.currentTimeMillis()-prefs.getLong("weather_stamp",0)>3600000L)display+=" • Last known";
  weatherLabel=text(formatLargeWeather(display),wide?21:compact?13:16);weatherLabel.setMaxLines(4);weatherLabel.setGravity(Gravity.CENTER_VERTICAL);weatherLabel.setTypeface(null,android.graphics.Typeface.BOLD);weather.addView(weatherLabel,new LinearLayout.LayoutParams(0,-2,1));
  weather.setContentDescription("Weather location");weather.setFocusable(true);weather.setClickable(true);weather.setOnFocusChangeListener((v,f)->{if(weatherLabel!=null)weatherLabel.setTextColor(f?focusAccent():Color.WHITE);});weather.setOnClickListener(v->{if(!loading)weatherMenu();});info.addView(weather,wide?new LinearLayout.LayoutParams(dp(330),-2):new LinearLayout.LayoutParams(0,-2,1.1f));root.addView(info);refreshWeather(false);
 }'''.replace('\n',' '))
change(' String installedVersionLabel(){',' String formatLargeWeather(String value){return value==null?"Weather":value.replace(" • ","\\n");}\n String installedVersionLabel(){')
change('if(weatherLabel!=null)weatherLabel.setText(display);if(weatherArt!=null)weatherArt.set(condition,daytime);','if(weatherLabel!=null)weatherLabel.setText(formatLargeWeather(display));if(weatherArt!=null)weatherArt.set(condition,daytime);')
p.write_text(s)
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 74; versionName '74.0'" in t;g.write_text(t.replace("versionCode 74; versionName '74.0'","versionCode 75; versionName '75.0'"))
(root/'V75-NOTES.txt').write_text('Default Auto Fit: proportional zoom for comparable orientations/aspects, fit for mismatched or extreme ratios, responsive to player layout and source video size; manual ratio modes retained. Tamil-first audio (ta/tam, regional tags and Tamil-labelled supported tracks), normal fallback and manual track overrides retained. Larger two-line live clock/date and animated weather area with adaptive mobile sizes. Existing TV preview fit, playback and signing retained. Device validation required.\n')
