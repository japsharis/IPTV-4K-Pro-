package com.iptv4kpro.player;

import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;
import android.database.sqlite.SQLiteStatement;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import java.security.KeyStore;
import java.security.SecureRandom;
import java.nio.charset.StandardCharsets;
import java.util.*;
import javax.crypto.*;
import javax.crypto.spec.*;
import org.json.*;

// Indexed, app-private catalogue. Stream URLs, provider IDs and artwork URLs
// are authenticated/encrypted per row; the searchable name/group/date remain
// app-private metadata. The original encrypted snapshot is kept for migration.
final class IndexedCatalog extends SQLiteOpenHelper {
 static final int PAGE=30;
 private final Context context;
 private static final String ALIAS="iptv_catalog_wrap_v72";
 private static final Object KEY_LOCK=new Object();
 private SecretKey dataKey;
 IndexedCatalog(Context c){super(c.getApplicationContext(),"catalog-v72.db",null,1);context=c.getApplicationContext();setWriteAheadLoggingEnabled(true);}
 @Override public void onCreate(SQLiteDatabase db){
  db.execSQL("CREATE TABLE items(account TEXT NOT NULL, ordinal INTEGER NOT NULL, kind TEXT NOT NULL, grp TEXT NOT NULL, name TEXT NOT NULL COLLATE NOCASE, added INTEGER NOT NULL, itemhash TEXT NOT NULL, payload BLOB NOT NULL, PRIMARY KEY(account,ordinal))");
  db.execSQL("CREATE INDEX by_group ON items(account,kind,grp,ordinal)");
  db.execSQL("CREATE INDEX by_added ON items(account,kind,added DESC,ordinal)");
  db.execSQL("CREATE INDEX by_name ON items(account,kind,name COLLATE NOCASE,ordinal)");
  db.execSQL("CREATE INDEX by_hash ON items(account,kind,itemhash)");
  db.execSQL("CREATE TABLE snapshots(account TEXT PRIMARY KEY, t0 INTEGER,t1 INTEGER,t2 INTEGER)");
 }
 @Override public void onUpgrade(SQLiteDatabase db,int old,int version){throw new IllegalStateException("Unexpected catalog schema");}
 private SecretKey key()throws Exception{
  synchronized(KEY_LOCK){
   if(dataKey!=null)return dataKey;
   KeyStore store=KeyStore.getInstance("AndroidKeyStore");store.load(null);
   android.content.SharedPreferences p=context.getSharedPreferences("catalog_crypto_v72",0);
   String saved=p.getString("wrapped",null);
   if(!store.containsAlias(ALIAS)){
    if(saved!=null)throw new IllegalStateException("Catalog key unavailable");
    KeyGenerator gen=KeyGenerator.getInstance("AES","AndroidKeyStore");
    gen.init(new KeyGenParameterSpec.Builder(ALIAS,KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT).setBlockModes("GCM").setEncryptionPaddings("NoPadding").build());gen.generateKey();
   }
   SecretKey wrapper=(SecretKey)store.getKey(ALIAS,null);Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
   if(saved==null){byte[] raw=new byte[32];new SecureRandom().nextBytes(raw);cipher.init(Cipher.ENCRYPT_MODE,wrapper);byte[] enc=cipher.doFinal(raw),iv=cipher.getIV();byte[] blob=new byte[iv.length+enc.length];System.arraycopy(iv,0,blob,0,iv.length);System.arraycopy(enc,0,blob,iv.length,enc.length);if(!p.edit().putString("wrapped",Base64.encodeToString(blob,Base64.NO_WRAP)).commit())throw new IllegalStateException("Cannot save catalog key");dataKey=new SecretKeySpec(raw,"AES");Arrays.fill(raw,(byte)0);}
   else{byte[] blob=Base64.decode(saved,Base64.NO_WRAP);if(blob.length<29)throw new IllegalStateException("Invalid catalog key");cipher.init(Cipher.DECRYPT_MODE,wrapper,new GCMParameterSpec(128,Arrays.copyOf(blob,12)));byte[] raw=cipher.doFinal(blob,12,blob.length-12);dataKey=new SecretKeySpec(raw,"AES");Arrays.fill(raw,(byte)0);}
   return dataKey;
  }
 }
 private byte[] seal(Cipher cipher,SecretKey key,String aad,String text)throws Exception{
  cipher.init(Cipher.ENCRYPT_MODE,key);cipher.updateAAD(aad.getBytes(StandardCharsets.UTF_8));byte[] enc=cipher.doFinal(text.getBytes(StandardCharsets.UTF_8)),iv=cipher.getIV();byte[] out=new byte[12+enc.length];System.arraycopy(iv,0,out,0,12);System.arraycopy(enc,0,out,12,enc.length);return out;
 }
 private String unseal(Cipher cipher,SecretKey key,String aad,byte[] raw)throws Exception{
  if(raw.length<28)throw new IllegalStateException("Invalid row");
  cipher.init(Cipher.DECRYPT_MODE,key,new GCMParameterSpec(128,Arrays.copyOf(raw,12)));cipher.updateAAD(aad.getBytes(StandardCharsets.UTF_8));return new String(cipher.doFinal(raw,12,raw.length-12),StandardCharsets.UTF_8);
 }
 long[] stamps(String account){try(Cursor c=getReadableDatabase().rawQuery("SELECT t0,t1,t2 FROM snapshots WHERE account=?",new String[]{account})){if(c.moveToFirst())return new long[]{c.getLong(0),c.getLong(1),c.getLong(2)};return null;}}
 boolean ready(String account)throws Exception{if(stamps(account)==null)return false;key();return true;}
 void replace(String account,String server,List<MainActivity.Channel> channels,long[] times)throws Exception{
  SecretKey key=key();Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");SQLiteDatabase db=getWritableDatabase();db.beginTransaction();
  try(SQLiteStatement stmt=db.compileStatement("INSERT INTO items(account,ordinal,kind,grp,name,added,itemhash,payload) VALUES(?,?,?,?,?,?,?,?)")){
   db.delete("items","account=?",new String[]{account});
   int i=0;for(MainActivity.Channel c:channels){if(Thread.currentThread().isInterrupted())throw new InterruptedException();
    JSONObject o=new JSONObject();o.put("url",c.url);o.put("id",c.id);o.put("logo",c.logo);o.put("archive",c.archiveDays);
    stmt.clearBindings();stmt.bindString(1,account);stmt.bindLong(2,i);stmt.bindString(3,c.type);stmt.bindString(4,c.group);stmt.bindString(5,c.name);stmt.bindLong(6,c.added);stmt.bindString(7,PlaylistCache.hash(c.url.isEmpty()?"series:"+server+":"+c.id:c.url));stmt.bindBlob(8,seal(cipher,key,account+":"+i,o.toString()));stmt.executeInsert();i++;
   }
   db.execSQL("INSERT OR REPLACE INTO snapshots(account,t0,t1,t2) VALUES(?,?,?,?)",new Object[]{account,times[0],times[1],times[2]});db.setTransactionSuccessful();
  }finally{db.endTransaction();}
 }
 void remove(String account){SQLiteDatabase db=getWritableDatabase();db.beginTransaction();try{db.delete("items","account=?",new String[]{account});db.delete("snapshots","account=?",new String[]{account});db.setTransactionSuccessful();}finally{db.endTransaction();}}
 static final class Filter {
  final String account,kind,group,query;
  final Set<String> allowed,hashes;
  final int sort,recent;
  Filter(String a,String k,String g,String q,Set<String> allowed,Set<String> hashes,int sort,int recent){account=a;kind=k;group=g;query=q;this.allowed=allowed;this.hashes=hashes;this.sort=sort;this.recent=recent;}
 }
 private static final class Where{
  final StringBuilder sql=new StringBuilder("account=? AND kind=?");final ArrayList<String> args=new ArrayList<>();
  Where(Filter f){args.add(f.account);args.add(f.kind);if(f.allowed!=null)addSet("grp",f.allowed);if(f.hashes!=null)addSet("itemhash",f.hashes);}
  void addSet(String col,Set<String> set){if(set.isEmpty()){sql.append(" AND 0");return;}if(set.size()>800)throw new IllegalArgumentException("Too many selected groups");sql.append(" AND ").append(col).append(" IN (");for(String s:set){if(sql.charAt(sql.length()-1)!='(')sql.append(',');sql.append('?');args.add(s);}sql.append(')');}
  String[] values(){return args.toArray(new String[0]);}
 }
 private static String order(Filter f){if("Recently Added".equals(f.group)||f.sort==1)return "added DESC,ordinal";if(f.sort==2)return "name COLLATE NOCASE ASC,ordinal";if(f.sort==3)return "name COLLATE NOCASE DESC,ordinal";return "ordinal";}
 ArrayList<MainActivity.Channel> page(Filter f,int offset,int limit)throws Exception{
  Where w=new Where(f);boolean recent="Recently Added".equals(f.group);
  if(!recent&&!"All categories".equals(f.group)&&f.hashes==null){w.sql.append(" AND grp=?");w.args.add(f.group);}
  if(recent)w.sql.append(" AND added>0");
  String fields="ordinal,kind,grp,name,added,payload";String base="SELECT "+fields+" FROM items WHERE "+w.sql;
  if(recent){base="SELECT "+fields+" FROM ("+base+" ORDER BY added DESC,ordinal LIMIT "+Math.max(1,Math.min(f.recent,1000))+")";if(!f.query.isEmpty()){base+=" WHERE instr(lower(name),lower(?))>0";w.args.add(f.query);}}
  else if(!f.query.isEmpty()){base+=" AND instr(lower(name),lower(?))>0";w.args.add(f.query);}
  ArrayList<MainActivity.Channel> rows=new ArrayList<>();Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");SecretKey key=key();
  try(Cursor c=getReadableDatabase().rawQuery(base+" ORDER BY "+order(f)+" LIMIT "+Math.max(1,Math.min(limit,120))+" OFFSET "+Math.max(0,offset),w.values())){
   while(c.moveToNext()){JSONObject x=new JSONObject(unseal(cipher,key,f.account+":"+c.getInt(0),c.getBlob(5)));MainActivity.Channel item=new MainActivity.Channel(c.getString(3),x.optString("url"),c.getString(2),c.getString(1),x.optString("id"));item.added=c.getLong(4);item.logo=x.optString("logo");item.archiveDays=x.optInt("archive");rows.add(item);}
  }return rows;
 }
 TreeMap<String,Integer> groups(Filter f){Where w=new Where(f);TreeMap<String,Integer> counts=new TreeMap<>();try(Cursor c=getReadableDatabase().rawQuery("SELECT grp,COUNT(*) FROM items WHERE "+w.sql+" GROUP BY grp",w.values())){while(c.moveToNext())counts.put(c.getString(0),c.getInt(1));}return counts;}
 int count(Filter f,boolean recent){Where w=new Where(f);if(recent)w.sql.append(" AND added>0");try(Cursor c=getReadableDatabase().rawQuery("SELECT COUNT(*) FROM items WHERE "+w.sql,w.values())){return c.moveToFirst()?c.getInt(0):0;}}
}
