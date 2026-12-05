from pathlib import Path
import sys,re
root=Path(sys.argv[1])
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
def change(a,b):
 global s
 assert s.count(a)==1,a[:160]
 s=s.replace(a,b,1)

# Use a lifecycle-aware, bounded memory/disk image loader. First visible
# posters get priority; cached images survive application restarts.
a=s.index(' void logo(ImageView image,String url)');b=s.index('\n',a)
s=s[:a]+''' void logo(ImageView image,String url){logo(image,url,true);}
 void logo(ImageView image,String url,boolean priority){if(image==null||isDestroyed()||isFinishing())return;com.bumptech.glide.RequestManager manager=com.bumptech.glide.Glide.with(this);if(url==null||!(url.startsWith("https://")||url.startsWith("http://"))){manager.clear(image);return;}com.bumptech.glide.RequestBuilder<android.graphics.Bitmap> request=manager.asBitmap().load(url).diskCacheStrategy(com.bumptech.glide.load.engine.DiskCacheStrategy.ALL).priority(priority?com.bumptech.glide.Priority.HIGH:com.bumptech.glide.Priority.NORMAL).dontAnimate().timeout(10000);android.graphics.drawable.Drawable placeholder=image.getDrawable();if(placeholder!=null)request=request.placeholder(placeholder).error(placeholder);if(image.getScaleType()==ImageView.ScaleType.CENTER_CROP)request=request.centerCrop();else request=request.fitCenter();request.into(image);}
 void clearArtwork(View v){if(v instanceof ImageView)com.bumptech.glide.Glide.with(this).clear(v);else if(v instanceof android.view.ViewGroup){android.view.ViewGroup g=(android.view.ViewGroup)v;for(int i=0;i<g.getChildCount();i++)clearArtwork(g.getChildAt(i));}}'''+s[b:]
# All grid artwork remains within a padded frame, without cropping.
change('icon.setScaleType(tiles&&poster?ImageView.ScaleType.CENTER_CROP:ImageView.ScaleType.FIT_CENTER);row.addView(icon,new LinearLayout.LayoutParams(tiles?-1:dp(44),dp(tiles?(poster?150:60):40)));logo(icon,c.logo);','''icon.setScaleType(ImageView.ScaleType.FIT_CENTER);icon.setAdjustViewBounds(false);icon.setPadding(dp(2),dp(2),dp(2),dp(2));icon.setBackgroundColor(0xff081927);row.setClipChildren(true);row.setClipToPadding(true);int posterHeight=libraryPosterHeight(cols);row.addView(icon,new LinearLayout.LayoutParams(tiles?-1:dp(44),dp(tiles?(poster?posterHeight:60):40)));logo(icon,c.logo,count<cols*3);''')
change('LinearLayout.LayoutParams card=new LinearLayout.LayoutParams(0,dp(poster?210:105),1);','LinearLayout.LayoutParams card=new LinearLayout.LayoutParams(0,dp(poster?posterHeight+68:105),1);')
# Cancel stale view requests when a category changes. Filter before sorting,
# rather than sorting every channel/movie/series in every provider category.
change('list.removeAllViews();String q=query.toLowerCase(Locale.ROOT);','clearArtwork(list);list.removeAllViews();if(restoringCache&&channels.isEmpty()){list.addView(text("Loading saved library…",14));return;}String q=query.toLowerCase(Locale.ROOT);')
change('ArrayList<Channel> ordered=new ArrayList<>(channels);if(sortMode==1||chosenGroup.equals("Recently Added"))','ArrayList<Channel> ordered=new ArrayList<>();for(Channel candidate:channels)if(matches(candidate)&&inGroup(candidate,chosenGroup)&&candidate.name.toLowerCase(Locale.ROOT).contains(q))ordered.add(candidate);if(sortMode==1||chosenGroup.equals("Recently Added"))')
change('for(Channel c:ordered){if(!matches(c)||!c.name.toLowerCase(Locale.ROOT).contains(q)||!inGroup(c,chosenGroup))continue;','for(Channel c:ordered){')
# Existing cache memory recovery also clears the new artwork cache.
s=s.replace('logos.evictAll();','logos.evictAll();com.bumptech.glide.Glide.get(this).clearMemory();')
# Portrait sliders use a compact centered height rather than match-parent.
change('if(!isTelevision()){centerArea.addView(sideLevel(true),new FrameLayout.LayoutParams(dp(44),-1,Gravity.LEFT|Gravity.CENTER_VERTICAL));centerArea.addView(sideLevel(false),new FrameLayout.LayoutParams(dp(44),-1,Gravity.RIGHT|Gravity.CENTER_VERTICAL));}','if(!isTelevision()){int sideHeight=landscape()?-1:dp(144);centerArea.addView(sideLevel(true),new FrameLayout.LayoutParams(dp(44),sideHeight,Gravity.LEFT|Gravity.CENTER_VERTICAL));centerArea.addView(sideLevel(false),new FrameLayout.LayoutParams(dp(44),sideHeight,Gravity.RIGHT|Gravity.CENTER_VERTICAL));}')
# Main libraries open at once, even when a local cache is being read.
# Build the real library shell and fill its existing contents on completion.
change('if(restoringCache){pendingDashboardAction=null;pendingLibrary=sections[i];return;}','if(restoringCache){pendingDashboardAction=null;pendingLibrary=null;tab=sections[i];home();return;}')
change('void home(){if(restoringCache){pendingDashboardAction=null;pendingLibrary=tab;return;}if(loading){syncBusy();return;}','void home(){if(loading&&!restoringCache){syncBusy();return;}startupLibraryOpen=restoringCache;')
change('void dashboard(){clearMovieNavigation();','void dashboard(){startupLibraryOpen=false;clearMovieNavigation();')
change('loading=false;restoringCache=false;rememberSuccessfulRefresh(o,snapshot.times);dashboard();if(convert)savePlaylistSnapshot();openPendingLibrary();','loading=false;restoringCache=false;rememberSuccessfulRefresh(o,snapshot.times);finishStartupLibrary();if(convert||snapshot.batch<512)savePlaylistSnapshot();openPendingLibrary();')
change('loading=false;restoringCache=false;active=o;base=','loading=false;restoringCache=false;startupLibraryOpen=false;active=o;base=')
# TV empty lists also have an explicit, non-modal loading state.
change('tvGroups();tvRows();\n  if(selectedPreview!=null)','tvGroups();tvRows();if(restoringCache&&channels.isEmpty()&&guideInfo!=null)guideInfo.setText("Loading saved channels…");\n  if(selectedPreview!=null)')
helpers=r'''
 boolean startupLibraryOpen;
 int libraryPosterHeight(int columns){int width=(int)(getResources().getDisplayMetrics().widthPixels/getResources().getDisplayMetrics().density);if(landscape()&&gridMode)width=(int)(width*.70f);int card=Math.max(64,(width-24)/Math.max(1,columns)-12);return Math.max(105,Math.min(270,(int)(card*1.5f)));}
 void finishStartupLibrary(){boolean populate=startupLibraryOpen&&!dashboard&&!settingsPage&&!playing&&!expanded;startupLibraryOpen=false;if(populate){buildLibrary();}else dashboard();}
'''
change(' String installedVersionLabel(){',helpers+'\n String installedVersionLabel(){')
p.write_text(s)

# Fewer authenticated records for new caches: preserve existing encryption and
# old format compatibility. Split oversized batches instead of losing a cache.
cache=p.parent/'ChunkPlaylistCache.java';t=cache.read_text()
def rep(a,b):
 global t
 assert t.count(a)==1,a[:150]
 t=t.replace(a,b,1)
rep('BATCH=128;','BATCH=512;')
rep('header.put("count",items.size());writeRecord','header.put("count",items.size());header.put("batch",BATCH);writeRecord')
rep('writeRecord(out,key,id,index++,a.toString());','index=writeBatch(out,key,id,index,a);')
rep('    static final class Snapshot {final','''    private static int writeBatch(DataOutputStream out,SecretKey key,String id,int index,JSONArray rows)throws Exception{
        String raw=rows.toString();if(raw.getBytes(StandardCharsets.UTF_8).length<=MAX_RECORD-16){writeRecord(out,key,id,index,raw);return index+1;}
        if(rows.length()<=1)throw new IOException("Cache record too large");
        JSONArray first=new JSONArray(),second=new JSONArray();int mid=rows.length()/2;for(int i=0;i<rows.length();i++){if(i<mid)first.put(rows.get(i));else second.put(rows.get(i));}
        return writeBatch(out,key,id,writeBatch(out,key,id,index,first),second);
    }
    static final class Snapshot {int batch=128;final''')
rep('int count=header.getInt("count");if(count<=0','int count=header.getInt("count");result.batch=header.optInt("batch",128);if(result.batch<1||result.batch>512)throw new IOException("Invalid batch size");if(count<=0')
rep('int expected=Math.min(BATCH,count-result.items.size());if(a.length()!=expected)throw new IOException("Invalid item batch");','int expected=Math.min(result.batch,count-result.items.size());if(a.length()<1||a.length()>expected||(result.batch==128&&a.length()!=expected))throw new IOException("Invalid item batch");')
cache.write_text(t)
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 70; versionName '70.0'" in t;g.write_text(t.replace("versionCode 70; versionName '70.0'","versionCode 71; versionName '71.0'")+"\ndependencies { implementation 'com.github.bumptech.glide:glide:4.16.0' }\n")
(root/'V71-NOTES.txt').write_text('Artwork: Glide memory/disk cache, prioritized first rows, fit-center padded poster frames with responsive heights, cancel stale image requests, filter before sorting. Mobile portrait side sliders capped at 144dp; landscape retained and TV hidden. Main libraries open while encrypted cache restores, then populate; compatible larger authenticated cache batches migrate automatically, with no repeated network updates. Cold-cache image and playlist load times remain dependent on device/provider. Device testing required.\n')
