from pathlib import Path
import sys,re
root=Path(sys.argv[1])
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
def change(a,b):
    global s
    assert s.count(a)==1,a[:160]
    s=s.replace(a,b,1)
# TV series gets its own persistent header and virtualized episode list.
change('void showSeries(){\n  Channel c=seriesDetail;if(c==null)return;', 'void showSeries(){\n  Channel c=seriesDetail;if(c==null)return;if(isTelevision()&&seriesData!=null){showTvSeries(c);return;}')
change('seriesDetail=c; seriesData=null; seriesSeason=""; seriesCast=false;', 'seriesDetail=c; seriesData=null; seriesSeason=""; seriesCast=false;tvEpisodeIndex=0;tvEpisodeTop=0;tvEpisodeList=null;')
change('void leaveSeries(){seriesRequest++;','void leaveSeries(){tvEpisodeList=null;tvEpisodeIndex=0;tvEpisodeTop=0;seriesRequest++;')
# Restore the last episode focus on return from playback; season changes reset it.
# Make mobile episode rows visibly focusable as well.
change('row.setFocusable(true);row.setOnClickListener(v->play(ep));LinearLayout.LayoutParams lp=', 'row.setFocusable(true);row.setOnFocusChangeListener((v,f)->{tvRowColors(v,f);});row.setOnClickListener(v->play(ep));LinearLayout.LayoutParams lp=')
# Strengthen existing selection highlighting without adding new lines or boxes.
change('int focusAccent(){return new int[]{0xffd5ff43,0xfff5ff6b,0xff7bffff,0xff6dffcd,0xff79ffff,0xffffe35b}[themeIndex()];}', 'int focusAccent(){return new int[]{0xffffff00,0xffffff35,0xff79ffff,0xff65ffb2,0xff70ffff,0xffffed35}[themeIndex()];}')
change('int cardFocusAccent(int i){return new int[]{0xffaaff3f,0xffffdf46,0xffff83f5}[Math.max(0,Math.min(2,i))];}', 'int cardFocusAccent(int i){return new int[]{0xffbaff00,0xffffff00,0xffff84ff}[Math.max(0,Math.min(2,i))];}')
change('t.setShadowLayer(dp(focused?4:2),0,focused?0:1,focused?color:Color.BLACK);','t.getPaint().setFakeBoldText(focused);t.setShadowLayer(dp(focused?5:2),0,1,focused?0xff172037:Color.BLACK);t.invalidate();')
change('t.setShadowLayer(dp(focus?4:1),0,0,focus?focusAccent():Color.BLACK);','t.getPaint().setFakeBoldText(focus);t.setShadowLayer(dp(focus?4:1),0,1,Color.BLACK);t.invalidate();')
helpers=r'''
 ListView tvEpisodeList;
 int tvEpisodeIndex=0,tvEpisodeTop=0;
 TextView tvEpisodeStatus;
 void tvSeriesChooseSeason(ArrayList<String> seasons){
  if(seasons.isEmpty())return;
  String[] labels=new String[seasons.size()];
  for(int i=0;i<labels.length;i++)labels[i]="Season "+seasons.get(i);
  new AlertDialog.Builder(this).setTitle("Select season").setSingleChoiceItems(labels,seasons.indexOf(seriesSeason),(d,i)->{
   seriesSeason=seasons.get(i);seriesCast=false;tvEpisodeIndex=0;tvEpisodeTop=0;d.dismiss();showSeries();
  }).setNegativeButton("Cancel",null).show();
 }
 void tvSeriesInfo(Channel c,JSONObject info){
  String details="Directed by: "+info.optString("director","Not available")+"\nRelease date: "+info.optString("releaseDate",info.optString("release_date","Not available"))+"\nGenre: "+info.optString("genre","Not available")+"\n\n"+info.optString("plot","No storyline available");
  String trailer=info.optString("youtube_trailer","");
  AlertDialog.Builder dialog=new AlertDialog.Builder(this).setTitle(c.name).setMessage(details).setNegativeButton("Close",null).setNeutralButton(fav.contains(itemKey(c))?"Remove favourite":"Add favourite",(d,w)->{if(!fav.add(itemKey(c)))fav.remove(itemKey(c));prefs.edit().putStringSet("fav",new HashSet<>(fav)).apply();});
  if(!trailer.isEmpty()&&!trailer.equals("null"))dialog.setPositiveButton("Watch trailer",(d,w)->{try{String url=trailer.matches("[A-Za-z0-9_-]{11}")?"https://www.youtube.com/watch?v="+trailer:trailer;if(url.startsWith("https://")||url.startsWith("http://"))startActivity(new Intent(Intent.ACTION_VIEW,android.net.Uri.parse(url)));}catch(Exception e){Toast.makeText(this,"Trailer unavailable",Toast.LENGTH_SHORT).show();}});
  dialog.show();
 }
 void paintEpisodeFocus(ListView list){
  if(list==null||list!=tvEpisodeList)return;
  int selected=list.getSelectedItemPosition();
  for(int i=0;i<list.getChildCount();i++){
   View row=list.getChildAt(i);boolean focused=list.hasFocus()&&list.getFirstVisiblePosition()+i==selected;
   tvRowColors(row,focused);
   View play=row.findViewWithTag("episode_play");
   if(play instanceof ImageView)((ImageView)play).setColorFilter(focused?focusAccent():Color.WHITE);
  }
  if(tvEpisodeStatus!=null&&selected>=0&&list.hasFocus()){Object obj=list.getAdapter().getItem(selected);if(obj instanceof JSONObject){JSONObject x=(JSONObject)obj;tvEpisodeStatus.setText("Selected: S"+seriesSeason+" • E"+x.optString("episode_num",String.valueOf(selected+1)));tvEpisodeStatus.setTextColor(focusAccent());}}
 }
 void playTvEpisode(Channel series,JSONArray episodes,int position){
  JSONObject ep=episodes.optJSONObject(position);if(ep==null)return;
  tvEpisodeIndex=position;tvEpisodeTop=0;
  if(tvEpisodeList!=null){int child=position-tvEpisodeList.getFirstVisiblePosition();View v=tvEpisodeList.getChildAt(child);if(v!=null)tvEpisodeTop=v.getTop();}
  play(episodeChannel(series,ep));
 }
 void showTvSeries(Channel c){
  dashboard=false;settingsPage=false;list=null;tvEpisodeList=null;tvEpisodeStatus=null;
  root=column();root.setPadding(dp(10),dp(6),dp(10),dp(6));root.setBackground(new GradientDrawable(GradientDrawable.Orientation.TL_BR,new int[]{themeColor(0xff031424),themeColor(0xff092c4c),themeColor(0xff06162c)}));setContentView(root);
  JSONObject metadata=seriesData.optJSONObject("info");final JSONObject info=metadata==null?new JSONObject():metadata;
  JSONObject data=normalizedSeasons(seriesData.opt("episodes"));ArrayList<String> seasons=new ArrayList<>();Iterator<String> keys=data.keys();while(keys.hasNext())seasons.add(keys.next());Collections.sort(seasons,(a,b)->Integer.compare(Integer.parseInt(a),Integer.parseInt(b)));
  if(!seasons.contains(seriesSeason)){seriesSeason=seasons.isEmpty()?"":seasons.get(0);tvEpisodeIndex=0;tvEpisodeTop=0;}
  JSONArray selection=data.optJSONArray(seriesSeason);final JSONArray episodes=selection==null?new JSONArray():selection;
  LinearLayout header=new LinearLayout(this);header.setGravity(Gravity.CENTER_VERTICAL);addHudIcon(header,R.drawable.hud_back,"Back to series",()->leaveSeries());TextView title=text(c.name,20);title.setSingleLine(true);title.setEllipsize(android.text.TextUtils.TruncateAt.END);header.addView(title,new LinearLayout.LayoutParams(0,-2,1));root.addView(header,new LinearLayout.LayoutParams(-1,dp(48)));
  LinearLayout toolbar=new LinearLayout(this);toolbar.setGravity(Gravity.CENTER_VERTICAL);root.addView(toolbar,new LinearLayout.LayoutParams(-1,dp(55)));
  Button seasonButton=button(seasons.isEmpty()?"No seasons":"Season "+seriesSeason+" ▾",()->tvSeriesChooseSeason(seasons));seasonButton.setEnabled(!seasons.isEmpty());toolbar.addView(seasonButton,new LinearLayout.LayoutParams(0,-1,1.2f));
  Button episodesButton=button("Episodes ("+episodes.length()+")",()->{seriesCast=false;showSeries();});toolbar.addView(episodesButton,new LinearLayout.LayoutParams(0,-1,1.2f));
  toolbar.addView(button("Cast",()->{seriesCast=true;showSeries();}),new LinearLayout.LayoutParams(0,-1,.8f));
  toolbar.addView(button("Details",()->tvSeriesInfo(c,info)),new LinearLayout.LayoutParams(0,-1,.8f));
  tvEpisodeStatus=text("Season "+seriesSeason+" • "+episodes.length()+" episodes",12);tvEpisodeStatus.setPadding(dp(8),dp(3),dp(8),dp(3));root.addView(tvEpisodeStatus);
  if(seriesCast){ScrollView sc=new ScrollView(this);sc.addView(text(info.optString("cast","Cast information unavailable"),16));root.addView(sc,new LinearLayout.LayoutParams(-1,0,1));seasonButton.requestFocus();return;}
  if(episodes.length()==0){root.addView(text("No episodes available for this season",15));seasonButton.requestFocus();return;}
  final ListView episodeList=new ListView(this);tvEpisodeList=episodeList;episodeList.setId(View.generateViewId());episodeList.setFocusable(true);episodeList.setItemsCanFocus(false);episodeList.setChoiceMode(ListView.CHOICE_MODE_SINGLE);episodeList.setSelector(new android.graphics.drawable.ColorDrawable(Color.TRANSPARENT));episodeList.setDivider(new android.graphics.drawable.ColorDrawable(themeColor(0xff24465c)));episodeList.setDividerHeight(dp(1));root.addView(episodeList,new LinearLayout.LayoutParams(-1,0,1));
  BaseAdapter adapter=new BaseAdapter(){
   public int getCount(){return episodes.length();}public Object getItem(int pos){return episodes.optJSONObject(pos);}public long getItemId(int pos){return pos;}
   public View getView(int pos,View old,android.view.ViewGroup parent){
    JSONObject x=episodes.optJSONObject(pos);if(x==null)return text("Episode unavailable",14);
    JSONObject meta=x.optJSONObject("info");if(meta==null)meta=new JSONObject();
    Channel ep=episodeChannel(c,x);LinearLayout row=new LinearLayout(MainActivity.this);row.setGravity(Gravity.CENTER_VERTICAL);row.setPadding(dp(9),dp(5),dp(9),dp(5));row.setLayoutParams(new AbsListView.LayoutParams(-1,dp(83)));row.setBackgroundColor(Color.TRANSPARENT);
    ImageView thumb=new ImageView(MainActivity.this);thumb.setScaleType(ImageView.ScaleType.FIT_CENTER);thumb.setImageResource(R.drawable.app_icon);row.addView(thumb,new LinearLayout.LayoutParams(dp(73),dp(71)));logo(thumb,meta.optString("movie_image",c.logo));
    LinearLayout words=column();words.setGravity(Gravity.CENTER_VERTICAL);words.setPadding(dp(8),0,dp(6),0);row.addView(words,new LinearLayout.LayoutParams(0,-1,1));
    TextView name=text("S"+seriesSeason+" • E"+x.optString("episode_num",String.valueOf(pos+1))+"  "+ep.name,15);name.setMaxLines(2);name.setEllipsize(android.text.TextUtils.TruncateAt.END);words.addView(name);
    long saved=prefs.getLong(resumeKey(ep),0);String sub=meta.optString("duration","");if(saved>0)sub+="  •  Resume at "+String.format(Locale.ROOT,"%d:%02d",saved/60000,(saved/1000)%60);TextView secondary=text(sub,12);words.addView(secondary);
    ImageView play=new ImageView(MainActivity.this);play.setImageResource(R.drawable.hud_play);play.setTag("episode_play");play.setContentDescription(saved>0?"Resume episode":"Play episode");row.addView(play,new LinearLayout.LayoutParams(dp(30),dp(30)));
    boolean selected=episodeList.hasFocus()&&pos==episodeList.getSelectedItemPosition();tvRowColors(row,selected);play.setColorFilter(selected?focusAccent():Color.WHITE);return row;
   }
  };
  episodeList.setAdapter(adapter);
  episodeList.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener(){public void onItemSelected(AdapterView<?> p,View v,int pos,long id){tvEpisodeIndex=pos;episodeList.post(()->paintEpisodeFocus(episodeList));}public void onNothingSelected(AdapterView<?> p){paintEpisodeFocus(episodeList);}});
  episodeList.setOnFocusChangeListener((v,f)->episodeList.post(()->paintEpisodeFocus(episodeList)));
  episodeList.setOnItemClickListener((p,v,pos,id)->playTvEpisode(c,episodes,pos));
  seasonButton.setId(View.generateViewId());episodesButton.setId(View.generateViewId());episodeList.setNextFocusUpId(seasonButton.getId());seasonButton.setNextFocusDownId(episodeList.getId());episodesButton.setNextFocusDownId(episodeList.getId());
  TextView hint=text("↑ / ↓ Select episode   •   OK Play   •   Season selector above",11);hint.setPadding(dp(6),dp(3),dp(6),dp(2));root.addView(hint);
  final int initial=Math.max(0,Math.min(tvEpisodeIndex,episodes.length()-1)),offset=tvEpisodeTop;
  episodeList.requestFocus();episodeList.setSelectionFromTop(initial,Math.max(0,offset));episodeList.post(()->paintEpisodeFocus(episodeList));
 }
'''
change(' String installedVersionLabel(){',helpers+'\n String installedVersionLabel(){')
p.write_text(s)
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 66; versionName '66.0'" in t;g.write_text(t.replace("versionCode 66; versionName '66.0'","versionCode 67; versionName '67.0'"))
(root/'V67-NOTES.txt').write_text('Android TV series: persistent season selector, selected-season episode count, single focus target per episode, neon text and play icon focus, selected episode status, previous episode focus on return, cast and details/trailer/favourite controls retained. Global color-only focus contrast strengthened. No new underline or filled focus background. Physical remote testing required.\n')
