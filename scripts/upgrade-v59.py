from pathlib import Path
import sys,re
root=Path(sys.argv[1])
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
def change(a,b):
    global s
    assert s.count(a)==1,a[:160]
    s=s.replace(a,b,1)
def line(name,body):
    global s
    s,n=re.subn(r'(?m)^ '+name+r'[^\n]*\n',lambda m:body+'\n',s)
    assert n==1,name
# Back on a TV hides the complete player HUD before returning to the browser.
change('@Override public void onBackPressed(){if(multiActive)', '@Override public void onBackPressed(){if(isTelevision()&&(expanded||playing)&&overlayControls!=null&&(overlayControls.getVisibility()==View.VISIBLE||trackDrawer!=null)){if(trackDrawer!=null)closeTracks();overlayHandler.removeCallbacks(hideControls);hideControls.run();if(gestureLabel!=null)gestureLabel.setVisibility(View.GONE);if(view!=null)view.requestFocus();return;}if(multiActive)')
# No Cast shortcut on dashboard. Casting inside the full-screen player is retained.
change('for(int k=0;k<3;k++){final int j=k;int[] icons={R.drawable.hud_cast,R.drawable.hud_settings,R.drawable.dash_account};String[] names={"Cast","Settings","Playlists"};TextView t=dashAction(icons[k],names[k],()->{if(j==0)startActivity(new Intent(this,CastScreen.class));else if(j==1)settings();else choose();},true);', 'for(int k=0;k<2;k++){final int j=k;int[] icons={R.drawable.hud_settings,R.drawable.dash_account};String[] names={"Settings","Playlists"};TextView t=dashAction(icons[k],names[k],()->{if(j==0)settings();else choose();},true);')
change('root.addView(header);\n ScrollView sc=new ScrollView(this);sc.setFillViewport(true);', 'root.addView(header);\n ScrollView sc=new ScrollView(this);sc.setFillViewport(true);') # verify dashboard anchor
change('dashRow(body,new int[]{R.drawable.dash_multi,R.drawable.hud_download,R.drawable.dash_refresh},new String[]{"Multi-screen","Saved videos","Update all"},new Runnable[]{()->multiMenu(),()->savedVideos(),()->{if(active!=null)load(active);else choose();}});','''dashRow(body,new int[]{R.drawable.dash_multi,R.drawable.hud_download,R.drawable.dash_refresh},new String[]{"Multi-screen","Saved videos","Update all"},new Runnable[]{()->multiMenu(),()->savedVideos(),()->{if(active!=null)load(active);else choose();}});
 TextView versionLabel=text(installedVersionLabel(),11);versionLabel.setGravity(Gravity.END);versionLabel.setTextColor(themeColor(0xffa2c6dc));versionLabel.setPadding(dp(4),dp(2),dp(6),dp(2));root.addView(versionLabel,new LinearLayout.LayoutParams(-1,-2));''')
change('statuses[i].setSingleLine(true);statuses[i].setEllipsize(android.text.TextUtils.TruncateAt.END);','statuses[i].setSingleLine(false);statuses[i].setMaxLines(3);statuses[i].setEllipsize(android.text.TextUtils.TruncateAt.END);statuses[i].setPadding(dp(4),dp(2),dp(2),dp(2));')
line('String status\\(int i\\)',r''' String status(int i){long t=prefs.getLong("updated_"+i,0);return t<=0?"Not updated yet":"Last updated\n"+android.text.format.DateFormat.format("dd MMM yyyy",t)+" · "+android.text.format.DateFormat.getTimeFormat(this).format(new java.util.Date(t));}''')
line('void paintSync\\(int i\\)',r''' void paintSync(int i){String state=syncText[i];boolean failed=state!=null&&state.startsWith("Failed"),finished=state!=null&&syncValue[i]>=100;boolean running=state!=null&&!failed&&!finished;if(statuses[i]!=null){statuses[i].setText(running?state:failed?"Failed · Retry\n"+status(i):status(i));statuses[i].setTextColor(failed?0xffffa4a4:themeColor(0xff86f4ff));}ProgressBar b=syncBars[i];if(b!=null){b.setVisibility(running?View.VISIBLE:View.GONE);b.setIndeterminate(running&&syncValue[i]<0);if(syncValue[i]>=0)b.setProgress(syncValue[i]);}}''')
# Saved theme palette. Restrict hue mapping to blue/cyan/purple/green UI colors,
# preserving semantic warning/record reds and neutral white text.
helpers=r'''
 String installedVersionLabel(){try{return "App version "+getPackageManager().getPackageInfo(getPackageName(),0).versionName;}catch(Exception e){return "IPTV 4K PRO";}}
 final String[] themeNames={"Neon Cinema","Emerald Green","Royal Purple","Midnight Gold","Ruby Red","Ocean Blue"};
 int themeIndex(){int i=prefs==null?0:prefs.getInt("appearance_theme",0);return i>=0&&i<themeNames.length?i:0;}
 int themeColor(int c){int i=themeIndex();if(i==0)return c;float[] hsv=new float[3];Color.colorToHSV(c,hsv);if(hsv[1]<.17f||hsv[2]<.035f||hsv[0]<65||hsv[0]>310)return c;float[] hues={190f,151f,272f,43f,355f,218f};float delta=(hsv[0]-195f)*.24f;hsv[0]=(hues[i]+delta+360f)%360f;if(i==3&&hsv[2]<.32f){hsv[1]=Math.min(hsv[1],.42f);hsv[2]*=.76f;}return Color.HSVToColor(Color.alpha(c),hsv);}
 void themeMenu(){if(loading){syncBusy();return;}ScrollView scroll=new ScrollView(this);LinearLayout options=column();options.setPadding(dp(8),dp(5),dp(8),dp(5));scroll.addView(options);final int[] pick={themeIndex()};final TextView[] choices=new TextView[themeNames.length];int[] accents={0xff00e7f7,0xff2ce8a1,0xffb18aff,0xffe9bb56,0xffff667b,0xff69aaff};for(int k=0;k<themeNames.length;k++){final int i=k;TextView row=text((i==pick[0]?"✓   ":"      ")+themeNames[i],16);row.setGravity(Gravity.CENTER_VERTICAL);row.setTextColor(Color.WHITE);dashSurface(row,0xff152537,0xff07101e,accents[i]);android.graphics.drawable.GradientDrawable swatch=new android.graphics.drawable.GradientDrawable();swatch.setColor(accents[i]);swatch.setShape(android.graphics.drawable.GradientDrawable.OVAL);swatch.setBounds(0,0,dp(24),dp(24));row.setCompoundDrawables(swatch,null,null,null);row.setCompoundDrawablePadding(dp(12));row.setContentDescription(themeNames[i]);LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,dp(52));lp.setMargins(0,dp(3),0,dp(3));options.addView(row,lp);choices[i]=row;row.setOnClickListener(v->{pick[0]=i;for(int j=0;j<choices.length;j++)if(choices[j]!=null)choices[j].setText((j==i?"✓   ":"      ")+themeNames[j]);});}new AlertDialog.Builder(this).setTitle("Appearance • Choose theme").setView(scroll).setPositiveButton("Apply",(d,w)->{prefs.edit().putInt("appearance_theme",pick[0]).apply();dashboard();}).setNegativeButton("Cancel",null).show();choices[pick[0]].requestFocus();}
'''
change(' int dp(int n)',helpers+'\n int dp(int n)')
change('"Playback performance","HTTP compatibility"};', '"Playback performance","HTTP compatibility","Appearance / Themes"};')
change('()->performanceMenu(),()->httpSettings()};','()->performanceMenu(),()->httpSettings(),()->themeMenu()};')
# Apply palette dynamically in selected instance UI methods, without touching static
# drawing classes or data/recording status colors. Keep approved default unchanged.
names=['Button button','void dashboard','void settings','void buildLibrary','void tvLibrary','void tvListStyle','TextView tvLabel','GradientDrawable hudSurface','GradientDrawable circleHud','void fullLayout','void dashSurface','TextView dashAction','LinearLayout playlistPage','LinearLayout profileTile','void trackPanel','void render','void refreshGroups','void home']
for name in names:
    pattern=r'(?m)^ '+re.escape(name)+r'\('
    m=re.search(pattern,s)
    if not m:continue
    # Methods in this code are generally compact single lines; multi-line dashboard and TV
    # layout end immediately before a class-level method/field at one-space indentation.
    start=m.start(); rest=s[m.end():]
    endmatch=re.search(r'\n (?:(?:@Override|static|final|private|public|protected)\s+)*(?:void|boolean|int|long|String|TextView|LinearLayout|GradientDrawable|ImageButton|Button|ListView|BaseAdapter|EditText|ArrayList<[^>]+>|final\s+\w+)\s+\w+|\n \}',rest)
    end=m.end()+endmatch.start() if endmatch else s.find('\n',m.end())
    if end<start:continue
    chunk=s[start:end]
    # only eight-digit ARGB literals, excluding already wrapped values
    def color(mm):
        v=int(mm.group(),16);r=(v>>16)&255;g=(v>>8)&255;b=v&255
        if max(r,g,b)-min(r,g,b)<14 or (r>g*1.35 and r>b*1.25):return mm.group()
        return 'themeColor('+mm.group()+')'
    chunk=re.sub(r'(?<!themeColor\()0x[0-9a-fA-F]{8}\b',color,chunk)
    s=s[:start]+chunk+s[end:]
# Some dashboard colors are on separate lines: verify active palette.
assert 'themeColor(0xff031424)' in s
# Apply accent on custom vertical sliders without changing the static class's access.
change('VerticalLevel slider=new VerticalLevel(this,max,initial,brightness?"Brightness":"Volume",n->','VerticalLevel slider=new VerticalLevel(this,max,initial,brightness?"Brightness":"Volume",themeColor(0xff00dcef),n->')
change('final int max;int value;final LevelChange change;','final int max,accent;int value;final LevelChange change;')
change('VerticalLevel(Context c,int m,int v,String name,LevelChange fn){super(c);max=m;','VerticalLevel(Context c,int m,int v,String name,int color,LevelChange fn){super(c);max=m;accent=color;')
change('paint.setColor(0xff00dcef);c.drawLine(x,y,x,bottom,paint);','paint.setColor(accent);c.drawLine(x,y,x,bottom,paint);')
p.write_text(s)
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 58; versionName '58.0'" in t;g.write_text(t.replace("versionCode 58; versionName '58.0'","versionCode 59; versionName '59.0'"))
(root/'V59-NOTES.txt').write_text('TV Back hides visible controls first, then exits player on next Back. Six saved appearance themes, default Neon Cinema, dashboard Cast removed (player Cast retained), actual per-section successful update date/time, progress shown only while running, small installed version footer. Existing permanent signing and updater retained. TV testing required.\n')
