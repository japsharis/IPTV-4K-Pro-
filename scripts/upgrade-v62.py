from pathlib import Path
import sys,re
root=Path(sys.argv[1]); scripts=Path(__file__).resolve().parent
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
def change(a,b):
    global s
    assert s.count(a)==1,a[:140]
    s=s.replace(a,b,1)
def method(name,body):
    global s
    s,n=re.subn(r'(?m)^ void '+name+r'\([^\n]*\n',lambda m:body+'\n',s)
    assert n==1,name
# Keep icons and text in their existing positions and size. No focus underline,
# circles, borders or filled highlight on the flat controls.
method('flatIcon',''' void flatIcon(View v){v.setBackground(null);v.setFocusable(true);v.setClickable(true);v.setOnFocusChangeListener((item,focused)->focusColors(item,focused));focusColors(v,v.hasFocus());}''')
s,n=re.subn(r'(?m)^ android.graphics.drawable.Drawable focusUnderline\(\)[^\n]*\n','',s)
assert n==1
helpers=r'''
 int focusAccent(){return themeColor(0xff00f7ff);}
 void focusColors(View v,boolean focused){int color=focused?focusAccent():Color.WHITE;v.setAlpha(1f);v.setScaleX(1f);v.setScaleY(1f);if(v instanceof TextView){TextView t=(TextView)v;t.setTextColor(color);t.setShadowLayer(2,0,1,Color.BLACK);for(android.graphics.drawable.Drawable d:t.getCompoundDrawables())if(d!=null)d.mutate().setTint(color);}if(v instanceof ImageView)((ImageView)v).setColorFilter(color);if(v instanceof android.view.ViewGroup){android.view.ViewGroup g=(android.view.ViewGroup)v;for(int i=0;i<g.getChildCount();i++)focusColors(g.getChildAt(i),focused);}}
 void tvPaintFocus(ListView list){if(list==null)return;int selected=list.getSelectedItemPosition();for(int i=0;i<list.getChildCount();i++){View row=list.getChildAt(i);if(row==null)continue;boolean focus=list.hasFocus()&&list.getFirstVisiblePosition()+i==selected;tvRowColors(row,focus);}}
 void tvRowColors(View row,boolean focus){if(row instanceof TextView)((TextView)row).setTextColor(focus?focusAccent():Color.WHITE);else if(row instanceof android.view.ViewGroup){android.view.ViewGroup g=(android.view.ViewGroup)row;for(int i=0;i<g.getChildCount();i++)tvRowColors(g.getChildAt(i),focus);}}
 void watchTvFocus(ListView list){list.setSelector(new android.graphics.drawable.ColorDrawable(Color.TRANSPARENT));list.setOnFocusChangeListener((v,f)->list.post(()->tvPaintFocus(list)));list.setOnItemSelectedListener(new android.widget.AdapterView.OnItemSelectedListener(){public void onItemSelected(AdapterView<?> parent,View row,int pos,long id){tvPaintFocus(list);}public void onNothingSelected(AdapterView<?> parent){tvPaintFocus(list);}});}
 // Record exception type and source locations only. Never store credentials,
 // playlist addresses, exception messages or stream content in diagnostics.
 boolean recoveringFromCrash=false;
 Thread.UncaughtExceptionHandler previousCrashHandler,localCrashHandler;
 void setupCrashDiagnostics(){recoveringFromCrash=prefs.getBoolean("runtime_crash_pending",false);prefs.edit().putBoolean("runtime_crash_pending",false).apply();previousCrashHandler=Thread.getDefaultUncaughtExceptionHandler();localCrashHandler=(thread,error)->{try{StringBuilder detail=new StringBuilder(error.getClass().getName());StackTraceElement[] stack=error.getStackTrace();for(int i=0;i<Math.min(stack.length,12);i++)detail.append("\n").append(stack[i].getClassName()).append(".").append(stack[i].getMethodName()).append(":").append(stack[i].getLineNumber());prefs.edit().putString("runtime_crash_details",detail.toString()).putBoolean("runtime_crash_pending",true).commit();}catch(Throwable ignored){}finally{if(previousCrashHandler!=null)previousCrashHandler.uncaughtException(thread,error);else android.os.Process.killProcess(android.os.Process.myPid());}};Thread.setDefaultUncaughtExceptionHandler(localCrashHandler);}
 void crashDetails(){String report=prefs.getString("runtime_crash_details","No recorded crash in this version.");new AlertDialog.Builder(this).setTitle("Runtime diagnostics").setMessage(report).setPositiveButton("Copy",(d,w)->{android.content.ClipboardManager clipboard=(android.content.ClipboardManager)getSystemService(CLIPBOARD_SERVICE);if(clipboard!=null)clipboard.setPrimaryClip(android.content.ClipData.newPlainText("IPTV diagnostic",report));Toast.makeText(this,"Diagnostic copied",Toast.LENGTH_SHORT).show();}).setNeutralButton("Enable automation",(d,w)->{recoveringFromCrash=false;Toast.makeText(this,"Automatic refresh enabled",Toast.LENGTH_SHORT).show();}).setNegativeButton("Close",null).show();}
 void startupNotice(){if(recoveringFromCrash)Toast.makeText(this,"Previous crash detected. Automatic refresh paused for this session. See Settings > Runtime diagnostics.",Toast.LENGTH_LONG).show();}
'''
change(' String installedVersionLabel(){',helpers+'\n String installedVersionLabel(){')
# Existing filled menus retain normal backgrounds, but selected state changes text,
# not outline, background or scale. Channel logos are kept recognizable.
a=s.index(' void dashSurface(');b=s.index('\n',a)
s=s[:a]+''' void dashSurface(View v,int start,int end,int edge){v.setBackground(dashGradient(start,end,edge));v.setFocusable(true);v.setClickable(true);v.setOnFocusChangeListener((item,focused)->focusColors(item,focused));}'''+s[b:]
a=s.index(' Button button(');b=s.index('\n',a)
line=s[a:b]
line=line.replace('states.addState(new int[]{android.R.attr.state_focused},f);','states.addState(new int[]{android.R.attr.state_focused},d);')
line=re.sub(r'b\.setOnFocusChangeListener\(\(v,selected\)->\{[^}]+\}\);','b.setOnFocusChangeListener((v,selected)->focusColors(v,selected));',line)
assert 'focusColors(v,selected)' in line
s=s[:a]+line+s[b:]
change('tvCategoryView.setAdapter(tvCategoryAdapter);tvChannelView.setAdapter(tvChannelAdapter);','tvCategoryView.setAdapter(tvCategoryAdapter);tvChannelView.setAdapter(tvChannelAdapter);watchTvFocus(tvCategoryView);watchTvFocus(tvChannelView);')
# Apply focus again after row data changes, when the new children exist.
change('tvCategoryAdapter.notifyDataSetChanged();int i=tvGroupNames.indexOf(chosenGroup);','tvCategoryAdapter.notifyDataSetChanged();tvCategoryView.post(()->tvPaintFocus(tvCategoryView));int i=tvGroupNames.indexOf(chosenGroup);')
change('tvChannelAdapter.notifyDataSetChanged();if(!tvItems.isEmpty())tvChannelView.setSelection','tvChannelAdapter.notifyDataSetChanged();tvChannelView.post(()->tvPaintFocus(tvChannelView));if(!tvItems.isEmpty())tvChannelView.setSelection')
# Keep active category / playing row indicated by color, not extra borders.
s=re.sub(r't\.setBackground\(tvBorder\([^;]+?\)\);t\.setTextColor\([^;]+?\);','t.setTextColor(focusAccent());',s)
s=re.sub(r'if\(c==selectedPreview\)row\.setBackground\(tvBorder\([^;]+?\)\);','',s)
# Avoid a normal dashboard Back press exiting immediately.
change('else super.onBackPressed();}', 'else new AlertDialog.Builder(this).setTitle("Exit IPTV 4K Pro?").setPositiveButton("Exit",(d,w)->finish()).setNegativeButton("Stay",null).show();}')
# Replace high-memory playlist serialization with encrypted small batches.
change('worker.execute(()->PlaylistCache.delete(this,id));','worker.execute(()->{PlaylistCache.delete(this,id);ChunkPlaylistCache.delete(this,id);});') if 'worker.execute(()->PlaylistCache.delete(this,id));' in s else change('cacheWriter.execute(()->PlaylistCache.delete(this,id));','cacheWriter.execute(()->{PlaylistCache.delete(this,id);ChunkPlaylistCache.delete(this,id);});')
method('savePlaylistSnapshot',''' void savePlaylistSnapshot(){if(active==null)return;final String id=accountCacheKey(active);final ArrayList<Channel> copy=new ArrayList<>(channels);final long[] times={prefs.getLong("updated_0",0),prefs.getLong("updated_1",0),prefs.getLong("updated_2",0)};if(cacheWriter.isShutdown())return;cacheWriter.execute(()->{try{ChunkPlaylistCache.write(this,id,copy,times);PlaylistCache.delete(this,id);}catch(Exception|OutOfMemoryError e){runOnUiThread(()->{if(!isFinishing()&&!isDestroyed())Toast.makeText(this,"Playlist cache unavailable. Current playlist is still loaded.",Toast.LENGTH_LONG).show();});}});}''')
method('restoreStartup',r''' void restoreStartup(JSONObject o){if(o==null)return;restoringCache=true;loading=true;final String id=accountCacheKey(o);worker.execute(()->{try{ChunkPlaylistCache.Snapshot data;boolean migrate=false;try{data=ChunkPlaylistCache.read(this,id);}catch(Exception missing){File legacy=new File(getFilesDir(),"playlist-"+id+".cache");if(!legacy.isFile()||legacy.length()>4*1024*1024L)throw missing;JSONObject old=new JSONObject(PlaylistCache.read(this,id));JSONArray items=old.getJSONArray("items"),times=old.getJSONArray("times");data=new ChunkPlaylistCache.Snapshot();for(int k=0;k<3;k++)data.times[k]=times.optLong(k);for(int i=0;i<items.length();i++){JSONObject x=items.getJSONObject(i);Channel c=new Channel(x.getString("name"),x.getString("url"),x.getString("group"),x.getString("type"),x.getString("id"));c.logo=x.optString("logo");c.added=x.optLong("added");c.archiveDays=x.optInt("archive");data.items.add(c);}migrate=true;}if(data.items.isEmpty())throw new IOException("Empty cache");final ChunkPlaylistCache.Snapshot snapshot=data;final boolean convert=migrate;runOnUiThread(()->{if(isFinishing()||isDestroyed())return;active=o;channels=snapshot.items;base=o.optInt("kind")==1?o.optString("url").replaceAll("/+$",""):"";user=o.optString("user");pass=o.optString("pass");android.content.SharedPreferences.Editor e=prefs.edit();for(int k=0;k<3;k++)e.putLong("updated_"+k,snapshot.times[k]);e.apply();loading=false;restoringCache=false;dashboard();if(convert)savePlaylistSnapshot();});}catch(Exception|OutOfMemoryError e){final boolean lowMemory=e instanceof OutOfMemoryError;runOnUiThread(()->{if(isFinishing()||isDestroyed())return;loading=false;restoringCache=false;active=o;base=o.optInt("kind")==1?o.optString("url").replaceAll("/+$",""):"";user=o.optString("user");pass=o.optString("pass");if(!lowMemory&&!recoveringFromCrash&&autoAllowed(o,"playlist")){markAuto(o,"playlist");load(o);}else{if(lowMemory)recoveringFromCrash=true;for(int k=0;k<3;k++)syncNow(k,"Failed · Use Update all",0);dashboard();Toast.makeText(this,lowMemory?"Not enough memory to restore playlist. Automatic refresh paused.":"Cached playlist unavailable. Use Update all if needed.",Toast.LENGTH_LONG).show();}});}});}''')
# Recover from memory pressure in playlist refresh without abandoning accounts.
a=s.index(' void load(JSONObject o)');b=s.index('\n',a)
line=s[a:b];assert 'catch(Exception e){base=previousBase;' in line
line=line.replace('catch(Exception e){base=previousBase;','catch(Exception|OutOfMemoryError e){base=previousBase;')
line=line.replace('loading=false;syncAccount=null;for(int k=0;k<3;k++)syncNow(k,"Failed • Retry",0);dashboard();','loading=false;syncAccount=null;if(e instanceof OutOfMemoryError){recoveringFromCrash=true;logos.evictAll();}for(int k=0;k<3;k++)syncNow(k,"Failed • Retry",0);dashboard();')
s=s[:a]+line+s[b:]
a=s.index(' void refreshSection(');b=s.index('\n',a)
line=s[a:b];line=line.replace('catch(Exception e){runOnUiThread','catch(Exception|OutOfMemoryError e){runOnUiThread')
line=line.replace('loading=false;syncAccount=null;syncNow(i,"Failed • Retry",0);dashboard();','loading=false;syncAccount=null;if(e instanceof OutOfMemoryError){recoveringFromCrash=true;logos.evictAll();}syncNow(i,"Failed • Retry",0);dashboard();')
s=s[:a]+line+s[b:]
change('prefs=getSharedPreferences("iptv",0);try{accounts=', 'prefs=getSharedPreferences("iptv",0);setupCrashDiagnostics();try{accounts=')
change('dashboard();noteInstalledVersion();checkUpdate(false);int saved=', 'dashboard();startupNotice();noteInstalledVersion();checkUpdate(false);int saved=')
change('if(active!=null){long now=System.currentTimeMillis();long oldest=', 'if(active!=null&&!recoveringFromCrash){long now=System.currentTimeMillis();long oldest=')
change('"Weather location","Dolby audio"};','"Weather location","Dolby audio","Runtime diagnostics"};')
change('()->weatherMenu(),()->dolbyMenu()};','()->weatherMenu(),()->dolbyMenu(),()->crashDetails()};')
change('if(appUpdater!=null)appUpdater.close();super.onDestroy();','if(appUpdater!=null)appUpdater.close();if(Thread.getDefaultUncaughtExceptionHandler()==localCrashHandler)Thread.setDefaultUncaughtExceptionHandler(previousCrashHandler);super.onDestroy();')
p.write_text(s)
(p.parent/'ChunkPlaylistCache.java').write_text((scripts/'ChunkPlaylistCache.java').read_text())
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 61; versionName '61.0'" in t;g.write_text(t.replace("versionCode 61; versionName '61.0'","versionCode 62; versionName '62.0'"))
(root/'V62-NOTES.txt').write_text('Color-only focus on existing symbols and text, no underline or focus enlargement. TV list focus uses text color. Bounded encrypted cache batches, small legacy-cache migration, daily checks retained, exit confirmation and local redacted crash diagnostics. Root cause of reported unexpected closure not confirmed without device crash log. Large legacy cache may require one manual update. Runtime testing required.\n')
