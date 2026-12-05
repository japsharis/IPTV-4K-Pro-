package com.iptv4kpro.player;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.ProgressDialog;
import android.content.Intent;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.content.pm.Signature;
import android.net.Uri;
import android.os.Build;
import android.provider.Settings;
import android.widget.Toast;
import androidx.core.content.FileProvider;
import org.json.*;
import java.io.*;
import java.net.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.concurrent.*;

final class AppUpdater {
    private static final String REPO="japsharis/IPTV-4K-Pro-";
    private static final String API="https://api.github.com/repos/"+REPO+"/releases/latest";
    private static final long MAX_APK=300L*1024*1024;
    private final Activity activity;
    private final ExecutorService io=Executors.newSingleThreadExecutor();
    private final android.content.SharedPreferences prefs;
    private boolean busy, waitingPermission;
    private volatile boolean closed;
    private File pending;
    private ProgressDialog progress;
    AppUpdater(Activity a){activity=a;prefs=a.getSharedPreferences("app_updates",0);}
    private boolean alive(){return !closed&&!activity.isFinishing()&&!activity.isDestroyed();}
    private void ui(Runnable r){activity.runOnUiThread(()->{if(alive())r.run();});}
    private void say(String s){Toast.makeText(activity,s,Toast.LENGTH_LONG).show();}
    private int installed() throws Exception{return activity.getPackageManager().getPackageInfo(activity.getPackageName(),0).versionCode;}
    void settings(){
        boolean auto=prefs.getBoolean("auto",true);
        new AlertDialog.Builder(activity).setTitle("Automatic updates")
            .setSingleChoiceItems(new String[]{"Check automatically","Manual checks only"},auto?0:1,(d,i)->prefs.edit().putBoolean("auto",i==0).remove("checked").apply())
            .setPositiveButton("Done",null).setNeutralButton("Check now",(d,w)->check(true)).show();
    }
    void check(boolean manual){
        if(busy||waitingPermission||!alive())return;
        long now=System.currentTimeMillis();
        if(!manual&&(!prefs.getBoolean("auto",true)||now-prefs.getLong("checked",0)<6L*60*60*1000))return;
        busy=true;
        io.execute(()->{try{
            JSONObject release=new JSONObject(readText(API));
            String tag=release.getString("tag_name");
            if(!tag.matches("apk-v[0-9]+")||release.optBoolean("draft")||release.optBoolean("prerelease"))throw new IOException("Invalid release");
            int version=Integer.parseInt(tag.substring(5));
            if(version<=installed()){ui(()->{busy=false;prefs.edit().putLong("checked",now).apply();if(manual)say("Already up to date");});return;}
            JSONArray assets=release.getJSONArray("assets");JSONObject apk=null;
            String filename="IPTV-4K-Pro-V"+version+".apk";
            for(int i=0;i<assets.length();i++){JSONObject x=assets.getJSONObject(i);if(filename.equals(x.optString("name"))&&"uploaded".equals(x.optString("state"))){apk=x;break;}}
            if(apk==null)throw new IOException("APK not published yet");
            String url=apk.getString("browser_download_url");
            if(!url.equals("https://github.com/"+REPO+"/releases/download/"+tag+"/"+filename))throw new IOException("Unexpected APK location");
            long size=apk.getLong("size");if(size<=0||size>MAX_APK)throw new IOException("Unexpected APK size");
            String digest=apk.optString("digest","");
            if(!digest.matches("sha256:[a-fA-F0-9]{64}"))throw new IOException("Release checksum unavailable");
            ui(()->{busy=false;prefs.edit().putLong("checked",now).apply();new AlertDialog.Builder(activity).setTitle("IPTV 4K Pro V"+version+" available").setMessage("Update directly without removing your current playlists or settings.\n\nDownload size: "+(size/1048576)+" MB").setPositiveButton("Update now",(d,w)->download(version,url,size,digest.substring(7))).setNegativeButton("Later",null).show();});
        }catch(Exception e){ui(()->{busy=false;if(manual)say("Update check failed. Check your connection or try again later.");});}});
    }
    private HttpURLConnection open(String input)throws Exception{
        URL url=new URL(input);
        for(int i=0;i<6;i++){
            String host=url.getHost().toLowerCase(Locale.ROOT);
            if(!"https".equals(url.getProtocol())||!(host.equals("api.github.com")||host.equals("github.com")||host.equals("release-assets.githubusercontent.com")||host.equals("objects.githubusercontent.com")))throw new IOException("Untrusted update host");
            HttpURLConnection c=(HttpURLConnection)url.openConnection();c.setInstanceFollowRedirects(false);c.setRequestMethod("GET");c.setConnectTimeout(15000);c.setReadTimeout(30000);c.setRequestProperty("User-Agent","IPTV4KPro-Updater");
            if(host.equals("api.github.com"))c.setRequestProperty("Accept","application/vnd.github+json");
            int status=c.getResponseCode();
            if(status>=300&&status<400){String target=c.getHeaderField("Location");c.disconnect();if(target==null)throw new IOException("Missing redirect");url=new URL(url,target);continue;}
            if(status!=200){c.disconnect();throw new IOException("HTTP "+status);}return c;
        }throw new IOException("Too many redirects");
    }
    private String readText(String url)throws Exception{
        HttpURLConnection c=open(url);
        try(InputStream in=c.getInputStream();ByteArrayOutputStream out=new ByteArrayOutputStream()){
            byte[] b=new byte[8192];int n;while((n=in.read(b))!=-1){out.write(b,0,n);if(out.size()>1024*1024)throw new IOException("Release response too large");}return out.toString("UTF-8");
        }finally{c.disconnect();}
    }
    private static String hex(byte[] b){StringBuilder s=new StringBuilder();for(byte x:b)s.append(String.format(Locale.US,"%02x",x&255));return s.toString();}
    private Set<String> signers(PackageInfo p)throws Exception{
        Signature[] sigs;
        if(Build.VERSION.SDK_INT>=28)sigs=p.signingInfo==null?null:p.signingInfo.getApkContentsSigners();else sigs=p.signatures;
        if(sigs==null||sigs.length==0)throw new IOException("Missing signing certificate");
        Set<String> result=new HashSet<>();for(Signature x:sigs)result.add(hex(MessageDigest.getInstance("SHA-256").digest(x.toByteArray())));return result;
    }
    private void verify(File file,int version)throws Exception{
        PackageManager pm=activity.getPackageManager();
        int flags=Build.VERSION.SDK_INT>=28?PackageManager.GET_SIGNING_CERTIFICATES:PackageManager.GET_SIGNATURES;
        PackageInfo candidate=pm.getPackageArchiveInfo(file.getAbsolutePath(),flags);
        PackageInfo current=pm.getPackageInfo(activity.getPackageName(),flags);
        if(candidate==null||!activity.getPackageName().equals(candidate.packageName)||candidate.versionCode!=version||candidate.versionCode<=current.versionCode)throw new IOException("Incorrect package or version");
        if(!signers(current).equals(signers(candidate)))throw new SecurityException("Signing key differs. Update rejected to protect your existing installation.");
    }
    private void download(int version,String url,long size,String sha){
        if(busy)return;busy=true;
        progress=new ProgressDialog(activity);progress.setTitle("Downloading update");progress.setProgressStyle(ProgressDialog.STYLE_HORIZONTAL);progress.setMax(100);progress.setCancelable(false);progress.show();
        io.execute(()->{
            File dir=new File(activity.getCacheDir(),"updates");File partial=new File(dir,"update-partial.apk");File apk=new File(dir,"update.apk");
            try{
                if(!dir.isDirectory()&&!dir.mkdirs())throw new IOException("Cannot create update folder");
                if(dir.getUsableSpace()<size+20L*1024*1024)throw new IOException("Not enough free storage");
                if(apk.exists()&&!apk.delete())throw new IOException("Cannot replace old download");
                MessageDigest md=MessageDigest.getInstance("SHA-256");HttpURLConnection c=open(url);
                try(InputStream in=c.getInputStream();FileOutputStream out=new FileOutputStream(partial)){
                    byte[] b=new byte[65536];long count=0;int n,last=-1;
                    while((n=in.read(b))!=-1){if(closed||Thread.currentThread().isInterrupted())throw new IOException("Cancelled");count+=n;if(count>size)throw new IOException("File too large");out.write(b,0,n);md.update(b,0,n);int percent=(int)(count*100/size);if(percent!=last){last=percent;ui(()->{if(progress!=null)progress.setProgress(percent);});}}
                    if(count!=size||!hex(md.digest()).equalsIgnoreCase(sha))throw new IOException("Download checksum mismatch");
                    out.getFD().sync();
                }finally{c.disconnect();}
                verify(partial,version);
                if(!partial.renameTo(apk))throw new IOException("Cannot finalize update");
                ui(()->{busy=false;dismissProgress();pending=apk;install();});
            }catch(Exception e){partial.delete();apk.delete();ui(()->{busy=false;dismissProgress();String message=e instanceof SecurityException?e.getMessage():"Download or verification failed: "+e.getClass().getSimpleName();new AlertDialog.Builder(activity).setTitle("Update not installed").setMessage(message).setPositiveButton("OK",null).show();});}
        });
    }
    private void dismissProgress(){if(progress!=null){progress.dismiss();progress=null;}}
    private void install(){
        if(pending==null||!pending.isFile())return;
        try{
            if(Build.VERSION.SDK_INT>=26&&!activity.getPackageManager().canRequestPackageInstalls()){
                new AlertDialog.Builder(activity).setTitle("Allow app updates").setMessage("Enable Allow from this source for IPTV 4K Pro, then return to install the verified update.")
                .setPositiveButton("Open settings",(d,w)->{try{waitingPermission=true;activity.startActivityForResult(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,Uri.parse("package:"+activity.getPackageName())),856);}catch(Exception ex){waitingPermission=false;say("Installation permission settings unavailable on this device.");}})
                .setNegativeButton("Later",null).show();return;
            }
            Uri uri=FileProvider.getUriForFile(activity,activity.getPackageName()+".updates",pending);
            Intent i=new Intent(Intent.ACTION_VIEW);i.setDataAndType(uri,"application/vnd.android.package-archive");i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);i.setClipData(android.content.ClipData.newRawUri("APK update",uri));activity.startActivity(i);
        }catch(Exception e){say("Android package installer unavailable or restricted by device settings.");}
    }
    void permissionResult(){if(!waitingPermission)return;waitingPermission=false;if(Build.VERSION.SDK_INT<26||activity.getPackageManager().canRequestPackageInstalls())install();else say("Installation permission was not granted.");}
    void close(){closed=true;io.shutdownNow();dismissProgress();}
}
