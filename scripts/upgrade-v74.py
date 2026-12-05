from pathlib import Path
import sys
root=Path(sys.argv[1])
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
old='void returnFromPlayer(){if(movieDetail!=null){returnToMovieCategory();return;}'
new='void returnFromPlayer(){if(movieDetail!=null){returnToMovieDetails();return;}'
assert s.count(old)==1
s=s.replace(old,new,1)
old=' void returnToMovieCategory(){'
assert s.count(old)==1
s=s.replace(old,''' void returnToMovieDetails(){
  if(movieDetail==null)return;
  // Release saves the current playback position before clearing the player.
  release();playing=false;expanded=false;settingsPage=false;
  // Retain the movie metadata and original library navigation snapshot.
  // The existing details builder updates its Play/Resume label from saved progress.
  showMovieDetails();
 }
 void returnToMovieCategory(){''',1)
# Keep movie metadata and library position until leaving the details screen.
assert 'else if(movieDetail!=null)returnToMovieCategory();' in s
assert 'int index=movieReturnIndex;clearMovieNavigation();settingsPage=false;catalogRestorePosition=index;buildLibrary();' in s
assert 'if(movieDetail!=null)showMovieDetails();else if(seriesDetail!=null)showSeries();else buildLibrary();' in s
p.write_text(s)
g=root/'app/build.gradle'
t=g.read_text()
assert "versionCode 73; versionName '73.0'" in t
g.write_text(t.replace("versionCode 73; versionName '73.0'","versionCode 74; versionName '74.0'"))
(root/'V74-NOTES.txt').write_text('Movie navigation: category -> movie details -> player -> same movie details -> original category. Playback release saves resume position; movie metadata and original category, query, sorting, grid mode and scroll/focus restoration state survive player exit. Existing TV first-Back HUD hide behavior retained. Physical mobile/TV testing required.\n')
