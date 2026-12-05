from pathlib import Path
import sys,re
root=Path(sys.argv[1])
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
def change(a,b):
    global s
    assert s.count(a)==1,a[:150]
    s=s.replace(a,b,1)
# A daily automatic network-attempt budget survives app restarts and APK replacements.
# Manual refresh and initial load of a newly added account remain possible.
change('now-oldest>=days("playlist_days",2)&&now-autoAttempt>=300000','now-oldest>=days("playlist_days",1)&&autoAllowed(active,"playlist")')
change('autoAttempt=now;load(active);','markAuto(active,"playlist");autoAttempt=now;load(active);')
change('now-epgAttempt>=300000','autoAllowed(active,"epg")')
change('epgAttempt=now;refreshGuideCache(false);','markAuto(active,"epg");epgAttempt=now;refreshGuideCache(false);')
change('intervalSelector("playlist_days",2)','intervalSelector("playlist_days",1)')
change('Checks when the app is open on its main screen. Playlist downloads use the inline progress bars. EPG refreshes cached Xtream channel guides (up to 16).','Checks while the main screen is idle. Automatic checks run at most once per 24 hours per playlist, including failed attempts. Manual Update all remains available. EPG refreshes up to 16 cached Xtream guides.')
# A successful full download, including a manual one, counts toward the daily budget.
change('ed.apply();savePlaylistSnapshot();tab="Live TV";dashboard();','ed.apply();markAuto(o,"playlist");savePlaylistSnapshot();tab="Live TV";dashboard();')
# If cache is unavailable, bootstrap once; subsequent launches do not loop downloads.
change('loading=false;restoringCache=false;autoAttempt=System.currentTimeMillis();load(o);','''loading=false;restoringCache=false;active=o;base=o.optInt("kind")==1?o.optString("url").replaceAll("/+$",""):"";user=o.optString("user");pass=o.optString("pass");if(autoAllowed(o,"playlist")){markAuto(o,"playlist");autoAttempt=System.currentTimeMillis();load(o);}else{for(int k=0;k<3;k++)syncNow(k,"Failed · Use Update all",0);dashboard();}''')
# Save a snapshot independently of the main network executor so closing an activity
# does not cancel its queued disk write. Android can still terminate the process.
change('final ExecutorService weatherWorker=Executors.newSingleThreadExecutor();','final ExecutorService weatherWorker=Executors.newSingleThreadExecutor();\n final ExecutorService cacheWriter=Executors.newSingleThreadExecutor();')
change('worker.execute(()->PlaylistCache.delete(this,id));','cacheWriter.execute(()->PlaylistCache.delete(this,id));')
change('worker.execute(()->{try{JSONObject snapshot=new JSONObject();','cacheWriter.execute(()->{try{JSONObject snapshot=new JSONObject();')
change('automationHandler.removeCallbacksAndMessages(null);weatherWorker.shutdownNow();','automationHandler.removeCallbacksAndMessages(null);cacheWriter.shutdown();weatherWorker.shutdownNow();')
# Cache failure must be visible rather than silently causing repeated downloads.
change('PlaylistCache.write(this,id,snapshot.toString());}catch(Exception ignored){}','PlaylistCache.write(this,id,snapshot.toString());}catch(Exception e){runOnUiThread(()->{if(!isFinishing()&&!isDestroyed())Toast.makeText(this,"Playlist saved for this session; offline cache unavailable. Use Update all if needed.",Toast.LENGTH_LONG).show();});}')
# When leaving the dashboard due to APK installation, preserve a version marker.
change('dashboard();checkUpdate(false);int saved=','dashboard();noteInstalledVersion();checkUpdate(false);int saved=')
helpers=r'''
 String autoKey(JSONObject o,String type){return "daily_"+type+"_"+guideAccountKey(o);}
 boolean autoAllowed(JSONObject o,String type){long last=prefs.getLong(autoKey(o,type),0),now=System.currentTimeMillis();return last<=0||last>now||now-last>=86400000L;}
 void markAuto(JSONObject o,String type){if(o!=null)prefs.edit().putLong(autoKey(o,type),System.currentTimeMillis()).commit();}
 void noteInstalledVersion(){try{int version=getPackageManager().getPackageInfo(getPackageName(),0).versionCode;int previous=prefs.getInt("last_seen_app_version",0);prefs.edit().putInt("last_seen_app_version",version).apply();if(previous>0&&version>previous)Toast.makeText(this,"IPTV 4K Pro updated successfully • V"+version,Toast.LENGTH_LONG).show();}catch(Exception ignored){}}
 android.graphics.drawable.Drawable focusUnderline(){return new android.graphics.drawable.Drawable(){final android.graphics.Paint p=new android.graphics.Paint(3);public void draw(android.graphics.Canvas c){android.graphics.Rect b=getBounds();float y=b.bottom-dp(3),inset=Math.min(dp(8),b.width()/6f);p.setColor(0xffffffff);p.setStrokeWidth(dp(4));p.setStrokeCap(android.graphics.Paint.Cap.ROUND);c.drawLine(b.left+inset,y,b.right-inset,y,p);p.setColor(themeColor(0xff00e7f7));p.setStrokeWidth(dp(2));c.drawLine(b.left+inset,y-dp(2),b.right-inset,y-dp(2),p);}public void setAlpha(int a){}public void setColorFilter(android.graphics.ColorFilter f){}public int getOpacity(){return android.graphics.PixelFormat.TRANSLUCENT;}};}
'''
change(' String installedVersionLabel(){',helpers+'\n String installedVersionLabel(){')
# Flat symbols remain background-free; use vivid focus underline, larger icon,
# bright text and content description. Preserve click handlers.
a=s.index(' void flatIcon(');b=s.index('\n',a)
s=s[:a]+''' void flatIcon(View v){v.setBackground(null);v.setFocusable(true);v.setClickable(true);if(v instanceof TextView){((TextView)v).setShadowLayer(3,0,1,Color.BLACK);}if(v instanceof ImageButton)((ImageButton)v).setColorFilter(Color.WHITE);android.graphics.drawable.StateListDrawable focus=new android.graphics.drawable.StateListDrawable();focus.addState(new int[]{android.R.attr.state_focused},focusUnderline());focus.addState(new int[]{android.R.attr.state_pressed},focusUnderline());focus.addState(new int[]{},new android.graphics.drawable.ColorDrawable(Color.TRANSPARENT));v.setBackground(focus);v.setOnFocusChangeListener((item,selected)->{item.setAlpha(selected?1f:.86f);item.setScaleX(selected?1.10f:1f);item.setScaleY(selected?1.10f:1f);if(item instanceof ImageButton)((ImageButton)item).setColorFilter(selected?themeColor(0xff00e7f7):Color.WHITE);if(item instanceof TextView){TextView t=(TextView)item;t.setTextColor(selected?themeColor(0xffb4ffff):Color.WHITE);t.setShadowLayer(selected?5:3,0,1,Color.BLACK);}if(item instanceof android.view.ViewGroup){android.view.ViewGroup g=(android.view.ViewGroup)item;for(int i=0;i<g.getChildCount();i++){View child=g.getChildAt(i);if(child instanceof TextView)((TextView)child).setTextColor(selected?themeColor(0xffb4ffff):Color.WHITE);}}});}'''+s[b:]
# Clear, high-contrast TV list focus and retained playing-row selection.
change('tvBorder(0xff087f9d,0xff65f8ff,2)','tvBorder(0xff096d91,0xffffffff,3)') if s.count('tvBorder(0xff087f9d,0xff65f8ff,2)')==1 else None
s=s.replace('tvBorder(0xff087f9d,0xff65f8ff,2)','tvBorder(0xff096d91,0xffffffff,3)')
s=s.replace('tvBorder(themeColor(0xff087f9d),themeColor(0xff65f8ff),2)','tvBorder(themeColor(0xff096d91),0xffffffff,3)')
# Strong focus on ordinary settings buttons and theme/profile options.
a=s.index(' Button button(');b=s.index('\n',a)
chunk=s[a:b];chunk=chunk.replace('f.setStroke(dp(2),','f.setStroke(dp(3),')
chunk=chunk.replace('b.setFocusable(true);return b;','b.setFocusable(true);b.setOnFocusChangeListener((v,selected)->{b.setTextColor(selected?themeColor(0xffb4ffff):Color.WHITE);b.setScaleX(selected?1.025f:1f);b.setScaleY(selected?1.025f:1f);});return b;')
s=s[:a]+chunk+s[b:]
s=s.replace('d.setStroke(dp(1),edge);','d.setStroke(dp(edge==0xffffffff?3:1),edge);')
s=s.replace('themeColor(0xff5bffff));','0xffffffff);') if False else s
# Don't force app restart after Android package installation. Android owns the installer.
p.write_text(s)
u=p.parent/'AppUpdater.java'
a=u.read_text()
old='now-prefs.getLong("checked",0)<6L*60*60*1000'
assert a.count(old)==1
a=a.replace(old,'now-prefs.getLong("auto_attempt",prefs.getLong("checked",0))<24L*60*60*1000')
old='busy=true;\n        io.execute(()->{try{'
assert a.count(old)==1
a=a.replace(old,'if(!manual)prefs.edit().putLong("auto_attempt",now).commit();\n        busy=true;\n        io.execute(()->{try{',1)
a=a.replace('Download size: "+(size/1048576)+" MB','Android will close the current app to install the update. Choose Open after installation; your playlists and settings stay saved.\\n\\nDownload size: "+(size/1048576)+" MB')
a=a.replace('"Check automatically","Manual checks only"','"Check automatically (once every 24 hours)","Manual checks only"')
u.write_text(a)
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 60; versionName '60.0'" in t;g.write_text(t.replace("versionCode 60; versionName '60.0'","versionCode 61; versionName '61.0'"))
(root/'V61-NOTES.txt').write_text('Daily persisted automatic playlist, EPG and APK checks; manual refresh available; default playlist interval one day, saved longer intervals retained. Cache writes separated from network shutdown, visible cache errors, post-upgrade version acknowledgement, high-contrast focus underline and larger symbols without filled player buttons. Android must close the process during APK replacement. Runtime testing and crash log needed if app closes unexpectedly after reopening.\n')
