from pathlib import Path
import sys,re
root=Path(sys.argv[1])
main=root/'app/src/main'
manifest=main/'AndroidManifest.xml'
s=manifest.read_text()
assert 'android:label="IPTV 4K Pro"' in s
# Change only display branding, not identifiers, backup formats or endpoints.
for p in main.rglob('*'):
    if p.is_file() and p.suffix in ('.java','.kt','.xml'):
        t=p.read_text()
        t2=t.replace('IPTV 4K PRO','JAPZ IPTV 4K PRO').replace('IPTV 4K Pro','Japz IPTV 4K Pro')
        if t2!=t:p.write_text(t2)
assert 'android:label="Japz IPTV 4K Pro"' in manifest.read_text()
activity=main/'java/com/iptv4kpro/player/MainActivity.java'
t=activity.read_text()
# Let the longer dashboard brand wrap rather than disappear on narrow screens.
t=t.replace('TextView brand=text("JAPZ IPTV 4K PRO",18);brand.setTypeface(null,android.graphics.Typeface.BOLD);brand.setSingleLine(true);','TextView brand=text("JAPZ IPTV 4K PRO",18);brand.setTypeface(null,android.graphics.Typeface.BOLD);brand.setMaxLines(2);')
activity.write_text(t)
g=root/'app/build.gradle';t=g.read_text()
assert "versionCode 75; versionName '75.0'" in t
g.write_text(t.replace("versionCode 75; versionName '75.0'","versionCode 76; versionName '76.0'"))
(root/'V76-NOTES.txt').write_text('Display name changed to Japz IPTV 4K Pro on launcher, manifest, dashboard, library/detail headers and app dialogs. Existing icon, application ID, signing, update repository, APK filename convention, storage keys and backup format retained for compatibility. All V75 features retained.\n')
