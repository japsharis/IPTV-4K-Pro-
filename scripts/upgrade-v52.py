from pathlib import Path
import sys
root=Path(sys.argv[1])
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
def change(old,new):
    global s
    assert s.count(old)==1, old[:100]
    s=s.replace(old,new,1)
a=s.index(' void applySize()'); b=s.index('\n',s.index(' void sizeMenu()',a))
s=s[:a]+''' int[] ratioModes={0,3,4,1,2};
 String[] ratioLabels={"Fit","Fill","Zoom","Width","Height"};
 TextView ratioControl;
 int ratioIndex(){int mode=prefs.getInt("screen_size",0);for(int i=0;i<ratioModes.length;i++)if(ratioModes[i]==mode)return i;return 0;}
 String ratioName(){return ratioLabels[ratioIndex()];}
 void applySize(){if(view!=null)view.setResizeMode(ratioModes[ratioIndex()]);}
 void cycleRatio(){if(view==null)return;int next=(ratioIndex()+1)%ratioModes.length;prefs.edit().putInt("screen_size",ratioModes[next]).apply();applySize();if(ratioControl!=null){ratioControl.setText(ratioName());ratioControl.setContentDescription("Aspect ratio: "+ratioName()+". Activate to change");}}
''' +s[b:]
change('timeline=null;trackDrawer=null;', 'timeline=null;ratioControl=null;playToggle=null;trackDrawer=null;')
change('TextView elapsed,total,playToggle,gestureLabel;', 'TextView elapsed,total,gestureLabel; ImageButton playToggle;')
change('playToggle.setText(player.isPlaying()?"Ⅱ":"▶");','if(playToggle!=null){boolean playingNow=player.isPlaying();if(!Boolean.valueOf(playingNow).equals(playToggle.getTag())){playToggle.setImageResource(playingNow?R.drawable.hud_pause:R.drawable.hud_play);playToggle.setContentDescription(playingNow?"Pause":"Play");playToggle.setTag(playingNow);}}')
start=s.index(' void fullLayout('); end=s.index('\n',start)
line=s[start:end]
line=line.replace('overlayControls.setBackgroundColor(0x66000000);','overlayControls.setBackgroundColor(0x28000000);overlayControls.setPadding(dp(8),dp(4),dp(8),dp(6));')
line=line.replace('top.addView(control("‹",()->onBackPressed()));top.addView(text(c==null?"Player":c.name,16),new LinearLayout.LayoutParams(0,-2,1));','top.setPadding(0,0,0,dp(4));addHudIcon(top,R.drawable.hud_back,"Back",()->onBackPressed());TextView title=text(c==null?"Player":c.name,16);title.setSingleLine(true);title.setEllipsize(android.text.TextUtils.TruncateAt.END);top.addView(title,new LinearLayout.LayoutParams(0,-2,1));')
line=line.replace('top.addView(control("Lock",','addHudIcon(top,R.drawable.hud_lock,"Lock controls",').replace('Toast.LENGTH_SHORT).show();}));top.addView(control("PiP",()->enterMiniPlayer()));top.addView(control("Cast",','Toast.LENGTH_SHORT).show();});addHudIcon(top,R.drawable.hud_pip,"Picture-in-picture",()->enterMiniPlayer());addHudIcon(top,R.drawable.hud_cast,"Cast",')
line=line.replace('startActivity(intent);}));top.addView(control("Settings",()->trackPanel()));','startActivity(intent);});addHudIcon(top,R.drawable.hud_settings,"Settings",()->trackPanel());')
left=line.index('center.addView(control('); right=line.index('overlayControls.addView(center',left)
line=line[:left]+'''addCenterIcon(center,hudIcon(live?R.drawable.hud_prev:R.drawable.hud_back10,live?"Previous channel":"Rewind 10 seconds",()->{if(live)stepChannel(-1);else skipTime(-10000);}),48);playToggle=hudIcon(R.drawable.hud_play,"Play",()->{if(player!=null){if(player.isPlaying())player.pause();else player.play();}});addCenterIcon(center,playToggle,64);addCenterIcon(center,hudIcon(live?R.drawable.hud_next:R.drawable.hud_forward10,live?"Next channel":"Forward 10 seconds",()->{if(live)stepChannel(1);else skipTime(10000);}),48);'''+line[right:]
line=line.replace('timeRow.setGravity(Gravity.CENTER_VERTICAL);','timeRow.setGravity(Gravity.CENTER_VERTICAL);timeRow.setBackground(hudSurface(false));timeRow.setPadding(dp(5),0,dp(5),0);')
line=line.replace('timeline.setMax(1000);','timeline.setMax(1000);timeline.setProgressTintList(android.content.res.ColorStateList.valueOf(0xff63cfff));timeline.setThumbTintList(android.content.res.ColorStateList.valueOf(0xffa78bfa));')
line=line.replace('total=text("--:--",12);','total=text("--:--",12);if(live)total.setTextColor(0xffff8499);')
left=line.index('bottom.addView(control('); right=line.index('overlayControls.addView(bottom)',left)
line=line[:left]+'''bottom.setPadding(0,dp(4),0,0);addHudAction(bottom,live?R.drawable.hud_tv:R.drawable.hud_speed,live?"Channels":"Speed",()->{if(live)channelPicker();else speedMenu();});addHudAction(bottom,live?R.drawable.hud_record:R.drawable.hud_download,live?"Record":"Download",()->{if(c!=null)saveStream(c);});ratioControl=addHudAction(bottom,R.drawable.hud_ratio,ratioName(),()->cycleRatio());ratioControl.setContentDescription("Aspect ratio: "+ratioName()+". Activate to change");addHudAction(bottom,R.drawable.hud_audio,"Audio / CC",()->trackPanel());'''+line[right:]
assert 'sizeMenu' not in line and 'top.addView(control(' not in line and 'addHudIcon(top,R.drawable.hud_cast' in line
s=s[:start]+line+s[end:]
change('panel.addView(button("Aspect ratio",()->sizeMenu()));','Button ratioSetting=button("Aspect ratio · "+ratioName(),()->{});ratioSetting.setOnClickListener(v->{cycleRatio();ratioSetting.setText("Aspect ratio · "+ratioName());});panel.addView(ratioSetting);')
helpers='''
 GradientDrawable hudSurface(boolean active){GradientDrawable d=new GradientDrawable(GradientDrawable.Orientation.TL_BR,active?new int[]{0xff254d80,0xff56347e}:new int[]{0xd922344c,0xdb101320,0xd92c1949});d.setCornerRadius(dp(16));d.setStroke(dp(active?2:1),active?0xff92dfff:0xff556c98);return d;}
 void hudStyle(View v){android.graphics.drawable.StateListDrawable states=new android.graphics.drawable.StateListDrawable();states.addState(new int[]{android.R.attr.state_pressed},hudSurface(true));states.addState(new int[]{android.R.attr.state_focused},hudSurface(true));states.addState(new int[]{},hudSurface(false));v.setBackground(states);v.setFocusable(true);v.setClickable(true);}
 ImageButton hudIcon(int icon,String description,Runnable action){ImageButton b=new ImageButton(this);b.setImageResource(icon);b.setScaleType(ImageView.ScaleType.CENTER_INSIDE);b.setPadding(dp(9),dp(9),dp(9),dp(9));b.setContentDescription(description);if(android.os.Build.VERSION.SDK_INT>=26)b.setTooltipText(description);hudStyle(b);b.setOnClickListener(v->{showControls();action.run();});return b;}
 void addHudIcon(LinearLayout row,int icon,String description,Runnable action){LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(dp(48),dp(48));lp.setMargins(dp(3),0,dp(3),0);row.addView(hudIcon(icon,description,action),lp);}
 void addCenterIcon(LinearLayout row,ImageButton b,int size){FrameLayout cell=new FrameLayout(this);row.addView(cell,new LinearLayout.LayoutParams(0,-2,1));cell.addView(b,new FrameLayout.LayoutParams(dp(size),dp(size),Gravity.CENTER));}
 TextView addHudAction(LinearLayout row,int icon,String label,Runnable action){TextView t=text(label,12);t.setTextColor(Color.WHITE);t.setGravity(Gravity.CENTER);t.setSingleLine(true);t.setEllipsize(android.text.TextUtils.TruncateAt.END);t.setPadding(dp(4),dp(4),dp(4),dp(4));android.graphics.drawable.Drawable d=getDrawable(icon);d.setBounds(0,0,dp(23),dp(23));boolean wide=getResources().getConfiguration().screenWidthDp>=600;if(wide)t.setCompoundDrawables(d,null,null,null);else t.setCompoundDrawables(null,d,null,null);t.setCompoundDrawablePadding(dp(4));hudStyle(t);t.setContentDescription(label);t.setOnClickListener(v->{showControls();action.run();});LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,dp(wide?48:58),1);lp.setMargins(dp(3),0,dp(3),0);row.addView(t,lp);return t;}
'''
s=s.replace(' void fullLayout(',helpers+' void fullLayout(',1)
p.write_text(s)
icons={
'back':'M15,5 L8,12 L15,19 L17,17 L12,12 L17,7 Z',
'lock':'M7,10 L7,7 A5,5 0 0,1 17,7 L17,10 L19,10 L19,22 L5,22 L5,10 Z M9,10 L15,10 L15,7 A3,3 0 0,0 9,7 Z M12,14 A2,2 0 1,0 12,18 A2,2 0 1,0 12,14 Z',
'pip':'M2,3 H22 V21 H2 Z M4,5 V19 H20 V5 Z M11,11 H19 V18 H11 Z',
'cast':'M2,3 H22 V19 H11 V17 H20 V5 H2 Z M2,10 A9,9 0 0,1 11,19 H9 A7,7 0 0,0 2,12 Z M2,14 A5,5 0 0,1 7,19 H5 A3,3 0 0,0 2,16 Z M2,18 H4 V20 H2 Z',
'settings':'M10,2 H14 L15,5 L17,6 L20,5 L22,9 L20,11 V13 L22,15 L20,19 L17,18 L15,19 L14,22 H10 L9,19 L7,18 L4,19 L2,15 L4,13 V11 L2,9 L4,5 L7,6 L9,5 Z M12,8 A4,4 0 1,0 12,16 A4,4 0 1,0 12,8 Z',
'play':'M7,3 L21,12 L7,21 Z','pause':'M6,4 H10 V20 H6 Z M14,4 H18 V20 H14 Z',
'prev':'M4,5 H7 V19 H4 Z M20,5 L9,12 L20,19 Z','next':'M17,5 H20 V19 H17 Z M4,5 L15,12 L4,19 Z',
'back10':'M11,3 V0 L3,6 L11,12 V8 A7,7 0 1,1 5,16 L2,16 A10,10 0 1,0 11,5 Z M9,12 H11 V18 H9 Z M13,12 H17 V18 H13 Z M14,13 V17 H16 V13 Z',
'forward10':'M13,3 V0 L21,6 L13,12 V8 A7,7 0 1,0 19,16 L22,16 A10,10 0 1,1 13,5 Z M8,12 H10 V18 H8 Z M12,12 H16 V18 H12 Z M13,13 V17 H15 V13 Z',
'ratio':'M2,4 H22 V20 H2 Z M4,6 V18 H20 V6 Z M6,8 H11 V10 H8 V13 H6 Z M18,11 H16 V14 H13 V16 H18 Z',
'audio':'M3,12 A9,9 0 0,1 21,12 V20 H16 V12 H19 A7,7 0 0,0 5,12 H8 V20 H3 Z',
'record':'M12,2 A10,10 0 1,0 12,22 A10,10 0 1,0 12,2 Z M12,4 A8,8 0 1,0 12,20 A8,8 0 1,0 12,4 Z M12,7 A5,5 0 1,0 12,17 A5,5 0 1,0 12,7 Z',
'download':'M10,2 H14 V12 H19 L12,19 L5,12 H10 Z M3,20 H21 V22 H3 Z',
'tv':'M4,6 H10 L6,2 L7,1 L12,6 L17,1 L18,2 L14,6 H20 Q22,6 22,8 V20 H2 V8 Q2,6 4,6 Z M4,8 V18 H20 V8 Z',
'speed':'M2,14 A10,10 0 1,1 22,14 V20 H2 Z M4,14 V18 H20 V14 A8,8 0 1,0 4,14 Z M11,14 L17,8 L14,16 Z'
}
d=root/'app/src/main/res/drawable'
for name,path in icons.items():
    color='#FF738D' if name=='record' else '#F2F6FF'
    (d/f'hud_{name}.xml').write_text(f'<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="28dp" android:height="28dp" android:viewportWidth="24" android:viewportHeight="24"><path android:fillColor="{color}" android:fillType="evenOdd" android:pathData="{path}"/></vector>\n')
b=root/'app/build.gradle';g=b.read_text();assert 'versionCode 51; versionName \'51.0\'' in g;b.write_text(g.replace("versionCode 51; versionName '51.0'","versionCode 52; versionName '52.0'"))
w=root/'.github/workflows/build-apk.yml';w.write_text(w.read_text().replace('V51','V52'))
(root/'APK-WORKFLOW.txt').write_text(w.read_text())
(root/'V52-NOTES.txt').write_text('V52: Native vector HUD icons, glass-effect blue/violet controls, direct resize cycling Fit / Fill / Zoom / Width / Height. No aspect-ratio dialog. Existing HTTP handling and playback retained. Android device testing required.\n')
