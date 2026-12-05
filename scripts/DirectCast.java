package com.iptv4kpro.player;

import android.app.Activity;
import android.app.AlertDialog;
import android.os.Handler;
import android.os.Looper;
import android.widget.ArrayAdapter;
import android.widget.Toast;
import androidx.mediarouter.media.MediaRouter;
import androidx.mediarouter.media.MediaRouteSelector;
import com.google.android.gms.cast.*;
import com.google.android.gms.cast.framework.*;
import com.google.android.gms.cast.framework.media.RemoteMediaClient;
import java.util.ArrayList;
import java.util.Locale;

final class DirectCast {
 private final Activity activity;
 private final Handler handler=new Handler(Looper.getMainLooper());
 private CastContext context;
 private MediaRouter router;
 private MediaRouteSelector selector;
 private AlertDialog chooser;
 private ArrayAdapter<String> names;
 private final ArrayList<MediaRouter.RouteInfo> routes=new ArrayList<>();
 private boolean discovering, listening, pending, sending;
 private String url,title;
 private boolean live;
 private long position;
 private Runnable accepted;
 private final Runnable timeout=()->{if(pending){toast("Cast connection timed out");close();}};
 DirectCast(Activity a){activity=a;}
 private boolean alive(){return !activity.isFinishing()&&!activity.isDestroyed();}
 private void toast(String s){if(alive())Toast.makeText(activity,s,Toast.LENGTH_LONG).show();}
 private final MediaRouter.Callback discovery=new MediaRouter.Callback(){
  @Override public void onRouteAdded(MediaRouter r,MediaRouter.RouteInfo route){refresh();}
  @Override public void onRouteRemoved(MediaRouter r,MediaRouter.RouteInfo route){refresh();}
  @Override public void onRouteChanged(MediaRouter r,MediaRouter.RouteInfo route){refresh();}
 };
 private final SessionManagerListener<CastSession> listener=new SessionManagerListener<CastSession>(){
  public void onSessionStarting(CastSession s){}
  public void onSessionStarted(CastSession s,String id){if(pending)send(s);}
  public void onSessionStartFailed(CastSession s,int e){if(pending){toast("Cast connection failed ("+e+")");close();}}
  public void onSessionEnding(CastSession s){}
  public void onSessionEnded(CastSession s,int e){if(pending)close();}
  public void onSessionResuming(CastSession s,String id){}
  public void onSessionResumed(CastSession s,boolean suspended){if(pending)send(s);}
  public void onSessionResumeFailed(CastSession s,int e){if(pending){toast("Could not connect to receiver");close();}}
  public void onSessionSuspended(CastSession s,int e){}
 };
 void show(String u,String name,boolean isLive,long pos,Runnable success){
  close();if(!alive())return;
  if(u==null||(!u.startsWith("http://")&&!u.startsWith("https://"))){toast("Only network streams can be cast");return;}
  url=u;title=name;live=isLive;position=pos;accepted=success;
  try{
   context=CastContext.getSharedInstance(activity);
   router=MediaRouter.getInstance(activity);selector=context.getMergedSelector();
   names=new ArrayAdapter<>(activity,android.R.layout.simple_list_item_1,new ArrayList<String>());
   AlertDialog.Builder builder=new AlertDialog.Builder(activity).setTitle("Available Cast devices").setAdapter(names,null).setNegativeButton("Cancel",null);CastSession existing=context.getSessionManager().getCurrentCastSession();if(existing!=null&&existing.isConnected())builder.setNeutralButton("Disconnect",(d,w)->{context.getSessionManager().endCurrentSession(true);});chooser=builder.create();
   chooser.setOnDismissListener(d->{stopDiscovery();chooser=null;if(!pending)close();});
   chooser.show();chooser.getListView().setOnItemClickListener((parent,v,i,id)->{if(i<routes.size()){select(i);if(chooser!=null)chooser.dismiss();}});
   // Keep the list live while the dialog is visible.
   router.addCallback(selector,discovery,MediaRouter.CALLBACK_FLAG_REQUEST_DISCOVERY|MediaRouter.CALLBACK_FLAG_PERFORM_ACTIVE_SCAN);discovering=true;
   refresh();
  }catch(Exception|LinkageError e){close();toast("Google Cast unavailable on this device");}
 }
 private void refresh(){
  if(chooser==null||router==null||names==null)return;
  routes.clear();names.clear();
  for(MediaRouter.RouteInfo r:router.getRoutes()){
   if(!r.isEnabled()||r.isDefault()||!r.matchesSelector(selector))continue;
   routes.add(r);names.add(r.getName()+(r.isSelected()?" • Connected":""));
  }
  if(routes.isEmpty())names.add("Searching… No compatible device found");
  names.notifyDataSetChanged();
 }
 private void select(int i){
  if(i<0||i>=routes.size()){toast("No compatible Cast device detected");return;}
  MediaRouter.RouteInfo route=routes.get(i);
  try{
   pending=true;context.getSessionManager().addSessionManagerListener(listener,CastSession.class);listening=true;
   handler.postDelayed(timeout,25000);
   CastSession current=context.getSessionManager().getCurrentCastSession();
   if(route.isSelected()&&current!=null&&current.isConnected()){send(current);return;}
   router.selectRoute(route);
  }catch(Exception e){toast("Could not connect to Cast device");close();}
 }
 private void send(CastSession s){
  if(!pending||sending||s==null||!s.isConnected())return;sending=true;RemoteMediaClient client=s.getRemoteMediaClient();if(client==null){toast("Receiver unavailable");close();return;}
  handler.removeCallbacks(timeout);
  try{
   String path=android.net.Uri.parse(url).getPath();path=path==null?"":path.toLowerCase(Locale.ROOT);
   String mime=path.endsWith(".m3u8")?"application/x-mpegURL":path.endsWith(".mpd")?"application/dash+xml":path.endsWith(".ts")?"video/mp2t":"video/mp4";
   MediaMetadata meta=new MediaMetadata(MediaMetadata.MEDIA_TYPE_GENERIC);meta.putString(MediaMetadata.KEY_TITLE,title==null?"IPTV 4K Pro":title);
   MediaInfo media=new MediaInfo.Builder(url).setContentType(mime).setStreamType(live?MediaInfo.STREAM_TYPE_LIVE:MediaInfo.STREAM_TYPE_BUFFERED).setMetadata(meta).build();
   client.load(new MediaLoadRequestData.Builder().setMediaInfo(media).setAutoplay(true).setCurrentTime(live?0:position).build()).setResultCallback(result->{
    if(!pending)return;
    if(result.getStatus().isSuccess()){if(accepted!=null&&alive())accepted.run();toast("Casting to "+(s.getCastDevice()==null?"receiver":s.getCastDevice().getFriendlyName()));}
    else toast("Receiver could not play this stream");
    close();
   });
   handler.postDelayed(timeout,25000);
  }catch(Exception e){toast("Unable to send stream to receiver");close();}
 }
 private void stopDiscovery(){if(discovering&&router!=null){router.removeCallback(discovery);discovering=false;}}
 void close(){
  pending=false;sending=false;handler.removeCallbacks(timeout);stopDiscovery();
  if(listening&&context!=null){context.getSessionManager().removeSessionManagerListener(listener,CastSession.class);listening=false;}
  if(chooser!=null){AlertDialog d=chooser;chooser=null;d.setOnDismissListener(null);d.dismiss();}
  accepted=null;url=null;title=null;
 }
}
