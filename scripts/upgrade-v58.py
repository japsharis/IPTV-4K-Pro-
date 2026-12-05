from pathlib import Path
import sys,re
root=Path(sys.argv[1])
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
def replace(a,b):
    global s
    assert s.count(a)==1,a[:130]
    s=s.replace(a,b,1)
def method(name,body):
    global s
    s,n=re.subn(r'(?m)^ void '+name+r'\([^\n]*\n',lambda m:body+'\n',s)
    assert n==1,name
replace(' void buildLibrary(){',' void buildLibrary(){if(isTelevision()&&"Live TV".equals(tab)){tvLibrary();return;}tvCategoryView=null;tvChannelView=null;')
replace(' void refreshGroups(){',' void refreshGroups(){if(tvMode()){tvGroups();return;}')
replace(' void render(){',' void render(){if(tvMode()){tvRows();return;}')
# Keep the TV browser view and its scroll position when returning from full screen.
method('collapsePreview',''' void collapsePreview(){if(!expanded)return;expanded=false;PlayerView target=preview;PlayerView source=view;clearOverlay();if(player!=null&&target!=null)PlayerView.switchTargetView(player,source,target);if(tvMode()){setContentView(root);tvFocusChannel(selectedPreview);tvGuideRequest(selectedPreview);}else buildLibrary();getWindow().getDecorView().setSystemUiVisibility(0);}''')
replace(' void expandPreview(){if(player==null||preview==null||expanded)return;',' void expandPreview(){if(player==null||preview==null||expanded)return;if(tvMode())tvRememberFocus();')
# Preserve the existing HTTP fallback, VPN and parental checks.
method('previewAllowed',''' void previewAllowed(Channel c){previewAllowed(c,false);}
 void previewAllowed(Channel c,boolean full){if(selectedPreview==c&&player!=null&&player.getPlaybackState()!=Player.STATE_IDLE){if(!expanded)expandPreview();return;}vpn.beforePlayback(()->{if(preview==null||dashboard||settingsPage)return;if(expanded)collapsePreview();release();selectedPreview=c;retried=false;previewTitle.setText(c.name+" • Connecting…");recent.add(c.url);prefs.edit().putStringSet("recent",new HashSet<>(recent)).apply();if(tvMode()){tvChannelAdapter.notifyDataSetChanged();tvGuideRequest(c);}else render();player=createPlayer();preview.setPlayer(player);player.addListener(new Player.Listener(){public void onPlaybackStateChanged(int state){if(selectedPreview==c&&previewTitle!=null){if(state==Player.STATE_READY)previewTitle.setText(c.name+" • LIVE");else if(state==Player.STATE_BUFFERING)previewTitle.setText(c.name+" • Buffering…");}}public void onPlayerError(PlaybackException e){if(selectedPreview!=c)return;if(retryLive(c,e,player))return;Throwable cause=e.getCause();while(cause!=null&&!(cause instanceof androidx.media3.datasource.HttpDataSource.InvalidResponseCodeException))cause=cause.getCause();previewTitle.setText(cause instanceof androidx.media3.datasource.HttpDataSource.InvalidResponseCodeException?"Server HTTP "+((androidx.media3.datasource.HttpDataSource.InvalidResponseCodeException)cause).responseCode:"Playback: "+e.getErrorCodeName());}});player.setMediaItem(MediaItem.fromUri(c.url));player.prepare();player.play();if(full&&tvMode())expandPreview();});}''')
# scope channel switching to the chosen category on TV; keep mobile behavior.
method('stepChannel',''' void stepChannel(int delta){if(fullChannel==null||!"Live TV".equals(tab))return;ArrayList<Channel> live=new ArrayList<>();if(tvMode()&&expanded)live.addAll(tvItems);else for(Channel c:channels)if(c.type.equals(fullChannel.type))live.add(c);if(live.isEmpty())return;int pos=0;for(int i=0;i<live.size();i++)if(live.get(i).url.equals(fullChannel.url))pos=i;Channel next=live.get((pos+delta+live.size())%live.size());if(tvMode()&&expanded)tvSelect(next,true);else play(next);}''')
replace('new AlertDialog.Builder(this).setTitle("Channels").setItems(names,(d,i)->play(live.get(i)))','new AlertDialog.Builder(this).setTitle("Channels").setItems(names,(d,i)->{if(tvMode()&&expanded)tvSelect(live.get(i),true);else play(live.get(i));})')
replace(' void dashboard(){release();',' void dashboard(){tvCategoryView=null;tvChannelView=null;tvGuideGeneration++;release();')
replace(' void home(){if(loading){syncBusy();return;}',' void home(){if(loading){syncBusy();return;}tvCategoryView=null;tvChannelView=null;tvGuideGeneration++;')
replace('if(appUpdater!=null)appUpdater.close();super.onDestroy();','tvGuideWorker.shutdownNow();if(appUpdater!=null)appUpdater.close();super.onDestroy();')
code=r'''
 ListView tvCategoryView,tvChannelView;
 BaseAdapter tvCategoryAdapter,tvChannelAdapter;
 final ArrayList<String> tvGroupNames=new ArrayList<>(),tvGroupLabels=new ArrayList<>();
 final ArrayList<Channel> tvItems=new ArrayList<>();
 EditText tvCategorySearch;
 int tvSavedRow=0,tvSavedTop=0,tvGuideGeneration=0;
 final ExecutorService tvGuideWorker=Executors.newSingleThreadExecutor();
 boolean tvMode(){return tvCategoryView!=null&&tvChannelView!=null&&isTelevision()&&"Live TV".equals(tab)&&!dashboard&&!settingsPage;}
 GradientDrawable tvBorder(int fill,int border,int width){GradientDrawable d=new GradientDrawable();d.setColor(fill);d.setCornerRadius(dp(5));d.setStroke(dp(width),border);return d;}
 void tvListStyle(ListView v){v.setBackground(tvBorder(0xff061b31,0xff194969,1));v.setDivider(new android.graphics.drawable.ColorDrawable(0xff18374e));v.setDividerHeight(dp(1));v.setItemsCanFocus(false);v.setChoiceMode(ListView.CHOICE_MODE_SINGLE);android.graphics.drawable.StateListDrawable st=new android.graphics.drawable.StateListDrawable();st.addState(new int[]{android.R.attr.state_focused},tvBorder(0xff087f9d,0xff65f8ff,2));st.addState(new int[]{android.R.attr.state_pressed},tvBorder(0xff087f9d,0xff65f8ff,2));st.addState(new int[]{},tvBorder(0xff0c435b,0xff247994,1));v.setSelector(st);v.setDrawSelectorOnTop(false);v.setFocusable(true);}
 TextView tvLabel(String label,int size){TextView t=text(label,size);t.setPadding(dp(7),dp(3),dp(7),dp(3));t.setGravity(Gravity.CENTER_VERTICAL);return t;}
 LinearLayout tvPanel(){LinearLayout p=column();p.setPadding(dp(4),0,dp(4),0);return p;}
 void tvWatch(EditText e,Runnable changed){e.addTextChangedListener(new TextWatcher(){public void beforeTextChanged(CharSequence s,int start,int count,int after){}public void onTextChanged(CharSequence s,int start,int before,int count){changed.run();}public void afterTextChanged(Editable e){}});}
 void tvLibrary(){
  dashboard=false;settingsPage=false;
  PlayerView old=preview;
  root=column();root.setPadding(dp(10),dp(5),dp(10),dp(6));
  root.setBackground(new GradientDrawable(GradientDrawable.Orientation.TL_BR,new int[]{0xff031424,0xff092c4c,0xff06162c}));
  setContentView(root);
  LinearLayout header=new LinearLayout(this);header.setGravity(Gravity.CENTER_VERTICAL);
  addHudIcon(header,R.drawable.hud_back,"Back to home",()->dashboard());
  TextView title=tvLabel("IPTV 4K PRO  |  LIVE TV",16);title.setTypeface(null,android.graphics.Typeface.BOLD);title.setTextColor(0xff91efff);header.addView(title,new LinearLayout.LayoutParams(0,-2,1));
  TextClock clock=new TextClock(this);clock.setFormat12Hour("hh:mm a  •  MMM dd, yyyy");clock.setFormat24Hour("HH:mm  •  MMM dd, yyyy");clock.setTextColor(0xffd2f2ff);clock.setTextSize(12);header.addView(clock,new LinearLayout.LayoutParams(-2,-2));
  addHudIcon(header,R.drawable.tv_search,"Search channels",()->{if(search!=null)search.requestFocus();});
  addHudIcon(header,R.drawable.hud_settings,"Live TV settings",()->libraryOptions());
  root.addView(header,new LinearLayout.LayoutParams(-1,dp(54)));
  LinearLayout body=new LinearLayout(this);root.addView(body,new LinearLayout.LayoutParams(-1,0,1));
  LinearLayout left=tvPanel(),middle=tvPanel(),right=tvPanel();
  body.addView(left,new LinearLayout.LayoutParams(0,-1,28));body.addView(middle,new LinearLayout.LayoutParams(0,-1,34));body.addView(right,new LinearLayout.LayoutParams(0,-1,38));
  tvCategorySearch=new EditText(this);tvCategorySearch.setSingleLine(true);tvCategorySearch.setTextSize(12);tvCategorySearch.setHint("Search categories");tvCategorySearch.setText(categoryQuery);left.addView(tvCategorySearch,new LinearLayout.LayoutParams(-1,dp(38)));
  search=new EditText(this);search.setSingleLine(true);search.setTextSize(12);search.setHint("Search Live TV");search.setText(query);middle.addView(search,new LinearLayout.LayoutParams(-1,dp(38)));
  tvCategoryView=new ListView(this);tvChannelView=new ListView(this);tvCategoryView.setId(View.generateViewId());tvChannelView.setId(View.generateViewId());tvListStyle(tvCategoryView);tvListStyle(tvChannelView);
  categoryList=null;groups=null;list=null;channelScroll=null;
  left.addView(tvCategoryView,new LinearLayout.LayoutParams(-1,0,1));middle.addView(tvChannelView,new LinearLayout.LayoutParams(-1,0,1));
  previewHost=column();previewHost.setBackground(tvBorder(0xff020a13,0xff28799d,1));right.addView(previewHost,new LinearLayout.LayoutParams(-1,0,54));
  preview=new PlayerView(this);preview.setId(View.generateViewId());preview.setUseController(false);preview.setFocusable(true);preview.setClickable(true);preview.setContentDescription("Live preview. Press OK for full screen");preview.setOnClickListener(v->{if(player!=null&&selectedPreview!=null)expandPreview();else if(!tvItems.isEmpty()){int index=tvChannelView.getSelectedItemPosition();tvSelect(tvItems.get(Math.max(0,Math.min(tvItems.size()-1,index))),false);}});preview.setOnFocusChangeListener((v,f)->previewHost.setBackground(tvBorder(0xff020a13,f?0xff66ffff:0xff28799d,f?3:1)));
  previewHost.addView(preview,new LinearLayout.LayoutParams(-1,0,1));
  previewTitle=tvLabel(selectedPreview==null?"Select a channel • Press OK to play":selectedPreview.name,13);previewTitle.setMaxLines(2);previewHost.addView(previewTitle,new LinearLayout.LayoutParams(-1,-2));
  if(player!=null)PlayerView.switchTargetView(player,old,preview);
  TextView guideHeader=tvLabel("TV GUIDE",13);guideHeader.setTextColor(0xff72e8ff);guideHeader.setTypeface(null,android.graphics.Typeface.BOLD);right.addView(guideHeader);
  guideInfo=tvLabel("Programme details appear when a channel is selected",12);guideInfo.setGravity(Gravity.TOP);ScrollView gs=new ScrollView(this);gs.addView(guideInfo);right.addView(gs,new LinearLayout.LayoutParams(-1,0,46));
  TextView help=tvLabel("OK: Play / Full screen   •   Hold OK: Options   •   Back: Home",11);help.setTextColor(0xffa2c6dc);root.addView(help);
  tvCategoryView.setNextFocusRightId(tvChannelView.getId());tvChannelView.setNextFocusLeftId(tvCategoryView.getId());tvChannelView.setNextFocusRightId(preview.getId());preview.setNextFocusLeftId(tvChannelView.getId());
  tvCategoryAdapter=new BaseAdapter(){
   public int getCount(){return tvGroupNames.size();}public Object getItem(int p){return tvGroupNames.get(p);}public long getItemId(int p){return p;}
   public View getView(int position,View unused,android.view.ViewGroup parent){TextView t=tvLabel(tvGroupLabels.get(position),12);t.setSingleLine(true);t.setEllipsize(android.text.TextUtils.TruncateAt.END);t.setLayoutParams(new AbsListView.LayoutParams(-1,dp(38)));if(tvGroupNames.get(position).equals(chosenGroup)){t.setBackground(tvBorder(0x5521b9d5,0xff2599b8,1));t.setTextColor(0xffeaffff);}return t;}
  };
  tvChannelAdapter=new BaseAdapter(){
   public int getCount(){return tvItems.size();}public Object getItem(int p){return tvItems.get(p);}public long getItemId(int p){return p;}
   public View getView(int position,View unused,android.view.ViewGroup parent){Channel c=tvItems.get(position);LinearLayout row=new LinearLayout(MainActivity.this);row.setGravity(Gravity.CENTER_VERTICAL);row.setPadding(dp(4),dp(2),dp(3),dp(2));row.setLayoutParams(new AbsListView.LayoutParams(-1,dp(45)));if(c==selectedPreview)row.setBackground(tvBorder(0x5521b9d5,0xff2599b8,1));TextView number=tvLabel(String.valueOf(position+1),10);number.setTextColor(0xffa0c9de);row.addView(number,new LinearLayout.LayoutParams(dp(32),-1));ImageView icon=new ImageView(MainActivity.this);icon.setScaleType(ImageView.ScaleType.FIT_CENTER);icon.setImageResource(R.drawable.neon_tv);row.addView(icon,new LinearLayout.LayoutParams(dp(37),dp(35)));logo(icon,c.logo);TextView name=tvLabel(c.name+(fav.contains(itemKey(c))?"  ★":""),12);name.setMaxLines(2);name.setEllipsize(android.text.TextUtils.TruncateAt.END);row.addView(name,new LinearLayout.LayoutParams(0,-1,1));return row;}
  };
  tvCategoryView.setAdapter(tvCategoryAdapter);tvChannelView.setAdapter(tvChannelAdapter);
  tvCategoryView.setOnItemClickListener((parent,v,pos,id)->{chosenGroup=tvGroupNames.get(pos);tvCategoryAdapter.notifyDataSetChanged();tvRows();if(!tvItems.isEmpty()){tvChannelView.requestFocus();tvChannelView.setSelection(0);}});
  tvChannelView.setOnItemClickListener((parent,v,pos,id)->{if(pos>=0&&pos<tvItems.size())tvSelect(tvItems.get(pos),false);});
  tvChannelView.setOnItemLongClickListener((parent,v,pos,id)->{if(pos<0||pos>=tvItems.size())return true;Channel c=tvItems.get(pos);new AlertDialog.Builder(this).setTitle(c.name).setItems(new String[]{fav.contains(itemKey(c))?"Remove favourite":"Add favourite","TV guide","Full screen"},(d,i)->{if(i==0){if(!fav.add(itemKey(c)))fav.remove(itemKey(c));prefs.edit().putStringSet("fav",new HashSet<>(fav)).apply();tvGroups();tvRows();}else if(i==1){if(locked(c))verifyPin(()->epg(c));else epg(c);}else tvSelect(c,true);}).show();return true;});
  tvWatch(tvCategorySearch,()->{categoryQuery=tvCategorySearch.getText().toString();tvGroups();});
  tvWatch(search,()->{query=search.getText().toString();searchHandler.removeCallbacks(searchRender);searchHandler.postDelayed(searchRender,200);});
  tvGroups();tvRows();
  if(selectedPreview!=null){tvFocusChannel(selectedPreview);tvGuideRequest(selectedPreview);}else tvCategoryView.requestFocus();
 }
 void tvGroups(){if(!tvMode())return;updateRecentAdded();TreeMap<String,Integer> counts=new TreeMap<>();int total=0,f=0,h=0;for(Channel c:channels)if("Live TV".equals(c.type)){total++;if(fav.contains(itemKey(c)))f++;if(recent.contains(itemKey(c)))h++;counts.put(c.group,counts.getOrDefault(c.group,0)+1);}tvGroupNames.clear();tvGroupLabels.clear();String[] fixed={"All categories","Favourites","Channels history","Recently Added"};int[] totals={total,f,h,recentAddedSet.size()};for(int i=0;i<fixed.length;i++)tvGroupAdd(fixed[i],totals[i]);for(Map.Entry<String,Integer> e:counts.entrySet())tvGroupAdd(e.getKey(),e.getValue());tvCategoryAdapter.notifyDataSetChanged();int i=tvGroupNames.indexOf(chosenGroup);if(i>=0)tvCategoryView.setItemChecked(i,true);}
 void tvGroupAdd(String label,int count){if(label.toLowerCase(Locale.ROOT).contains(categoryQuery.toLowerCase(Locale.ROOT))){tvGroupNames.add(label);tvGroupLabels.add(label+"  ·  "+count);}}
 void tvRows(){searchHandler.removeCallbacks(searchRender);if(!tvMode())return;int old=tvChannelView.getFirstVisiblePosition();tvItems.clear();String q=query.toLowerCase(Locale.ROOT);for(Channel c:channels)if("Live TV".equals(c.type)&&inGroup(c,chosenGroup)&&c.name.toLowerCase(Locale.ROOT).contains(q))tvItems.add(c);if(sortMode==1||"Recently Added".equals(chosenGroup))tvItems.sort((a,b)->Long.compare(b.added,a.added));else if(sortMode!=0)tvItems.sort((a,b)->sortMode==2?a.name.compareToIgnoreCase(b.name):b.name.compareToIgnoreCase(a.name));tvChannelAdapter.notifyDataSetChanged();if(!tvItems.isEmpty())tvChannelView.setSelection(Math.min(old,tvItems.size()-1));}
 void tvSelect(Channel c,boolean full){if(c==null||loading)return;if(locked(c)){verifyPin(()->previewAllowed(c,full));return;}previewAllowed(c,full);}
 void tvRememberFocus(){if(tvChannelView==null)return;tvSavedRow=tvChannelView.getFirstVisiblePosition();View v=tvChannelView.getChildAt(0);tvSavedTop=v==null?0:v.getTop();}
 void tvFocusChannel(Channel c){if(!tvMode()||c==null)return;int i=tvItems.indexOf(c);if(i<0)return;tvChannelView.requestFocus();tvChannelView.setSelectionFromTop(i,Math.max(0,dp(12)));}
 void tvGuideRequest(Channel c){if(!tvMode()||c==null||guideInfo==null)return;final int request=++tvGuideGeneration;final TextView target=guideInfo;if(base.isEmpty()||c.id==null||c.id.isEmpty()){target.setText("No programme guide supplied for this channel");return;}target.setText("Loading programme information…");final String url=api("get_short_epg")+"&stream_id="+enc(c.id)+"&limit=8";tvGuideWorker.execute(()->{String message;try{String raw=tvGuideRead(url);JSONArray entries=new JSONObject(raw).optJSONArray("epg_listings");StringBuilder out=new StringBuilder();long now=System.currentTimeMillis()/1000;if(entries!=null)for(int i=0;i<Math.min(5,entries.length());i++){JSONObject e=entries.optJSONObject(i);if(e==null)continue;long start=e.optLong("start_timestamp",0),end=e.optLong("stop_timestamp",0);if(out.length()>0)out.append("\n\n");if(start<=now&&now<end)out.append("NOW • ");out.append(guideText(e.optString("title","Programme")));String time=e.optString("start");if(!time.isEmpty())out.append("\n").append(time).append(" – ").append(e.optString("end"));}message=out.length()==0?"No programme information available":out.toString();}catch(Exception e){message="Programme guide unavailable";}final String result=message;runOnUiThread(()->{if(!isDestroyed()&&!isFinishing()&&tvMode()&&request==tvGuideGeneration&&selectedPreview==c&&target==guideInfo)target.setText(result);});});}
 String tvGuideRead(String url)throws Exception{HttpURLConnection c=(HttpURLConnection)new URL(url).openConnection();c.setRequestMethod("GET");c.setConnectTimeout(8000);c.setReadTimeout(8000);c.setRequestProperty("User-Agent",httpAgent());try(InputStream in=c.getInputStream();ByteArrayOutputStream out=new ByteArrayOutputStream()){byte[] b=new byte[4096];int n;while((n=in.read(b))!=-1){if(out.size()+n>1024*1024)throw new IOException("Guide too large");out.write(b,0,n);}return out.toString("UTF-8");}finally{c.disconnect();}}
'''
# Python raw literal preserves Java escape sequences.
replace(' void buildLibrary(){',code+'\n void buildLibrary(){')
# Preserve focus and category when a channel selection changes through full screen.
# List selector is visible beneath translucent playing row backgrounds.
p.write_text(s)
d=root/'app/src/main/res/drawable';(d/'tv_search.xml').write_text('<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="28dp" android:height="28dp" android:viewportWidth="24" android:viewportHeight="24"><path android:fillColor="#C6F4FF" android:fillType="evenOdd" android:pathData="M10,2 A8,8 0 1,0 10,18 A8,8 0 1,0 10,2 Z M10,4 A6,6 0 1,0 10,16 A6,6 0 1,0 10,4 Z M16,15 L23,22 L21,24 L14,17 Z"/></vector>\n')
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 57; versionName '57.0'" in t;g.write_text(t.replace("versionCode 57; versionName '57.0'","versionCode 58; versionName '58.0'"))
(root/'V58-NOTES.txt').write_text('Android TV Live TV: native virtualized three-panel category/channel/preview layout, remote focus, press OK for preview and full screen, long-press options, inline Xtream guide, clock/search/settings header. Existing mobile library and signed in-app updates retained. TV testing required.\n')
