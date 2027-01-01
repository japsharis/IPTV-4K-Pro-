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
 # Remove the two buttons at the ends of the time bar. Remote left/right still skips 30 seconds.
 ('if(!live)addHudIcon(timeRow,R.drawable.hud_back10,"Rewind 30 seconds",()->{skipTime(-30000);showControls();});','',1),
 ('addHudIcon(timeRow,R.drawable.hud_forward10,"Forward 30 seconds",()->{skipTime(30000);showControls();});','',1),
])
edit(root/'app/build.gradle',[("versionCode 92; versionName '92.0'","versionCode 93; versionName '93.0'",1)])
(root/'V93-NOTES.txt').write_text('Removed the buttons at the ends of the time bar.\n')
