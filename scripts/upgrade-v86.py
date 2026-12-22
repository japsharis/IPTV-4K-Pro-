from pathlib import Path
import sys
root=Path(sys.argv[1])
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
def change(a,b):
 global s
 assert s.count(a)==1,(a[:150],s.count(a))
 s=s.replace(a,b,1)
# Fill the exact existing preview window (including older 4:3 programmes).
change('preview.setResizeMode(androidx.media3.ui.AspectRatioFrameLayout.RESIZE_MODE_FIT);','preview.setResizeMode(androidx.media3.ui.AspectRatioFrameLayout.RESIZE_MODE_FILL);')
change('preview=new PlayerView(this);preview.setUseController(false);preview.setFocusable(true);','preview=new PlayerView(this);preview.setUseController(false);preview.setResizeMode(androidx.media3.ui.AspectRatioFrameLayout.RESIZE_MODE_FILL);preview.setFocusable(true);')
# Persist recent play order separately from the legacy unordered membership.
# Hashes avoid putting stream credentials into any new preference.
helpers=r'''
 String historyOrderKey(){return "live_order_v86_"+categoryAccountId();}
 ArrayList<String> liveOrder(){
  ArrayList<String> order=new ArrayList<>();String raw=prefs.getString(historyOrderKey(),"");
  for(String hash:raw.split(","))if(hash.matches("[0-9a-f]{64}")&&!order.contains(hash))order.add(hash);
  return order;
 }
 void sortLiveHistory(ArrayList<Channel> rows){
  HashMap<String,Integer> positions=new HashMap<>();int index=0;for(String key:liveOrder())positions.put(key,index++);
  HashMap<Channel,Integer> ranks=new HashMap<>();for(Channel c:rows)ranks.put(c,positions.getOrDefault(PlaylistCache.hash(itemKey(c)),Integer.MAX_VALUE));
  rows.sort((a,b)->Integer.compare(ranks.get(a),ranks.get(b)));
 }
 void rememberLive(Channel c){
  String key=itemKey(c),hash=PlaylistCache.hash(key);ArrayList<String> order=liveOrder();
  boolean changed=order.isEmpty()||!hash.equals(order.get(0))||!recent.contains(key);
  if(!changed)return;
  order.remove(hash);order.add(0,hash);while(order.size()>700)order.remove(order.size()-1);
  recent.add(key);prefs.edit().putStringSet("recent",new HashSet<>(recent)).putString(historyOrderKey(),android.text.TextUtils.join(",",order)).apply();
  // Refresh history when visible, but never tear down the preview/player.
  if(!dashboard&&!playing&&!expanded&&!settingsPage&&"Live TV".equals(tab)){
   refreshGroups();if("Channels history".equals(chosenGroup))render();
  }
 }
 void observeLivePlayback(final ExoPlayer source,final Channel c){
  source.addListener(new Player.Listener(){boolean recorded=false;
   @Override public void onIsPlayingChanged(boolean now){
    if(now&&!recorded&&player==source){recorded=true;rememberLive(c);}
   }
  });
 }
 String completedSeriesKey(Channel c){return "series_completed_v86_"+seriesResumeKey(c);}
 void updateSeriesMembership(Channel c,boolean keep,android.content.SharedPreferences.Editor edit){
  String key=itemKey(c);boolean changed=keep?recent.add(key):recent.remove(key);
  if(changed)edit.putStringSet("recent",new HashSet<>(recent));
 }
 boolean continuing(Channel c){
  return recent.contains(itemKey(c));
 }
 void migrateSeriesHistory(){
  if(active==null||channels.isEmpty())return;
  String marker="series_history_migrated_v86_"+categoryAccountId();
  if(prefs.getBoolean(marker,false))return;
  boolean changed=false,hasSeries=false;
  for(Channel c:channels)if("Series".equals(c.type)&&c.url.isEmpty()){hasSeries=true;if(!prefs.getBoolean(completedSeriesKey(c),false)&&!prefs.getString(seriesResumeKey(c),"").isEmpty())changed|=recent.add(itemKey(c));}
  if(!hasSeries)return;
  android.content.SharedPreferences.Editor e=prefs.edit().putBoolean(marker,true);if(changed)e.putStringSet("recent",new HashSet<>(recent));e.apply();
 }
 void rememberSeriesStart(Channel episode){
  if(!seriesPlayback(episode))return;
  activeSeriesSeason=seriesSeason;Channel parent=seriesDetail;android.content.SharedPreferences.Editor e=prefs.edit().putBoolean(completedSeriesKey(parent),false)
   .putString(seriesResumeKey(parent),episode.id).putString("series_season_"+seriesResumeKey(parent),seriesSeason);
  updateSeriesMembership(parent,true,e);e.apply();
 }
 // Keep the parent in Continue watching until the final episode finishes.
 // Store the next episode/season when the currently watched episode completes.
 void saveSeriesProgress(boolean finished,long saved){
  if(!seriesPlayback(fullChannel))return;
  Channel parent=seriesDetail;android.content.SharedPreferences.Editor e=prefs.edit().putLong(resumeKey(fullChannel),saved);
  if(finished){
   EpisodeTarget next=nextSeriesEpisode;
   if(next!=null){
    e.putBoolean(completedSeriesKey(parent),false).putString(seriesResumeKey(parent),next.channel.id).putString("series_season_"+seriesResumeKey(parent),next.season);
    updateSeriesMembership(parent,true,e);
   }else{
    e.putBoolean(completedSeriesKey(parent),true);updateSeriesMembership(parent,false,e);
   }
  }else{
   e.putBoolean(completedSeriesKey(parent),false).putString(seriesResumeKey(parent),fullChannel.id).putString("series_season_"+seriesResumeKey(parent),activeSeriesSeason);
   updateSeriesMembership(parent,true,e);
  }
  e.apply();
 }
 String activeSeriesSeason="";
 long lastProgressSave=0;
 ExoPlayer startedVodPlayer;
 void observeVodPlayback(final ExoPlayer source,final Channel c){
  source.addListener(new Player.Listener(){
   @Override public void onIsPlayingChanged(boolean now){
    if(now&&player==source&&startedVodPlayer!=source){
     startedVodPlayer=source;lastProgressSave=0;
     if(seriesPlayback(c))rememberSeriesStart(c);
     else if(recent.add(itemKey(c)))prefs.edit().putStringSet("recent",new HashSet<>(recent)).apply();
    }
   }
   @Override public void onPlaybackStateChanged(int state){
    if(state==Player.STATE_ENDED&&source==player)savePlaybackPosition();
   }
  });
 }
'''
# Existing histories from V85 contain no chronology. Keep all old membership,
# place newly viewed channels first and keep provider order for unknown dates.
change(' String itemKey(Channel c){',helpers+'\n String itemKey(Channel c){')
# SQLite indexed catalogue and memory fallback both ignore other sort options for history.
change('return new IndexedCatalog.Filter(catalogReadyId,tab,group,searchText,allowed,hashes,sortMode,recentLimit());','return new IndexedCatalog.Filter(catalogReadyId,tab,group,searchText,allowed,hashes,sortMode,recentLimit(),"Channels history".equals(group)?liveOrder():Collections.emptyList());')
change('history=catalogFilter("Channels history","");','history=catalogFilter(type.equals("Live TV")?"Channels history":"Continue watching","");')
change('if(sortMode==1||"Recently Added".equals(chosenGroup))tvItems.sort','if("Channels history".equals(chosenGroup))sortLiveHistory(tvItems);else if(sortMode==1||"Recently Added".equals(chosenGroup))tvItems.sort')
change('if(sortMode==1||chosenGroup.equals("Recently Added"))ordered.sort','if("Channels history".equals(chosenGroup))sortLiveHistory(ordered);else if(sortMode==1||chosenGroup.equals("Recently Added"))ordered.sort')
# Migration runs after restored playlist data is available and again after refresh.
change('startupLibraryOpen=false;if(playing||expanded','startupLibraryOpen=false;migrateSeriesHistory();if(playing||expanded')
change('if(catalogUsable()&&!dashboard){return;}if(populate)','if(catalogUsable()&&!dashboard){if("Series".equals(tab)){refreshGroups();render();}return;}if(populate)')
change('channels=result;active=o;android.content.SharedPreferences.Editor ed=','channels=result;active=o;migrateSeriesHistory();android.content.SharedPreferences.Editor ed=')
change('void buildLibrary(){resetCatalogViews();','void buildLibrary(){if(!restoringCache)migrateSeriesHistory();resetCatalogViews();')
# When selecting an already playing preview use URL identity (indexed rows are reconstructed).
change('if(selectedPreview==c&&player!=null&&player.getPlaybackState()!=Player.STATE_IDLE)','if(selectedPreview!=null&&selectedPreview.url.equals(c.url)&&player!=null&&player.getPlaybackState()!=Player.STATE_IDLE)')
change('recent.add(c.url);prefs.edit().putStringSet("recent",new HashSet<>(recent)).apply();if(tvMode())','if(tvMode())')
change('player=createPlayer();preview.setPlayer(player);player.addListener','player=createPlayer();preview.setPlayer(player);observeLivePlayback(player,c);player.addListener')
change('release();playing=true;recent.add(c.url);prefs.edit().putStringSet("recent",new HashSet<>(recent)).apply();fullLayout(c);player=createPlayer();view.setPlayer(player);','release();playing=true;fullLayout(c);player=createPlayer();view.setPlayer(player);if("Live TV".equals(c.type))observeLivePlayback(player,c);else observeVodPlayback(player,c);')
# Refresh just the history category when collapsing a full-screen preview.
change('setContentView(root);tvFocusChannel(selectedPreview);tvGuideRequest(selectedPreview);','setContentView(root);tvFocusChannel(selectedPreview);tvGuideRequest(selectedPreview);tvGroups();if("Channels history".equals(chosenGroup))tvRows();')
# Do not let speculative selection overwrite actual resume target.
change('prefs.edit().putString(seriesResumeKey(series),ep.optString("id")).apply();play(episodeChannel(series,ep));','play(episodeChannel(series,ep));')
change('prefs.edit().putString(seriesResumeKey(seriesDetail),current.id).putString("series_season_"+seriesResumeKey(seriesDetail),season).apply();','')
change('if(seriesDetail!=null)prefs.edit().putString(seriesResumeKey(seriesDetail),target.channel.id).apply();','')
# Keep chosen season aligned to saved target on reopening / returning from playback.
change('seriesDetail=c; seriesData=null; seriesSeason="";','seriesDetail=c; seriesData=null; seriesSeason=prefs.getString("series_season_"+seriesResumeKey(c),"");')
change('if(seriesDetail!=null){release();playing=false;showSeries();}','if(seriesDetail!=null){release();playing=false;seriesSeason=prefs.getString("series_season_"+seriesResumeKey(seriesDetail),seriesSeason);showSeries();}')
change('if(!seasons.contains(seriesSeason))seriesSeason=seasons.isEmpty()?"":seasons.get(0);','if(!seasons.contains(seriesSeason)){String last=prefs.getString("series_season_"+seriesResumeKey(c),"");seriesSeason=seasons.contains(last)?last:seasons.isEmpty()?"":seasons.get(0);}')
change('Button start=button("Play • S"+seriesSeason+":E"+(current==null||current.length()==0?"1":current.optJSONObject(0).optString("episode_num","1")),()->{JSONObject x=current==null?null:current.optJSONObject(0);if(x!=null)play(episodeChannel(c,x));});start.setEnabled(current!=null&&current.length()>0);actions.addView(start);',
'''int resumeIndex=0;String resumeId=prefs.getString(seriesResumeKey(c),"");
  if(current!=null)for(int i=0;i<current.length();i++){JSONObject x=current.optJSONObject(i);if(x!=null&&resumeId.equals(x.optString("id"))){resumeIndex=i;break;}}
  final JSONObject resumeEpisode=current==null?null:current.optJSONObject(resumeIndex);
  boolean hasProgress=resumeEpisode!=null&&prefs.getLong(resumeKey(episodeChannel(c,resumeEpisode)),0)>0;
  Button start=button((hasProgress?"Resume":"Play")+" • S"+seriesSeason+":E"+(resumeEpisode==null?"1":resumeEpisode.optString("episode_num",String.valueOf(resumeIndex+1))),()->{if(resumeEpisode!=null)play(episodeChannel(c,resumeEpisode));});start.setEnabled(resumeEpisode!=null);actions.addView(start);''')
# Prevent saves from a not-yet-started failed stream, mark real completion,
# and retain the next episode after the app's existing 40s auto-next behaviour.
change('void savePlaybackPosition(){if(!playing||player==null||fullChannel==null||"Live TV".equals(fullChannel.type)||!player.isCurrentMediaItemSeekable())return;long duration=player.getDuration(),pos=player.getCurrentPosition();if(duration<=0)return;long saved=(pos<5000||duration-pos<15000||player.getPlaybackState()==Player.STATE_ENDED)?0:pos;prefs.edit().putLong(resumeKey(fullChannel),saved).apply();}',
'''void savePlaybackPosition(){
  if(!playing||player==null||fullChannel==null||"Live TV".equals(fullChannel.type)||startedVodPlayer!=player)return;
  long duration=player.getDuration(),pos=player.getCurrentPosition();
  boolean ended=player.getPlaybackState()==Player.STATE_ENDED;
  if(!ended&&(!player.isCurrentMediaItemSeekable()||duration<=0))return;
  boolean finished=ended||(duration>0&&duration-pos<15000)||(seriesPlayback(fullChannel)&&nextEpisodeSwitching&&duration>0&&duration-pos<=40000);
  long saved=finished||pos<5000?0:pos;
  if(seriesPlayback(fullChannel))saveSeriesProgress(finished,saved);
  else{
   android.content.SharedPreferences.Editor e=prefs.edit().putLong(resumeKey(fullChannel),saved);
   if("Series".equals(fullChannel.type)){updateSeriesMembership(fullChannel,!finished,e);}
   e.apply();
  }
 }''')
change('}tickNextEpisode();overlayHandler.postDelayed(this,500);','}if(playing&&player!=null&&player.isPlaying()&&android.os.SystemClock.elapsedRealtime()-lastProgressSave>=10000){lastProgressSave=android.os.SystemClock.elapsedRealtime();savePlaybackPosition();}tickNextEpisode();overlayHandler.postDelayed(this,500);')
# Series cards should show a Continue watching badge via the parent record.
change('poster&&prefs.getLong(resumeKey(c),0)>0?','poster&&("Series".equals(c.type)&&c.url.isEmpty()?continuing(c):prefs.getLong(resumeKey(c),0)>0)?')
change('if(poster&&prefs.getLong(resumeKey(c),0)>0)row.addView','if(poster&&("Series".equals(c.type)&&c.url.isEmpty()?continuing(c):prefs.getLong(resumeKey(c),0)>0))row.addView')
# On preview expansion/collapse, do not depend on row Java identity.
change('int i=tvItems.indexOf(c);if(i<0)return;','int i=-1;for(int n=0;n<tvItems.size();n++)if(tvItems.get(n).url.equals(c.url)){i=n;break;}if(i<0)return;')
change('if(player!=null){player.release();player=null;}getWindow().getDecorView().setSystemUiVisibility(0);','if(player!=null){player.release();player=null;}startedVodPlayer=null;getWindow().getDecorView().setSystemUiVisibility(0);')
p.write_text(s)
j=p.parent/'IndexedCatalog.java'
t=j.read_text()
def db(a,b):
 global t
 assert t.count(a)==1,a
 t=t.replace(a,b,1)
db('final int sort,recent;','final int sort,recent;final List<String> playOrder;')
db('Set<String> hashes,int sort,int recent){account=a;kind=k;group=g;query=q;this.allowed=allowed;this.hashes=hashes;this.sort=sort;this.recent=recent;}','Set<String> hashes,int sort,int recent,List<String> order){account=a;kind=k;group=g;query=q;this.allowed=allowed;this.hashes=hashes;this.sort=sort;this.recent=recent;this.playOrder=new ArrayList<>(order);}')
db('private static String order(Filter f){if("Recently Added".equals(f.group)||f.sort==1)', '''private static String order(Filter f){
  if("Channels history".equals(f.group)){
   if(f.playOrder.isEmpty())return "ordinal";
   StringBuilder rank=new StringBuilder("CASE itemhash");int i=0;
   for(String hash:f.playOrder)if(hash.matches("[0-9a-f]{64}"))rank.append(" WHEN '").append(hash).append("' THEN ").append(i++);
   if(i==0)return "ordinal";
   return rank.append(" ELSE ").append(Integer.MAX_VALUE).append(" END,ordinal").toString();
  }
  if("Recently Added".equals(f.group)||f.sort==1)''')
# History queries do not use the recently-added subquery; itemhash is a valid ORDER BY column.
j.write_text(t)
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 85; versionName '85.0'" in t
g.write_text(t.replace("versionCode 85; versionName '85.0'","versionCode 86; versionName '86.0'"))
(root/'V86-NOTES.txt').write_text("Live TV preview stretches to fill frame. History now records successful playback newest-first, persisting per-playlist order; older entries retained in provider order until played. Continue watching records parent series, resumes saved season/episode and progress, advances to the next episode on completion and removes finished final series. Legacy series pointers are recovered when saved playlist loads. Existing permanent signing and fullscreen aspect control retained.\n")
