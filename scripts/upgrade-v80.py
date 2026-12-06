from pathlib import Path
import sys
root=Path(sys.argv[1])
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
def change(a,b):
 global s
 assert s.count(a)==1,a[:150]
 s=s.replace(a,b,1)
# Start once per foreground opening, not once per persisted calendar day.
change('noteInstalledVersion();checkUpdate(false);int saved=', 'noteInstalledVersion();int saved=')
change('@Override protected void onStart(){super.onStart();','@Override protected void onStart(){super.onStart();if(appUpdater==null)appUpdater=new AppUpdater(this);appUpdater.onForeground();')
change('@Override protected void onStop(){','@Override protected void onStop(){if(appUpdater!=null)appUpdater.onBackground();')
p.write_text(s)
u=p.parent/'AppUpdater.java'
s=u.read_text()
change('private boolean busy, waitingPermission;', 'private boolean busy, waitingPermission, foreground, checkedThisOpening, returningFromInstaller;\n    private AlertDialog updateOffer;')
change('void settings(){','''void onForeground(){
        foreground=true;
        if(returningFromInstaller){returningFromInstaller=false;checkedThisOpening=true;return;}
        check(false);
    }
    void onBackground(){
        foreground=false;checkedThisOpening=false;
        if(updateOffer!=null){updateOffer.dismiss();updateOffer=null;}
    }
    void settings(){''')
change('"Check automatically (once every 24 hours)","Manual checks only"','"Check whenever app opens","Manual checks only"')
change('if(busy||waitingPermission||!alive())return;', 'if(busy||waitingPermission||updateOffer!=null||!alive()||!foreground)return;')
change('if(!manual&&(!prefs.getBoolean("auto",true)||now-prefs.getLong("auto_attempt",prefs.getLong("checked",0))<24L*60*60*1000))return;', 'if(!manual&&(!prefs.getBoolean("auto",true)||checkedThisOpening))return;')
change('if(!manual)prefs.edit().putLong("auto_attempt",now).commit();','if(!manual)checkedThisOpening=true;')
# Keep existing exact asset validation, SHA-256, signature and installer.
# Show just one offer at a time and never display it over a background app.
a=s.index('            ui(()->{busy=false;prefs.edit().putLong("checked",now).apply();new AlertDialog.Builder(activity).setTitle(')
b=s.index('\n',a)
line=s[a:b]
assert 'setPositiveButton("Update now"' in line and 'setNegativeButton("Later"' in line
s=s[:a]+r'''            ui(()->{
                busy=false;prefs.edit().putLong("checked",now).apply();
                if(!foreground||updateOffer!=null||(!manual&&!prefs.getBoolean("auto",true)))return;
                final int current;
                try{current=installed();}catch(Exception ignored){return;}
                if(version<=current)return;
                updateOffer=new AlertDialog.Builder(activity)
                    .setTitle("App update available")
                    .setMessage("Japz IPTV 4K Pro\n\nInstalled version: V"+current+"\nNew version: V"+version+"\nDownload size: "+Math.max(1,(size+524288)/1048576)+" MB\n\nYour playlists and settings will be kept. Android will ask you to confirm installation.")
                    .setPositiveButton("Update now",(d,w)->{download(version,url,size,digest.substring(7));})
                    .setNegativeButton("Later",(d,w)->{checkedThisOpening=true;})
                    .create();
                updateOffer.setOnDismissListener(d->{if(updateOffer==d)updateOffer=null;});
                updateOffer.show();
            });'''+s[b:]
change('activity.startActivity(i);','returningFromInstaller=true;try{activity.startActivity(i);}catch(Exception e){returningFromInstaller=false;throw e;}')
change('void close(){closed=true;io.shutdownNow();dismissProgress();}', 'void close(){closed=true;onBackground();io.shutdownNow();dismissProgress();}')
u.write_text(s)
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 79; versionName '79.0'" in t;g.write_text(t.replace("versionCode 79; versionName '79.0'","versionCode 80; versionName '80.0'"))
(root/'V80-NOTES.txt').write_text('Check published signed APK on every foreground opening when automatic checks are enabled. Show one Update now / Later offer per opening only for a newer verified-metadata release. Later suppresses repeated offers during that opening; manual checks remain available. No dialog when current, silent automatic network failures, no popup while backgrounded. Existing download digest/package/certificate verification and Android installation confirmation retained. Playlist and EPG daily refresh policy unchanged. Physical device testing required.\n')
