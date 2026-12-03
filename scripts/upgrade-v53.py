from pathlib import Path
import sys
root=Path(sys.argv[1])
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
a=s.index(' void dashboard()'); b=s.index('\n String status(',a)
s=s[:a]+''' GradientDrawable dashGradient(int start,int end,int edge){GradientDrawable d=new GradientDrawable(GradientDrawable.Orientation.TL_BR,new int[]{start,end});d.setCornerRadius(dp(20));d.setStroke(dp(1),edge);return d;}
 void dashSurface(View v,int start,int end,int edge){android.graphics.drawable.StateListDrawable states=new android.graphics.drawable.StateListDrawable();states.addState(new int[]{android.R.attr.state_pressed},dashGradient(0xff294e78,0xff352550,0xff92dfff));states.addState(new int[]{android.R.attr.state_focused},dashGradient(0xff294e78,0xff352550,0xff92dfff));states.addState(new int[]{},dashGradient(start,end,edge));v.setBackground(states);v.setFocusable(true);v.setClickable(true);}
 TextView dashAction(int icon,String label,Runnable action,boolean vertical){TextView t=text(label,12);t.setGravity(Gravity.CENTER);t.setPadding(dp(6),dp(6),dp(6),dp(6));t.setSingleLine(true);t.setEllipsize(android.text.TextUtils.TruncateAt.END);android.graphics.drawable.Drawable d=getDrawable(icon);int z=dp(vertical?26:21);d.setBounds(0,0,z,z);if(vertical)t.setCompoundDrawables(null,d,null,null);else t.setCompoundDrawables(d,null,null,null);t.setCompoundDrawablePadding(dp(5));dashSurface(t,0xff192d44,0xff101c2d,0xff38536d);t.setContentDescription(label);t.setOnClickListener(v->action.run());return t;}
 void dashRow(LinearLayout body,int[] icons,String[] labels,Runnable[] actions){LinearLayout row=new LinearLayout(this);for(int i=0;i<labels.length;i++){LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,dp(68),1);lp.setMargins(dp(4),dp(4),dp(4),dp(4));row.addView(dashAction(icons[i],labels[i],actions[i],true),lp);}body.addView(row);}
 void dashboard(){release();playing=false;dashboard=true;settingsPage=false;root=column();root.setPadding(dp(10),dp(6),dp(10),dp(6));root.setBackground(new GradientDrawable(GradientDrawable.Orientation.TL_BR,new int[]{0xff080f1c,0xff101d32,0xff17142c}));setContentView(root);
 LinearLayout header=new LinearLayout(this);header.setGravity(Gravity.CENTER_VERTICAL);ImageView logo=new ImageView(this);logo.setImageResource(R.drawable.app_icon);header.addView(logo,new LinearLayout.LayoutParams(dp(36),dp(36)));TextView brand=text("IPTV 4K PRO",18);brand.setTypeface(null,android.graphics.Typeface.BOLD);brand.setSingleLine(true);brand.setEllipsize(android.text.TextUtils.TruncateAt.END);header.addView(brand,new LinearLayout.LayoutParams(0,-2,1));
 for(int k=0;k<3;k++){final int j=k;int[] icons={R.drawable.hud_cast,R.drawable.hud_settings,R.drawable.dash_account};String[] names={"Cast","Settings","Accounts"};TextView t=dashAction(icons[k],names[k],()->{if(j==0)startActivity(new Intent(this,CastScreen.class));else if(j==1)settings();else choose();},true);LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(dp(landscape()?76:60),dp(54));lp.setMargins(dp(3),0,0,0);header.addView(t,lp);}root.addView(header);
 ScrollView sc=new ScrollView(this);sc.setFillViewport(true);root.addView(sc,new LinearLayout.LayoutParams(-1,0,1));LinearLayout body=column();sc.addView(body);TextView welcome=text(active==null?"Choose or add a playlist to begin":"Welcome • "+active.optString("name","Playlist"),15);welcome.setTextColor(0xffc9d8ea);body.addView(welcome);LinearLayout cards=new LinearLayout(this);cards.setOrientation(landscape()?0:1);body.addView(cards);
 int[] symbols={R.drawable.hud_tv,R.drawable.dash_movie,R.drawable.dash_series};String[] subtitles={"Live channels","On-demand cinema","Seasons & episodes"};int[] c1={0xff125c65,0xff59334f,0xff304788},c2={0xff102b3b,0xff301b35,0xff201e47},edges={0xff52cbd2,0xffd68ab3,0xff9ca8ff};
 for(int k=0;k<3;k++){final int i=k;LinearLayout tile=column();tile.setPadding(dp(6),dp(6),dp(6),dp(6));tile.setBackground(dashGradient(c2[i],0xff0e1727,edges[i]));LinearLayout open=column();open.setGravity(Gravity.CENTER);open.setPadding(dp(4),dp(4),dp(4),dp(4));dashSurface(open,c1[i],c2[i],edges[i]);ImageView graphic=new ImageView(this);graphic.setImageResource(symbols[i]);graphic.setColorFilter(0xfff0f6ff);open.addView(graphic,new LinearLayout.LayoutParams(dp(landscape()?45:37),dp(landscape()?45:37)));TextView name=text(sections[i].toUpperCase(Locale.ROOT),landscape()?20:18);name.setPadding(0,dp(3),0,0);name.setGravity(Gravity.CENTER);name.setTypeface(null,android.graphics.Typeface.BOLD);open.addView(name);TextView desc=text(subtitles[i],12);desc.setPadding(0,dp(2),0,0);desc.setTextColor(0xffd1dceb);open.addView(desc);open.setContentDescription(sections[i]);open.setOnClickListener(v->{tab=sections[i];home();});tile.addView(open,new LinearLayout.LayoutParams(-1,dp(landscape()?118:108)));LinearLayout footer=new LinearLayout(this);footer.setGravity(Gravity.CENTER_VERTICAL);statuses[i]=text(status(i),11);statuses[i].setSingleLine(true);statuses[i].setEllipsize(android.text.TextUtils.TruncateAt.END);footer.addView(statuses[i],new LinearLayout.LayoutParams(0,-2,1));ImageButton refresh=hudIcon(R.drawable.dash_refresh,"Refresh "+sections[i],()->refreshSection(i));footer.addView(refresh,new LinearLayout.LayoutParams(dp(43),dp(40)));tile.addView(footer);LinearLayout.LayoutParams lp=landscape()?new LinearLayout.LayoutParams(0,-2,1):new LinearLayout.LayoutParams(-1,-2);lp.setMargins(dp(4),dp(4),dp(4),dp(4));cards.addView(tile,lp);}
 dashRow(body,new int[]{R.drawable.dash_guide,R.drawable.dash_heart,R.drawable.dash_history},new String[]{"Live EPG","Favourites","History"},new Runnable[]{()->guidePicker(),()->{tab="Favourites";home();},()->{tab="Recent";home();}});
 dashRow(body,new int[]{R.drawable.dash_multi,R.drawable.hud_download,R.drawable.dash_refresh},new String[]{"Multi-screen","Saved videos","Update all"},new Runnable[]{()->multiMenu(),()->savedVideos(),()->{if(active!=null)load(active);else choose();}});
 }
''' +s[b:]
p.write_text(s)
p=root/'app/src/main/java/com/iptv4kpro/player/CastScreen.java'
s=p.read_text()
s=s.replace(' private TextView status;', ''' private TextView status;
 private MediaRouteButton route;
 private boolean requestSent=false;
 private final SessionManagerListener<CastSession> sessions=new SessionManagerListener<CastSession>(){
  public void onSessionStarting(CastSession session){status.setText("Connecting to receiver…");}
  public void onSessionStarted(CastSession session,String id){connected(session);startRequested();}
  public void onSessionStartFailed(CastSession session,int error){requestSent=false;status.setText("Connection failed ("+error+"). Tap Cast to retry.");}
  public void onSessionEnding(CastSession session){}
  public void onSessionEnded(CastSession session,int error){requestSent=false;status.setText("Disconnected. Tap Cast to select a device.");}
  public void onSessionResuming(CastSession session,String id){}
  public void onSessionResumed(CastSession session,boolean suspended){connected(session);}
  public void onSessionResumeFailed(CastSession session,int error){requestSent=false;status.setText("Unable to resume casting. Select a device.");}
  public void onSessionSuspended(CastSession session,int reason){status.setText("Cast connection suspended");}
 };
 private void connected(CastSession session){CastDevice device=session.getCastDevice();status.setText("Connected • "+(device==null?"Cast receiver":device.getFriendlyName()));}
 private void startRequested(){if(requestSent||getIntent().getStringExtra("url")==null||client()==null)return;requestSent=true;loadStream();}
 @Override protected void onStart(){super.onStart();if(context!=null){context.getSessionManager().addSessionManagerListener(sessions,CastSession.class);CastSession session=context.getSessionManager().getCurrentCastSession();if(session!=null&&session.isConnected()){connected(session);startRequested();}}}
 @Override protected void onStop(){if(context!=null)context.getSessionManager().removeSessionManagerListener(sessions,CastSession.class);super.onStop();}
''')
s=s.replace('Select a Cast device, then start playback. The stream URL will be sent to your receiver.','Select your Chromecast or Google Cast TV. Keep both devices on the same Wi-Fi network.')
s=s.replace('MediaRouteButton route=new MediaRouteButton(this);','route=new MediaRouteButton(this);')
s=s.replace('layout.addView(route,new LinearLayout.LayoutParams(96,96));','layout.addView(route,new LinearLayout.LayoutParams(96,96));if(state==null)route.post(()->{if(!isFinishing())route.showDialog();});')
a=s.index(' button(layout,"Start casting",()->{');b=s.index('\n button(layout,"Play / pause"',a)
method=s[a:b]
assert method.endswith('});')
method=method[len(' button(layout,"Start casting",()->{'):-3]
method=method.replace('if(url==null||!(url.startsWith("https://")||url.startsWith("http://")))return;','if(url==null||!(url.startsWith("https://")||url.startsWith("http://"))){status.setText("Select a channel or movie to cast.");return;}')
method=method.replace('result->status.setText(result.getStatus().isSuccess()?"Playback request accepted by receiver":"Receiver rejected playback request")','result->{if(!result.getStatus().isSuccess())requestSent=false;status.setText(result.getStatus().isSuccess()?"Playback request accepted by receiver":"Receiver rejected playback request. Try another stream.");}')
s=s[:a]+''' button(layout,"Choose Chromecast",()->{if(route!=null)route.showDialog();});
 button(layout,"Retry selected stream",()->{requestSent=false;startRequested();});'''+s[b:]
s=s[:-2]+' private void loadStream(){try{'+method+'}catch(Exception e){requestSent=false;status.setText("Unable to send stream to receiver");}}\n}\n'
p.write_text(s)
icons={
'account':'M12,2 A5,5 0 1,0 12,12 A5,5 0 1,0 12,2 Z M3,22 V19 Q3,14 12,14 Q21,14 21,19 V22 Z',
'movie':'M2,7 H22 V22 H2 Z M4,9 V20 H20 V9 Z M2,2 L21,0 L22,5 L3,7 Z M6,2 L9,5 L11,5 L8,1 Z M14,1 L17,4 L19,4 L16,0 Z M10,11 L16,14.5 L10,18 Z',
'series':'M2,2 H20 V5 H2 Z M4,7 H22 V22 H4 Z M6,9 V20 H20 V9 Z M10,11 L16,14.5 L10,18 Z',
'guide':'M3,4 H21 V22 H3 Z M5,9 V20 H19 V9 Z M7,1 H9 V7 H7 Z M15,1 H17 V7 H15 Z M7,11 H11 V13 H7 Z M13,11 H17 V13 H13 Z M7,15 H11 V17 H7 Z M13,15 H17 V17 H13 Z',
'heart':'M12,21 L3,12 C-3,4 7,-1 12,6 C17,-1 27,4 21,12 Z',
'history':'M12,2 A10,10 0 1,0 22,12 H20 A8,8 0 1,1 12,4 V8 L19,3 L12,0 Z M11,8 H13 V13 L16,15 L15,17 L11,14 Z',
'multi':'M2,3 H22 V21 H2 Z M4,5 V11 H11 V5 Z M13,5 V11 H20 V5 Z M4,13 V19 H11 V13 Z M13,13 V19 H20 V13 Z',
'refresh':'M20,4 V1 L23,8 L16,10 V7 A8,8 0 1,0 20,14 H22 A10,10 0 1,1 20,4 Z'
}
d=root/'app/src/main/res/drawable'
for name,path in icons.items():
    (d/f'dash_{name}.xml').write_text(f'<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="36dp" android:height="36dp" android:viewportWidth="24" android:viewportHeight="24"><path android:fillColor="#F2F6FF" android:fillType="evenOdd" android:pathData="{path}"/></vector>\n')
b=root/'app/build.gradle';g=b.read_text();assert "versionCode 52; versionName '52.0'" in g;b.write_text(g.replace("versionCode 52; versionName '52.0'","versionCode 53; versionName '53.0'"))
w=root/'.github/workflows/build-apk.yml';w.write_text(w.read_text().replace('V52','V53'))
(root/'APK-WORKFLOW.txt').write_text(w.read_text())
(root/'V53-NOTES.txt').write_text('V53: dashboard vector symbols and labels, contrasting gradient cards, Cast shortcut, automatic standard Cast chooser, auto-load selected network stream after connection. Requires compatible Google Cast receiver and network. Device testing required.\n')
