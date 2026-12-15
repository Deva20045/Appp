/* Regression: completed-unit continuation, saved positions, immediate edits, automatic cloud sync. */
const {PW_PATH,HTML,launchOptions}=require('./test-env');
const {chromium}=require(PW_PATH);
const assert=require('assert');

function bridge(){
  const hash=s=>{let h=2166136261;for(let i=0;i<s.length;i++){h^=s.charCodeAt(i);h=Math.imul(h,16777619);}return ('00000000'+(h>>>0).toString(16)).slice(-8);};
  window.__cloud={loads:0,writes:[],remote:null,fp:''};
  window.PulseAndroid={
    getAuthStateJson(){return JSON.stringify({uid:'continuity-user',email:'study@example.test'});},
    signInGoogle(){},signOutGoogle(){},setTheme(){},vibrate(){},exportProgress(){},pickProgressFile(){},
    progressFingerprint:hash,
    loadCloudProgress(){window.__cloud.loads++;},
    saveCloudProgress(json,fingerprint,expected,force){window.__cloud.writes.push({json,fingerprint,expected,force});}
  };
}
async function page(browser, withBridge=false){
  const p=await browser.newPage({viewport:{width:393,height:851},isMobile:true,hasTouch:true});
  if(withBridge) await p.addInitScript(bridge);
  p.on('dialog',d=>d.accept());
  await p.goto(HTML); await p.waitForFunction(()=>window.__pulse);
  return p;
}
async function reset(p){ await p.evaluate(()=>localStorage.clear()); await p.reload(); await p.waitForFunction(()=>window.__pulse); }
async function sendRemote(p,remote){
  return p.evaluate(remote=>{
    const json=typeof remote==='string'?remote:JSON.stringify(remote), fp=window.PulseAndroid.progressFingerprint(json);
    window.__cloud.remote=json; window.__cloud.fp=fp; window.PulseNativeCloudLoaded(json,fp,'continuity-user');
    return fp;
  },remote);
}
async function completeWrite(p,index){
  return p.evaluate(index=>{
    const w=window.__cloud.writes[index]; window.__cloud.remote=w.json; window.__cloud.fp=w.fingerprint;
    window.PulseNativeCloudSyncComplete(w.fingerprint,'continuity-user');
  },index);
}

(async()=>{
  const b=await chromium.launch(launchOptions());
  const errors=[];
  try{
    const p=await page(b); p.on('pageerror',e=>errors.push(e.message));
    await reset(p);
    const surgery=await p.evaluate(()=>{
      const P=window.__pulse,s=P.SUBJECTS.find(s=>s.id==='surg');
      const i=s.d.u.findIndex(u=>u[2]==='Peptic Ulcer: Bleeding'), n=s.d.u.findIndex(u=>u[2]==='Peptic Ulcer: Perforation');
      P.startUnit(s,i,false); return {i,n,c:s.d.u[i][0],count:s.d.u[i][6]};
    });
    assert.equal(surgery.n,surgery.i+1);
    for(let i=0;i<surgery.count;i++){
      await p.click('#skipQ'); await p.click('#nextQ');
    }
    assert.equal(await p.evaluate(()=>!!window.__pulse.S.active),false);
    await p.evaluate(()=>window.__pulse.setTab('subjects'));
    assert((await p.textContent('[data-continue]')).includes('Peptic Ulcer: Perforation'));
    assert(!(await p.textContent('[data-continue]')).includes('Bleeding'));
    assert(!(await p.textContent('[data-continue]')).includes('questions left'));
    await p.reload(); await p.waitForFunction(()=>window.__pulse);
    assert((await p.textContent('[data-continue]')).includes('Peptic Ulcer: Perforation'),'old completion still advances after reload');
    await p.click('[data-continue]');
    assert.equal(await p.evaluate(()=>window.__pulse.nav.at(-1).i),surgery.n);
    await p.evaluate(c=>{const P=window.__pulse;P.nav=[{v:'home'},{v:'chapters',s:'surg'},{v:'chapter',s:'surg',c}];P.render();},surgery.c);
    assert(await p.locator('[data-unit="'+surgery.i+'"]').evaluate(el=>el.classList.contains('done')));
    assert(await p.locator('[data-unit="'+surgery.n+'"]').evaluate(el=>el.classList.contains('current')),'chapter highlights the next unit despite holes elsewhere');
    console.log('PASS completed Surgery unit advances on Home, reload and chapter path');

    await reset(p);
    const fill=await p.evaluate(()=>{
      const P=window.__pulse,s=P.SUBJECTS.find(s=>s.id==='pharm');
      const qi=s.d.q.findIndex(q=>P.richKind(q)==='fill'); P.startDrill(s,0,'drill',[s.id+'#'+qi]); return qi;
    });
    await p.fill('#fillBox','persistent draft'); await p.reload(); await p.waitForFunction(()=>window.__pulse);
    assert.equal(await p.inputValue('#fillBox'),'persistent draft');
    const match=await p.evaluate(()=>{
      const P=window.__pulse,s=P.SUBJECTS.find(s=>s.id==='pharm');
      const qi=s.d.q.findIndex(q=>P.richKind(q)==='match'); P.startDrill(s,0,'drill',[s.id+'#'+qi]); return qi;
    });
    await p.click('[data-mchip]'); const selected=await p.evaluate(()=>window.__pulse.run.match.slice());
    await p.reload(); await p.waitForFunction(()=>window.__pulse);
    assert.deepEqual(await p.evaluate(()=>window.__pulse.run.match),selected,'matching selection survives reload');
    await p.evaluate(()=>{const P=window.__pulse;P.startCards(['peds#0','peds#1'],'Saved cards',false);});
    await p.click('#cardFlip'); await p.reload(); await p.waitForFunction(()=>window.__pulse);
    assert(await p.locator('#fcard').evaluate(el=>el.classList.contains('flipped')),'flashcard reveal survives reload');
    await p.evaluate(()=>window.__pulse.setTab('subjects'));
    assert(await p.isVisible('[data-resume-cards]')); assert(await p.isVisible('[data-resume-quiz]'));
    await p.click('[data-resume-quiz]'); await p.reload(); await p.waitForFunction(()=>window.__pulse);
    assert(await p.isVisible('.qtext'),'explicitly selected quiz becomes preferred on reload');
    console.log('PASS fill drafts, matching selections, card flips and latest-session preference');

    await reset(p);
    const edit=await p.evaluate(()=>{
      const P=window.__pulse,s=P.SUBJECTS.find(s=>s.id==='peds'),q=s.d.q[4107];
      P.startDrill(s,0,'drill',['peds#4107']); return {correct:q[2],stem:q[0],chosen:0,other:q[2]===0?1:0};
    });
    await p.click('[data-opt="0"]');
    const recorded=await p.evaluate(()=>({ok:window.__pulse.run.log[0].ok,correct:window.__pulse.run.correct,snapshot:window.__pulse.run.log[0].question[0]}));
    await p.click('[data-edit-question]'); await p.fill('#editStem','CONTINUITY edited stem');
    await p.fill('[data-edit-option="0"]','CONTINUITY edited option'); await p.fill('#editExplanation','CONTINUITY edited explanation');
    await p.check('input[name="editCorrect"][value="'+edit.other+'"]'); await p.click('[data-edit-save]');
    assert((await p.textContent('.qtext')).includes('CONTINUITY edited stem'));
    assert((await p.textContent('[data-opt="0"]')).includes('CONTINUITY edited option'));
    assert((await p.textContent('.exp')).includes('CONTINUITY edited explanation'));
    assert.equal(await p.locator('.opt.right').getAttribute('data-opt'),String(edit.other));
    assert.deepEqual(await p.evaluate(()=>({ok:window.__pulse.run.log[0].ok,correct:window.__pulse.run.correct,snapshot:window.__pulse.run.log[0].question[0]})),recorded);
    await p.reload(); await p.waitForFunction(()=>window.__pulse);
    assert((await p.textContent('.qtext')).includes('CONTINUITY edited stem'),'answered question stays edited after reload');
    await p.click('#nextQ'); await p.click('[data-rev="0"]');
    assert((await p.textContent('.rev')).includes('CONTINUITY edited stem'));
    await p.click('[data-edit-question]'); await p.fill('#editStem','CONTINUITY results edit'); await p.click('[data-edit-save]');
    assert((await p.textContent('.rev')).includes('CONTINUITY results edit'));
    assert(await p.locator('.rev').evaluate(el=>el.classList.contains('open')),'result stays open after edit');
    await p.click('[data-edit-question]'); await p.click('[data-edit-original]');
    assert((await p.textContent('.rev')).includes(edit.stem.slice(0,45)));
    assert.deepEqual(await p.evaluate(()=>({ok:window.__pulse.run.log[0].ok,correct:window.__pulse.run.correct,snapshot:window.__pulse.run.log[0].question[0]})),recorded,'restoring does not rewrite the attempt');
    console.log('PASS immediate quiz/results edits, reload and unchanged historical scores');

    const c=await page(b,true); c.on('pageerror',e=>errors.push(e.message));
    await c.click('[data-gear]'); await c.waitForFunction(()=>window.__cloud.loads===1);
    await c.evaluate(()=>window.PulseNativeCloudLoaded('','','continuity-user'));
    await c.waitForFunction(()=>window.__cloud.writes.length===1);
    await completeWrite(c,0);
    assert((await c.textContent('.cloud-status')).includes('synced'));
    await c.evaluate(()=>window.__pulse.setPref('goal',100));
    await c.waitForFunction(()=>window.__cloud.writes.length===2);
    const second=await c.evaluate(()=>window.__cloud.writes[1]);
    assert.equal(second.expected,await c.evaluate(()=>window.__cloud.writes[0].fingerprint));
    assert.equal(second.force,false); assert.equal(JSON.parse(second.json).prefs.goal,100);
    await completeWrite(c,1);
    const remote=await c.evaluate(()=>{const s=JSON.parse(window.__cloud.remote);s.xp=321;s.edits['peds#4107']=JSON.parse(JSON.stringify(window.__pulse.SUBJECTS.find(x=>x.id==='peds').d.q[4107]));s.edits['peds#4107'][0]='CLOUD edited stem';return s;});
    await sendRemote(c,remote);
    assert.equal(await c.evaluate(()=>window.__pulse.S.xp),321,'remote-only change applies automatically');
    assert.equal(await c.evaluate(()=>window.__pulse.S.edits['peds#4107'][0]),'CLOUD edited stem');
    const loads=await c.evaluate(()=>window.__cloud.loads);
    await c.evaluate(()=>window.dispatchEvent(new Event('online')));
    assert.equal(await c.evaluate(()=>window.__cloud.loads),loads+1,'reconnect refreshes cloud');
    await c.evaluate(()=>window.PulseNativeCloudError('network','continuity-user'));
    assert((await c.textContent('.cloud-status')).includes('retry automatically'));
    await c.waitForFunction(n=>window.__cloud.loads>n,loads+1,{timeout:8500});
    await sendRemote(c,remote);
    assert((await c.textContent('.cloud-status')).includes('matches'));
    await c.evaluate(()=>window.__pulse.setPref('goal',200));
    await c.waitForFunction(()=>window.__cloud.writes.length===3);
    await c.evaluate(()=>window.__pulse.setPref('goal',25));
    await completeWrite(c,2);
    await c.waitForFunction(()=>window.__cloud.writes.length===4);
    assert.equal(await c.evaluate(()=>JSON.parse(window.__cloud.writes[3].json).prefs.goal),25,'newer local edit is uploaded after an older write completes');
    await completeWrite(c,3);
    assert((await c.textContent('.cloud-status')).includes('synced'));
    await c.waitForTimeout(2600);
    const resumedLoads=await c.evaluate(()=>window.__cloud.loads);
    await c.evaluate(()=>window.PulseNativeAppResumed());
    assert.equal(await c.evaluate(()=>window.__cloud.loads),resumedLoads+1,'native foreground event refreshes cloud');
    await sendRemote(c,await c.evaluate(()=>JSON.parse(window.__cloud.remote)));
    await c.evaluate(()=>{const P=window.__pulse;P.setTab('subjects');P.startDrill(null,0,'drill',['peds#0','peds#1']);});
    await c.waitForFunction(()=>window.__cloud.writes.length===5);
    await completeWrite(c,4);
    await c.evaluate(()=>window.__pulse.setTab('subjects'));
    const advanced=await c.evaluate(()=>{const s=JSON.parse(window.__cloud.remote);s.active.idx=1;s.active.answered=1;s.active.log[0]={chosen:0,ok:true,question:window.__pulse.SUBJECTS.find(x=>x.id==='peds').d.q[0]};return s;});
    await sendRemote(c,advanced);
    assert((await c.textContent('.qmeta')).includes('Question 2 of 2'),'remote continuation resumes at the newer position');
    console.log('PASS automatic writes, remote edits, reconnect, retry, foreground and cross-device continuation');
    assert.deepEqual(errors,[]); console.log('ALL PASS');
  }finally{ await b.close(); }
})().catch(e=>{console.error('FAIL',e);process.exit(1);});
