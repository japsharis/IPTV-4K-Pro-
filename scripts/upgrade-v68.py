from pathlib import Path
import sys,re
root=Path(sys.argv[1])
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
def change(a,b):
    global s
    assert s.count(a)==1,a[:150]
    s=s.replace(a,b,1)
# Series details use the approved poster/metadata/control layout, with a fixed
# header and virtualized episodes underneath. Keep the portrait mobile layout.
change('if(isTelevision()&&seriesData!=null){showTvSeries(c);return;}','if((isTelevision()||landscape())&&seriesData!=null){showTvSeries(c);return;}')
change('  LinearLayout toolbar=new LinearLayout(this);toolbar.setGravity(Gravity.CENTER_VERTICAL);root.addView(toolbar,new LinearLayout.LayoutParams(-1,dp(55)));','''  LinearLayout hero=new LinearLayout(this);hero.setGravity(Gravity.CENTER_VERTICAL);hero.setPadding(dp(6),dp(3),dp(6),dp(3));root.addView(hero,new LinearLayout.LayoutParams(-1,0,42));
  LinearLayout posterColumn=column();posterColumn.setGravity(Gravity.CENTER);hero.addView(posterColumn,new LinearLayout.LayoutParams(dp(104),-1));
  FrameLayout poster=new FrameLayout(this);poster.setBackground(tvBorder(themeColor(0xff12263c),themeColor(0xff41657e),1));posterColumn.addView(poster,new LinearLayout.LayoutParams(-1,0,1));
  TextView placeholder=text("No image\\nAvailable",12);placeholder.setGravity(Gravity.CENTER);poster.addView(placeholder,new FrameLayout.LayoutParams(-1,-1));
  ImageView cover=new ImageView(this);cover.setScaleType(ImageView.ScaleType.FIT_CENTER);poster.addView(cover,new FrameLayout.LayoutParams(-1,-1));String image=info.optString("cover",c.logo);if(!image.isEmpty()&&!image.equals("null"))logo(cover,image);
  double rating=info.optDouble("rating_5based",-1);if(rating<0){double raw=info.optDouble("rating",-1);if(raw>=0)rating=raw/2;}if(rating>=0&&rating<=5){TextView stars=text(String.format(Locale.ROOT,"★ %.1f / 5",rating),12);stars.setTextColor(0xffffd34e);posterColumn.addView(stars);}
  LinearLayout detail=column();detail.setPadding(dp(12),0,dp(4),0);hero.addView(detail,new LinearLayout.LayoutParams(0,-1,1));
  LinearLayout metadataBlock=column();ScrollView metaScroll=new ScrollView(this);metaScroll.setFillViewport(false);metaScroll.addView(metadataBlock);detail.addView(metaScroll,new LinearLayout.LayoutParams(-1,0,1));
  seriesMetaLine(metadataBlock,"Directed by",info.optString("director","Not available"));seriesMetaLine(metadataBlock,"Release date",info.optString("releaseDate",info.optString("release_date","Not available")));seriesMetaLine(metadataBlock,"Genre",info.optString("genre","Not available"));seriesMetaLine(metadataBlock,"Plot",info.optString("plot","No storyline available"));
  LinearLayout toolbar=new LinearLayout(this);toolbar.setGravity(Gravity.CENTER_VERTICAL);detail.addView(toolbar,new LinearLayout.LayoutParams(-1,dp(46)));
  int resumeIndex=0;String resumeId=prefs.getString(seriesResumeKey(c),"");for(int i=0;i<episodes.length();i++){JSONObject ep=episodes.optJSONObject(i);if(ep!=null&&resumeId.equals(ep.optString("id"))){resumeIndex=i;break;}}
  final int startIndex=resumeIndex;JSONObject start=episodes.optJSONObject(startIndex);String startNumber=start==null?"":start.optString("episode_num",String.valueOf(startIndex+1));boolean resume=start!=null&&prefs.getLong(resumeKey(episodeChannel(c,start)),0)>0;
  Button resumeButton=button((resume?"Resume":"Play")+" • S"+seriesSeason+":E"+startNumber,()->playTvEpisode(c,episodes,startIndex));resumeButton.setEnabled(start!=null);toolbar.addView(resumeButton,new LinearLayout.LayoutParams(0,-1,1.25f));''')
# Keep season control alongside Resume and trailer. Episode/Cast tabs below hero.
change('toolbar.addView(seasonButton,new LinearLayout.LayoutParams(0,-1,1.2f));','''toolbar.addView(seasonButton,new LinearLayout.LayoutParams(0,-1,1f));
  Button trailerButton=button("Watch Trailer",()->seriesTrailer(info));toolbar.addView(trailerButton,new LinearLayout.LayoutParams(0,-1,1.1f));String trailer=info.optString("youtube_trailer","");trailerButton.setEnabled(!trailer.isEmpty()&&!trailer.equals("null"));
  Button favourite=button(fav.contains(itemKey(c))?"♥":"♡",()->{if(!fav.add(itemKey(c)))fav.remove(itemKey(c));prefs.edit().putStringSet("fav",new HashSet<>(fav)).apply();showSeries();});favourite.setContentDescription("Toggle series favourite");toolbar.addView(favourite,new LinearLayout.LayoutParams(dp(44),-1));
  LinearLayout tabs=new LinearLayout(this);root.addView(tabs,new LinearLayout.LayoutParams(-1,dp(42)));''')
change('toolbar.addView(episodesButton,new LinearLayout.LayoutParams(0,-1,1.2f));','tabs.addView(episodesButton,new LinearLayout.LayoutParams(0,-1,1));if(!seriesCast)episodesButton.setTextColor(themeColor(0xff65efff));')
change('toolbar.addView(button("Cast",()->{seriesCast=true;showSeries();}),new LinearLayout.LayoutParams(0,-1,.8f));','Button castTab=button("Cast",()->{seriesCast=true;showSeries();});tabs.addView(castTab,new LinearLayout.LayoutParams(0,-1,1));if(seriesCast)castTab.setTextColor(themeColor(0xff65efff));')
change('toolbar.addView(button("Details",()->tvSeriesInfo(c,info)),new LinearLayout.LayoutParams(0,-1,.8f));','tabs.addView(button("Details",()->tvSeriesInfo(c,info)),new LinearLayout.LayoutParams(0,-1,.7f));')
change('root.addView(episodeList,new LinearLayout.LayoutParams(-1,0,1));','root.addView(episodeList,new LinearLayout.LayoutParams(-1,0,58));')
change('root.addView(sc,new LinearLayout.LayoutParams(-1,0,1));seasonButton.requestFocus();return;','root.addView(sc,new LinearLayout.LayoutParams(-1,0,58));seasonButton.requestFocus();return;')
change('if(!seasons.contains(seriesSeason)){seriesSeason=seasons.isEmpty()?"":seasons.get(0);tvEpisodeIndex=0;tvEpisodeTop=0;}','if(!seasons.contains(seriesSeason)){String last=prefs.getString("series_season_"+seriesResumeKey(c),"");seriesSeason=seasons.contains(last)?last:seasons.isEmpty()?"":seasons.get(0);tvEpisodeIndex=0;tvEpisodeTop=0;}')
change('addHudIcon(header,R.drawable.hud_back,"Back to series",()->leaveSeries());TextView title=', 'addHudIcon(header,R.drawable.hud_back,"Back to series",()->leaveSeries());TextView brand=text("IPTV 4K PRO",12);brand.setTextColor(themeColor(0xff62ecff));brand.setPadding(dp(6),0,dp(12),0);header.addView(brand);TextView title=')
change('ratioControl.setText("");Toast.makeText(this,"Aspect ratio: "+ratioName(),Toast.LENGTH_SHORT).show();','ratioControl.setText(seriesPlayback(fullChannel)?ratioName():"");Toast.makeText(this,"Aspect ratio: "+ratioName(),Toast.LENGTH_SHORT).show();')
change('row.setLayoutParams(new AbsListView.LayoutParams(-1,dp(83)));','row.setLayoutParams(new AbsListView.LayoutParams(-1,dp(66)));')
change('new LinearLayout.LayoutParams(dp(73),dp(71))','new LinearLayout.LayoutParams(dp(91),dp(56))')
change('play(episodeChannel(series,ep));','prefs.edit().putString(seriesResumeKey(series),ep.optString("id")).apply();play(episodeChannel(series,ep));')
# Hide side sliders on television only, including Live TV and VOD.
change('centerArea.addView(sideLevel(true),new FrameLayout.LayoutParams(dp(44),-1,Gravity.LEFT|Gravity.CENTER_VERTICAL));centerArea.addView(sideLevel(false),new FrameLayout.LayoutParams(dp(44),-1,Gravity.RIGHT|Gravity.CENTER_VERTICAL));','if(!isTelevision()){centerArea.addView(sideLevel(true),new FrameLayout.LayoutParams(dp(44),-1,Gravity.LEFT|Gravity.CENTER_VERTICAL));centerArea.addView(sideLevel(false),new FrameLayout.LayoutParams(dp(44),-1,Gravity.RIGHT|Gravity.CENTER_VERTICAL));}')
# Series-specific controls: episode picker, aspect, speed, subtitles and next.
a=s.index(' void fullLayout(Channel c)');b=s.index('\n',a)
line=s[a:b]
start=line.index('addHudAction(bottom,live?R.drawable.hud_tv:R.drawable.hud_speed')
end=line.index('overlayControls.addView(bottom);',start)
old=line[start:end]
line=line[:start]+'''if(seriesPlayback(c)){TextView epAction=addSeriesAction(bottom,R.drawable.hud_tv,"Episodes",()->playerEpisodes());epAction.setOnLongClickListener(v->{if(c!=null)saveStream(c);return true;});ratioControl=addSeriesAction(bottom,R.drawable.hud_ratio,"Aspect Ratio",()->cycleRatio());ratioControl.setContentDescription("Aspect ratio: "+ratioName());addSeriesAction(bottom,R.drawable.hud_speed,"Speed",()->speedMenu());addSeriesAction(bottom,R.drawable.hud_audio,"Subtitles / Audio",()->trackPanel());TextView next=addSeriesAction(bottom,R.drawable.hud_next,"Next Episode",()->advanceEpisode());next.setEnabled(nextSeriesEpisode!=null);}else{'''+old+'''}'''+line[end:]
line=line.replace('fullChannel=c;boolean live=', 'fullChannel=c;prepareEpisodeSequence(c);boolean live=')
line=line.replace('overlay.addView(gestureLabel,new FrameLayout.LayoutParams(-2,-2,Gravity.CENTER));','overlay.addView(gestureLabel,new FrameLayout.LayoutParams(-2,-2,Gravity.CENTER));buildNextEpisodeBanner();')
assert 'buildNextEpisodeBanner();' in line
s=s[:a]+line+s[b:]
change('void clearOverlay(){overlayHandler.removeCallbacks(clockTick);','void clearOverlay(){nextEpisodeBanner=null;nextEpisodeText=null;nextSeriesEpisode=null;nextEpisodeCancelled=false;nextEpisodeArmed=false;nextEpisodeSwitching=false;overlayHandler.removeCallbacks(clockTick);')
# Position-driven countdown independent of HUD visibility, no wall-clock timer.
a=s.index(' final Runnable clockTick=');b=s.index('\n',a)
line=s[a:b];assert 'overlayHandler.postDelayed(this,500);' in line
line=line.replace('overlayHandler.postDelayed(this,500);','tickNextEpisode();overlayHandler.postDelayed(this,500);')
s=s[:a]+line+s[b:]
# Keep countdown disabled while activity is stopped or app dialogs have focus.
change('@Override protected void onStart(){super.onStart();','@Override protected void onStart(){super.onStart();episodeActivityStarted=true;')
change('@Override protected void onStop(){','@Override protected void onStop(){episodeActivityStarted=false;if(nextEpisodeBanner!=null)nextEpisodeBanner.setVisibility(View.GONE);')
helpers=r'''
 static final class EpisodeTarget {final String season;final int index;final Channel channel;final String number;EpisodeTarget(String s,int i,Channel c,String n){season=s;index=i;channel=c;number=n;}}
 EpisodeTarget nextSeriesEpisode;
 LinearLayout nextEpisodeBanner;
 TextView nextEpisodeText;
 boolean nextEpisodeCancelled,nextEpisodeArmed,nextEpisodeSwitching,episodeActivityStarted;
 boolean seriesPlayback(Channel c){return c!=null&&seriesDetail!=null&&seriesData!=null&&"Series".equals(c.type)&&!c.url.isEmpty();}
 String seriesResumeKey(Channel c){return "series_last_"+PlaylistCache.hash(categoryAccountId()+"|"+c.id+"|"+c.name);}
 void seriesMetaLine(LinearLayout panel,String label,String value){LinearLayout row=new LinearLayout(this);row.setPadding(0,dp(2),0,dp(2));TextView k=text(label+":",12);k.setTextColor(themeColor(0xff91dcfa));k.setTypeface(null,android.graphics.Typeface.BOLD);row.addView(k,new LinearLayout.LayoutParams(dp(85),-2));TextView v=text(value==null||value.isEmpty()?"Not available":value,12);v.setMaxLines(label.equals("Plot")?3:1);v.setEllipsize(android.text.TextUtils.TruncateAt.END);row.addView(v,new LinearLayout.LayoutParams(0,-2,1));panel.addView(row);}
 void seriesTrailer(JSONObject info){String trailer=info.optString("youtube_trailer","");try{String url=trailer.matches("[A-Za-z0-9_-]{11}")?"https://www.youtube.com/watch?v="+trailer:trailer;if(!url.startsWith("https://")&&!url.startsWith("http://"))throw new IllegalArgumentException();startActivity(new Intent(Intent.ACTION_VIEW,android.net.Uri.parse(url)));}catch(Exception e){Toast.makeText(this,"Trailer unavailable",Toast.LENGTH_SHORT).show();}}
 ArrayList<String> episodeSeasons(JSONObject data){ArrayList<String> list=new ArrayList<>();Iterator<String> keys=data.keys();while(keys.hasNext())list.add(keys.next());Collections.sort(list,(a,b)->Integer.compare(Integer.parseInt(a),Integer.parseInt(b)));return list;}
 EpisodeTarget targetEpisode(String season,JSONArray rows,int index){JSONObject e=rows==null?null:rows.optJSONObject(index);if(e==null||e.optString("id","").isEmpty()||e.optString("id").equals("null"))return null;return new EpisodeTarget(season,index,episodeChannel(seriesDetail,e),e.optString("episode_num",String.valueOf(index+1)));}
 void prepareEpisodeSequence(Channel current){
  nextSeriesEpisode=null;nextEpisodeCancelled=false;nextEpisodeArmed=false;nextEpisodeSwitching=false;
  if(!seriesPlayback(current))return;
  JSONObject data=normalizedSeasons(seriesData.opt("episodes"));ArrayList<String> seasons=episodeSeasons(data);boolean found=false;
  for(String season:seasons){JSONArray rows=data.optJSONArray(season);if(rows==null)continue;for(int i=0;i<rows.length();i++){EpisodeTarget candidate=targetEpisode(season,rows,i);if(candidate==null)continue;if(found){nextSeriesEpisode=candidate;return;}if(candidate.channel.url.equals(current.url)){found=true;seriesSeason=season;tvEpisodeIndex=i;prefs.edit().putString(seriesResumeKey(seriesDetail),current.id).putString("series_season_"+seriesResumeKey(seriesDetail),season).apply();}}}
 }
 TextView addSeriesAction(LinearLayout row,int icon,String label,Runnable action){TextView t=addHudAction(row,icon,label,action);t.setText(label);android.graphics.drawable.Drawable[] icons=t.getCompoundDrawables();if(icons[1]!=null&&landscape())t.setCompoundDrawables(icons[1],null,null,null);t.setTextSize(11);t.setGravity(Gravity.CENTER);t.setSingleLine(true);t.setEllipsize(android.text.TextUtils.TruncateAt.END);return t;}
 void buildNextEpisodeBanner(){
  if(nextSeriesEpisode==null||overlay==null)return;
  nextEpisodeBanner=new LinearLayout(this);nextEpisodeBanner.setGravity(Gravity.CENTER_VERTICAL);nextEpisodeBanner.setPadding(dp(9),dp(5),dp(9),dp(5));nextEpisodeBanner.setBackground(tvBorder(0xe5091e32,themeColor(0xff00d8f5),1));
  nextEpisodeText=text("",13);nextEpisodeBanner.addView(nextEpisodeText,new LinearLayout.LayoutParams(0,-2,1));
  Button now=button("Play now",()->advanceEpisode());nextEpisodeBanner.addView(now,new LinearLayout.LayoutParams(dp(90),dp(40)));
  Button cancel=button("Cancel",()->{nextEpisodeCancelled=true;nextEpisodeArmed=false;if(nextEpisodeBanner!=null)nextEpisodeBanner.setVisibility(View.GONE);if(playToggle!=null&&overlayControls!=null&&overlayControls.getVisibility()==View.VISIBLE)playToggle.requestFocus();});nextEpisodeBanner.addView(cancel,new LinearLayout.LayoutParams(dp(74),dp(40)));
  FrameLayout.LayoutParams lp=new FrameLayout.LayoutParams(landscape()?dp(360):-1,-2,Gravity.BOTTOM|Gravity.RIGHT);lp.setMargins(dp(8),0,dp(8),dp(105));overlay.addView(nextEpisodeBanner,lp);nextEpisodeBanner.setVisibility(View.GONE);
 }
 void tickNextEpisode(){
  if(nextEpisodeBanner==null||nextSeriesEpisode==null||player==null||!playing||nextEpisodeSwitching||nextEpisodeCancelled)return;
  if(!episodeActivityStarted||!hasWindowFocus()||screenLocked||trackDrawer!=null){nextEpisodeBanner.setVisibility(View.GONE);return;}
  long duration=player.getDuration(),position=player.getCurrentPosition();if(duration<=0||duration==C.TIME_UNSET){nextEpisodeBanner.setVisibility(View.GONE);return;}
  long remaining=duration-position;
  if(remaining>30000){nextEpisodeArmed=false;nextEpisodeBanner.setVisibility(View.GONE);return;}
  if(player.getPlaybackState()==Player.STATE_ENDED){if(nextEpisodeArmed){advanceEpisode();}return;}
  if(remaining<=0)return;
  if(player.isPlaying())nextEpisodeArmed=true;
  if(!nextEpisodeArmed)return;
  int seconds=(int)Math.max(1,(remaining+999)/1000);
  nextEpisodeText.setText("Next episode in "+seconds+"s\\nS"+nextSeriesEpisode.season+" • E"+nextSeriesEpisode.number);
  nextEpisodeBanner.setVisibility(View.VISIBLE);
 }
 void advanceEpisode(){
  EpisodeTarget target=nextSeriesEpisode;if(target==null||nextEpisodeSwitching||player==null)return;
  nextEpisodeSwitching=true;if(nextEpisodeBanner!=null)nextEpisodeBanner.setVisibility(View.GONE);seriesSeason=target.season;tvEpisodeIndex=target.index;tvEpisodeTop=0;seriesCast=false;
  if(seriesDetail!=null)prefs.edit().putString(seriesResumeKey(seriesDetail),target.channel.id).apply();
  play(target.channel);
  // VPN or parental checks may defer or cancel the transition. Allow a manual
  // retry, but never repeatedly auto-trigger on an ended old stream.
  nextEpisodeCancelled=true;nextEpisodeSwitching=false;
 }
 void playerEpisodes(){
  if(!seriesPlayback(fullChannel))return;
  JSONObject data=normalizedSeasons(seriesData.opt("episodes"));ArrayList<String> seasons=episodeSeasons(data);if(seasons.isEmpty())return;
  String[] names=new String[seasons.size()];for(int i=0;i<names.length;i++)names[i]="Season "+seasons.get(i);
  new AlertDialog.Builder(this).setTitle("Episodes • Choose season").setItems(names,(d,i)->playerEpisodeList(seasons.get(i),data.optJSONArray(seasons.get(i)))).setNegativeButton("Cancel",null).show();
 }
 void playerEpisodeList(String season,JSONArray rows){
  if(rows==null)return;ArrayList<EpisodeTarget> items=new ArrayList<>();ArrayList<String> names=new ArrayList<>();for(int i=0;i<rows.length();i++){EpisodeTarget target=targetEpisode(season,rows,i);if(target!=null){items.add(target);names.add("E"+target.number+" • "+target.channel.name);}}
  new AlertDialog.Builder(this).setTitle("Season "+season).setItems(names.toArray(new String[0]),(d,i)->{EpisodeTarget target=items.get(i);seriesSeason=target.season;tvEpisodeIndex=target.index;tvEpisodeTop=0;seriesCast=false;play(target.channel);}).setNegativeButton("Cancel",null).show();
 }
'''
# Java raw string should contain actual Java newline escape (not double).
helpers=helpers.replace('s\\\\nS','s\\nS') if False else helpers
helpers=helpers.replace('+"s\\\\nS','+"s\\nS')
change(' String installedVersionLabel(){',helpers+'\n String installedVersionLabel(){')
# Correct a synchronous play transition: don't cancel the new episode after
# play() replaces the player. Cancel only on the old player.
change('  play(target.channel);\n  // VPN', '  ExoPlayer previous=player;play(target.channel);\n  // VPN')
change('  nextEpisodeCancelled=true;nextEpisodeSwitching=false;\n }','  if(player==previous){nextEpisodeCancelled=true;nextEpisodeSwitching=false;}\n }')
p.write_text(s)
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 67; versionName '67.0'" in t;g.write_text(t.replace("versionCode 67; versionName '67.0'","versionCode 68; versionName '68.0'"))
(root/'V68-NOTES.txt').write_text('Reference-inspired series detail layout with poster, metadata, actual rating, favourite, resume, season picker, trailer and episode/cast tabs. Series player episode picker, labelled next episode and position-driven last-30-seconds countdown with Play now/Cancel, automatic advance at end when armed; next available season supported. TV side brightness/volume sliders removed, mobile retained. Auto-next requires known duration and provider episode identifiers. Existing permanent signing retained. Physical testing required.\n')
