from pathlib import Path
import sys

root=Path(sys.argv[1])
base=root/'app/src/main/java/com/iptv4kpro/player'

def edit(path,pairs):
    s=path.read_text()
    for old,new,count in pairs:
        assert s.count(old)==count,(path.name,old,s.count(old))
        s=s.replace(old,new)
    path.write_text(s)

edit(base/'MainActivity.java',[
 # Save the provider's rating (out of 5) while the movie and series lists download.
 ('item.archiveDays=c.optInt("tv_archive")==1?c.optInt("tv_archive_duration",0):0;result.add(item);}return result;}',
  'item.archiveDays=c.optInt("tv_archive")==1?c.optInt("tv_archive_duration",0):0;if(k>0){double r=c.optDouble("rating_5based",0);if(!(r>0))r=c.optDouble("rating",0)/2;if(r>0&&r<=5)stars.putFloat(ratingKey(item),(float)r);else stars.remove(ratingKey(item));}result.add(item);}stars.apply();return result;}',1),
 ('syncPost(k,"Processing 0%",0);',
  'syncPost(k,"Processing 0%",0);android.content.SharedPreferences.Editor stars=getSharedPreferences("ratings_v91",0).edit();',1),
 # Draw the rating on top of the poster.
 ('logo(h.art,c.logo,position<columns*3);h.title.setText(c.name);',
  'logo(h.art,c.logo,position<columns*3);showStars(h.art,c);h.title.setText(c.name);',1),
 # Timeline: 30-second buttons beside it, and remote left/right moves 30 seconds.
 ('timeRow.addView(elapsed);',
  'if(!live)addHudIcon(timeRow,R.drawable.hud_back10,"Rewind 30 seconds",()->{skipTime(-30000);showControls();});timeRow.addView(elapsed);',1),
 ('timeRow.addView(total);',
  '''timeRow.addView(total);if(!live){addHudIcon(timeRow,R.drawable.hud_forward10,"Forward 30 seconds",()->{skipTime(30000);showControls();});timeline.setOnKeyListener((v,key,e)->{if(key!=android.view.KeyEvent.KEYCODE_DPAD_LEFT&&key!=android.view.KeyEvent.KEYCODE_DPAD_RIGHT)return false;if(e.getAction()==android.view.KeyEvent.ACTION_DOWN){skipTime(key==android.view.KeyEvent.KEYCODE_DPAD_RIGHT?30000:-30000);showControls();}return true;});}''',1),
 (' void skipTime(long delta){',
  ''' String ratingKey(Channel c){return categoryAccountId()+"|"+c.type+"|"+c.id;}
 void showStars(ImageView art,Channel c){
  float rating=0;
  if("Movies".equals(c.type)||"Series".equals(c.type)&&c.url.isEmpty())rating=getSharedPreferences("ratings_v91",0).getFloat(ratingKey(c),0);
  if(rating<=0){art.setForeground(null);return;}
  final String label=String.format(Locale.ROOT,"\\u2605 %.1f",rating);
  art.setForeground(new android.graphics.drawable.ColorDrawable(0){
   @Override public void draw(android.graphics.Canvas canvas){
    android.graphics.Paint paint=new android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG);
    paint.setTextSize(dp(12));paint.setFakeBoldText(true);
    float left=getBounds().left+dp(4),top=getBounds().top+dp(4);
    paint.setColor(0xcc000000);
    canvas.drawRoundRect(new android.graphics.RectF(left,top,left+paint.measureText(label)+dp(10),top+dp(20)),dp(5),dp(5),paint);
    paint.setColor(0xffffd34e);canvas.drawText(label,left+dp(5),top+dp(14),paint);
   }
  });
 }
 void skipTime(long delta){''',1),
])
edit(root/'app/build.gradle',[("versionCode 90; versionName '90.0'","versionCode 91; versionName '91.0'",1)])
(root/'V91-NOTES.txt').write_text('Star ratings on movie and series posters. 30-second buttons on the time bar.\n')

# TV: with the controls hidden, left/right skips 30 seconds at once and selects the time bar.
edit(base/'MainActivity.java',[
 ('showControls();if(hidden){if(playToggle!=null)playToggle.requestFocus();return true;}',
  'showControls();if(hidden){if(isTelevision()&&(k==KeyEvent.KEYCODE_DPAD_LEFT||k==KeyEvent.KEYCODE_DPAD_RIGHT)&&player.isCurrentMediaItemSeekable()&&fullChannel!=null&&!"Live TV".equals(fullChannel.type)&&timeline!=null){skipTime(k==KeyEvent.KEYCODE_DPAD_RIGHT?30000:-30000);timeline.setEnabled(true);timeline.requestFocus();return true;}if(playToggle!=null)playToggle.requestFocus();return true;}',1),
])
