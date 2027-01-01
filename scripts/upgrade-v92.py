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

main=base/'MainActivity.java'
# Each change is added only if the V91 script that ran did not include it.
if 'skipTime(k==KeyEvent.KEYCODE_DPAD_RIGHT' not in main.read_text():
    # TV: with the controls hidden, left/right skips 30 seconds at once and selects the time bar.
    edit(base/'MainActivity.java',[
     ('showControls();if(hidden){if(playToggle!=null)playToggle.requestFocus();return true;}',
      'showControls();if(hidden){if(isTelevision()&&(k==KeyEvent.KEYCODE_DPAD_LEFT||k==KeyEvent.KEYCODE_DPAD_RIGHT)&&player.isCurrentMediaItemSeekable()&&fullChannel!=null&&!"Live TV".equals(fullChannel.type)&&timeline!=null){skipTime(k==KeyEvent.KEYCODE_DPAD_RIGHT?30000:-30000);timeline.setEnabled(true);timeline.requestFocus();return true;}if(playToggle!=null)playToggle.requestFocus();return true;}',1),
    ])

if 'fetchStars' not in main.read_text():
    # If the list had no rating, ask the provider for that title's details and remember the answer.
    edit(base/'MainActivity.java',[
     ('if("Movies".equals(c.type)||"Series".equals(c.type)&&c.url.isEmpty())rating=getSharedPreferences("ratings_v91",0).getFloat(ratingKey(c),0);',
      '''starTargets.remove(art);
      if("Movies".equals(c.type)||"Series".equals(c.type)&&c.url.isEmpty()){
       android.content.SharedPreferences saved=getSharedPreferences("ratings_v91",0);String key=ratingKey(c);
       if(saved.contains(key))rating=saved.getFloat(key,0);else{starTargets.put(art,c);fetchStars(c,key);}
      }''',1),
     ('logo(icon,c.logo,count<cols*3);','logo(icon,c.logo,count<cols*3);showStars(icon,c);',1),
     (' void showStars(ImageView art,Channel c){',
      ''' final java.util.WeakHashMap<ImageView,Channel> starTargets=new java.util.WeakHashMap<>();
     final Set<String> starPending=new HashSet<>();
     final java.util.concurrent.LinkedBlockingDeque<Runnable> starQueue=new java.util.concurrent.LinkedBlockingDeque<>();
     final java.util.concurrent.ExecutorService starWorker=new java.util.concurrent.ThreadPoolExecutor(2,2,0L,java.util.concurrent.TimeUnit.MILLISECONDS,starQueue);
     void fetchStars(Channel c,String key){
      if(base.isEmpty()||c.id.isEmpty()||!starPending.add(key))return;
      final boolean series="Series".equals(c.type);
      final String endpoint=api(series?"get_series_info":"get_vod_info")+(series?"&series_id=":"&vod_id=")+enc(c.id);
      starWorker.execute(()->{
       float found=-1;
       try{
        JSONObject info=new JSONObject(tvGuideRead(endpoint)).optJSONObject("info");
        double r=info==null?0:info.optDouble("rating_5based",0);
        if(!(r>0)&&info!=null)r=info.optDouble("rating",0)/2;
        found=r>0&&r<=5?(float)r:0;
       }catch(Exception ignored){}
       final float value=found;
       runOnUiThread(()->{
        if(value<0||isFinishing()||isDestroyed())return;
        getSharedPreferences("ratings_v91",0).edit().putFloat(key,value).apply();
        for(Map.Entry<ImageView,Channel> target:new ArrayList<>(starTargets.entrySet()))
         if(key.equals(ratingKey(target.getValue())))showStars(target.getKey(),target.getValue());
       });
      });
     }
     void showStars(ImageView art,Channel c){''',1),
    ])

edit(root/'app/build.gradle',[("versionCode 91; versionName '91.0'","versionCode 92; versionName '92.0'",1)])
(root/'V92-NOTES.txt').write_text('Ratings are fetched for posters when the list has none. TV left and right skip 30 seconds.\n')
