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

# Add the 30-second skip if the V89 script that ran did not include it.
if 'skipTime(-30000)' not in (base/'MainActivity.java').read_text():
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

edit(root/'app/build.gradle',[("versionCode 89; versionName '89.0'","versionCode 90; versionName '90.0'",1)])
(root/'V90-NOTES.txt').write_text('Movies and series skip back and forward 30 seconds.\n')
