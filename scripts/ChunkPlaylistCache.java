package com.iptv4kpro.player;

import android.content.Context;
import android.util.AtomicFile;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import java.io.*;
import java.security.KeyStore;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import javax.crypto.*;
import javax.crypto.spec.GCMParameterSpec;
import org.json.*;

final class ChunkPlaylistCache {
    private static final String ALIAS="iptv_playlist_cache_v62";
    private static final int MAGIC=0x49505436, MAX_RECORD=2*1024*1024, MAX_ITEMS=300000, BATCH=128;
    private static synchronized SecretKey key() throws Exception {
        KeyStore store=KeyStore.getInstance("AndroidKeyStore");store.load(null);
        if(store.containsAlias(ALIAS))return (SecretKey)store.getKey(ALIAS,null);
        KeyGenerator g=KeyGenerator.getInstance("AES","AndroidKeyStore");
        g.init(new KeyGenParameterSpec.Builder(ALIAS,KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT).setKeySize(256).setBlockModes("GCM").setEncryptionPaddings("NoPadding").build());
        return g.generateKey();
    }
    private static AtomicFile file(Context c,String id){return new AtomicFile(new File(c.getFilesDir(),"playlist62-"+id+".cache"));}
    private static byte[] aad(String id,int index){return (id+":"+index).getBytes(StandardCharsets.UTF_8);}
    private static void writeRecord(DataOutputStream out,SecretKey key,String id,int index,String text)throws Exception{
        byte[] raw=text.getBytes(StandardCharsets.UTF_8);if(raw.length>MAX_RECORD-16)throw new IOException("Cache record too large");
        Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");cipher.init(Cipher.ENCRYPT_MODE,key);cipher.updateAAD(aad(id,index));
        byte[] iv=cipher.getIV(),enc=cipher.doFinal(raw);if(iv.length!=12)throw new IOException("Invalid nonce");
        out.writeInt(enc.length);out.write(iv);out.write(enc);
    }
    private static String readRecord(DataInputStream in,SecretKey key,String id,int index)throws Exception{
        int size=in.readInt();if(size<16||size>MAX_RECORD)throw new IOException("Invalid record length");
        byte[] iv=new byte[12],enc=new byte[size];in.readFully(iv);in.readFully(enc);
        Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");cipher.init(Cipher.DECRYPT_MODE,key,new GCMParameterSpec(128,iv));cipher.updateAAD(aad(id,index));
        return new String(cipher.doFinal(enc),StandardCharsets.UTF_8);
    }
    static void write(Context c,String id,ArrayList<MainActivity.Channel> items,long[] times)throws Exception{
        if(items.size()>MAX_ITEMS)throw new IOException("Too many playlist items");
        SecretKey key=key();AtomicFile f=file(c,id);FileOutputStream raw=f.startWrite();
        try{
            DataOutputStream out=new DataOutputStream(new BufferedOutputStream(raw,65536));out.writeInt(MAGIC);
            JSONObject header=new JSONObject();JSONArray t=new JSONArray();for(long time:times)t.put(time);header.put("times",t);header.put("count",items.size());writeRecord(out,key,id,0,header.toString());
            int index=1;
            for(int start=0;start<items.size();start+=BATCH){
                JSONArray a=new JSONArray();
                for(int i=start;i<Math.min(items.size(),start+BATCH);i++){MainActivity.Channel x=items.get(i);JSONObject j=new JSONObject();j.put("name",x.name);j.put("url",x.url);j.put("group",x.group);j.put("type",x.type);j.put("id",x.id);j.put("logo",x.logo);j.put("added",x.added);j.put("archive",x.archiveDays);a.put(j);}
                writeRecord(out,key,id,index++,a.toString());
            }
            out.flush();f.finishWrite(raw);
        }catch(Exception|OutOfMemoryError e){f.failWrite(raw);throw e;}
    }
    static final class Snapshot {final ArrayList<MainActivity.Channel> items=new ArrayList<>();final long[] times=new long[3];}
    static Snapshot read(Context c,String id)throws Exception{
        SecretKey key=key();Snapshot result=new Snapshot();
        try(DataInputStream in=new DataInputStream(new BufferedInputStream(file(c,id).openRead(),65536))){
            if(in.readInt()!=MAGIC)throw new IOException("Invalid cache format");
            JSONObject header=new JSONObject(readRecord(in,key,id,0));int count=header.getInt("count");if(count<=0||count>MAX_ITEMS)throw new IOException("Invalid item count");JSONArray t=header.getJSONArray("times");for(int k=0;k<3;k++)result.times[k]=t.optLong(k);
            for(int index=1;result.items.size()<count;index++){
                JSONArray a=new JSONArray(readRecord(in,key,id,index));
                int expected=Math.min(BATCH,count-result.items.size());if(a.length()!=expected)throw new IOException("Invalid item batch");
                for(int i=0;i<a.length();i++){JSONObject x=a.getJSONObject(i);MainActivity.Channel item=new MainActivity.Channel(x.getString("name"),x.getString("url"),x.getString("group"),x.getString("type"),x.getString("id"));item.logo=x.optString("logo");item.added=x.optLong("added");item.archiveDays=x.optInt("archive");result.items.add(item);}
            }
            if(in.read()!=-1)throw new IOException("Trailing cache data");return result;
        }
    }
    static void delete(Context c,String id){file(c,id).delete();}
}
