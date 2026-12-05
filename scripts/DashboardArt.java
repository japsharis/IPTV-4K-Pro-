package com.iptv4kpro.player;

import android.graphics.*;
import android.graphics.drawable.Drawable;

final class DashboardArt extends Drawable {
 final int kind, top, bottom, edge;
 float phase;
 private final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
 DashboardArt(int kind,int top,int bottom,int edge){this.kind=kind;this.top=top;this.bottom=bottom;this.edge=edge;}
 private void fill(int c){p.setShader(null);p.setStyle(Paint.Style.FILL);p.setColor(c);}
 private void rect(Canvas c,float l,float t,float r,float b,float radius,int color){fill(color);c.drawRoundRect(l,t,r,b,radius,radius,p);}
 private void circle(Canvas c,float x,float y,float radius,int color){fill(color);c.drawCircle(x,y,radius,p);}
 private void line(Canvas c,float x,float y,float xx,float yy,float stroke,int color){fill(color);p.setStrokeWidth(stroke);p.setStrokeCap(Paint.Cap.ROUND);c.drawLine(x,y,xx,yy,p);}
 private void path(Canvas c,int color,float... points){fill(color);Path a=new Path();a.moveTo(points[0],points[1]);for(int i=2;i<points.length;i+=2)a.lineTo(points[i],points[i+1]);a.close();c.drawPath(a,p);}
 private void sky(Canvas c,float x,float y,float w,float h){
  c.save();c.translate(x,y);c.scale(w/100,h/60);p.setStyle(Paint.Style.FILL);p.setShader(new LinearGradient(0,0,0,60,new int[]{0xff3299f9,0xffa7e8ff,0xfff9d49b},null,Shader.TileMode.CLAMP));c.drawRect(0,0,100,60,p);p.setShader(null);
  circle(c,74,15,7,0xffffe284);float drift=phase*22-11;circle(c,22+drift,16,5,0xffeffbff);circle(c,29+drift,15,7,0xffeffbff);rect(c,15+drift,17,38+drift,21,2,0xffeffbff);
  path(c,0xff377d9b,0,44,26,16,46,41,68,20,100,47,100,60,0,60);
  path(c,0xfff4fbff,17,26,26,16,34,27,26,24);
  path(c,0xff268858,0,48,21,39,48,51,77,37,100,45,100,60,0,60);
  path(c,0xff67b2cd,0,55,40,48,74,56,100,51,100,60,0,60);
  c.restore();
 }
 @Override public void draw(Canvas c){
  Rect b=getBounds();if(b.width()<1||b.height()<1)return;c.save();c.translate(b.left,b.top);c.scale(b.width()/320f,b.height()/150f);
  Path clip=new Path();clip.addRoundRect(new RectF(0,0,320,150),15,15,Path.Direction.CW);c.clipPath(clip);
  p.setStyle(Paint.Style.FILL);p.setShader(new LinearGradient(0,0,320,150,new int[]{top,0xff081b30,bottom},null,Shader.TileMode.CLAMP));c.drawRect(0,0,320,150,p);p.setShader(null);
  float glow=155+(float)Math.sin(phase*6.283)*70;
  p.setShader(new RadialGradient(glow,45,135,new int[]{0x667ad8ff,0x001b3656},null,Shader.TileMode.CLAMP));c.drawRect(0,0,320,150,p);p.setShader(null);
  // Colorful native vector artwork, distinct for each library.
  if(kind==0){
   c.save();c.translate(205,19);c.rotate(-5,48,46);
   rect(c,0,0,102,74,8,0xff08111f);rect(c,3,3,99,68,5,0xff99b6c8);
   c.save();c.clipRect(7,7,95,64);sky(c,7,7,88,57);c.restore();
   rect(c,47,74,56,82,2,0xffc6d8e1);rect(c,31,82,72,85,2,0xff6b879f);
   circle(c,93,70,1.4f,0xff58ffac);c.restore();
   for(int i=0;i<4;i++){float x=202+i*23;float h=5+9*(float)Math.abs(Math.sin(phase*6.283+i));rect(c,x,108-h,x+13,108,3,0xff35c8c2);}
  }else if(kind==1){
   c.save();c.translate(209,21);c.rotate(7,47,44);
   rect(c,0,25,96,85,5,0xff161d34);rect(c,5,29,91,80,3,0xff293a56);
   sky(c,10,33,38,42);path(c,0xffffbb58,56,47,76,57,56,67);
   c.save();c.rotate(-8-14*(float)Math.sin(phase*3.14159),4,23);rect(c,0,8,96,23,2,0xffe6edf4);
   for(int i=0;i<5;i++)path(c,0xff24344d,i*20,8,i*20+9,8,i*20+17,23,i*20+8,23);
   c.restore();rect(c,1,24,95,29,1,0xff7f93ad);c.restore();
   for(int i=0;i<3;i++)circle(c,235+i*25,117,3,(i==(int)(phase*3)%3)?0xffffdc71:0xff516387);
  }else{
   c.save();c.translate(202,15);
   rect(c,36,0,105,85,5,0xff744fb4);rect(c,39,4,102,80,4,0xffaa78c7);
   rect(c,18,10,87,95,5,0xffbf6d68);rect(c,21,14,84,90,4,0xffe2a28b);
   rect(c,0,20,69,105,5,0xff111b30);rect(c,4,24,65,79,3,0xff254b80);
   circle(c,45,39,10,0xffffc76a);path(c,0xff6a50b7,4,65,29,40,49,63,65,45,65,79,4,79);
   rect(c,9,85,57,88,1,0xffe3eaff);rect(c,9,93,43,96,1,0xff8ba0bf);
   c.restore();
   float x=204+88*phase;rect(c,204,131,300,134,1,0xff5c537d);rect(c,x,131,Math.min(300,x+12),134,1,0xffffb1dc);
  }
  // Fade the art behind the real foreground icon and text, not a static screenshot.
  p.setShader(new LinearGradient(90,0,223,0,new int[]{0x00051629,0x44051629,0x00051629},null,Shader.TileMode.CLAMP));c.drawRect(0,0,320,150,p);p.setShader(null);c.restore();
  p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(1.5f);p.setColor(edge);c.drawRoundRect(b.left+1,b.top+1,b.right-1,b.bottom-1,14,14,p);p.setStyle(Paint.Style.FILL);
 }
 @Override public void setAlpha(int a){} @Override public void setColorFilter(ColorFilter f){} @Override public int getOpacity(){return PixelFormat.TRANSLUCENT;}

 static final class Weather extends Drawable{
  int code=-1;boolean day=true;float phase;final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
  void set(int value,boolean daytime){code=value;day=daytime;invalidateSelf();}
  void dot(Canvas c,float x,float y,float r,int color){p.setStyle(Paint.Style.FILL);p.setColor(color);c.drawCircle(x,y,r,p);}
  void cloud(Canvas c,float x,float y,int color){dot(c,x+12,y+11,9,color);dot(c,x+23,y+6,13,color);dot(c,x+38,y+12,10,color);p.setColor(color);c.drawRoundRect(x+3,y+11,x+48,y+23,9,9,p);}
  @Override public void draw(Canvas c){Rect b=getBounds();if(b.width()<=0||b.height()<=0)return;c.save();c.translate(b.left,b.top);c.scale(b.width()/72f,b.height()/64f);
   if(code<0){cloud(c,10,19,0xff91a7bb);c.restore();return;}
   if(code<=2){
    if(day){dot(c,25,23,11,0xffffd34e);p.setColor(0xffffd34e);p.setStrokeWidth(2);p.setStrokeCap(Paint.Cap.ROUND);for(int i=0;i<8;i++){double a=i*Math.PI/4+phase*.3;c.drawLine(25+15*(float)Math.cos(a),23+15*(float)Math.sin(a),25+20*(float)Math.cos(a),23+20*(float)Math.sin(a),p);}}
    else {dot(c,24,23,14,0xffe7e9ff);dot(c,30,17,12,0xff122a42);}
   }
   if(code>=1){float drift=(float)Math.sin(phase*6.283)*3;cloud(c,14+drift,20,code>=51?0xffa9c2db:0xffe7f6ff);}
   if(code>=51){p.setStrokeWidth(2.5f);p.setStrokeCap(Paint.Cap.ROUND);p.setColor(code>=71&&code<=77?0xffefffff:0xff53c9ff);for(int i=0;i<4;i++){float x=22+i*9,y=43+(phase*12+i*3)%12;c.drawLine(x,y,x-3,y+5,p);}}
   if(code>=95){p.setColor(0xffffd552);Path z=new Path();z.moveTo(39,32);z.lineTo(29,45);z.lineTo(39,45);z.lineTo(34,59);z.lineTo(48,40);z.lineTo(39,40);z.close();c.drawPath(z,p);}
   if(code>=45&&code<=48){p.setColor(0xffb9d4e4);p.setStrokeWidth(3);for(int i=0;i<3;i++)c.drawLine(10,46+i*5,61,46+i*5,p);}
   c.restore();
  }
  @Override public void setAlpha(int a){} @Override public void setColorFilter(ColorFilter f){} @Override public int getOpacity(){return PixelFormat.TRANSLUCENT;}
 }
}
