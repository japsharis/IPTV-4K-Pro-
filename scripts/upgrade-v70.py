from pathlib import Path
import sys,re
root=Path(sys.argv[1])
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
def change(a,b):
 global s
 assert s.count(a)==1,a[:150]
 s=s.replace(a,b,1)
# Movies open a detail page before play, including from search/favourites.
change('else if(tab.equals("Live TV")&&preview!=null)selectPreview(c);else play(c);','else if(tab.equals("Live TV")&&preview!=null)selectPreview(c);else if("Movies".equals(c.type))openMovie(c,v);else play(c);')
# Tag only rendered movie cards, preserving their actual poster and focus.
change('row.setOnClickListener(v->{if(c.type.equals("Series")&&c.url.isEmpty())episodes(c);','if("Movies".equals(c.type))row.setTag(movieCardTag(c));row.setOnClickListener(v->{if(c.type.equals("Series")&&c.url.isEmpty())episodes(c);')
change('void returnFromPlayer(){if(seriesDetail!=null)', 'void returnFromPlayer(){if(movieDetail!=null){returnToMovieCategory();return;}if(seriesDetail!=null)')
change('else if(playing)returnFromPlayer();else if(seriesDetail!=null)', 'else if(playing)returnFromPlayer();else if(movieDetail!=null)returnToMovieCategory();else if(seriesDetail!=null)')
change('if(seriesDetail!=null)showSeries();else buildLibrary();','if(movieDetail!=null)showMovieDetails();else if(seriesDetail!=null)showSeries();else buildLibrary();')
change('void dashboard(){stopDashboardAnimation();','void dashboard(){clearMovieNavigation();stopDashboardAnimation();')
# Keep library rendering from touching a detached movie browser while details
# are visible (including pending search and rotation callbacks).
change('void render(){if(tvMode())','void render(){if(movieDetail!=null&&!playing)return;if(tvMode())')
# Build detail UI natively; do not embed reference screenshot or invented data.
helpers=r'''
 Channel movieDetail;
 JSONObject movieInfo;
 int movieDetailGeneration=0;
 boolean movieMetadataLoading=false,movieMetadataFailed=false;
 String movieReturnTab,movieReturnGroup,movieReturnQuery,movieReturnCategoryQuery,movieReturnTag;
 int movieReturnShown,movieReturnSort,movieReturnScroll,movieReturnCategoryScroll;
 boolean movieReturnGrid,movieReturnHideNames;
 String movieCardTag(Channel c){return "movie-card:"+itemKey(c);}
 void clearMovieNavigation(){movieDetailGeneration++;movieDetail=null;movieInfo=null;movieMetadataLoading=false;movieMetadataFailed=false;movieReturnTag=null;}
 void openMovie(Channel c,View card){if(locked(c)){verifyPin(()->openMovieAllowed(c,card));return;}openMovieAllowed(c,card);}
 void openMovieAllowed(Channel c,View card){
  if(c==null||loading)return;
  movieReturnTab=tab;movieReturnGroup=chosenGroup;movieReturnQuery=query;movieReturnCategoryQuery=categoryQuery;movieReturnShown=shown;movieReturnSort=sortMode;movieReturnGrid=gridMode;movieReturnHideNames=hideNames;movieReturnTag=movieCardTag(c);
  movieReturnScroll=channelScroll==null?0:channelScroll.getScrollY();movieReturnCategoryScroll=categoryList!=null&&categoryList.getParent() instanceof ScrollView?((ScrollView)categoryList.getParent()).getScrollY():0;
  searchHandler.removeCallbacks(searchRender);rotationHandler.removeCallbacks(rotationRebuild);
  release();playing=false;movieDetail=c;movieInfo=null;movieMetadataFailed=false;
  requestMovieDetails();
 }
 void requestMovieDetails(){
  final Channel c=movieDetail;if(c==null)return;
  final int request=++movieDetailGeneration;
  movieMetadataFailed=false;
  movieMetadataLoading=active!=null&&active.optInt("kind")==1&&base!=null&&!base.isEmpty()&&c.id!=null&&!c.id.isEmpty()&&!"null".equals(c.id);
  showMovieDetails();
  if(!movieMetadataLoading)return;
  final String endpoint=api("get_vod_info")+"&vod_id="+enc(c.id);
  worker.execute(()->{JSONObject result=null;try{String raw=tvGuideRead(endpoint);result=new JSONObject(raw);}catch(Exception ignored){}
   final JSONObject loaded=result;runOnUiThread(()->{if(isFinishing()||isDestroyed()||movieDetail!=c||request!=movieDetailGeneration)return;movieMetadataLoading=false;movieMetadataFailed=loaded==null;movieInfo=loaded;if(!playing)showMovieDetails();});});
 }
 String movieValue(JSONObject info,JSONObject data,String... keys){for(String key:keys){String value=info.optString(key,"");if(value.isEmpty()||value.equals("null"))value=data.optString(key,"");if(!value.isEmpty()&&!value.equals("null"))return value;}return "";}
 String movieDuration(JSONObject info,JSONObject data){String value=movieValue(info,data,"duration");long sec=info.optLong("duration_secs",data.optLong("duration_secs",0));if(sec>0)return String.format(Locale.ROOT,"%dh %02dm",sec/3600,(sec%3600)/60);return value;}
 void movieMeta(LinearLayout panel,String key,String value){if(!value.isEmpty())seriesMetaLine(panel,key,value);}
 String movieBackdrop(JSONObject info){Object value=info.opt("backdrop_path");if(value instanceof JSONArray)return ((JSONArray)value).optString(0,"");return value instanceof String?(String)value:"";}
 void showMovieDetails(){
  final Channel c=movieDetail;if(c==null||playing)return;
  dashboard=false;settingsPage=false;
  JSONObject x=movieInfo==null?null:movieInfo.optJSONObject("info");final JSONObject info=x==null?new JSONObject():x;
  JSONObject m=movieInfo==null?null:movieInfo.optJSONObject("movie_data");final JSONObject data=m==null?new JSONObject():m;
  boolean wide=landscape()||isTelevision();
  FrameLayout screen=new FrameLayout(this);screen.setBackground(new GradientDrawable(GradientDrawable.Orientation.TL_BR,new int[]{themeColor(0xff031424),themeColor(0xff092c4c),themeColor(0xff06162c)}));
  String backdrop=movieBackdrop(info);if(backdrop.startsWith("https://")||backdrop.startsWith("http://")){ImageView bg=new ImageView(this);bg.setScaleType(ImageView.ScaleType.CENTER_CROP);bg.setAlpha(.27f);screen.addView(bg,new FrameLayout.LayoutParams(-1,-1));logo(bg,backdrop);}
  root=column();root.setPadding(dp(12),dp(8),dp(12),dp(8));screen.addView(root,new FrameLayout.LayoutParams(-1,-1));setContentView(screen);
  LinearLayout header=new LinearLayout(this);header.setGravity(Gravity.CENTER_VERTICAL);addHudIcon(header,R.drawable.hud_back,"Back to movie category",()->returnToMovieCategory());TextView brand=text("IPTV 4K PRO",12);brand.setTextColor(themeColor(0xff62ecff));brand.setPadding(dp(4),0,dp(10),0);header.addView(brand);
  TextView title=text(c.name,wide?19:16);title.setTypeface(null,android.graphics.Typeface.BOLD);title.setMaxLines(2);title.setEllipsize(android.text.TextUtils.TruncateAt.END);header.addView(title,new LinearLayout.LayoutParams(0,-2,1));
  Button favButton=button(fav.contains(itemKey(c))?"♥":"♡",()->{if(!fav.add(itemKey(c)))fav.remove(itemKey(c));prefs.edit().putStringSet("fav",new HashSet<>(fav)).apply();showMovieDetails();});favButton.setContentDescription("Toggle movie favourite");header.addView(favButton,new LinearLayout.LayoutParams(dp(48),dp(42)));root.addView(header);
  ScrollView scroll=new ScrollView(this);scroll.setFillViewport(true);LinearLayout content=column();content.setPadding(dp(3),dp(5),dp(3),dp(8));scroll.addView(content);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
  LinearLayout hero=new LinearLayout(this);hero.setOrientation(wide?LinearLayout.HORIZONTAL:LinearLayout.VERTICAL);hero.setGravity(Gravity.TOP);content.addView(hero,new LinearLayout.LayoutParams(-1,-2));
  LinearLayout posterColumn=column();posterColumn.setGravity(Gravity.CENTER_HORIZONTAL);hero.addView(posterColumn,wide?new LinearLayout.LayoutParams(dp(145),-2):new LinearLayout.LayoutParams(-1,-2));
  FrameLayout poster=new FrameLayout(this);poster.setBackground(tvBorder(themeColor(0xff12263c),themeColor(0xff41657e),1));posterColumn.addView(poster,new LinearLayout.LayoutParams(dp(wide?132:156),dp(wide?198:234)));
  TextView noImage=text("No image\nAvailable",12);noImage.setGravity(Gravity.CENTER);poster.addView(noImage,new FrameLayout.LayoutParams(-1,-1));ImageView art=new ImageView(this);art.setScaleType(ImageView.ScaleType.FIT_CENTER);poster.addView(art,new FrameLayout.LayoutParams(-1,-1));String cover=movieValue(info,data,"movie_image","cover_big","cover","stream_icon");if(cover.isEmpty())cover=c.logo;if(cover!=null&&!cover.isEmpty())logo(art,cover);
  double rating=info.optDouble("rating_5based",-1);if(rating<0){double raw=info.optDouble("rating",-1);if(raw>=0&&raw<=10)rating=raw/2;}if(rating>=0&&rating<=5){TextView stars=text(String.format(Locale.ROOT,"★ %.1f / 5",rating),14);stars.setTextColor(0xffffd34e);posterColumn.addView(stars);}
  LinearLayout details=column();details.setPadding(dp(wide?16:4),dp(4),dp(4),dp(4));hero.addView(details,wide?new LinearLayout.LayoutParams(0,-2,1):new LinearLayout.LayoutParams(-1,-2));
  movieMeta(details,"Directed by",movieValue(info,data,"director"));movieMeta(details,"Release date",movieValue(info,data,"releasedate","releaseDate","release_date"));movieMeta(details,"Duration",movieDuration(info,data));movieMeta(details,"Genre",movieValue(info,data,"genre"));movieMeta(details,"Cast",movieValue(info,data,"cast","actors"));
  if(movieMetadataLoading)details.addView(text("Loading movie information…",13));else if(movieMetadataFailed)details.addView(button("Retry movie information",()->requestMovieDetails()));else if(movieInfo==null||info.length()==0)details.addView(text("Movie information not supplied by provider",13));
  LinearLayout actions=new LinearLayout(this);actions.setGravity(Gravity.CENTER_VERTICAL);details.addView(actions,new LinearLayout.LayoutParams(-1,-2));long resume=prefs.getLong(resumeKey(c),0);Button start=button(resume>0?"▶ Resume":"▶ Play",()->play(c));actions.addView(start,new LinearLayout.LayoutParams(0,dp(48),1));
  if(resume>0)actions.addView(button("Start over",()->{prefs.edit().remove(resumeKey(c)).apply();play(c);}),new LinearLayout.LayoutParams(0,dp(48),1));
  String trailer=movieValue(info,data,"youtube_trailer");if(!trailer.isEmpty())details.addView(button("Watch Trailer",()->seriesTrailer(info)));
  details.addView(button("Download",()->saveStream(c)));
  String plot=movieValue(info,data,"plot","description");if(!plot.isEmpty()){TextView heading=text("Overview",16);heading.setTextColor(themeColor(0xff91dcfa));heading.setPadding(dp(4),dp(9),dp(4),dp(3));content.addView(heading);TextView synopsis=text(plot,wide?14:15);synopsis.setPadding(dp(4),dp(2),dp(4),dp(6));content.addView(synopsis);}
  if(isTelevision())start.requestFocus();
 }
 void returnToMovieCategory(){
  if(movieDetail==null)return;
  release();playing=false;
  String tag=movieReturnTag;int scroll=movieReturnScroll,categoryScroll=movieReturnCategoryScroll;
  tab=movieReturnTab;chosenGroup=movieReturnGroup;query=movieReturnQuery;categoryQuery=movieReturnCategoryQuery;shown=movieReturnShown;sortMode=movieReturnSort;gridMode=movieReturnGrid;hideNames=movieReturnHideNames;
  clearMovieNavigation();settingsPage=false;buildLibrary();
  final ScrollView target=channelScroll;final LinearLayout cards=list;final LinearLayout categories=categoryList;
  if(target!=null)target.post(()->{if(channelScroll!=target||movieDetail!=null||playing||dashboard)return;if(isTelevision()&&cards!=null&&tag!=null){View selected=cards.findViewWithTag(tag);if(selected!=null)selected.requestFocus();}target.scrollTo(0,scroll);if(categories!=null&&categories.getParent() instanceof ScrollView)((ScrollView)categories.getParent()).scrollTo(0,categoryScroll);});
 }
'''
change(' String installedVersionLabel(){',helpers+'\n String installedVersionLabel(){')
p.write_text(s)
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 69; versionName '69.0'" in t;g.write_text(t.replace("versionCode 69; versionName '69.0'","versionCode 70; versionName '70.0'"))
(root/'V70-NOTES.txt').write_text('Movie selection opens provider-backed detail screen before playback, with poster/backdrop, director/date/duration/genre/cast/plot/rating when supplied, Play/Resume, Start over, favourite and download. Back from player or movie details restores original category, query, sort, grid/list, loaded count, scroll and TV movie focus. M3U movies show available playlist name/poster without invented metadata. Existing TV first-Back HUD hide retained. Physical testing required.\n')
