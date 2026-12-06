from pathlib import Path
import sys,re
root=Path(sys.argv[1])
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
a=s.index(' void dashboard(){')
b=s.index('\n String status(',a)
dash=s[a:b]
old='for(int k=0;k<2;k++){final int j=k;int[] icons={R.drawable.hud_settings,R.drawable.dash_account};String[] names={"Settings","Playlists"};TextView t=dashAction(icons[k],names[k],()->{if(j==0)settings();else choose();},true);LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(dp(landscape()?76:60),dp(54));lp.setMargins(dp(3),0,0,0);header.addView(t,lp);}'
assert dash.count(old)==1,'dashboard header'
new='''LinearLayout welcomeHeader=column();welcomeHeader.setGravity(Gravity.END|Gravity.CENTER_VERTICAL);welcomeHeader.setPadding(dp(4),0,dp(5),0);String displayUser=active==null?"Guest":active.optString("name","User");if(displayUser.trim().isEmpty())displayUser="User";TextView welcomeCaption=text("Welcome",landscape()?13:10);welcomeCaption.setTextColor(themeColor(0xffc9efff));welcomeCaption.setGravity(Gravity.END);welcomeHeader.addView(welcomeCaption);TextView welcomeUser=text(displayUser,landscape()?17:13);welcomeUser.setTypeface(null,android.graphics.Typeface.BOLD);welcomeUser.setGravity(Gravity.END);welcomeUser.setSingleLine(true);welcomeUser.setEllipsize(android.text.TextUtils.TruncateAt.END);welcomeHeader.addView(welcomeUser,new LinearLayout.LayoutParams(-1,-2));header.addView(welcomeHeader,new LinearLayout.LayoutParams(dp(landscape()?180:88),-2));TextView settingsIcon=dashAction(R.drawable.hud_settings,"Settings",()->settings(),true);LinearLayout.LayoutParams settingsLp=new LinearLayout.LayoutParams(dp(landscape()?76:52),dp(54));settingsLp.setMargins(dp(3),0,0,0);header.addView(settingsIcon,settingsLp);'''
dash=dash.replace(old,new,1)
# V57 adds an Updating greeting and V59 themes the color. Match the
# declaration and insertion boundaries rather than the obsolete literal.
dash,n=re.subn(r'TextView welcome=text\([^;]*\);welcome\.setTextColor\([^;]*\);body\.addView\(welcome\);', '', dash, count=1)
assert n==1,'dashboard greeting'
dash,n=re.subn(r'TextView switcher=dashAction\([^;]*\);body\.addView\(switcher,[^;]*\);', '', dash, count=1)
assert n==1,'dashboard switcher'
assert 'body.addView(welcome)' not in dash and 'body.addView(switcher' not in dash
# Keep original Settings actions regardless of their historical labels.
# Explicitly add a Manage playlists entry to the settings page, using the
# root after the existing settings builder has initialized it.
s=s[:a]+dash+s[b:]
a=s.index(' void settings(){')
b=s.index('\n',a+1)
line=s[a:b]
if '()->choose()' in line and ('"Accounts"' in line or '"Playlists"' in line or '"Manage playlists"' in line):
    line=line.replace('"Accounts"','"Manage playlists"').replace('"Playlists"','"Manage playlists"')
else:
    # The settings method may span multiple lines. Insert via a wrapper
    # after the original method has constructed its view hierarchy.
    s=s.replace(' void settings(){',' void settingsBaseV77(){',1)
    helper=''' void settings(){settingsBaseV77();if(settingsPage&&root!=null){Button manage=button("Manage playlists",()->choose());root.addView(manage,Math.min(1,root.getChildCount()),new LinearLayout.LayoutParams(-1,dp(46)));}}'''
    s=s.replace(' void settingsBaseV77(){',helper+'\n void settingsBaseV77(){',1)
if ' void settingsBaseV77(){' not in s:s=s[:a]+line+s[b:]
p.write_text(s)
g=root/'app/build.gradle'
t=g.read_text()
assert "versionCode 76; versionName '76.0'" in t
g.write_text(t.replace("versionCode 76; versionName '76.0'","versionCode 77; versionName '77.0'"))
(root/'V77-NOTES.txt').write_text('Dashboard greeting and active playlist display name moved immediately before Settings icon. Removed duplicate Switch Playlist action and header Playlists shortcut. Playlist management retained in Settings under Manage playlists. Existing branding, features, data and signing unchanged.\n')
