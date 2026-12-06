from pathlib import Path
import sys,re
root=Path(sys.argv[1])
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
def change(a,b):
 global s
 assert s.count(a)==1,a[:160]
 s=s.replace(a,b,1)
# The original compound-drawable text controls need more vertical room than
# V78's fixed-height slots provide. Use independent icon and label views.
change('TextView settingsIcon=dashAction(R.drawable.hud_settings,"Settings",()->settings(),true);LinearLayout.LayoutParams settingsLp=new LinearLayout.LayoutParams(dp(landscape()?76:44),dp(46));header.addView(settingsIcon,settingsLp);TextView playlistsIcon=dashAction(R.drawable.dash_account,"Playlists",()->choose(),true);header.addView(playlistsIcon,new LinearLayout.LayoutParams(dp(landscape()?76:48),dp(46)));',
'''View settingsIcon=dashboardActionV79(R.drawable.hud_settings,"Settings",()->settings(),true);header.addView(settingsIcon,new LinearLayout.LayoutParams(dp(landscape()?80:52),dp(isTelevision()?58:52)));View playlistsIcon=dashboardActionV79(R.drawable.dash_account,"Playlists",()->choose(),true);header.addView(playlistsIcon,new LinearLayout.LayoutParams(dp(landscape()?80:55),dp(isTelevision()?58:52)));''')
a=s.index(' void dashRow(');b=s.index('\n',a)
s=s[:a]+''' void dashRow(LinearLayout body,int[] icons,String[] labels,Runnable[] actions){LinearLayout row=new LinearLayout(this);boolean shortLandscape=landscape()&&!isTelevision();for(int i=0;i<labels.length;i++){LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,dp(isTelevision()?60:shortLandscape?38:53),1);lp.setMargins(dp(2),dp(1),dp(2),dp(1));row.addView(dashboardActionV79(icons[i],labels[i],actions[i],!shortLandscape),lp);}body.addView(row);}'''+s[b:]
helper=r'''
 View dashboardActionV79(int icon,String title,Runnable action,boolean vertical){
  LinearLayout control=new LinearLayout(this);control.setOrientation(vertical?LinearLayout.VERTICAL:LinearLayout.HORIZONTAL);control.setGravity(Gravity.CENTER);control.setPadding(dp(2),dp(2),dp(2),dp(2));control.setClipChildren(false);
  ImageView symbol=new ImageView(this);symbol.setImageResource(icon);symbol.setScaleType(ImageView.ScaleType.FIT_CENTER);symbol.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
  int size=isTelevision()?25:vertical?21:20;
  LinearLayout.LayoutParams imageParams=new LinearLayout.LayoutParams(dp(size),dp(size));if(vertical)imageParams.bottomMargin=dp(2);else imageParams.rightMargin=dp(5);control.addView(symbol,imageParams);
  TextView label=text(title,isTelevision()?13:vertical?11:12);label.setIncludeFontPadding(false);label.setGravity(Gravity.CENTER);label.setSingleLine(true);label.setEllipsize(android.text.TextUtils.TruncateAt.END);label.setPadding(0,0,0,0);
  control.addView(label,new LinearLayout.LayoutParams(vertical?-1:-2,-2));control.setContentDescription(title);
  flatIcon(control);control.setOnClickListener(v->{if(restoringCache&&(!title.equals("Settings")&&!title.equals("Playlists"))){pendingLibrary=null;pendingDashboardAction=action;return;}if(loading&&!title.equals("Settings")&&!title.equals("Playlists")&&!browseDuringSync()){syncBusy();return;}action.run();});
  return control;
 }
'''
change(' String installedVersionLabel(){',helper+'\n String installedVersionLabel(){')
# Remove excessive inset from the tiny refresh buttons in the three cards.
a=s.index(' void dashboard(){');b=s.index('\n String status(',a)
d=s[a:b]
d,n=re.subn(r'(ImageButton refresh=hudIcon\(R\.drawable\.dash_refresh,[^;]*\);)',r'\1refresh.setPadding(dp(4),dp(4),dp(4),dp(4));',d,count=1)
assert n==1,'card refresh icon'
# Give narrow headers more space for the app brand without wrapping the
# Welcome username. The full account name remains in the account dialog.
d=d.replace('dp(landscape()?210:104)','dp(landscape()?210:94)')
s=s[:a]+d+s[b:]
p.write_text(s)
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 78; versionName '78.0'" in t;g.write_text(t.replace("versionCode 78; versionName '78.0'","versionCode 79; versionName '79.0'"))
(root/'V79-NOTES.txt').write_text('Fix V78 dashboard clipping: independent image and text controls, adequate TV header and shortcut heights, compact mobile layout and horizontal shortcuts on short landscape phones, smaller refresh button inset. Existing weighted single-screen dashboard, account details, audio language and enhancements retained. Physical display testing required.\n')
