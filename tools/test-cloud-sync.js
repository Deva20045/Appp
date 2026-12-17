/* PULSE Android cloud-sync UI/state tests using a simulated native bridge. */
const {PW_PATH,HTML,launchOptions}=require('./test-env');
const {chromium}=require(PW_PATH);
const assert=require('assert');

(async()=>{
  const b=await chromium.launch(launchOptions());
  const p=await b.newPage({viewport:{width:393,height:851},isMobile:true,hasTouch:true});
  const errors=[]; p.on('pageerror',e=>errors.push(e.message));
  await p.addInitScript(()=>{
    const hash=s=>{let h=2166136261;for(let i=0;i<s.length;i++){h^=s.charCodeAt(i);h=Math.imul(h,16777619);}return ('00000000'+(h>>>0).toString(16)).slice(-8);};
    window.PulseAndroid={
      signInGoogle(){window.__signInCalled=true;},
      signOutGoogle(){window.__signOutCalled=true;},
      loadCloudProgress(){window.__loadCalled=true;},
      saveCloudProgress(json,fingerprint,expected,force){window.__lastCloudWrite={json,fingerprint,expected,force};},
      progressFingerprint(json){return hash(json);},
      setTheme(){},vibrate(){},exportProgress(){},pickProgressFile(){}
    };
  });
  await p.goto(HTML); await p.waitForTimeout(400);
  await p.click('[data-gear]'); await p.waitForTimeout(100);
  assert(await p.isVisible('[data-google-signin]'),'Android account sign-in controls render');
  await p.click('[data-google-signin]');
  assert(await p.evaluate(()=>!!window.__signInCalled),'sign-in button calls native bridge');

  await p.evaluate(()=>window.PulseNativeAuthChanged(JSON.stringify({uid:'test-user',email:'test@example.com',displayName:'Test'})));
  assert(await p.evaluate(()=>!!window.__loadCalled),'auth event asks native bridge for cloud state');
  await p.evaluate(()=>window.PulseNativeCloudLoaded('','','test-user'));
  await p.waitForFunction(()=>!!window.__lastCloudWrite);
  const initial=await p.evaluate(()=>JSON.parse(window.__lastCloudWrite.json));
  assert.equal(initial.xp,0,'first sign-in uploads the existing local snapshot when cloud is empty');
  await p.evaluate(()=>window.PulseNativeCloudSyncComplete(window.__lastCloudWrite.fingerprint,'test-user'));
  assert((await p.textContent('.cloud-status')).includes('synced'),'successful sync status is shown');
  console.log('PASS Android-only sign-in controls and first-device upload');
  await p.evaluate(()=>{
    window.__loadCalled=false;
    window.dispatchEvent(new Event('online'));
  });
  assert(await p.evaluate(()=>window.__loadCalled),'reconnect reads cloud even without a local edit');
  await p.evaluate(()=>{
    const {json,fingerprint}=window.__lastCloudWrite;
    window.PulseNativeCloudLoaded(json,fingerprint,'test-user');
  });
  await p.click('[data-close-sheet]');
  await p.evaluate(()=>{
    window.__loadCalled=false;
    const target=document.getElementById('top');
    const start=new Event('touchstart',{bubbles:true});
    Object.defineProperty(start,'touches',{value:[{clientX:50,clientY:25}]});
    target.dispatchEvent(start);
    const end=new Event('touchend',{bubbles:true});
    Object.defineProperty(end,'changedTouches',{value:[{clientX:55,clientY:140}]});
    target.dispatchEvent(end);
  });
  assert(await p.evaluate(()=>window.__loadCalled),'pulling down at the top requests cloud refresh');
  console.log('PASS reconnect and pull-down refresh');
  await b.close();

  const b2=await chromium.launch(launchOptions());
  const p2=await b2.newPage({viewport:{width:393,height:851},isMobile:true,hasTouch:true});
  p2.on('pageerror',e=>errors.push(e.message));
  await p2.addInitScript(()=>{
    const hash=s=>{let h=2166136261;for(let i=0;i<s.length;i++){h^=s.charCodeAt(i);h=Math.imul(h,16777619);}return ('00000000'+(h>>>0).toString(16)).slice(-8);};
    window.PulseAndroid={signInGoogle(){},signOutGoogle(){},loadCloudProgress(){},
      saveCloudProgress(json,fingerprint,expected,force){window.__lastCloudWrite={json,fingerprint,expected,force};},
      progressFingerprint(json){return hash(json);},setTheme(){},vibrate(){},exportProgress(){},pickProgressFile(){}};
  });
  await p2.goto(HTML); await p2.waitForTimeout(400);
  await p2.click('[data-gear]');
  await p2.evaluate(()=>{const s=window.__pulse.S; s.xp=17; s.done={phone:{r:3,t:3}, shared:{r:4,t:5}}; s.cardsDone={phone:{ts:1}};});
  const remote=await p2.evaluate(()=>{const s=JSON.parse(JSON.stringify(window.__pulse.S));s.xp=42;s.done={tablet:{r:2,t:2},shared:{r:1,t:5}};s.cardsDone={tablet:{ts:2}};return JSON.stringify(s);});
  const fp=await p2.evaluate(s=>window.PulseAndroid.progressFingerprint(s),remote);
  await p2.evaluate(()=>window.PulseNativeAuthChanged(JSON.stringify({uid:'conflict-user',email:'test@example.com'})));
  await p2.evaluate(({remote})=>window.PulseNativeCloudLoaded(remote,'incorrect-fingerprint','conflict-user'),{remote});
  assert((await p2.textContent('.cloud-status')).includes('could not be verified'),'mismatched cloud fingerprint is rejected');
  assert.equal(await p2.locator('[data-cloud-use]').count(),0,'invalid cloud copy cannot be selected for restore');
  await p2.evaluate(({remote,fp})=>window.PulseNativeCloudLoaded(remote,fp,'conflict-user'),{remote,fp});
  assert(await p2.isVisible('[data-cloud-use]'),'conflicting local/cloud state asks before replacement');
  assert(await p2.isVisible('[data-cloud-keep]'),'conflict offers to keep this device');
  await p2.click('[data-cloud-use]');
  assert.equal(await p2.evaluate(()=>window.__pulse.S.xp),42,'choosing cloud restores its progress');
  const merged=await p2.evaluate(()=>window.__lastCloudWrite);
  assert.equal(merged.expected,fp,'merge uses the verified cloud snapshot as its write precondition');
  assert.equal(merged.force,false,'merge cannot overwrite a concurrent write');
  const state=JSON.parse(merged.json);
  assert.deepEqual(Object.keys(state.done).sort(),['phone','shared','tablet']);
  assert.equal(state.done.shared.r,4,'better completion score survives');
  assert.deepEqual(Object.keys(state.cardsDone).sort(),['phone','tablet']);
  await p2.evaluate(({remote,fp})=>{
    // Simulate a device that was already fully synced when another device
    // replaced the cloud snapshot with an older copy missing its completions.
    const uid='conflict-user';
    window.PulseNativeCloudSyncComplete(window.PulseAndroid.progressFingerprint(JSON.stringify(window.__pulse.S)),uid);
    window.PulseNativeCloudLoaded(remote,fp,uid);
  },{remote,fp});
  assert(await p2.evaluate(()=>!!window.__pulse.S.done.phone),'automatic cloud restore keeps local completion');
  assert.equal(await p2.evaluate(()=>window.__lastCloudWrite.expected),fp);
  await p2.evaluate(({remote,fp})=>{
    window.__pulse.S.xp=73;
    window.__pulse.S.done={phone:{r:3,t:3}};
    window.PulseNativeCloudConflict(remote,fp,'conflict-user');
  },{remote,fp});
  await p2.click('[data-cloud-keep]');
  const kept=await p2.evaluate(()=>window.__lastCloudWrite);
  assert.equal(JSON.parse(kept.json).xp,73,'keep-device choice keeps other local data');
  assert(JSON.parse(kept.json).done.tablet,'keep-device choice also retains cloud completions');
  assert.equal(kept.expected,fp);
  assert.equal(kept.force,false);
  await p2.evaluate(({remote,fp})=>{
    window.__pulse.S.xp=99;
    window.PulseNativeAuthChanged('null');
    window.PulseNativeAuthChanged(JSON.stringify({uid:'other-user'}));
    window.PulseNativeCloudLoaded(remote,fp,'conflict-user');
  },{remote,fp});
  assert.equal(await p2.evaluate(()=>window.__pulse.S.xp),99,'late cloud callback from a signed-out account is ignored');

  const p3=await b2.newPage(); p3.on('pageerror',e=>errors.push(e.message));
  await p3.goto(HTML); await p3.waitForTimeout(300); await p3.click('[data-gear]');
  assert.equal(await p3.locator('[data-google-signin]').count(),0,'browser/web version does not expose account login');
  const revision=await p3.evaluate(()=>{
    const {S,revisionBatch,srsRate,SUBJECTS}=window.__pulse;
    const id=SUBJECTS[0].id, now=Date.now();
    for(let i=0;i<40;i++) S.srs[id+'#'+i]=[0,now-100000+i];
    const first=revisionBatch();
    for(const key of first) srsRate(key,'good');
    const second=revisionBatch(id);
    for(const key of second) srsRate(key,'good');
    return {first,second,after:revisionBatch(),scheduled:Object.keys(S.srs).length};
  });
  assert.equal(revision.first.length,10);
  assert(revision.first[0].endsWith('#0'),'oldest due question goes first');
  assert.equal(revision.second.length,10);
  assert(revision.second[0].endsWith('#10'),'the next batch advances past reviewed questions');
  assert.equal(revision.after.length,0,'daily target stops the standard queue after 20 unique reviews');
  assert.equal(revision.scheduled,40,'waiting questions stay scheduled');
  console.log('PASS spaced revision batches and shared daily target');
  assert.deepEqual(errors,[],'no browser-side errors');
  console.log('PASS cloud restore and both conflict choices preserve completions; stale account callbacks are ignored');
  await b2.close();
})().catch(e=>{console.error('FAIL',e);process.exit(1);});
