from pathlib import Path
import sys,re,xml.etree.ElementTree as ET
root=Path(sys.argv[1]); scripts=Path(__file__).resolve().parent
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
for name,body in [('checkUpdate',' void checkUpdate(boolean manual){if(appUpdater==null)appUpdater=new AppUpdater(this);appUpdater.check(manual);}'),('updateSource',' void updateSource(){if(appUpdater==null)appUpdater=new AppUpdater(this);appUpdater.settings();}')]:
    pattern=r'(?m)^ void '+name+r'\([^\n]*\n'
    s,n=re.subn(pattern,body+'\n',s)
    assert n==1,name
s=s.replace(' void checkUpdate(boolean manual)', ' AppUpdater appUpdater;\n void checkUpdate(boolean manual)',1)
s=s.replace('"Update source"','"Automatic updates"')
assert 'super.onActivityResult(r,c,d);' in s
s=s.replace('super.onActivityResult(r,c,d);','super.onActivityResult(r,c,d);if(r==856){if(appUpdater!=null)appUpdater.permissionResult();return;}',1)
assert 'super.onDestroy();}' in s
s=s.replace('super.onDestroy();}','if(appUpdater!=null)appUpdater.close();super.onDestroy();}',1)
p.write_text(s)
(p.parent/'AppUpdater.java').write_text((scripts/'AppUpdater.java').read_text())
(p.parent/'UpdateFileProvider.java').write_text('package com.iptv4kpro.player;\npublic final class UpdateFileProvider extends androidx.core.content.FileProvider {}\n')
manifest=root/'app/src/main/AndroidManifest.xml'
t=manifest.read_text()
assert '<application ' in t and '</application>' in t
t=t.replace('<application ','<uses-permission android:name="android.permission.REQUEST_INSTALL_PACKAGES"/><application ',1)
t=t.replace('</application>','<provider android:name=".UpdateFileProvider" android:authorities="com.iptv4kpro.player.updates" android:exported="false" android:grantUriPermissions="true"><meta-data android:name="android.support.FILE_PROVIDER_PATHS" android:resource="@xml/update_paths"/></provider></application>')
ET.fromstring(t);manifest.write_text(t)
xml=root/'app/src/main/res/xml';xml.mkdir(exist_ok=True)
(xml/'update_paths.xml').write_text('<paths xmlns:android="http://schemas.android.com/apk/res/android"><cache-path name="verified_update" path="updates/"/></paths>\n')
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 55; versionName '55.0'" in t;g.write_text(t.replace("versionCode 55; versionName '55.0'","versionCode 56; versionName '56.0'"))
(root/'V56-NOTES.txt').write_text('Automatic GitHub update checks, Settings manual check and auto-check toggle, in-app download, SHA-256 and package/certificate verification, Android installer. Requires stable signing key and OS approval. Existing playlists retained for compatible in-place updates.\n')
