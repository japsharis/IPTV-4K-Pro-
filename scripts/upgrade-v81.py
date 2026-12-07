from pathlib import Path
import sys
root=Path(sys.argv[1]);p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
def change(a,b):
 global s
 assert s.count(a)==1,a[:150]
 s=s.replace(a,b,1)
# Real playback of a prepared dubbed version. Do not label an unprocessed
# movie as AI-dubbed, automatically upload IPTV URLs, or expose an API key.
change('"Default programme audio language","Audio enhancement"};','"Default programme audio language","Audio enhancement","AI Dubbing (prepared video)"};')
change('()->preferredLanguageMenu(),()->audioEnhancementMenu()};','()->preferredLanguageMenu(),()->audioEnhancementMenu(),()->aiDubbingMenuV81()};')
change('panel.addView(button("Default programme audio language",()->preferredLanguageMenu()));','panel.addView(button("Default programme audio language",()->preferredLanguageMenu()));panel.addView(button("AI Dubbing (prepared video)",()->aiDubbingMenuV81()));')
helpers=r'''
 void aiDubbingMenuV81(){
  LinearLayout panel=column();panel.setPadding(dp(12),dp(6),dp(12),dp(6));
  panel.addView(text("AI dubbing beta · prepared video",18));
  panel.addView(text("Use an authorized video already processed by an AI dubbing service. The dub can retain each speaker's voice style, casual dialogue and background soundtrack. This player does not generate a live dub yet.",13));
  EditText title=new EditText(this);title.setSingleLine(true);title.setHint("Dubbed movie title");if(fullChannel!=null&&playing)title.setText(fullChannel.name+" · AI Dub");panel.addView(title);
  EditText url=new EditText(this);url.setSingleLine(true);url.setInputType(android.text.InputType.TYPE_CLASS_TEXT|android.text.InputType.TYPE_TEXT_VARIATION_URI);url.setHint("HTTPS URL of completed dubbed video");panel.addView(url);
  CheckBox rights=new CheckBox(this);rights.setText("I have permission to play this dubbed version");panel.addView(rights);
  final AlertDialog dialog=new AlertDialog.Builder(this).setTitle("JAPZ AI Dubbing").setView(panel).setPositiveButton("Play dubbed video",null).setNegativeButton("Cancel",null).create();
  dialog.setOnShowListener(d->dialog.getButton(-1).setOnClickListener(v->{
   if(!rights.isChecked()){rights.setError("Confirm permission");return;}
   String link=url.getText().toString().trim();try{java.net.URI uri=new java.net.URI(link);if(!"https".equalsIgnoreCase(uri.getScheme())||uri.getHost()==null||uri.getUserInfo()!=null)throw new IllegalArgumentException();}catch(Exception e){url.setError("Enter a valid HTTPS media URL");return;}
   String name=title.getText().toString().trim();if(name.isEmpty())name="AI dubbed video";
   Channel dubbed=new Channel(name,link,"AI Dubbing","Movies","");dialog.dismiss();if(trackDrawer!=null)closeTracks();play(dubbed);
  }));dialog.show();
 }
'''
change(' String installedVersionLabel(){',helpers+'\n String installedVersionLabel(){')
p.write_text(s)
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 80; versionName '80.0'" in t;g.write_text(t.replace("versionCode 80; versionName '80.0'","versionCode 81; versionName '81.0'"))
(root/'V81-NOTES.txt').write_text('AI Dubbing beta: play an authorized, already-prepared dubbed video using its HTTPS media URL from Settings or player settings. Server-side Sarvam submission tool separately in repository ai-dubbing/; voice cloning, speaker auto-detection, modern-colloquial or alternative register, mixed audio/video exports. No live inference engine, no automatic media uploads, no embedded API credentials. Requires provider account and processing before playback; original features and signing retained. Device and provider testing required.\n')
