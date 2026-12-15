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
  await p2.evaluate(()=>{window.__pulse.S.xp=17;});
  const remote=await p2.evaluate(()=>{const s=JSON.parse(JSON.stringify(window.__pulse.S));s.xp=42;return JSON.stringify(s);});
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
  assert.deepEqual(errors,[],'no browser-side errors');
  console.log('PASS conflict choice, cloud restore, and Android-only account UI');
  await b2.close();
})().catch(e=>{console.error('FAIL',e);process.exit(1);});
