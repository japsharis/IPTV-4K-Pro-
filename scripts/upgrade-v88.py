from pathlib import Path
import sys

root=Path(sys.argv[1])
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
# Set off before media preparation on every new movie or episode. Do not
# disable the track renderer permanently; the existing track picker can
# re-enable it or select an individual subtitle language for this playback.
old='view.setPlayer(player);final ExoPlayer tunedPlayer=player;boolean live="Live TV".equals(c.type);'
new='if("Movies".equals(c.type)||"Series".equals(c.type)){player.setTrackSelectionParameters(player.getTrackSelectionParameters().buildUpon().clearOverridesOfType(C.TRACK_TYPE_TEXT).setTrackTypeDisabled(C.TRACK_TYPE_TEXT,true).build());}view.setPlayer(player);final ExoPlayer tunedPlayer=player;boolean live="Live TV".equals(c.type);'
assert s.count(old)==1
s=s.replace(old,new,1)
# Label subtitle disable clearly; manual Automatic or individual track
# selection already calls setTrackTypeDisabled(type,false).
old='off.setText("Disable");off.setTextColor(-1);'
new='off.setText(type==C.TRACK_TYPE_TEXT?"Off":"Disable");off.setTextColor(-1);'
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
g=root/'app/build.gradle'
t=g.read_text()
assert "versionCode 87; versionName '87.0'" in t
g.write_text(t.replace("versionCode 87; versionName '87.0'","versionCode 88; versionName '88.0'"))
(root/'V88-NOTES.txt').write_text('Movies and Series start with selectable subtitle tracks disabled, including auto-next episodes and resumed playback. Manually select a subtitle track or Automatic to enable for the current video. Embedded/burned-in subtitles cannot be switched off. Live TV and audio selections remain unchanged.\n')
