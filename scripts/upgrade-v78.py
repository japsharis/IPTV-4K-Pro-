from pathlib import Path
import sys,re
root=Path(sys.argv[1])
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
def change(a,b):
 global s
 assert s.count(a)==1,a[:150]
 s=s.replace(a,b,1)
# Modify only the existing dashboard. Keep all card actions, refresh
# progress, animated backgrounds, and shortcut rows.
a=s.index(' void dashboard(){');b=s.index('\n String status(',a)
d=s[a:b]
start=d.index('LinearLayout welcomeHeader=column();')
end=d.index('root.addView(header);',start)
d=d[:start]+'''String displayUser=active==null?"Guest":active.optString("name","User");if(displayUser.trim().isEmpty())displayUser="User";TextView welcomeUser=text("Welcome · "+displayUser,landscape()?15:11);welcomeUser.setSingleLine(true);welcomeUser.setEllipsize(android.text.TextUtils.TruncateAt.END);welcomeUser.setGravity(Gravity.CENTER_VERTICAL|Gravity.END);welcomeUser.setPadding(dp(3),0,dp(3),0);flatIcon(welcomeUser);welcomeUser.setContentDescription("Welcome "+displayUser+". Account details");welcomeUser.setOnClickListener(v->accountDetailsV78());header.addView(welcomeUser,new LinearLayout.LayoutParams(dp(landscape()?210:104),dp(44)));TextView settingsIcon=dashAction(R.drawable.hud_settings,"Settings",()->settings(),true);LinearLayout.LayoutParams settingsLp=new LinearLayout.LayoutParams(dp(landscape()?76:44),dp(46));header.addView(settingsIcon,settingsLp);TextView playlistsIcon=dashAction(R.drawable.dash_account,"Playlists",()->choose(),true);header.addView(playlistsIcon,new LinearLayout.LayoutParams(dp(landscape()?76:48),dp(46)));'''+d[end:]
d=d.replace('TextView brand=text("JAPZ IPTV 4K PRO",18);','TextView brand=text("JAPZ IPTV 4K PRO",landscape()?19:13);')
# The cards take up the remaining height. All six shortcuts remain visible.
d,n=re.subn(r'ScrollView sc=new ScrollView\(this\);sc\.setFillViewport\(true\);root\.addView\(sc,new LinearLayout\.LayoutParams\(-1,0,1\)\);LinearLayout body=column\(\);sc\.addView\(body\);','LinearLayout body=column();root.addView(body,new LinearLayout.LayoutParams(-1,0,1));',d,count=1)
assert n==1,'dashboard scroll container'
d,n=re.subn(r'body\.addView\(cards\);','body.addView(cards,new LinearLayout.LayoutParams(-1,0,1));',d,count=1)
assert n==1,'weighted card container'
d,n=re.subn(r'tile\.addView\(open,new LinearLayout\.LayoutParams\(-1,dp\([^;]*?\)\)\);','tile.addView(open,new LinearLayout.LayoutParams(-1,0,1));',d,count=1)
assert n==1,'weighted card artwork'
d,n=re.subn(r'LinearLayout\.LayoutParams lp=landscape\(\)\?new LinearLayout\.LayoutParams\(0,-2,1\):new LinearLayout\.LayoutParams\(-1,-2\);','LinearLayout.LayoutParams lp=landscape()?new LinearLayout.LayoutParams(0,-1,1):new LinearLayout.LayoutParams(-1,0,1);',d,count=1)
assert n==1,'weighted tiles'
d=d.replace('tile.setPadding(dp(6),dp(6),dp(6),dp(6));','tile.setPadding(dp(2),dp(1),dp(2),dp(1));')
d=d.replace('lp.setMargins(dp(4),dp(4),dp(4),dp(4));cards.addView(tile,lp);','lp.setMargins(dp(3),dp(2),dp(3),dp(2));cards.addView(tile,lp);')
d=d.replace('new LinearLayout.LayoutParams(dp(40),dp(40))','new LinearLayout.LayoutParams(dp(32),dp(28))')
d=d.replace('tile.addView(bar,new LinearLayout.LayoutParams(-1,dp(8)));','tile.addView(bar,new LinearLayout.LayoutParams(-1,dp(4)));')
# Preserve text and icon on short displays; use the background art in remaining space.
d=d.replace('open.setPadding(dp(16),dp(5),dp(8),dp(5));','open.setPadding(dp(9),dp(1),dp(4),dp(1));')
d=d.replace('dp(landscape()?45:37)','dp(landscape()?30:26)')
d=d.replace('landscape()?20:18','landscape()?16:15')
d=d.replace('open.addView(desc);','if(getResources().getConfiguration().screenHeightDp>=520||isTelevision())open.addView(desc);')
s=s[:a]+d+s[b:]
a=s.index(' void dashRow(');b=s.index('\n',a)
line=s[a:b].replace('dp(68)','dp(landscape()&&!isTelevision()?38:48)').replace('dp(4),dp(4),dp(4),dp(4)','dp(2),dp(1),dp(2),dp(1)')
s=s[:a]+line+s[b:]
# More compact date/weather on low-height landscape phones, larger on TV.
s=s.replace('clock.setTextSize(wide?32:compact?23:27);','clock.setTextSize(wide?(isTelevision()?32:24):compact?23:27);').replace('date.setTextSize(wide?18:compact?12:14);','date.setTextSize(wide?(isTelevision()?18:13):compact?12:14);')
s=s.replace('dp(wide?82:compact?45:56),dp(wide?70:compact?42:50)','dp(wide?(isTelevision()?82:52):compact?45:56),dp(wide?(isTelevision()?70:40):compact?42:50)')
# Settings entries share the existing list and native player settings drawer.
change('"Default library view","Dashboard animation"};','"Default library view","Dashboard animation","Default programme audio language","Audio enhancement"};')
change('()->defaultLibraryMenu(),()->dashboardAnimationMenu()};','()->defaultLibraryMenu(),()->dashboardAnimationMenu(),()->preferredLanguageMenu(),()->audioEnhancementMenu()};')
change('panel.addView(button("Dolby / surround audio",()->dolbyMenu()));','panel.addView(button("Dolby / surround audio",()->dolbyMenu()));panel.addView(button("Audio enhancement",()->audioEnhancementMenu()));panel.addView(button("Default programme audio language",()->preferredLanguageMenu()));')
# Generalize the V75 Tamil-first selector to a persistent language preference.
change('p.setTrackSelectionParameters(p.getTrackSelectionParameters().buildUpon().setPreferredAudioLanguages("ta","tam").build());','p.setTrackSelectionParameters(p.getTrackSelectionParameters().buildUpon().setPreferredAudioLanguages(programmeLanguageCodes()).build());')
change('int rank=tamilLanguage(f.language)?2:tamilLabel(f.label)?1:0;','int rank=programmeLanguageMatches(f.language,false)?2:programmeLanguageMatches(f.label,true)?1:0;')
change('if(initialAudioChecked)return;','if(player==p)applyAudioEnhancement(p);if(initialAudioChecked)return;')
change('boolean initialAudioChecked=false;','boolean initialAudioChecked=false;\n   @Override public void onAudioSessionIdChanged(int id){if(player==p)applyAudioEnhancement(p);}')
# Release session effects before every main-player release or replacement.
change(' void release(){',' void release(){releaseAudioEnhancement();')
helpers=r'''
 final String[] programmeNames={"Provider default","Tamil","English","Hindi","Malayalam","Telugu","Kannada","Arabic","Urdu","Bengali","French","Spanish","Other language"};
 final String[][] programmeCodes={{},{"ta","tam"},{"en","eng"},{"hi","hin"},{"ml","mal"},{"te","tel"},{"kn","kan"},{"ar","ara"},{"ur","urd"},{"bn","ben"},{"fr","fra","fre"},{"es","spa"},{}};
 String programmeLanguage(){return prefs.getString("programme_audio_v78","ta");}
 String[] programmeLanguageCodes(){String code=programmeLanguage();if(code.isEmpty())return new String[0];for(String[] codes:programmeCodes)if(codes.length>0&&codes[0].equals(code))return codes;return new String[]{code};}
 boolean programmeLanguageMatches(String value,boolean label){
  if(value==null||value.isEmpty()||programmeLanguage().isEmpty())return false;String normalized=value.trim().toLowerCase(Locale.ROOT).replace('_','-');
  if(programmeLanguage().equals("ta"))return label?tamilLabel(value):tamilLanguage(value);
  String[] codes=programmeLanguageCodes();for(String code:codes)if(normalized.equals(code)||normalized.startsWith(code+"-"))return true;
  if(label){for(int i=1;i<programmeCodes.length-1;i++)if(programmeCodes[i].length>0&&programmeCodes[i][0].equals(programmeLanguage())&&normalized.matches(".*\\b"+programmeNames[i].toLowerCase(Locale.ROOT)+"\\b.*"))return true;for(String code:codes)if(java.util.regex.Pattern.compile("(?:^|[^a-z])"+java.util.regex.Pattern.quote(code)+"(?:$|[^a-z])").matcher(normalized).find())return true;}
  return false;
 }
 void preferredLanguageMenu(){
  String code=programmeLanguage();int checked=programmeNames.length-1;if(code.isEmpty())checked=0;else for(int i=1;i<programmeCodes.length-1;i++)if(programmeCodes[i][0].equals(code))checked=i;
  new AlertDialog.Builder(this).setTitle("Default programme audio language").setSingleChoiceItems(programmeNames,checked,(dialog,i)->{dialog.dismiss();if(i==programmeNames.length-1){EditText input=new EditText(this);input.setSingleLine(true);input.setHint("ISO language code, e.g. de");new AlertDialog.Builder(this).setTitle("Other audio language").setView(input).setPositiveButton("Save",(dd,w)->{String v=input.getText().toString().trim().toLowerCase(Locale.ROOT);if(v.matches("[a-z]{2,3}(?:-[a-z]{2,8})?"))saveProgrammeLanguage(v);else Toast.makeText(this,"Enter a valid language code",Toast.LENGTH_SHORT).show();}).setNegativeButton("Cancel",null).show();}else saveProgrammeLanguage(programmeCodes[i].length==0?"":programmeCodes[i][0]);}).setNegativeButton("Close",null).show();
 }
 void saveProgrammeLanguage(String code){prefs.edit().putString("programme_audio_v78",code).apply();if(player!=null)player.setTrackSelectionParameters(player.getTrackSelectionParameters().buildUpon().clearOverridesOfType(C.TRACK_TYPE_AUDIO).setPreferredAudioLanguages(programmeLanguageCodes()).build());Toast.makeText(this,"Audio language saved for all programmes",Toast.LENGTH_SHORT).show();}
 android.media.audiofx.Equalizer voiceEq;
 android.media.audiofx.BassBoost bassFx;
 int enhancementSession=-1;boolean voiceApplied=false,bassApplied=false;
 void releaseAudioEnhancement(){if(voiceEq!=null){try{voiceEq.release();}catch(RuntimeException ignored){}voiceEq=null;}if(bassFx!=null){try{bassFx.release();}catch(RuntimeException ignored){}bassFx=null;}enhancementSession=-1;voiceApplied=false;bassApplied=false;}
 void applyAudioEnhancement(ExoPlayer p){
  if(p==null||p!=player)return;boolean voice=prefs.getBoolean("voice_boost_v78",false),bass=prefs.getBoolean("bass_boost_v78",false);
  int session=p.getAudioSessionId();
  if(prefs.getBoolean("dolby_native",false)||(!voice&&!bass)||session<=0){releaseAudioEnhancement();return;}
  if(enhancementSession==session&&voiceApplied==voice&&bassApplied==bass)return;
  releaseAudioEnhancement();enhancementSession=session;
  if(voice)try{voiceEq=new android.media.audiofx.Equalizer(0,session);short[] range=voiceEq.getBandLevelRange();for(short i=0;i<voiceEq.getNumberOfBands();i++){int hz=voiceEq.getCenterFreq(i)/1000;int gain=hz>=700&&hz<=4000?300:hz<300?-150:0;voiceEq.setBandLevel(i,(short)Math.max(range[0],Math.min(range[1],gain)));}voiceApplied=voiceEq.setEnabled(true)==android.media.audiofx.AudioEffect.SUCCESS;}catch(RuntimeException e){if(voiceEq!=null){try{voiceEq.release();}catch(RuntimeException ignored){}voiceEq=null;}}
  if(bass)try{bassFx=new android.media.audiofx.BassBoost(0,session);if(bassFx.getStrengthSupported())bassFx.setStrength((short)500);bassApplied=bassFx.setEnabled(true)==android.media.audiofx.AudioEffect.SUCCESS;}catch(RuntimeException e){if(bassFx!=null){try{bassFx.release();}catch(RuntimeException ignored){}bassFx=null;}}
 }
 void audioEnhancementMenu(){
  LinearLayout box=column();box.setPadding(dp(16),dp(8),dp(16),dp(12));
  Switch voice=new Switch(this);voice.setText("Voice Boost");voice.setChecked(prefs.getBoolean("voice_boost_v78",false));box.addView(voice);box.addView(text("Enhance speech and dialogue clarity",13));
  Switch bass=new Switch(this);bass.setText("Bass Boost");bass.setChecked(prefs.getBoolean("bass_boost_v78",false));box.addView(bass);box.addView(text("Enhance low-frequency sound",13));
  TextView note=text("Audio effects require a compatible decoded audio session. Native Dolby mode bypasses both effects to preserve surround output.",12);box.addView(note);
  Runnable save=()->{prefs.edit().putBoolean("voice_boost_v78",voice.isChecked()).putBoolean("bass_boost_v78",bass.isChecked()).apply();if(player!=null){releaseAudioEnhancement();applyAudioEnhancement(player);note.setText(prefs.getBoolean("dolby_native",false)?"Native Dolby mode: effects bypassed":"Voice: "+(voice.isChecked()?(voiceApplied?"ON":"Unavailable on this output"):"OFF")+" · Bass: "+(bass.isChecked()?(bassApplied?"ON":"Unavailable on this output"):"OFF"));}else note.setText("Saved. Effects will apply when compatible audio starts.");};
  voice.setOnCheckedChangeListener((v,on)->save.run());bass.setOnCheckedChangeListener((v,on)->save.run());
  new AlertDialog.Builder(this).setTitle("Audio enhancement").setView(box).setPositiveButton("Done",null).show();
 }
 String providerDate(String value){if(value==null||value.trim().isEmpty()||"null".equals(value)||"0".equals(value))return "Not supplied";try{long n=Long.parseLong(value);if(n<=0)return "Not supplied";if(n<100000000000L)n*=1000L;return android.text.format.DateFormat.format("dd MMM yyyy",n).toString();}catch(NumberFormatException e){return value;}}
 void accountDetailsV78(){
  final JSONObject account=active;if(account==null){new AlertDialog.Builder(this).setTitle("Account details").setMessage("No playlist selected.").setPositiveButton("Choose playlist",(d,w)->choose()).setNegativeButton("Close",null).show();return;}
  final String login=account.optString("user",""),name=account.optString("name","Playlist");final boolean xtream=account.optInt("kind")==1;
  final String summary="Playlist: "+name+"\nUsername: "+(login.isEmpty()?"Not supplied":login)+"\nType: "+(xtream?"Xtream Codes":"M3U playlist");
  final AlertDialog dialog=new AlertDialog.Builder(this).setTitle("Account details").setMessage(summary+(xtream?"\n\nLoading provider details…":"\nExpiry date: Not supplied by M3U")).setPositiveButton("Close",null).create();dialog.show();if(!xtream)return;
  final String endpoint=account.optString("url").replaceAll("/+$","")+"/player_api.php?username="+enc(login)+"&password="+enc(account.optString("pass"));
  catalogMetadataWorker.execute(()->{String output;try{JSONObject info=new JSONObject(tvGuideRead(endpoint)).optJSONObject("user_info");if(info==null)throw new IllegalStateException("No account data");output=summary+"\nStatus: "+info.optString("status","Not supplied")+"\nExpiry date: "+providerDate(info.optString("exp_date"))+"\nCreated: "+providerDate(info.optString("created_at"))+"\nActive connections: "+info.optString("active_cons","Not supplied")+"\nMaximum connections: "+info.optString("max_connections","Not supplied");}catch(Exception e){output=summary+"\nExpiry date: Unavailable\nProvider account information could not be loaded.";}final String shown=output;runOnUiThread(()->{if(!isFinishing()&&!isDestroyed()&&dialog.isShowing())dialog.setMessage(shown);});});
 }
'''
change(' String installedVersionLabel(){',helpers+'\n String installedVersionLabel(){')
p.write_text(s)
manifest=root/'app/src/main/AndroidManifest.xml';t=manifest.read_text()
if 'android.permission.MODIFY_AUDIO_SETTINGS' not in t:t=t.replace('<application','<uses-permission android:name="android.permission.MODIFY_AUDIO_SETTINGS" />\n    <application',1)
manifest.write_text(t)
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 77; versionName '77.0'" in t;g.write_text(t.replace("versionCode 77; versionName '77.0'","versionCode 78; versionName '78.0'"))
(root/'V78-NOTES.txt').write_text('Compact weighted no-scroll dashboard; single-line clickable Welcome account, actual Xtream expiry/status/connection details on demand, restored Playlists header icon. Persistent default programme audio language (Tamil default, other languages and provider default). Independent Voice Boost EQ and Bass Boost audio-session switches; hardware-dependent, native Dolby bypass. Existing features and permanent signing retained. Physical testing required.\n')
