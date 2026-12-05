from pathlib import Path
import sys,re
root=Path(sys.argv[1])
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
def change(a,b):
    global s
    assert s.count(a)==1,a[:140]
    s=s.replace(a,b,1)

# Normalize Xtream episode payloads: use explicit season or SxxExx in title,
# then the provider's season bucket. Never display episodes from other seasons.
change('JSONObject episodes=seriesData.optJSONObject("episodes");if(episodes==null)episodes=new JSONObject();','JSONObject episodes=normalizedSeasons(seriesData.opt("episodes"));')
change('int total=0;for(String s:seasons){JSONArray a=data.optJSONArray(s);if(a!=null)total+=a.length();}','int total=current==null?0:current.length();')
change('button("Episodes ("+total+")"', 'button("Season "+seriesSeason+" • Episodes ("+total+")"')
change('Button start=button("Play • S"+seriesSeason+":E1",','Button start=button("Play • S"+seriesSeason+":E"+(current==null||current.length()==0?"1":current.optJSONObject(0).optString("episode_num","1")),')
# Per-playlist, per-section category allow lists. No provider data is deleted.
change('boolean matches(Channel c){return tab.equals(', 'boolean matches(Channel c){if(!visibleCategory(c))return false;return tab.equals(')
change('boolean inGroup(Channel c,String g){return', 'boolean inGroup(Channel c,String g){if(!visibleCategory(c))return false;return')
# TV lists have their own path; filter category counts as well as rows.
change('for(Channel c:channels)if("Live TV".equals(c.type)){total++;','for(Channel c:channels)if("Live TV".equals(c.type)&&visibleCategory(c)){total++;')
# Keep secondary channel navigation within the visible categories.
s=s.replace('if(c.type.equals(fullChannel.type))live.add(c);','if(c.type.equals(fullChannel.type)&&visibleCategory(c))live.add(c);')
s=s.replace('if(fullChannel!=null&&c.type.equals(fullChannel.type))live.add(c);','if(fullChannel!=null&&c.type.equals(fullChannel.type)&&visibleCategory(c))live.add(c);')
s=s.replace('if(c.type.equals("Live TV"))live.add(c);','if(c.type.equals("Live TV")&&visibleCategory(c))live.add(c);')
# Default view for the three primary libraries, not Favourites/History.
change('chosenGroup="All categories";query="";shown=60;buildLibrary();','chosenGroup=mainLibrary(tab)&&prefs.getBoolean("default_recent",true)?"Recently Added":"All categories";categoryQuery="";query="";shown=60;buildLibrary();')
# Initial TV focus follows the actual selected category, not the first row.
change('if(selectedPreview!=null){tvFocusChannel(selectedPreview);tvGuideRequest(selectedPreview);}else tvCategoryView.requestFocus();','if(selectedPreview!=null){tvFocusChannel(selectedPreview);tvGuideRequest(selectedPreview);}else {tvCategoryView.requestFocus();int position=tvGroupNames.indexOf(chosenGroup);if(position>=0)tvCategoryView.setSelection(position);}')
# Add three settings entries.
change('"Dolby audio","Runtime diagnostics"};','"Dolby audio","Runtime diagnostics","Visible categories","Default library view","Dashboard animation"};')
change('()->dolbyMenu(),()->crashDetails()};','()->dolbyMenu(),()->crashDetails(),()->categoryVisibilityMenu(),()->defaultLibraryMenu(),()->dashboardAnimationMenu()};')
# Animated film perforations on the existing three card backgrounds only.
change('final boolean focused;final android.graphics.Paint paint=', 'final boolean focused;float phase=0;final android.graphics.Paint paint=')
change('for(float d=0;d<measure.getLength();d+=Math.max(12,h*.10f))','for(float d=phase*Math.max(12,h*.10f);d<measure.getLength();d+=Math.max(12,h*.10f))')
change('open.setBackground(new NeonFilm(c1[i],c2[i],edges[i],i,false));','NeonFilm film=new NeonFilm(c1[i],c2[i],edges[i],i,false);open.setBackground(film);dashboardFilms.add(film);')
change('void dashboard(){weatherLabel=null;','void dashboard(){stopDashboardAnimation();dashboardFilms.clear();weatherLabel=null;')
# Start only after the current dashboard is created.
change('root.addView(versionLabel,new LinearLayout.LayoutParams(-1,-2));','root.addView(versionLabel,new LinearLayout.LayoutParams(-1,-2));startDashboardAnimation();')
change('void settings(){settingsPage=true;','void settings(){stopDashboardAnimation();settingsPage=true;')
change('void home(){if(loading){syncBusy();return;}','void home(){if(loading){syncBusy();return;}stopDashboardAnimation();')
change('@Override protected void onStart(){super.onStart();','@Override protected void onStart(){super.onStart();if(dashboard&&!settingsPage)startDashboardAnimation();')
change('@Override protected void onStop(){automationHandler.removeCallbacks(automationTick);','@Override protected void onStop(){stopDashboardAnimation();automationHandler.removeCallbacks(automationTick);')
change('automationHandler.removeCallbacksAndMessages(null);cacheWriter.shutdown();','stopDashboardAnimation();automationHandler.removeCallbacksAndMessages(null);cacheWriter.shutdown();')
helpers=r'''
 boolean mainLibrary(String type){return "Live TV".equals(type)||"Movies".equals(type)||"Series".equals(type);}
 String categoryAccount="";
 final HashMap<String,Set<String>> allowedCategorySets=new HashMap<>();
 final HashSet<String> restrictedCategoryTypes=new HashSet<>();
 String categoryAccountId(){if(active==null)return "";return PlaylistCache.hash(active.optInt("kind")+"|"+active.optString("url")+"|"+active.optString("user"));}
 String categoryPreference(String type){return "visible_categories_"+categoryAccount+"_"+type;}
 void loadCategoryVisibility(){String id=categoryAccountId();if(id.equals(categoryAccount))return;categoryAccount=id;allowedCategorySets.clear();restrictedCategoryTypes.clear();if(id.isEmpty())return;for(String type:sections){String key=categoryPreference(type);if(prefs.contains(key)){restrictedCategoryTypes.add(type);allowedCategorySets.put(type,new HashSet<>(prefs.getStringSet(key,Collections.emptySet())));}}}
 boolean visibleCategory(Channel c){loadCategoryVisibility();if(!restrictedCategoryTypes.contains(c.type))return true;Set<String> allowed=allowedCategorySets.get(c.type);return allowed!=null&&allowed.contains(c.group);}
 void categoryVisibilityMenu(){if(loading){syncBusy();return;}if(active==null||channels.isEmpty()){Toast.makeText(this,"Load your playlist first",Toast.LENGTH_LONG).show();return;}loadCategoryVisibility();new AlertDialog.Builder(this).setTitle("Visible categories").setItems(new String[]{"Live TV","Movies","Series"},(d,i)->categoryVisibilityEditor(sections[i])).setNegativeButton("Back",null).show();}
 void categoryVisibilityEditor(String type){
  loadCategoryVisibility();final String account=categoryAccount;TreeSet<String> names=new TreeSet<>((x,y)->{int order=x.compareToIgnoreCase(y);return order==0?x.compareTo(y):order;});for(Channel c:channels)if(type.equals(c.type))names.add(c.group);
  if(names.isEmpty()){Toast.makeText(this,"No categories available",Toast.LENGTH_SHORT).show();return;}
  final ArrayList<String> all=new ArrayList<>(names),shownNames=new ArrayList<>();
  final HashSet<String> selected=new HashSet<>(restrictedCategoryTypes.contains(type)?allowedCategorySets.get(type):all);selected.retainAll(all);
  LinearLayout panel=column();EditText filter=new EditText(this);filter.setSingleLine(true);filter.setHint("Search categories");panel.addView(filter);
  TextView count=text("",13);panel.addView(count);
  LinearLayout actions=new LinearLayout(this);panel.addView(actions);
  ListView lv=new ListView(this);lv.setChoiceMode(ListView.CHOICE_MODE_MULTIPLE);panel.addView(lv,new LinearLayout.LayoutParams(-1,dp(landscape()?240:360)));
  ArrayAdapter<String> adapter=new ArrayAdapter<>(this,android.R.layout.simple_list_item_multiple_choice,shownNames);lv.setAdapter(adapter);
  Runnable renderChoices=()->{String q=filter.getText().toString().toLowerCase(Locale.ROOT);shownNames.clear();for(String name:all)if(name.toLowerCase(Locale.ROOT).contains(q))shownNames.add(name);lv.clearChoices();adapter.notifyDataSetChanged();for(int i=0;i<shownNames.size();i++)lv.setItemChecked(i,selected.contains(shownNames.get(i)));count.setText(selected.size()+" selected • "+all.size()+" categories");};
  actions.addView(button("Select all",()->{selected.addAll(all);renderChoices.run();}),new LinearLayout.LayoutParams(0,-2,1));
  actions.addView(button("Clear all",()->{selected.clear();renderChoices.run();}),new LinearLayout.LayoutParams(0,-2,1));
  lv.setOnItemClickListener((parent,v,pos,id)->{if(pos<0||pos>=shownNames.size())return;String name=shownNames.get(pos);if(lv.isItemChecked(pos))selected.add(name);else selected.remove(name);count.setText(selected.size()+" selected • "+all.size()+" categories");});
  filter.addTextChangedListener(new TextWatcher(){public void beforeTextChanged(CharSequence x,int st,int c,int a){}public void onTextChanged(CharSequence x,int st,int b,int c){renderChoices.run();}public void afterTextChanged(Editable x){}});
  renderChoices.run();
  new AlertDialog.Builder(this).setTitle(type+" • Show selected categories").setView(panel).setPositiveButton("Save",(d,w)->{if(!account.equals(categoryAccountId()))return;String key=categoryPreference(type);if(selected.containsAll(all)){prefs.edit().remove(key).apply();restrictedCategoryTypes.remove(type);allowedCategorySets.remove(type);}else{prefs.edit().putStringSet(key,new HashSet<>(selected)).apply();restrictedCategoryTypes.add(type);allowedCategorySets.put(type,new HashSet<>(selected));}Toast.makeText(this,"Category visibility saved",Toast.LENGTH_SHORT).show();}).setNegativeButton("Cancel",null).show();
 }
 void defaultLibraryMenu(){boolean recentDefault=prefs.getBoolean("default_recent",true);new AlertDialog.Builder(this).setTitle("Default library view").setSingleChoiceItems(new String[]{"Recently Added","All categories"},recentDefault?0:1,(d,i)->{prefs.edit().putBoolean("default_recent",i==0).apply();d.dismiss();Toast.makeText(this,"Default view saved",Toast.LENGTH_SHORT).show();}).setNegativeButton("Cancel",null).show();}
 // Explicit season values win over provider bucket names; title season is used
 // if an explicit season field is missing. Unknown values never create fake IDs.
 String seasonNumber(String value){if(value==null)return "";java.util.regex.Matcher m=java.util.regex.Pattern.compile("(?i)^(?:season\\s*|s)?(\\d{1,5})$").matcher(value.trim());if(!m.matches())return "";try{return String.valueOf(Integer.parseInt(m.group(1)));}catch(Exception e){return "";}}
 String episodeSeason(JSONObject item,String bucket){String result=seasonNumber(item.optString("season",""));if(result.isEmpty())result=seasonNumber(item.optString("season_number",""));if(result.isEmpty()){JSONObject info=item.optJSONObject("info");if(info!=null)result=seasonNumber(info.optString("season",""));}if(result.isEmpty()){java.util.regex.Matcher m=java.util.regex.Pattern.compile("(?i)\\bS(\\d{1,5})[ ._-]*E\\d+").matcher(item.optString("title",""));if(m.find())result=seasonNumber(m.group(1));}if(result.isEmpty())result=seasonNumber(bucket);return result.isEmpty()?"0":result;}
 int episodeOrder(JSONObject item){int n=item.optInt("episode_num",-1);if(n>=0)return n;java.util.regex.Matcher m=java.util.regex.Pattern.compile("(?i)\\bS\\d+[ ._-]*E(\\d+)").matcher(item.optString("title",""));if(m.find())try{return Integer.parseInt(m.group(1));}catch(Exception ignored){}return Integer.MAX_VALUE;}
 void addSeasonEpisodes(JSONArray a,String bucket,Map<String,ArrayList<JSONObject>> grouped,Set<String> seen){if(a==null)return;for(int i=0;i<a.length();i++){JSONObject x=a.optJSONObject(i);if(x==null)continue;String season=episodeSeason(x,bucket),id=x.optString("id","");if(!id.isEmpty()&&!id.equals("null")&&!seen.add(season+"|"+id))continue;ArrayList<JSONObject> rows=grouped.get(season);if(rows==null){rows=new ArrayList<>();grouped.put(season,rows);}rows.add(x);}}
 JSONObject normalizedSeasons(Object payload){Map<String,ArrayList<JSONObject>> grouped=new TreeMap<>();Set<String> seen=new HashSet<>();if(payload instanceof JSONObject){JSONObject obj=(JSONObject)payload;Iterator<String> keys=obj.keys();while(keys.hasNext()){String bucket=keys.next();addSeasonEpisodes(obj.optJSONArray(bucket),bucket,grouped,seen);}}else if(payload instanceof JSONArray)addSeasonEpisodes((JSONArray)payload,"",grouped,seen);JSONObject result=new JSONObject();for(Map.Entry<String,ArrayList<JSONObject>> e:grouped.entrySet()){Collections.sort(e.getValue(),(x,y)->Integer.compare(episodeOrder(x),episodeOrder(y)));JSONArray a=new JSONArray();for(JSONObject x:e.getValue())a.put(x);try{result.put(e.getKey(),a);}catch(JSONException ignored){}}return result;}
 final Handler dashboardAnimationHandler=new Handler(Looper.getMainLooper());
 final ArrayList<NeonFilm> dashboardFilms=new ArrayList<>();
 final Runnable dashboardAnimationTick=new Runnable(){public void run(){if(isFinishing()||isDestroyed()||!dashboard||settingsPage||playing||expanded||!prefs.getBoolean("dashboard_animation",true)||dashboardFilms.isEmpty())return;boolean slow=limitedVideoDevice();if(hasWindowFocus()){float phase=(SystemClock.uptimeMillis()%2200)/2200f;for(NeonFilm film:dashboardFilms){film.phase=phase;film.invalidateSelf();}}dashboardAnimationHandler.postDelayed(this,slow?180:90);}};
 void stopDashboardAnimation(){dashboardAnimationHandler.removeCallbacks(dashboardAnimationTick);}
 void startDashboardAnimation(){stopDashboardAnimation();if(prefs!=null&&prefs.getBoolean("dashboard_animation",true))dashboardAnimationHandler.postDelayed(dashboardAnimationTick,250);}
 void dashboardAnimationMenu(){boolean enabled=prefs.getBoolean("dashboard_animation",true);new AlertDialog.Builder(this).setTitle("Dashboard animation").setSingleChoiceItems(new String[]{"Animated film strips","Static dashboard"},enabled?0:1,(d,i)->{prefs.edit().putBoolean("dashboard_animation",i==0).apply();d.dismiss();dashboard();}).setNegativeButton("Cancel",null).show();}
'''
change(' String installedVersionLabel(){',helpers+'\n String installedVersionLabel(){')
# Avoid recalculating account hash for every channel in large lists.
# JSONObject identity is stable until a playlist is replaced.
s=s.replace('String categoryAccount="";','String categoryAccount="";JSONObject categoryLoadedAccount;')
s=s.replace('void loadCategoryVisibility(){String id=categoryAccountId();if(id.equals(categoryAccount))return;','void loadCategoryVisibility(){if(categoryLoadedAccount==active)return;categoryLoadedAccount=active;String id=categoryAccountId();if(id.equals(categoryAccount))return;')
p.write_text(s)
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 64; versionName '64.0'" in t;g.write_text(t.replace("versionCode 64; versionName '64.0'","versionCode 65; versionName '65.0'"))
(root/'V65-NOTES.txt').write_text('Series season normalization and selected-season count; animated film strips on dashboard with static option and low-memory cadence; per-playlist visible category selection for Live TV, Movies and Series; Recently Added default with configurable All categories alternative. Hidden categories are filtered from primary browsing, search, favourites/history and channel navigation. Existing player, signing and automation retained. Provider timestamps required for Recently Added. Device testing required.\n')
