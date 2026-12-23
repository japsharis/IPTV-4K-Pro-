"""Prepare V89 Play STORE edition from V88; does not edit the sideload build."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
here=Path(__file__).resolve().parent
java=root/'app/src/main/java/com/iptv4kpro/player'
p=java/'MainActivity.java'
s=p.read_text()
def replace(old,new):
    global s
    assert s.count(old)==1, old
    s=s.replace(old,new,1)
replace('super.onCreate(b);vpn=new VpnPanel(this);','super.onCreate(b);subscription=new PlaySubscription(this);vpn=new VpnPanel(this);')
replace('super.onStart();if(dashboard','super.onStart();subscription.foreground();if(dashboard')
replace('protected void onStop(){','protected void onStop(){subscription.background();')
replace('protected void onDestroy(){','protected void onDestroy(){subscription.close();')
# Replace the entire GitHub updater with Google Play listing access.
replace('void updateSource(){if(appUpdater==null)appUpdater=new AppUpdater(this);appUpdater.settings();}','void updateSource(){checkUpdate(true);}')
replace('void checkUpdate(boolean manual){if(appUpdater==null)appUpdater=new AppUpdater(this);appUpdater.check(manual);}','void checkUpdate(boolean manual){if(!manual)return;try{startActivity(new Intent(Intent.ACTION_VIEW,android.net.Uri.parse("market://details?id="+getPackageName())));}catch(Exception e){Toast.makeText(this,"Check for updates in Google Play",Toast.LENGTH_LONG).show();}}')
# Remove updater references from lifecycle, activity result, and declaration, then delete source.
for x in ['if(appUpdater!=null)appUpdater.onBackground();','if(appUpdater!=null)appUpdater.close();','if(appUpdater!=null)appUpdater.permissionResult();','AppUpdater appUpdater;']:
    replace(x,'')
# onStart may initialize updater directly, depending on version.
import re
s=re.sub(r'if\(appUpdater==null\)appUpdater=new AppUpdater\(this\);appUpdater.onForeground\(\);','',s)
assert 'appUpdater' not in s
replace('"VPN","Backup & restore"','"Premium subscription","Backup & restore"')
replace('()->vpn.show(),()->backupMenu()','()->subscription.show(),()->backupMenu()')
replace('"Check updates","Automatic updates"','"Play Store updates","Subscription status"')
replace('()->checkUpdate(true),()->updateSource()','()->checkUpdate(true),()->subscription.show()')
# Retain all existing accounts; limit creating new ones on free tier.
replace('void playlistEditor(int index,int kind){','void playlistEditor(int index,int kind){if(index<0&&accounts.length()>0&&!requirePremium())return;')
replace('if(loading)return;String name=n.getText().toString().trim(),url=u.getText().toString().trim();','if(loading)return;if(index<0&&accounts.length()>0&&!requirePremium())return;String name=n.getText().toString().trim(),url=u.getText().toString().trim();')
replace('void multiMenu(){','void multiMenu(){if(!requirePremium())return;')
replace('void openMulti(int count){','void openMulti(int count){if(!requirePremium())return;')
replace('void enhancementMenu(){','void enhancementMenu(){if(!requirePremium())return;')
replace('int enhancementHeight(){','int enhancementHeight(){if(!subscription.entitled())return 0;')
replace('void audioEnhancementMenu(){','void audioEnhancementMenu(){if(!requirePremium())return;')
replace('if(p==null||p!=player)return;boolean voice=','if(p==null||p!=player)return;if(!subscription.entitled()){releaseAudioEnhancement();return;}boolean voice=')
# Backup stays private or uses SAF, never requests all-files access in Play edition.
old=re.search(r' void backupMenu\(\)\{[^\n]+',s).group()
replace(old,''' void backupMenu(){if(loading||!requirePremium())return;new AlertDialog.Builder(this).setTitle("BACKUP & RESTORE").setItems(new String[]{"Create app-managed encrypted backup","Restore app-managed backup","Export using Android file picker","Import using Android file picker"},(d,i)->{if(loading||!requirePremium())return;if(i==0)backupDestination();else if(i==1)backupFiles();else {Intent f=new Intent(i==2?Intent.ACTION_CREATE_DOCUMENT:Intent.ACTION_OPEN_DOCUMENT);f.setType("application/octet-stream");f.addCategory(Intent.CATEGORY_OPENABLE);if(i==2)f.putExtra(Intent.EXTRA_TITLE,"JAPZ-IPTV-backup.iptvbackup");pickBackup(f,i==2?801:802);}}).show();}''')
replace('else storageLocations(false);','else backupFiles();')
replace('void backupResult(int r,Intent d,char[] pw){','void backupResult(int r,Intent d,char[] pw){if(!requirePremium())return;')
s=s.replace(' void updateSource(){', ' PlaySubscription subscription;\n boolean requirePremium(){if(subscription.entitled())return true;subscription.show();return false;}\n void updateSource(){',1)
s=re.sub(r' void storagePermission\(\)\{[^\n]+','',s)
s=re.sub(r' void storageLocations\(boolean export\)\{[^\n]+','',s)
s=re.sub(r' void browseBackup\(File folder,File boundary,boolean export\)\{[^\n]+','',s)
p.write_text(s)
(java/'PlaySubscription.java').write_text((here/'PlaySubscription.java').read_text())
(java/'AppUpdater.java').unlink()
(java/'UpdateFileProvider.java').unlink()
# VPN is not part of the initial Play build; keep playback callbacks compatible.
(java/'VpnPanel.java').write_text('package com.iptv4kpro.player;\nfinal class VpnPanel { VpnPanel(MainActivity a){} void beforePlayback(Runnable r){r.run();} void result(int r,int c,android.content.Intent d){} }\n')
m=root/'app/src/main/AndroidManifest.xml'
t=m.read_text()
for perm in ['REQUEST_INSTALL_PACKAGES','MANAGE_EXTERNAL_STORAGE']:
    t=t.replace(f'<uses-permission android:name="android.permission.{perm}"/>','')
t=re.sub(r'<provider android:name="\.UpdateFileProvider".*?</provider>','',t)
m.write_text(t)
g=root/'app/build.gradle'
t=g.read_text()
assert "versionCode 88; versionName '88.0'" in t
t=t.replace("versionCode 88; versionName '88.0'","versionCode 89; versionName '89.0-play'")
t=t.replace('compileSdk 35','compileSdk 36').replace('targetSdk 35','targetSdk 36')
t=t.replace("implementation 'com.wireguard.android:tunnel:1.0.20230706'; ",'')
t+='''\nandroid { buildFeatures { buildConfig true }; defaultConfig {
    def verifier = providers.environmentVariable("PLAY_VERIFIER_URL").orElse("").get()
    if (verifier && !(verifier ==~ /https:\\/\\/[A-Za-z0-9._:\\/-]+/)) throw new GradleException("PLAY_VERIFIER_URL must be HTTPS")
    buildConfigField "String", "PLAY_VERIFIER_URL", groovy.json.JsonOutput.toJson(verifier)
} }\ndependencies { implementation 'com.android.billingclient:billing:8.3.0' }\n'''
g.write_text(t)
top=root/'build.gradle'
top.write_text(top.read_text().replace("8.7.3","8.10.1"))
(root/'V89-PLAY-NOTES.txt').write_text('Play testing edition. Backend verifier is required before accepting payments; no production purchase status is faked. GitHub update installer, all-files permission and VPN are removed from this edition only. Test Play billing, TV/phone navigation, existing data, and 16KB native alignment before production.\n')
