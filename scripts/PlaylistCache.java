package com.iptv4kpro.player;
import android.content.Context;
import android.util.AtomicFile;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import java.io.*;
import java.security.*;
import javax.crypto.*;
import javax.crypto.spec.GCMParameterSpec;
import java.nio.charset.StandardCharsets;
final class PlaylistCache {
 private static final String ALIAS="iptv_playlist_cache_v60";
 private static final int MAX=64*1024*1024;
 private static synchronized SecretKey key()throws Exception{
  KeyStore ks=KeyStore.getInstance("AndroidKeyStore");ks.load(null);
  if(ks.containsAlias(ALIAS))return (SecretKey)ks.getKey(ALIAS,null);
  KeyGenerator g=KeyGenerator.getInstance("AES","AndroidKeyStore");
  g.init(new KeyGenParameterSpec.Builder(ALIAS,KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT).setBlockModes("GCM").setEncryptionPaddings("NoPadding").setKeySize(256).build());return g.generateKey();
 }
 static String hash(String input){try{byte[] b=MessageDigest.getInstance("SHA-256").digest(input.getBytes(StandardCharsets.UTF_8));StringBuilder s=new StringBuilder();for(byte x:b)s.append(String.format(java.util.Locale.US,"%02x",x&255));return s.toString();}catch(Exception e){throw new IllegalStateException(e);}}
 private static AtomicFile file(Context c,String id){return new AtomicFile(new File(c.getFilesDir(),"playlist-"+id+".cache"));}
 static void write(Context c,String id,String data)throws Exception{
  byte[] bytes=data.getBytes(StandardCharsets.UTF_8);if(bytes.length>MAX)throw new IOException("Playlist cache too large");
  Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");cipher.init(Cipher.ENCRYPT_MODE,key());cipher.updateAAD(id.getBytes(StandardCharsets.UTF_8));byte[] iv=cipher.getIV(),enc=cipher.doFinal(bytes);
  AtomicFile f=file(c,id);FileOutputStream out=f.startWrite();try{out.write(iv.length);out.write(iv);out.write(enc);f.finishWrite(out);}catch(Exception e){f.failWrite(out);throw e;}
 }
 static String read(Context c,String id)throws Exception{
  AtomicFile f=file(c,id);try(InputStream in=f.openRead();ByteArrayOutputStream out=new ByteArrayOutputStream()){
   int n=in.read();if(n!=12)throw new IOException("Invalid cache");byte[] iv=new byte[n];new DataInputStream(in).readFully(iv);byte[] b=new byte[65536];while((n=in.read(b))!=-1){if(out.size()+n>MAX+16)throw new IOException("Cache too large");out.write(b,0,n);}
   Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");cipher.init(Cipher.DECRYPT_MODE,key(),new GCMParameterSpec(128,iv));cipher.updateAAD(id.getBytes(StandardCharsets.UTF_8));return new String(cipher.doFinal(out.toByteArray()),StandardCharsets.UTF_8);
  }
 }
 static void delete(Context c,String id){file(c,id).delete();}
}
