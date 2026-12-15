/* Option randomisation, recall practice, flashcard completion/progression/resume. */
const {PW_PATH,HTML,launchOptions}=require('./test-env');
const {chromium}=require(PW_PATH);
const assert=require('assert');
(async()=>{
  const b=await chromium.launch(launchOptions());
  try{
    const p=await b.newPage({viewport:{width:393,height:851},isMobile:true,hasTouch:true});
    const errors=[]; p.on('pageerror',e=>errors.push(e.message));
    p.on('dialog',d=>d.accept());
    await p.goto(HTML); await p.waitForFunction(()=>window.__pulse);
    await p.evaluate(()=>{localStorage.clear();}); await p.reload();
    // Deterministic Fisher-Yates: all-zero RNG produces [1,2,3,0], not source order.
    const key=await p.evaluate(()=>{
      const P=window.__pulse,s=P.SUBJECTS.find(s=>s.id==='pharm');
      const qi=s.d.q.findIndex(q=>q[1].length===4 && !P.orderSensitive(q));
      Math.random=()=>0;
      P.startDrill(s,0,'drill',[s.id+'#'+qi]); return s.id+'#'+qi;
    });
    const order=await p.locator('[data-opt]').evaluateAll(es=>es.map(e=>+e.dataset.opt));
    assert.deepStrictEqual(order,[1,2,3,0]);
    assert.deepStrictEqual(await p.locator('.opt .l').allTextContents(),['A','B','C','D']);
    await p.keyboard.press('a');
    assert.strictEqual(await p.evaluate(()=>window.__pulse.run.log[0].chosen),1);
    const correct=await p.evaluate(()=>window.__pulse.run.items[0].snapshot?.[2] ?? window.__pulse.SUBJECTS.find(s=>s.id==='pharm').d.q[window.__pulse.run.items[0].q][2]);
    assert.strictEqual(await p.locator('.opt.right').getAttribute('data-opt'),String(correct));
    await p.evaluate(()=>window.__pulse.setPref('shuffleOpts',false));
    assert.deepStrictEqual(await p.locator('[data-opt]').evaluateAll(es=>es.map(e=>+e.dataset.opt)),order,'opened layout stays frozen');
    await p.reload();
    assert.deepStrictEqual(await p.locator('[data-opt]').evaluateAll(es=>es.map(e=>+e.dataset.opt)),order,'saved layout survives reload');
    console.log('PASS shuffled text/letters/keyboard/scoring, stable settings and reload');
    assert(await p.evaluate(()=>{
      const P=window.__pulse,it={};
      return JSON.stringify(P.getOptOrder(it,['Question',['One','Two','Three','All of the above'],3]))==='[0,1,2,3]';
    }));
    // Recall cannot be bypassed with A/1; mock tests never hide answer controls.
    await p.evaluate(k=>{const P=window.__pulse;P.setPref('shuffleOpts',true);P.setPref('recallFirst',true);P.startDrill(P.SUBJECTS.find(s=>s.id==='pharm'),0,'drill',[k]);},key);
    assert(await p.isVisible('#showOptions'));
    await p.keyboard.press('1');
    assert.strictEqual(await p.evaluate(()=>window.__pulse.run.answered),0);
    await p.click('#showOptions'); assert.strictEqual(await p.locator('[data-opt]').count(),4);
    await p.reload(); assert.strictEqual(await p.locator('[data-opt]').count(),4);
    await p.evaluate(k=>{const P=window.__pulse;P.startDrill(null,0,'test',[k]);},key);
    assert.strictEqual(await p.locator('[data-opt]').count(),4);
    console.log('PASS source-order protection and recall mode (including mock exclusion)');
    // Shuffle positions across many fresh attempts: every position should be represented.
    const counts=await p.evaluate(()=>{
      const P=window.__pulse;P.setPref('shuffleOpts',true);delete Math.random;
      // Replace the test-only RNG with an independent generator.
      let seed=1234567;Math.random=()=>((seed=(seed*1664525+1013904223)>>>0)/4294967296);
      const counts=[0,0,0,0]; for(let i=0;i<4000;i++)counts[P.getOptOrder({},['Q',['a','b','c','d'],0]).indexOf(0)]++;
      return counts;
    });
    assert(counts.every(n=>n>850 && n<1150),JSON.stringify(counts));
    console.log('PASS answer-position distribution',counts);
    // Clean state, no unlock-all: a completed unit deck must really open the next unit.
    await p.evaluate(()=>localStorage.clear()); await p.reload();
    const unit=await p.evaluate(()=>{
      const P=window.__pulse,s=P.SUBJECTS.find(s=>s.id==='peds'),u=s.d.u[0];
      const keys=Array.from({length:u[6]},(_,k)=>s.id+'#'+(u[5]+k));
      P.startCards(keys,u[2],false,{s:s.id,i:0}); return {n:keys.length,next:s.d.u[1][2]};
    });
    await p.click('#cardFlip'); await p.click('[data-card-rate="good"]');
    if(unit.n>1){
      await p.click('[data-card-nav="-1"]');
      await p.click('#cardFlip'); await p.click('[data-card-rate="hard"]');
      assert.strictEqual(await p.evaluate(()=>window.__pulse.cardRun.rated.good),0,'rerating replaces prior grade');
      await p.reload();
      assert.strictEqual(await p.evaluate(()=>window.__pulse.cardRun.i),1,'deck resumes at card 2');
      await p.evaluate(()=>window.__pulse.setTab('subjects'));
      assert(await p.isVisible('[data-resume-cards]')); await p.click('[data-resume-cards]');
    }
    while(await p.locator('#cardFlip').count()){
      await p.click('#cardFlip'); await p.click('[data-card-nav="1"]');
    }
    assert((await p.textContent('.kick')).includes('DECK COMPLETE'));
    assert.strictEqual(await p.evaluate(()=>Object.keys(window.__pulse.S.done).length),0,'cards do not award MCQ mastery');
    assert.strictEqual(await p.evaluate(()=>window.__pulse.S.xp),0);
    assert.strictEqual(await p.evaluate(()=>!!window.__pulse.S.activeCards),false);
    assert((await p.textContent('[data-unit="1"]')).includes(unit.next));
    assert(await p.isVisible('[data-cards-hard]'));
    await p.click('[data-unit="1"]');
    assert.strictEqual(await p.locator('[data-cards-unit="1"]').count(),1,'next unit is not locked');
    console.log('PASS full deck completion, unique ratings, resume, next unit without unlock-all');
    // Chapter boundary / final unit / mixed deck, using tiny decks for navigation checks.
    const boundary=await p.evaluate(()=>{
      const P=window.__pulse,s=P.SUBJECTS.find(s=>s.id==='peds');
      const i=s.d.u.findIndex((u,i)=>s.d.u[i+1] && s.d.u[i+1][0]!==u[0]);
      const u=s.d.u[i]; P.S.unlockAll=true;
      P.startCards([s.id+'#'+u[5]],u[2],false,{s:s.id,i});return i+1;
    });
    await p.click('#cardFlip');await p.click('[data-card-rate="easy"]');
    assert((await p.textContent('[data-unit="'+boundary+'"]')).includes('Next chapter'));
    await p.click('[data-unit="'+boundary+'"]');
    assert.strictEqual(await p.locator('[data-cards-unit="'+boundary+'"]').count(),1);
    await p.evaluate(()=>{
      const P=window.__pulse,s=P.SUBJECTS.find(s=>s.id==='peds'),i=s.d.u.length-1,u=s.d.u[i];
      P.startCards([s.id+'#'+u[5]],u[2],false,{s:s.id,i});
    });
    await p.click('#cardFlip');await p.click('[data-card-rate="easy"]');
    assert.strictEqual(await p.locator('[data-unit]').count(),0);
    await p.evaluate(()=>window.__pulse.startCards(['peds#0','pharm#0'],'Mixed',false));
    for(let i=0;i<2;i++){await p.click('#cardFlip');await p.click('[data-card-rate="hard"]');}
    assert.strictEqual(await p.locator('[data-unit]').count(),0,'mixed decks have no arbitrary next unit');
    await p.click('[data-cards-hard]');
    assert.strictEqual(await p.evaluate(()=>window.__pulse.cardRun.items.length),2);
    console.log('PASS chapter boundary, final unit, mixed decks and difficult-card retry');
    // Both sessions stay accessible; newest flashcard session is resumed on reload.
    await p.evaluate(k=>{const P=window.__pulse;P.startDrill(null,0,'drill',[k]);P.startCards(['peds#0'],'Saved cards',false);},key);
    await p.reload();assert(await p.isVisible('#cardFlip'));
    await p.evaluate(()=>window.__pulse.setTab('subjects'));
    assert(await p.isVisible('[data-resume-quiz]'));assert(await p.isVisible('[data-resume-cards]'));
    await p.click('[data-resume-quiz]');assert.strictEqual(await p.locator('.qtext').count(),1);
    // Skip this question, then retry only this session's mistakes.
    await p.click('#skipQ'); await p.click('#nextQ');
    await p.click('[data-retry-session]');
    assert.strictEqual(await p.evaluate(()=>window.__pulse.run.items.length),1);
    console.log('PASS concurrent saved sessions and session-only mistake retry');
    assert.deepStrictEqual(errors,[],'browser errors');
    console.log('ALL PASS');
  }finally{await b.close();}
})().catch(e=>{console.error('FAIL',e);process.exit(1);});
