from pathlib import Path
import sys,re
root=Path(sys.argv[1])
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
def change(a,b):
    global s
    assert s.count(a)==1,a[:160]
    s=s.replace(a,b,1)
def method(name,body):
    global s
    s,n=re.subn(r'(?m)^ void '+name+r'\([^\n]*\n',lambda m:body+'\n',s)
    assert n==1,name

# Keep the main dashboard flat, except for the three requested content cards.
change('flatIcon(open);ImageView graphic=', 'flatIcon(open);open.setBackground(new NeonFilm(c1[i],c2[i],edges[i],i,false));ImageView graphic=')
change('open.setOnClickListener(v->{if(loading){syncBusy();return;}tab=sections[i];home();});', '''open.setOnFocusChangeListener((v,focused)->paintFocusColor(v,focused?cardFocusAccent(i):Color.WHITE,focused));open.post(()->{if(open.isAttachedToWindow())paintFocusColor(open,open.hasFocus()?cardFocusAccent(i):Color.WHITE,open.hasFocus());});open.setOnClickListener(v->{if(loading){syncBusy();return;}tab=sections[i];home();});''')
# Keep all other dashboard controls and player controls background-free.
# Bright accents are intentionally different from the primary blue/cyan palette.
change('int focusAccent(){return themeColor(0xff00f7ff);}', '''int focusAccent(){return new int[]{0xffd5ff43,0xfff5ff6b,0xff7bffff,0xff6dffcd,0xff79ffff,0xffffe35b}[themeIndex()];}
 int cardFocusAccent(int i){return new int[]{0xffaaff3f,0xffffdf46,0xffff83f5}[Math.max(0,Math.min(2,i))];}''')
method('focusColors',''' void focusColors(View v,boolean focused){paintFocusColor(v,focused?focusAccent():Color.WHITE,focused);}
 void paintFocusColor(View v,int color,boolean focused){v.setAlpha(1f);v.setScaleX(1f);v.setScaleY(1f);if(v instanceof TextView){TextView t=(TextView)v;t.setTextColor(color);t.setShadowLayer(dp(focused?4:2),0,focused?0:1,focused?color:Color.BLACK);for(android.graphics.drawable.Drawable d:t.getCompoundDrawables())if(d!=null)d.mutate().setTint(color);}if(v instanceof ImageView)((ImageView)v).setColorFilter(color);if(v instanceof android.view.ViewGroup){android.view.ViewGroup g=(android.view.ViewGroup)v;for(int i=0;i<g.getChildCount();i++)paintFocusColor(g.getChildAt(i),color,focused);}}''')
method('tvRowColors',''' void tvRowColors(View row,boolean focus){if(row instanceof TextView){TextView t=(TextView)row;t.setTextColor(focus?focusAccent():Color.WHITE);t.setShadowLayer(dp(focus?4:1),0,0,focus?focusAccent():Color.BLACK);}else if(row instanceof android.view.ViewGroup){android.view.ViewGroup g=(android.view.ViewGroup)row;for(int i=0;i<g.getChildCount();i++)tvRowColors(g.getChildAt(i),focus);}}''')

# Fit the entire TV preview inside an independently measured 16:9 frame.
# The video is never stretched or cropped to fit the preview; non-16:9 video
# is letterboxed as necessary. Full screen resize preferences remain independent.
helpers=r'''
 static final class TvPreviewSlot extends android.view.ViewGroup {
  final int inset;
  TvPreviewSlot(Context c,int margin){super(c);inset=margin;setClipChildren(true);setClipToPadding(true);}
  @Override protected void onMeasure(int ws,int hs){
   int w=View.MeasureSpec.getSize(ws),h=View.MeasureSpec.getSize(hs);setMeasuredDimension(w,h);
   if(getChildCount()==0)return;
   int aw=Math.max(0,w-2*inset),ah=Math.max(0,h-2*inset);
   int fw=Math.min(aw,(int)(ah*16L/9L));int fh=Math.min(ah,(int)(fw*9L/16L));
   getChildAt(0).measure(View.MeasureSpec.makeMeasureSpec(fw,View.MeasureSpec.EXACTLY),View.MeasureSpec.makeMeasureSpec(fh,View.MeasureSpec.EXACTLY));
  }
  @Override protected void onLayout(boolean changed,int l,int t,int r,int b){
   if(getChildCount()==0)return;View v=getChildAt(0);int x=(getWidth()-v.getMeasuredWidth())/2,y=(getHeight()-v.getMeasuredHeight())/2;v.layout(x,y,x+v.getMeasuredWidth(),y+v.getMeasuredHeight());
  }
 }
 GradientDrawable previewFrame(boolean focused){GradientDrawable d=new GradientDrawable();d.setColor(0xff02070d);d.setCornerRadius(0);d.setStroke(dp(focused?3:1),focused?focusAccent():themeColor(0xff28799d));return d;}
'''
change(' void tvLibrary(){',helpers+'\n void tvLibrary(){')
# V58/59 may have wrapped original palette constants in themeColor().
s,n=re.subn(r'previewHost=column\(\);previewHost\.setBackground\(tvBorder\([^;]+\)\);right\.addView\(previewHost,new LinearLayout\.LayoutParams\(-1,0,54\)\);',
'''previewHost=column();previewHost.setBackgroundColor(Color.TRANSPARENT);right.addView(previewHost,new LinearLayout.LayoutParams(-1,0,54));TvPreviewSlot slot=new TvPreviewSlot(this,dp(2));previewHost.addView(slot,new LinearLayout.LayoutParams(-1,0,1));FrameLayout videoFrame=new FrameLayout(this);videoFrame.setPadding(dp(3),dp(3),dp(3),dp(3));videoFrame.setClipChildren(true);videoFrame.setClipToPadding(true);videoFrame.setBackground(previewFrame(false));slot.addView(videoFrame,new android.view.ViewGroup.LayoutParams(-1,-1));''',s)
assert n==1,'preview host'
change('preview=new PlayerView(this);preview.setId(View.generateViewId());preview.setUseController(false);', '''preview=new PlayerView(this);preview.setId(View.generateViewId());preview.setUseController(false);preview.setResizeMode(androidx.media3.ui.AspectRatioFrameLayout.RESIZE_MODE_FIT);preview.setBackgroundColor(Color.BLACK);preview.setShutterBackgroundColor(Color.BLACK);''')
s,n=re.subn(r'preview\.setOnFocusChangeListener\(\(v,f\)->previewHost\.setBackground\(tvBorder\([^;]+?\)\)\);','preview.setOnFocusChangeListener((v,f)->videoFrame.setBackground(previewFrame(f)));',s)
assert n==1,'preview focus'
change('previewHost.addView(preview,new LinearLayout.LayoutParams(-1,0,1));','videoFrame.addView(preview,new FrameLayout.LayoutParams(-1,-1));')
change('previewTitle.setMaxLines(2);previewHost.addView(previewTitle,new LinearLayout.LayoutParams(-1,-2));','previewTitle.setMaxLines(2);previewTitle.setGravity(Gravity.CENTER_VERTICAL);previewTitle.setPadding(dp(4),dp(2),dp(4),dp(2));previewHost.addView(previewTitle,new LinearLayout.LayoutParams(-1,-2));')
p.write_text(s)
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 62; versionName '62.0'" in t;g.write_text(t.replace("versionCode 62; versionName '62.0'","versionCode 63; versionName '63.0'"))
(root/'V63-NOTES.txt').write_text('TV preview bounded 16:9 frame with inset and FIT video resize; channel title outside video border. Bright theme-aware neon focus text/icons; Live TV lime, Movies yellow, Series pink selected symbols. Fixed decorative rectangular backgrounds only on the three dashboard content cards. Other dashboard and player actions remain flat. V62 crash diagnostics, daily refresh and signing retained. Physical TV testing required.\n')
