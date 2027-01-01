from pathlib import Path
import sys

root=Path(sys.argv[1])
base=root/'app/src/main/java/com/iptv4kpro/player'

def edit(path,pairs):
    s=path.read_text()
    for old,new,count in pairs:
        assert s.count(old)==count,(path.name,old,s.count(old))
        s=s.replace(old,new)
    path.write_text(s)

edit(base/'MainActivity.java',[
 # Live TV opens on Channels history once there is something in it.
 ('?"Recently Added":"All categories";categoryQuery="";query="";shown=60;buildLibrary();}',
  '?"Recently Added":"All categories";if("Live TV".equals(tab)&&!liveOrder().isEmpty())chosenGroup="Channels history";categoryQuery="";query="";shown=60;buildLibrary();}',1),
 # Continue watching is ordered by most recently played.
 ('"Channels history".equals(group)?liveOrder():Collections.emptyList()',
  '"Channels history".equals(group)?liveOrder():"Continue watching".equals(group)?vodOrder():Collections.emptyList()',1),
 ('if("Channels history".equals(chosenGroup))sortLiveHistory(',
  'if("Channels history".equals(chosenGroup)||"Continue watching".equals(chosenGroup))sortLiveHistory(',2),
 ('for(String key:liveOrder())positions.put(key,index++);',
  'for(String key:("Continue watching".equals(chosenGroup)?vodOrder():liveOrder()))positions.put(key,index++);',1),
 ('if(seriesPlayback(c))rememberSeriesStart(c);',
  'if(seriesPlayback(c)){rememberSeriesStart(c);rememberVodOrder(seriesDetail);}',1),
 ('else if(recent.add(itemKey(c)))prefs.edit().putStringSet("recent",new HashSet<>(recent)).apply();',
  'else{recent.add(itemKey(c));rememberVodOrder(c);}',1),
 # Finished movies (95% or ended) leave Continue watching.
 ('boolean finished=ended||',
  'boolean finished=ended||("Movies".equals(fullChannel.type)&&duration>0&&pos>=duration*95/100)||',1),
 ('if("Series".equals(fullChannel.type)){updateSeriesMembership(',
  'if("Series".equals(fullChannel.type)||"Movies".equals(fullChannel.type)){updateSeriesMembership(',1),
 (' void sortLiveHistory(ArrayList<Channel> rows){',
  ''' String vodOrderKey(){return "vod_order_v89_"+categoryAccountId();}
 ArrayList<String> vodOrder(){
  ArrayList<String> order=new ArrayList<>();
  for(String hash:prefs.getString(vodOrderKey(),"").split(","))if(hash.matches("[0-9a-f]{64}")&&!order.contains(hash))order.add(hash);
  return order;
 }
 void rememberVodOrder(Channel c){
  String hash=PlaylistCache.hash(itemKey(c));ArrayList<String> order=vodOrder();
  order.remove(hash);order.add(0,hash);while(order.size()>700)order.remove(order.size()-1);
  prefs.edit().putStringSet("recent",new HashSet<>(recent)).putString(vodOrderKey(),android.text.TextUtils.join(",",order)).apply();
 }
 void sortLiveHistory(ArrayList<Channel> rows){''',1),
])

edit(base/'IndexedCatalog.java',[
 ('if("Channels history".equals(f.group)){','if("Channels history".equals(f.group)||"Continue watching".equals(f.group)){',1),
])

edit(root/'app/build.gradle',[("versionCode 88; versionName '88.0'","versionCode 89; versionName '89.0'",1)])
(root/'V89-NOTES.txt').write_text('Live TV opens on Channels history. Continue watching lists the most recently played first. Movies are removed after 95% or the end.\n')

# Movie and episode skip buttons and remote keys move 30 seconds.
edit(base/'MainActivity.java',[
 ('skipTime(-10000)','skipTime(-30000)',1),
 ('skipTime(10000)','skipTime(30000)',1),
 ('?10000:-10000)','?30000:-30000)',1),
 ('"Rewind 10 seconds"','"Rewind 30 seconds"',1),
 ('"Forward 10 seconds"','"Forward 30 seconds"',1),
])
# Change the "10" drawn inside both skip icons to "30".
three='M7.5,12 H11.5 V18 H7.5 V16.8 H10 V15.6 H8 V14.4 H10 V13.2 H7.5 Z M13,12 H17 V18 H13 Z M14,13 V17 H16 V13 Z'
res=root/'app/src/main/res'
for name,old in [('hud_back10.xml','M9,12 H11 V18 H9 Z M13,12 H17 V18 H13 Z M14,13 V17 H16 V13 Z'),
                 ('hud_forward10.xml','M8,12 H10 V18 H8 Z M12,12 H16 V18 H12 Z M13,13 V17 H15 V13 Z')]:
    found=list(res.glob('drawable*/'+name))
    assert len(found)==1,name
    edit(found[0],[(old,three,1)])
