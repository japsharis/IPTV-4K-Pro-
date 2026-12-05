from pathlib import Path
import sys,re
root=Path(sys.argv[1]); scripts=Path(__file__).resolve().parent
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
def change(a,b):
    global s
    assert s.count(a)==1,a[:150]
    s=s.replace(a,b,1)
def method(name,body):
    global s
    s,n=re.subn(r'(?m)^ void '+name+r'\([^\n]*\n',lambda m:body+'\n',s)
    assert n==1,name

# Restoring the local cache is not a provider update. Do not mislabel it or
# block the requested library after the cache is ready.
change('void syncBusy(){Toast.makeText(this,"Playlist update running on dashboard",Toast.LENGTH_SHORT).show();}', 'void syncBusy(){Toast.makeText(this,restoringCache?"Opening saved playlist…":"Playlist update running on dashboard",Toast.LENGTH_SHORT).show();}')
change('open.setOnClickListener(v->{if(loading){syncBusy();return;}tab=sections[i];home();});','open.setOnClickListener(v->{if(restoringCache){pendingLibrary=sections[i];syncBusy();return;}if(loading){syncBusy();return;}tab=sections[i];home();});')
change('void restoreStartup(JSONObject o){if(o==null)return;restoringCache=true;loading=true;final String id=accountCacheKey(o);','void restoreStartup(JSONObject o){if(o==null)return;restoringCache=true;loading=true;active=o;dashboard();final String id=accountCacheKey(o);')
change('loading=false;restoringCache=false;dashboard();if(convert)savePlaylistSnapshot();','loading=false;restoringCache=false;rememberSuccessfulRefresh(o,snapshot.times);dashboard();if(convert)savePlaylistSnapshot();openPendingLibrary();')
# Previous timestamp is from the selected account at startup. If cache is
# missing/corrupt, retain credentials and avoid redundant same-day download.
change('if(!lowMemory&&!recoveringFromCrash&&autoAllowed(o,"playlist")){markAuto(o,"playlist");load(o);}', '''long last=Math.max(prefs.getLong("updated_0",0),Math.max(prefs.getLong("updated_1",0),prefs.getLong("updated_2",0)));if(last>0)rememberSuccessfulRefresh(o,new long[]{last});if(!lowMemory&&!recoveringFromCrash&&last==0&&autoAllowed(o,"playlist")){markAuto(o,"playlist");load(o);}''')
change('else{if(lowMemory)recoveringFromCrash=true;for(int k=0;k<3;k++)syncNow(k,"Failed · Use Update all",0);dashboard();','else{pendingLibrary=null;if(lowMemory)recoveringFromCrash=true;for(int k=0;k<3;k++)syncNow(k,"Failed · Use Update all",0);dashboard();')
# A completed manual or scheduled refresh should not trigger another refresh
# on the same day. Never reset the stamp when merely reopening the app.
change('syncNow(i,"Updated • 100%",100);savePlaylistSnapshot();dashboard();','syncNow(i,"Updated • 100%",100);markAuto(active,"playlist");savePlaylistSnapshot();dashboard();')
change('markAuto(o,"playlist");savePlaylistSnapshot();tab="Live TV";dashboard();','markAuto(o,"playlist");savePlaylistSnapshot();tab="Live TV";dashboard();openPendingLibrary();')
change('loading=false;syncAccount=null;if(e instanceof OutOfMemoryError){recoveringFromCrash=true;logos.evictAll();}for(int k=0;k<3;k++)syncNow(k,"Failed • Retry",0);dashboard();','loading=false;syncAccount=null;pendingLibrary=null;if(e instanceof OutOfMemoryError){recoveringFromCrash=true;logos.evictAll();}for(int k=0;k<3;k++)syncNow(k,"Failed • Retry",0);dashboard();')
change('automationHandler.postDelayed(automationTick,2000);','automationHandler.postDelayed(automationTick,60000);')
# Preserve once-per-24h rule across restarts; selected account cache is
# restored first, scheduled checks wait until a full minute on dashboard.
helpers=r'''
 String pendingLibrary;
 void openPendingLibrary(){String wanted=pendingLibrary;pendingLibrary=null;if(wanted!=null&&dashboard&&!settingsPage&&!loading&&!channels.isEmpty()){tab=wanted;home();}}
 void rememberSuccessfulRefresh(JSONObject account,long[] times){long newest=0;for(long t:times)newest=Math.max(newest,t);long now=System.currentTimeMillis();if(newest>0&&newest<=now){String key=autoKey(account,"playlist");if(newest>prefs.getLong(key,0))prefs.edit().putLong(key,newest).apply();}}
 DashboardArt.Weather weatherArt;
'''
change(' String installedVersionLabel(){',helpers+'\n String installedVersionLabel(){')
# Use full-color artwork for the three content tiles, while maintaining
# native clickable controls and the prior color-only focus behavior.
change('final ArrayList<NeonFilm> dashboardFilms=new ArrayList<>();','final ArrayList<DashboardArt> dashboardFilms=new ArrayList<>();')
change('NeonFilm film=new NeonFilm(c1[i],c2[i],edges[i],i,false);','DashboardArt film=new DashboardArt(i,c1[i],c2[i],edges[i]);')
change('open.setGravity(Gravity.CENTER);open.setPadding(dp(4),dp(4),dp(4),dp(4));flatIcon(open);','open.setGravity(Gravity.CENTER_VERTICAL|Gravity.LEFT);open.setPadding(dp(16),dp(5),dp(8),dp(5));flatIcon(open);')
change('name.setGravity(Gravity.CENTER);name.setTypeface(null,android.graphics.Typeface.BOLD);open.addView(name);','name.setGravity(Gravity.LEFT|Gravity.CENTER_VERTICAL);name.setTypeface(null,android.graphics.Typeface.BOLD);open.addView(name);')
change('void dashboard(){stopDashboardAnimation();dashboardFilms.clear();weatherLabel=null;','void dashboard(){stopDashboardAnimation();dashboardFilms.clear();weatherArt=null;weatherLabel=null;')
change('for(NeonFilm film:dashboardFilms){film.phase=phase;film.invalidateSelf();}','for(DashboardArt film:dashboardFilms){film.phase=phase;film.invalidateSelf();}if(weatherArt!=null){weatherArt.phase=phase;weatherArt.invalidateSelf();}')
change('new String[]{"Animated film strips","Static dashboard"}','new String[]{"Animated full-color graphics","Static dashboard"}')
# Weather uses actual weather code and local daytime returned by Open-Meteo.
# No GPS, guessed city, or fabricated current conditions.
method('addDashboardInfo',r''' void addDashboardInfo(){LinearLayout info=new LinearLayout(this);info.setGravity(Gravity.CENTER_VERTICAL);info.setOrientation(landscape()?LinearLayout.HORIZONTAL:LinearLayout.VERTICAL);TextClock clock=new TextClock(this);clock.setFormat12Hour("EEE, dd MMM yyyy  •  hh:mm a");clock.setFormat24Hour("EEE, dd MMM yyyy  •  HH:mm");clock.setTextColor(themeColor(0xffc9efff));clock.setTextSize(12);info.addView(clock,landscape()?new LinearLayout.LayoutParams(0,-2,1):new LinearLayout.LayoutParams(-1,-2));LinearLayout weather=new LinearLayout(this);weather.setGravity(Gravity.CENTER_VERTICAL);weather.setPadding(dp(2),dp(2),dp(2),dp(2));ImageView art=new ImageView(this);weatherArt=new DashboardArt.Weather();weatherArt.set(prefs.getInt("weather_code",-1),prefs.getBoolean("weather_day",true));art.setImageDrawable(weatherArt);weather.addView(art,new LinearLayout.LayoutParams(dp(49),dp(43)));String display=prefs.getString("weather_display","Weather • Set city");if(prefs.getLong("weather_stamp",0)>0&&System.currentTimeMillis()-prefs.getLong("weather_stamp",0)>3600000L)display+=" • Last known";weatherLabel=text(display,12);weatherLabel.setMaxLines(2);weatherLabel.setGravity(Gravity.CENTER_VERTICAL);weather.addView(weatherLabel,new LinearLayout.LayoutParams(0,-2,1));weather.setContentDescription("Weather location");weather.setFocusable(true);weather.setClickable(true);weather.setOnFocusChangeListener((v,f)->{if(weatherLabel!=null)weatherLabel.setTextColor(f?focusAccent():Color.WHITE);});weather.setOnClickListener(v->{if(!loading)weatherMenu();});info.addView(weather,landscape()?new LinearLayout.LayoutParams(dp(230),-2):new LinearLayout.LayoutParams(-1,-2));root.addView(info);refreshWeather(false);}''')
change('current=temperature_2m,weather_code&temperature_unit=celsius','current=temperature_2m,weather_code,is_day&temperature_unit=celsius')
change('String display=city+" • "+Math.round(current.getDouble("temperature_2m"))+"°C • "+weatherCode(current.getInt("weather_code"));','int condition=current.getInt("weather_code");boolean daytime=current.optInt("is_day",1)==1;String display=city+" • "+Math.round(current.getDouble("temperature_2m"))+"°C • "+weatherCode(condition);')
change('prefs.edit().putString("weather_display",display).putLong("weather_stamp",System.currentTimeMillis()).apply();if(weatherLabel!=null)weatherLabel.setText(display);','prefs.edit().putString("weather_display",display).putInt("weather_code",condition).putBoolean("weather_day",daytime).putLong("weather_stamp",System.currentTimeMillis()).apply();if(weatherLabel!=null)weatherLabel.setText(display);if(weatherArt!=null)weatherArt.set(condition,daytime);')
change('weatherBusy=false;if(weatherLabel!=null)weatherLabel.setText(city+" • Weather unavailable");','weatherBusy=false;if(!city.equals(prefs.getString("weather_city","")))return;if(weatherLabel!=null)weatherLabel.setText(city+" • Weather unavailable");if(weatherArt!=null)weatherArt.set(-1,true);')
s=s.replace('.remove("weather_display").remove("weather_stamp")','.remove("weather_display").remove("weather_stamp").remove("weather_code").remove("weather_day")')
change('if(weatherLabel!=null)weatherLabel.setText("Weather • Set city");','if(weatherLabel!=null)weatherLabel.setText("Weather • Set city");if(weatherArt!=null)weatherArt.set(-1,true);')
change('weatherAttempt=0;refreshWeather(true);','weatherAttempt=0;if(weatherArt!=null)weatherArt.set(-1,true);if(weatherLabel!=null)weatherLabel.setText("Loading weather…");refreshWeather(true);')
# Keep user-visible artwork from showing an old city's weather while a new
# location is being looked up.
p.write_text(s)
(p.parent/'DashboardArt.java').write_text((scripts/'DashboardArt.java').read_text())
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 65; versionName '65.0'" in t;g.write_text(t.replace("versionCode 65; versionName '65.0'","versionCode 66; versionName '66.0'"))
(root/'V66-NOTES.txt').write_text('Separate local cache restoration from network sync, queue library taps during restore, reconcile successful timestamps with daily refresh budget, no redundant same-day fetch on missing cache, scheduled checks after 60 seconds. Native full-color TV landscape, cinema clapper and series poster artwork; animated condition-driven weather icon with actual weather code and day/night, no GPS. User-selected city required. Existing features and signing retained. Physical TV and mobile verification required.\n')
