package com.iptv4kpro.player;

import android.app.AlertDialog;
import android.content.Intent;
import android.net.Uri;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.widget.*;
import com.android.billingclient.api.*;
import org.json.JSONObject;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.*;

// Play-only subscription controller. No entitlement is stored in an editable preference.
final class PlaySubscription implements PurchasesUpdatedListener {
    static final String PRODUCT = "japz_premium";
    private final MainActivity a;
    private final BillingClient billing;
    private final Handler main = new Handler(Looper.getMainLooper());
    private final ExecutorService verification = Executors.newSingleThreadExecutor();
    private boolean closed, connecting, foreground, premium, canPurchase;
    private long leaseUntil;
    private int generation;
    private String state = "Checking subscription…";
    private AlertDialog dialog;
    private LinearLayout body;
    private final Runnable tick = () -> refresh();
    PlaySubscription(MainActivity a) {
        this.a=a;
        billing=BillingClient.newBuilder(a).setListener(this)
            .enablePendingPurchases(PendingPurchasesParams.newBuilder().enableOneTimeProducts().build())
            .enableAutoServiceReconnection().build();
    }
    boolean configured() {
        try { URL u=new URL(BuildConfig.PLAY_VERIFIER_URL);return "https".equals(u.getProtocol())&&u.getHost()!=null&&!u.getHost().isEmpty()&&u.getUserInfo()==null; }
        catch(Exception e){return false;}
    }
    boolean entitled(){ return premium&&SystemClock.elapsedRealtime()<leaseUntil; }
    void foreground(){foreground=true;refresh();}
    void background(){foreground=false;main.removeCallbacks(tick);}
    void close(){closed=true;main.removeCallbacksAndMessages(null);billing.endConnection();verification.shutdownNow();}
    void ui(Runnable r){main.post(()->{if(!closed&&!a.isFinishing()&&!a.isDestroyed())r.run();});}
    void announce(String s){Toast.makeText(a,s,Toast.LENGTH_LONG).show();}
    void update(String message){state=message;if(body!=null&&dialog!=null&&dialog.isShowing())render();}
    void setEntitlement(long seconds){
        boolean before=premium;
        premium=seconds>0;leaseUntil=SystemClock.elapsedRealtime()+Math.max(0,Math.min(seconds,300))*1000;
        if(before&&!entitled()){a.releaseAudioEnhancement();if(a.multiActive)a.dashboard();}
        else if(!before&&entitled()&&a.player!=null)a.applyAudioEnhancement(a.player);
    }
    void refresh(){
        if(closed)return;
        if(premium&&!entitled())setEntitlement(0);
        main.removeCallbacks(tick);
        if(foreground)main.postDelayed(tick,60000);
        if(!configured()){setEntitlement(0);update("Subscription service not configured. Free playback is available.");return;}
        if(!billing.isReady()){
            if(connecting)return;
            connecting=true;
            billing.startConnection(new BillingClientStateListener(){
                public void onBillingSetupFinished(BillingResult r){ui(()->{connecting=false;if(r.getResponseCode()==0)refresh();else update("Google Play Billing unavailable. Try restoring purchases later.");});}
                public void onBillingServiceDisconnected(){ui(()->{connecting=false;update("Google Play disconnected. Reconnect to refresh.");});}
            });
            return;
        }
        int g=++generation;canPurchase=false;
        billing.queryPurchasesAsync(QueryPurchasesParams.newBuilder().setProductType(BillingClient.ProductType.SUBS).build(),(r,p)->ui(()->{
            if(g!=generation)return;
            if(r.getResponseCode()!=0){update("Could not refresh subscription. Try again.");return;}
            ArrayList<Purchase> owned=new ArrayList<>();boolean pending=false;
            for(Purchase purchase:p) if(purchase.getProducts().contains(PRODUCT)){
                if(purchase.getPurchaseState()==Purchase.PurchaseState.PURCHASED)owned.add(purchase);
                if(purchase.getPurchaseState()==Purchase.PurchaseState.PENDING)pending=true;
            }
            if(owned.isEmpty()){canPurchase=!pending;setEntitlement(0);update(pending?"Payment pending. Premium is not unlocked yet.":"Free plan");return;}
            update("Verifying subscription…");
            verification.execute(()->{
                long best=0;boolean failure=false;
                for(Purchase purchase:owned)try{best=Math.max(best,verify(purchase.getPurchaseToken()));}catch(Exception e){failure=true;}
                final long lease=best;final boolean failed=failure;
                ui(()->{
                    if(g!=generation)return;
                    if(lease>0){setEntitlement(lease);update("Premium active");}
                    else if(!failed){canPurchase=true;setEntitlement(0);update("Free plan — subscription inactive");}
                    else update("Verification temporarily unavailable. Retry before purchasing again.");
                });
            });
        }));
    }
    // The HTTPS backend verifies product, state and expiry with Google and acknowledges purchases.
    private long verify(String token)throws Exception{
        HttpURLConnection c=(HttpURLConnection)new URL(BuildConfig.PLAY_VERIFIER_URL).openConnection();
        c.setConnectTimeout(10000);c.setReadTimeout(10000);c.setInstanceFollowRedirects(false);
        c.setRequestMethod("POST");c.setRequestProperty("Content-Type","application/json");c.setDoOutput(true);
        try{
            byte[] data=new JSONObject().put("purchaseToken",token).toString().getBytes(StandardCharsets.UTF_8);
            try(OutputStream os=c.getOutputStream()){os.write(data);}
            if(c.getResponseCode()!=200)throw new IOException("Verification unavailable");
            ByteArrayOutputStream bytes=new ByteArrayOutputStream();
            try(InputStream input=c.getInputStream()){byte[] b=new byte[1024];int n;while((n=input.read(b))!=-1){if(bytes.size()+n>16384)throw new IOException("Invalid response");bytes.write(b,0,n);}}
            JSONObject result=new JSONObject(bytes.toString("UTF-8"));
            return result.optBoolean("active",false)?Math.max(0,Math.min(300,result.optLong("leaseSeconds",0))):0;
        }finally{c.disconnect();}
    }
    @Override public void onPurchasesUpdated(BillingResult result,List<Purchase> purchases){
        ui(()->{
            int code=result.getResponseCode();
            if(code==0||code==BillingClient.BillingResponseCode.ITEM_ALREADY_OWNED){refresh();}
            else {if(code!=BillingClient.BillingResponseCode.USER_CANCELED)announce("Purchase not completed. Use Restore purchases to check status.");refresh();}
        });
    }
    void show(){
        if(dialog!=null&&dialog.isShowing())return;
        ScrollView scroll=new ScrollView(a);
        body=a.column();scroll.addView(body);
        dialog=new AlertDialog.Builder(a).setTitle("JAPZ IPTV Premium").setView(scroll).setNegativeButton("Close",null).create();
        dialog.setOnDismissListener(d->{body=null;dialog=null;});
        dialog.show();render();refresh();
    }
    private void render(){
        if(body==null)return;
        body.removeAllViews();
        body.addView(a.text(entitled()?"Premium active":state,18));
        body.addView(a.text("Free: live TV, movies, series and one new saved playlist. Premium: additional playlists, multi-screen, video enhancement, voice/bass boost and encrypted backups. No channels or content are included.",14));
        if(configured()){
            if(canPurchase&&!entitled())body.addView(a.button("View monthly / yearly plans",()->plans()));
            body.addView(a.button("Restore purchases",()->refresh()));
            body.addView(a.button("Manage or cancel subscription",()->manage()));
        }
    }
    private void manage(){
        try{a.startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse("https://play.google.com/store/account/subscriptions?sku="+PRODUCT+"&package="+a.getPackageName())));}
        catch(Exception e){announce("Manage subscriptions from your Google Play account on a phone.");}
    }
    private void plans(){
        if(!canPurchase||!configured()||!billing.isReady()){announce("Google Play Billing is not ready.");refresh();return;}
        QueryProductDetailsParams params=QueryProductDetailsParams.newBuilder().setProductList(Collections.singletonList(
            QueryProductDetailsParams.Product.newBuilder().setProductId(PRODUCT).setProductType(BillingClient.ProductType.SUBS).build())).build();
        billing.queryProductDetailsAsync(params,(r,result)->ui(()->{
            if(r.getResponseCode()!=0||result.getProductDetailsList().isEmpty()){announce("No subscription plans are available for this account yet.");return;}
            ProductDetails details=result.getProductDetailsList().get(0);
            List<ProductDetails.SubscriptionOfferDetails> offers=details.getSubscriptionOfferDetails();
            if(offers==null||offers.isEmpty()){announce("No eligible plans.");return;}
            ArrayList<ProductDetails.SubscriptionOfferDetails> selectable=new ArrayList<>();
            ArrayList<String> labels=new ArrayList<>();
            for(ProductDetails.SubscriptionOfferDetails offer:offers){
                if(!Arrays.asList("monthly","yearly").contains(offer.getBasePlanId()))continue;
                StringBuilder label=new StringBuilder(offer.getBasePlanId().equals("monthly")?"Monthly":"Yearly");
                for(ProductDetails.PricingPhase phase:offer.getPricingPhases().getPricingPhaseList()){
                    label.append("\n").append(phase.getFormattedPrice()).append(" / ").append(period(phase.getBillingPeriod()));
                    if(phase.getRecurrenceMode()==ProductDetails.RecurrenceMode.INFINITE_RECURRING)label.append(" · auto-renews");
                    else if(phase.getBillingCycleCount()>0)label.append(" × ").append(phase.getBillingCycleCount());
                }
                selectable.add(offer);labels.add(label.toString());
            }
            if(labels.isEmpty()){announce("Monthly and yearly plans are not configured yet.");return;}
            new AlertDialog.Builder(a).setTitle("Select subscription • cancel in Google Play")
                .setItems(labels.toArray(new String[0]),(d,i)->{
                    if(!canPurchase||entitled()){announce("Refresh your subscription status first.");return;}
                    BillingFlowParams.ProductDetailsParams item=BillingFlowParams.ProductDetailsParams.newBuilder()
                        .setProductDetails(details).setOfferToken(selectable.get(i).getOfferToken()).build();
                    canPurchase=false;BillingResult launched=billing.launchBillingFlow(a,BillingFlowParams.newBuilder().setProductDetailsParamsList(Collections.singletonList(item)).build());
                    if(launched.getResponseCode()!=0){announce("Could not open checkout. Please try again.");refresh();}
                }).setNegativeButton("Cancel",null).show();
        }));
    }
    private static String period(String s){
        if(s.equals("P1M"))return "month";if(s.equals("P1Y"))return "year";if(s.equals("P7D")||s.equals("P1W"))return "7 days";return s;
    }
}
