from pathlib import Path
import sys,re
root=Path(sys.argv[1]); scripts=Path(__file__).resolve().parent
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
def change(a,b):
 global s
 assert s.count(a)==1,a[:150]
 s=s.replace(a,b,1)

# Keep original cache as recovery source. Build the index asynchronously and
# commit atomically; never replace old usable data with a partial sync.
change('final ArrayList<Channel> copy=new ArrayList<>(channels);final long[] times=', 'final ArrayList<Channel> copy=new ArrayList<>(channels);final String catalogServer=base;final long[] times=')
change('cacheWriter.execute(()->{try{ChunkPlaylistCache.write(this,id,copy,times);PlaylistCache.delete(this,id);}', 'cacheWriter.execute(()->{try{ChunkPlaylistCache.write(this,id,copy,times);PlaylistCache.delete(this,id);}')
change('Current playlist is still loaded.",Toast.LENGTH_LONG).show();});}});}', 'Current playlist is still loaded.",Toast.LENGTH_LONG).show();});}writeCatalog(id,catalogServer,copy,times);});}')
change('ChunkPlaylistCache.delete(this,id);});','ChunkPlaylistCache.delete(this,id);try{catalog().remove(id);}catch(Exception ignored){} });if(id.equals(catalogReadyId))catalogReadyId="";')
# Probe index before full legacy restore. Populate credentials for immediate
# indexed playback. Legacy full restore continues for secondary features.
change('loading=true;active=o;dashboard();final String id=accountCacheKey(o);worker.execute(()->{try{ChunkPlaylistCache.Snapshot data;', 'loading=true;active=o;base=o.optInt("kind")==1?o.optString("url").replaceAll("/+$",""):"";user=o.optString("user");pass=o.optString("pass");dashboard();final String id=accountCacheKey(o);worker.execute(()->{boolean indexed=false;try{indexed=catalog().ready(id);}catch(Exception ignored){}if(indexed){runOnUiThread(()->{if(isFinishing()||isDestroyed()||active!=o)return;catalogReadyId=id;if(startupLibraryOpen&&!dashboard&&!settingsPage&&!playing&&movieDetail==null&&seriesDetail==null){refreshGroups();render();}});}try{ChunkPlaylistCache.Snapshot data;')
change('if(convert||snapshot.batch<512)savePlaylistSnapshot();openPendingLibrary();','if(convert||snapshot.batch<512)savePlaylistSnapshot();else if(!id.equals(catalogReadyId))scheduleCatalog(id,base,new ArrayList<>(snapshot.items),snapshot.times);openPendingLibrary();')
# If original snapshot fails but the authenticated indexed catalog is valid,
# do not discard it or interrupt playback.
change('loading=false;restoringCache=false;startupLibraryOpen=false;active=o;base=', 'loading=false;restoringCache=false;startupLibraryOpen=false;if(id.equals(catalogReadyId)){if(lowMemory)recoveringFromCrash=true;return;}active=o;base=')
change('void finishStartupLibrary(){boolean populate=startupLibraryOpen&&!dashboard&&!settingsPage&&!playing&&!expanded;startupLibraryOpen=false;if(populate){buildLibrary();}else dashboard();}', 'void finishStartupLibrary(){boolean populate=startupLibraryOpen&&!dashboard&&!settingsPage&&!playing&&!expanded;startupLibraryOpen=false;if(playing||expanded||movieDetail!=null||seriesDetail!=null||settingsPage)return;if(catalogUsable()&&!dashboard){return;}if(populate){buildLibrary();}else if(dashboard)dashboard();}')
# Bypass restore gate for indexed primary browsing/playback. Explicit account
# switching and manual refresh keep their original protections.
change('if(c==null||loading)return;\n  movieReturnTab=', 'if(c==null||(loading&&!restoringCache))return;\n  movieReturnTab=')
change('void tvSelect(Channel c,boolean full){if(c==null||loading)return;', 'void tvSelect(Channel c,boolean full){if(c==null||(loading&&!restoringCache))return;')
# Recycled library grid uses existing category/search UI and preview.
change('void buildLibrary(){','void buildLibrary(){resetCatalogViews();')
change('void dashboard(){startupLibraryOpen=false;','void dashboard(){resetCatalogViews();startupLibraryOpen=false;')
change('void refreshGroups(){if(tvMode())','void refreshGroups(){if(catalogUsable()&&mainLibrary(tab)){indexedGroups();return;}if(tvMode())')
change('void render(){if(movieDetail!=null&&!playing)return;if(tvMode())','void render(){if(movieDetail!=null&&!playing)return;if(catalogUsable()&&mainLibrary(tab)&&!playing&&!dashboard&&!settingsPage){indexedRender();return;}if(tvMode())')
change('void tvGroups(){if(!tvMode())return;','void tvGroups(){if(!tvMode())return;if(catalogUsable()){indexedGroups();return;}')
change('void tvRows(){searchHandler.removeCallbacks(searchRender);if(!tvMode())return;','void tvRows(){searchHandler.removeCallbacks(searchRender);if(!tvMode())return;if(catalogUsable()){indexedRender();return;}')
# Metadata fetch should not queue behind the legacy full-cache read.
change('worker.execute(()->{JSONObject result=null;try{String raw=tvGuideRead(endpoint);','catalogMetadataWorker.execute(()->{JSONObject result=null;try{String raw=tvGuideRead(endpoint);')
# Record movie index position instead of scroll pixels when RecyclerView owns
# the library; restore on the next page request.
change('movieReturnScroll=channelScroll==null?0:channelScroll.getScrollY();','movieReturnIndex=catalogRecycler==null?-1:catalogRecycler.getChildAdapterPosition(card);movieReturnScroll=channelScroll==null?0:channelScroll.getScrollY();')
change('clearMovieNavigation();settingsPage=false;buildLibrary();','int index=movieReturnIndex;clearMovieNavigation();settingsPage=false;catalogRestorePosition=index;buildLibrary();')
change('cacheWriter.shutdown();weatherWorker.shutdownNow();','cacheWriter.shutdown();catalogQueryWorker.shutdownNow();catalogMetadataWorker.shutdownNow();weatherWorker.shutdownNow();')

helpers=r'''
 IndexedCatalog catalogDb;
 final ExecutorService catalogQueryWorker=Executors.newSingleThreadExecutor();
 final ExecutorService catalogMetadataWorker=Executors.newFixedThreadPool(2);
 String catalogReadyId="";
 int catalogGeneration=0,catalogGroupGeneration=0,catalogOffset=0,catalogRestorePosition=-1,movieReturnIndex=-1;
 boolean catalogPageBusy=false,catalogEnd=false;
 androidx.recyclerview.widget.RecyclerView catalogRecycler;
 CatalogAdapter catalogAdapter;
 final ArrayList<Channel> catalogRows=new ArrayList<>();
 IndexedCatalog.Filter currentCatalogFilter;
 synchronized IndexedCatalog catalog(){if(catalogDb==null)catalogDb=new IndexedCatalog(this);return catalogDb;}
 boolean catalogUsable(){return active!=null&&!catalogReadyId.isEmpty()&&catalogReadyId.equals(accountCacheKey(active));}
 void scheduleCatalog(String id,String server,ArrayList<Channel> rows,long[] times){if(!cacheWriter.isShutdown())cacheWriter.execute(()->writeCatalog(id,server,rows,times));}
 void writeCatalog(String id,String server,ArrayList<Channel> rows,long[] times){try{catalog().replace(id,server,rows,times);runOnUiThread(()->{if(isFinishing()||isDestroyed()||active==null||!id.equals(accountCacheKey(active)))return;boolean wasReady=id.equals(catalogReadyId);catalogReadyId=id;if(!wasReady&&!dashboard&&!settingsPage&&!playing&&!expanded&&movieDetail==null&&seriesDetail==null){refreshGroups();render();}});}catch(Exception|OutOfMemoryError ignored){/* original cache remains available */}}
 void resetCatalogViews(){catalogGeneration++;catalogGroupGeneration++;catalogPageBusy=false;catalogEnd=false;catalogOffset=0;catalogRecycler=null;catalogAdapter=null;currentCatalogFilter=null;catalogRows.clear();}
 IndexedCatalog.Filter catalogFilter(String group,String searchText){
  loadCategoryVisibility();Set<String> allowed=restrictedCategoryTypes.contains(tab)?new HashSet<>(allowedCategorySets.get(tab)):null;
  Set<String> hashes=null;Set<String> source="Favourites".equals(group)?fav:("Channels history".equals(group)||"Continue watching".equals(group))?recent:null;
  if(source!=null){hashes=new HashSet<>();for(String key:source)hashes.add(PlaylistCache.hash(key));}
  return new IndexedCatalog.Filter(catalogReadyId,tab,group,searchText,allowed,hashes,sortMode,recentLimit());
 }
 boolean validCatalogFilter(IndexedCatalog.Filter filter){return (filter.allowed==null?0:filter.allowed.size())+(filter.hashes==null?0:filter.hashes.size())<=800;}
 void indexedGroups(){
  final int request=++catalogGroupGeneration;final String type=tab;final boolean tv=tvMode();final IndexedCatalog.Filter all=catalogFilter("All categories","");
  final IndexedCatalog.Filter favourites=catalogFilter("Favourites",""),history=catalogFilter("Channels history","");
  if(!validCatalogFilter(all)){catalogFallback();return;}
  catalogQueryWorker.execute(()->{try{TreeMap<String,Integer> counts=catalog().groups(all);int sum=0;for(int count:counts.values())sum+=count;final int total=sum,f=validCatalogFilter(favourites)?catalog().count(favourites,false):0,h=validCatalogFilter(history)?catalog().count(history,false):0,r=Math.min(all.recent,catalog().count(all,true));runOnUiThread(()->{
    if(isDestroyed()||isFinishing()||request!=catalogGroupGeneration||!catalogUsable()||!tab.equals(type)||dashboard||playing||settingsPage||movieDetail!=null||seriesDetail!=null)return;
    String historyName=type.equals("Live TV")?"Channels history":"Continue watching";String[] fixed={"All categories","Favourites",historyName,"Recently Added"};int[] totals={total,f,h,r};
    if(tv&&tvMode()){tvGroupNames.clear();tvGroupLabels.clear();for(int i=0;i<fixed.length;i++)tvGroupAdd(fixed[i],totals[i]);for(Map.Entry<String,Integer> e:counts.entrySet())tvGroupAdd(e.getKey(),e.getValue());tvCategoryAdapter.notifyDataSetChanged();int i=tvGroupNames.indexOf(chosenGroup);if(i>=0){tvCategoryView.setItemChecked(i,true);if(tvCategoryView.hasFocus())tvCategoryView.setSelection(i);}return;}
    if(groups==null)return;ArrayList<String> names=new ArrayList<>(Arrays.asList(fixed));for(String name:counts.keySet())if(!names.contains(name))names.add(name);
    String selected=chosenGroup;groups.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,names));groups.setSelection(Math.max(0,names.indexOf(selected)),false);
    if(categoryList!=null){categoryList.removeAllViews();for(int i=0;i<names.size();i++){String name=names.get(i);if(!name.toLowerCase(Locale.ROOT).contains(categoryQuery.toLowerCase(Locale.ROOT)))continue;int count=i<4?totals[i]:counts.getOrDefault(name,0);Button b=button(name+"  ·  "+count,()->{chosenGroup=name;groups.setSelection(names.indexOf(name));shown=60;indexedRender();});b.setTextSize(12);b.setGravity(Gravity.CENTER_VERTICAL|Gravity.LEFT);categoryList.addView(b,new LinearLayout.LayoutParams(-1,dp(44)));}}
   });}catch(Exception e){runOnUiThread(()->{if(request==catalogGroupGeneration)catalogFallback();});}});
 }
 void catalogFallback(){if(isFinishing()||isDestroyed()||dashboard||playing||settingsPage||movieDetail!=null||seriesDetail!=null)return;catalogReadyId="";if(!restoringCache)buildLibrary();}
 void indexedRender(){
  searchHandler.removeCallbacks(searchRender);if(dashboard||playing||settingsPage||movieDetail!=null||seriesDetail!=null)return;
  IndexedCatalog.Filter filter=catalogFilter(chosenGroup,query);if(!validCatalogFilter(filter)){catalogFallback();return;}
  boolean tv=tvMode();if(tv){tvItems.clear();tvChannelAdapter.notifyDataSetChanged();tvChannelView.setOnScrollListener(new AbsListView.OnScrollListener(){public void onScrollStateChanged(AbsListView v,int state){}public void onScroll(AbsListView v,int first,int visible,int total){if(total>0&&first+visible>=total-5)fetchCatalogPage();}});}
  else{
   if(channelScroll==null)return;
   if(catalogRecycler==null){android.view.ViewParent parent=channelScroll.getParent();if(!(parent instanceof android.view.ViewGroup))return;android.view.ViewGroup host=(android.view.ViewGroup)parent;int pos=host.indexOfChild(channelScroll);android.view.ViewGroup.LayoutParams params=channelScroll.getLayoutParams();host.removeView(channelScroll);
    catalogRecycler=new androidx.recyclerview.widget.RecyclerView(this);catalogRecycler.setClipToPadding(true);catalogRecycler.setPadding(dp(3),dp(3),dp(3),dp(3));host.addView(catalogRecycler,pos,params);
    catalogRecycler.setItemAnimator(null);catalogRecycler.setHasFixedSize(true);
    boolean poster=!tab.equals("Live TV"),tiles=gridMode&&(landscape()||poster);int cols=tiles?(poster?(landscape()?5:2):3):1;
    catalogRecycler.setLayoutManager(new androidx.recyclerview.widget.GridLayoutManager(this,cols));catalogAdapter=new CatalogAdapter(tiles,poster,cols);catalogRecycler.setAdapter(catalogAdapter);
    catalogRecycler.addOnScrollListener(new androidx.recyclerview.widget.RecyclerView.OnScrollListener(){@Override public void onScrolled(androidx.recyclerview.widget.RecyclerView rv,int dx,int dy){androidx.recyclerview.widget.RecyclerView.LayoutManager lm=rv.getLayoutManager();if(lm instanceof androidx.recyclerview.widget.LinearLayoutManager&&((androidx.recyclerview.widget.LinearLayoutManager)lm).findLastVisibleItemPosition()>=catalogRows.size()-6)fetchCatalogPage();}});
   }
   catalogRows.clear();catalogAdapter.notifyDataSetChanged();
  }
  catalogGeneration++;currentCatalogFilter=filter;catalogOffset=0;catalogPageBusy=false;catalogEnd=false;fetchCatalogPage();
 }
 void fetchCatalogPage(){
  if(catalogPageBusy||catalogEnd||currentCatalogFilter==null||!catalogUsable()||dashboard||playing||settingsPage||movieDetail!=null||seriesDetail!=null)return;
  final int request=catalogGeneration,offset=catalogOffset;final IndexedCatalog.Filter filter=currentCatalogFilter;final boolean tv=tvMode();catalogPageBusy=true;
  catalogQueryWorker.execute(()->{try{ArrayList<Channel> result=catalog().page(filter,offset,IndexedCatalog.PAGE);runOnUiThread(()->{
    if(isFinishing()||isDestroyed()||request!=catalogGeneration||dashboard||playing||settingsPage||movieDetail!=null||seriesDetail!=null)return;
    catalogPageBusy=false;catalogOffset+=result.size();catalogEnd=result.size()<IndexedCatalog.PAGE;
    if(tv&&tvMode()){int previous=tvChannelView.getSelectedItemPosition();for(Channel item:result){if(selectedPreview!=null&&item.url.equals(selectedPreview.url))item=selectedPreview;tvItems.add(item);}tvChannelAdapter.notifyDataSetChanged();if(offset==0&&tvChannelView.hasFocus()&&!tvItems.isEmpty())tvChannelView.setSelection(Math.max(0,previous));if(tvItems.isEmpty()&&guideInfo!=null)guideInfo.setText("No matching channels");}
    else if(catalogAdapter!=null&&catalogRecycler!=null){int start=catalogRows.size();catalogRows.addAll(result);catalogAdapter.notifyItemRangeInserted(start,result.size());if(catalogRestorePosition>=0){if(catalogRestorePosition<catalogRows.size()||catalogEnd){int pos=Math.min(catalogRestorePosition,catalogRows.size()-1);catalogRestorePosition=-1;if(pos>=0){catalogRecycler.scrollToPosition(pos);if(isTelevision())catalogRecycler.post(()->{if(catalogRecycler!=null){androidx.recyclerview.widget.RecyclerView.ViewHolder holder=catalogRecycler.findViewHolderForAdapterPosition(pos);if(holder!=null)holder.itemView.requestFocus();}});}}else fetchCatalogPage();}}
   });}catch(Exception|OutOfMemoryError e){runOnUiThread(()->{if(request==catalogGeneration){catalogPageBusy=false;catalogFallback();}});}});
 }
 final class CatalogHolder extends androidx.recyclerview.widget.RecyclerView.ViewHolder {
  final LinearLayout row;final ImageView art;final TextView title,subtitle;
  CatalogHolder(LinearLayout row,ImageView art,TextView title,TextView subtitle){super(row);this.row=row;this.art=art;this.title=title;this.subtitle=subtitle;}
 }
 final class CatalogAdapter extends androidx.recyclerview.widget.RecyclerView.Adapter<CatalogHolder>{
  final boolean tiles,poster;final int columns;
  CatalogAdapter(boolean t,boolean p,int c){tiles=t;poster=p;columns=c;}
  @Override public int getItemCount(){return catalogRows.size();}
  @Override public CatalogHolder onCreateViewHolder(android.view.ViewGroup parent,int type){
   LinearLayout row=new LinearLayout(MainActivity.this);row.setOrientation(tiles?LinearLayout.VERTICAL:LinearLayout.HORIZONTAL);row.setGravity(Gravity.CENTER_VERTICAL);row.setPadding(dp(5),dp(4),dp(5),dp(4));row.setBackground(tvBorder(themeColor(0xff142b30),themeColor(0xff29464a),1));row.setFocusable(true);row.setClickable(true);
   int height=tiles?(poster?libraryPosterHeight(columns)+68:108):64;androidx.recyclerview.widget.RecyclerView.LayoutParams lp=new androidx.recyclerview.widget.RecyclerView.LayoutParams(-1,dp(height));lp.setMargins(dp(3),dp(3),dp(3),dp(3));row.setLayoutParams(lp);
   ImageView art=new ImageView(MainActivity.this);art.setScaleType(ImageView.ScaleType.FIT_CENTER);art.setPadding(dp(2),dp(2),dp(2),dp(2));art.setBackgroundColor(0xff081927);row.addView(art,new LinearLayout.LayoutParams(tiles?-1:dp(52),dp(tiles?(poster?libraryPosterHeight(columns):60):48)));
   LinearLayout words=column();words.setGravity(Gravity.CENTER_VERTICAL);row.addView(words,tiles?new LinearLayout.LayoutParams(-1,0,1):new LinearLayout.LayoutParams(0,-1,1));
   TextView name=text("",tiles?12:14);name.setMaxLines(2);name.setEllipsize(android.text.TextUtils.TruncateAt.END);words.addView(name);TextView sub=text("",10);words.addView(sub);
   CatalogHolder h=new CatalogHolder(row,art,name,sub);row.setOnFocusChangeListener((v,f)->{name.setTextColor(f?focusAccent():Color.WHITE);name.getPaint().setFakeBoldText(f);name.invalidate();sub.setTextColor(f?focusAccent():Color.WHITE);});return h;
  }
  @Override public void onBindViewHolder(CatalogHolder h,int position){
   Channel c=catalogRows.get(position);h.art.setImageResource(R.drawable.app_icon);logo(h.art,c.logo,position<columns*3);h.title.setText(c.name);h.title.setVisibility(tiles&&hideNames?View.GONE:View.VISIBLE);
   String sub=(fav.contains(itemKey(c))?"★ ":"")+(poster&&prefs.getLong(resumeKey(c),0)>0?"Continue watching":"");h.subtitle.setText(sub);h.subtitle.setVisibility(sub.isEmpty()?View.GONE:View.VISIBLE);h.title.setTextColor(h.row.hasFocus()?focusAccent():Color.WHITE);
   h.row.setTag("Movies".equals(c.type)?movieCardTag(c):null);
   h.row.setOnClickListener(v->{if("Series".equals(c.type)&&c.url.isEmpty())episodes(c);else if("Live TV".equals(c.type)&&preview!=null)selectPreview(c);else if("Movies".equals(c.type))openMovie(c,v);else play(c);});
   h.row.setOnLongClickListener(v->{new AlertDialog.Builder(MainActivity.this).setItems(new String[]{fav.contains(itemKey(c))?"Remove favourite":"Add favourite","EPG"},(d,i)->{if(i==0){if(!fav.add(itemKey(c)))fav.remove(itemKey(c));prefs.edit().putStringSet("fav",new HashSet<>(fav)).apply();refreshGroups();if(chosenGroup.equals("Favourites"))indexedRender();else notifyDataSetChanged();}else if(locked(c))verifyPin(()->epg(c));else epg(c);}).show();return true;});
  }
  @Override public void onViewRecycled(CatalogHolder h){if(!isDestroyed())com.bumptech.glide.Glide.with(MainActivity.this).clear(h.art);super.onViewRecycled(h);}
 }
'''
change(' String installedVersionLabel(){',helpers+'\n String installedVersionLabel(){')

# A valid warm catalog can be stale if the process was killed while indexing.
# Compare timestamps after legacy restore and rebuild if necessary.
change('boolean indexed=false;try{indexed=catalog().ready(id);}catch(Exception ignored){}if(indexed){', 'long[] oldStamps=null;try{if(catalog().ready(id))oldStamps=catalog().stamps(id);}catch(Exception ignored){}final long[] indexedStamps=oldStamps;if(indexedStamps!=null){')
change('else if(!id.equals(catalogReadyId))scheduleCatalog(id,base,new ArrayList<>(snapshot.items),snapshot.times);','else if(indexedStamps==null||!Arrays.equals(indexedStamps,snapshot.times))scheduleCatalog(id,base,new ArrayList<>(snapshot.items),snapshot.times);')
# Same-account refresh can continue using the old committed catalog. Account
# switches and initial downloads still require the original loading gate.
change('if(restoringCache){pendingDashboardAction=null;pendingLibrary=null;tab=sections[i];home();return;}if(loading){syncBusy();return;}', 'if(restoringCache||browseDuringSync()){pendingDashboardAction=null;pendingLibrary=null;tab=sections[i];home();return;}if(loading){syncBusy();return;}')
change('if(loading&&!restoringCache){syncBusy();return;}startupLibraryOpen=', 'if(loading&&!restoringCache&&!browseDuringSync()){syncBusy();return;}startupLibraryOpen=')
change('if(c==null||(loading&&!restoringCache))return;', 'if(c==null||(loading&&!restoringCache&&!browseDuringSync()))return;') if s.count('if(c==null||(loading&&!restoringCache))return;')==1 else None
s=s.replace('if(c==null||(loading&&!restoringCache))return;','if(c==null||(loading&&!restoringCache&&!browseDuringSync()))return;')
change('markAuto(o,"playlist");savePlaylistSnapshot();tab="Live TV";dashboard();openPendingLibrary();','markAuto(o,"playlist");savePlaylistSnapshot();if(dashboard){tab="Live TV";dashboard();openPendingLibrary();}else if(!catalogUsable()&&!playing&&!expanded&&movieDetail==null&&seriesDetail==null&&!settingsPage)buildLibrary();')
change('syncNow(i,"Updated • 100%",100);markAuto(active,"playlist");savePlaylistSnapshot();dashboard();','syncNow(i,"Updated • 100%",100);markAuto(active,"playlist");savePlaylistSnapshot();if(dashboard)dashboard();else if(!catalogUsable()&&!playing&&!expanded&&movieDetail==null&&seriesDetail==null&&!settingsPage)buildLibrary();')
change('for(int k=0;k<3;k++)syncNow(k,"Failed • Retry",0);dashboard();','for(int k=0;k<3;k++)syncNow(k,"Failed • Retry",0);if(dashboard)dashboard();')
change('syncNow(i,"Failed • Retry",0);dashboard();','syncNow(i,"Failed • Retry",0);if(dashboard)dashboard();')
change(' boolean catalogUsable(){',' boolean browseDuringSync(){return loading&&!restoringCache&&active!=null&&syncAccount==active&&catalogUsable();}\n boolean catalogUsable(){')
# Refresh the currently displayed page only after the new index commits.
change('if(!wasReady&&!dashboard&&!settingsPage&&!playing&&!expanded&&movieDetail==null&&seriesDetail==null){refreshGroups();render();}', 'if(!dashboard&&!settingsPage&&!playing&&!expanded&&movieDetail==null&&seriesDetail==null&&mainLibrary(tab)){if(wasReady&&catalogRecycler!=null&&catalogRecycler.getLayoutManager() instanceof androidx.recyclerview.widget.LinearLayoutManager)catalogRestorePosition=((androidx.recyclerview.widget.LinearLayoutManager)catalogRecycler.getLayoutManager()).findFirstVisibleItemPosition();refreshGroups();render();}')

p.write_text(s)
(p.parent/'IndexedCatalog.java').write_text((scripts/'IndexedCatalog.java').read_text())
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 71; versionName '71.0'" in t;g.write_text(t.replace("versionCode 71; versionName '71.0'","versionCode 72; versionName '72.0'")+"\ndependencies { implementation 'androidx.recyclerview:recyclerview:1.3.2' }\n")
(root/'V72-NOTES.txt').write_text('Indexed app-private SQLite catalog with encrypted stream/id/artwork payloads, atomic migration, retained original encrypted cache, indexed primary library categories/search and 30-item pages, recycled mobile/TV movie/series grid and native TV Live list paging. Primary libraries can query before legacy background restore finishes. Legacy features still use full snapshot. Same-account refresh retains committed catalog and active playback, daily budget retained; actual device timing not measured. Existing signing preserved.\n')
