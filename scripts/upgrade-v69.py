from pathlib import Path
import sys
root=Path(sys.argv[1])
p=root/'app/src/main/java/com/iptv4kpro/player/MainActivity.java'
s=p.read_text()
def change(a,b):
 global s
 assert s.count(a)==1,a[:160]
 s=s.replace(a,b,1)
# Local startup restore should not trigger a toast, even on repeated taps.
change('void syncBusy(){Toast.makeText(this,restoringCache?"Opening saved playlist…":"Playlist update running on dashboard",Toast.LENGTH_SHORT).show();}','void syncBusy(){if(!restoringCache)Toast.makeText(this,"Playlist update running on dashboard",Toast.LENGTH_SHORT).show();}')
change('if(restoringCache){pendingLibrary=sections[i];syncBusy();return;}','if(restoringCache){pendingDashboardAction=null;pendingLibrary=sections[i];return;}')
# The last requested action wins, including non-primary dashboard shortcuts.
change('t.setOnClickListener(v->{if(loading){syncBusy();return;}action.run();});return t;','t.setOnClickListener(v->{if(restoringCache){pendingLibrary=null;pendingDashboardAction=action;return;}if(loading){syncBusy();return;}action.run();});return t;')
change('void home(){if(loading){syncBusy();return;}','void home(){if(restoringCache){pendingDashboardAction=null;pendingLibrary=tab;return;}if(loading){syncBusy();return;}')
change('String pendingLibrary;','String pendingLibrary;Runnable pendingDashboardAction;')
change('void openPendingLibrary(){String wanted=pendingLibrary;pendingLibrary=null;if(wanted!=null&&dashboard&&!settingsPage&&!loading&&!channels.isEmpty()){tab=wanted;home();}}','void openPendingLibrary(){String wanted=pendingLibrary;Runnable action=pendingDashboardAction;pendingLibrary=null;pendingDashboardAction=null;if(!dashboard||settingsPage||loading||isFinishing()||isDestroyed())return;if(wanted!=null&&!channels.isEmpty()){tab=wanted;home();}else if(action!=null)action.run();}')
change('else{pendingLibrary=null;if(lowMemory)','else{pendingLibrary=null;pendingDashboardAction=null;if(lowMemory)')
change('syncAccount=null;pendingLibrary=null;if(e instanceof OutOfMemoryError)','syncAccount=null;pendingLibrary=null;pendingDashboardAction=null;if(e instanceof OutOfMemoryError)')
# Startup cache restore does not set network progress. Retain the existing
# 24h account-scoped automatic refresh budget and user-selected interval.
# Avoid an automatic refresh when a system clock moves backwards.
change('return last<=0||last>now||now-last>=86400000L;','return last<=0||(last<=now&&now-last>=86400000L);')
# Mark a real scheduled attempt as before; permit user-initiated updates.
# The due check waits until the dashboard has been idle for 60 seconds.
assert 'automationHandler.postDelayed(automationTick,60000)' in s
assert 'rememberSuccessfulRefresh(o,snapshot.times)' in s
p.write_text(s)
g=root/'app/build.gradle';t=g.read_text();assert "versionCode 68; versionName '68.0'" in t;g.write_text(t.replace("versionCode 68; versionName '68.0'","versionCode 69; versionName '69.0'"))
(root/'V69-NOTES.txt').write_text('Silent local startup cache restore, latest dashboard action queued during cache loading, no local-loading toast, retain actual network progress and daily refresh limit, guard clock rollback. V68 series enhancements retained. Cache disk loading is still necessary; no guarantee of instant cold-start on large playlists. Existing signed upgrade path retained. Device testing required.\n')
