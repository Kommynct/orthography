function require(ok,msg){if(!ok)throw new Error(msg)}

function validateFamilies(pilot,evaluation){
  require(Array.isArray(pilot)&&pilot.length===2&&Array.isArray(evaluation)&&evaluation.length===8,"two pilot and eight evaluation families required");
  const all=[...pilot,...evaluation];
  require(all.every(f=>typeof f.id==="string"&&f.id.length&&Array.isArray(f.items)&&f.items.length===6&&f.items.every(x=>typeof x==="string"&&x.length)),"six exact stimulus IDs per family");
  require(new Set(all.map(f=>f.id)).size===10,"family IDs must be distinct");
  require(new Set(all.flatMap(f=>f.items)).size===60,"stimulus IDs must be disjoint");
}

function parity(x){return (x^(x>>>1)^(x>>>2))&1}

function blocks(){
  return Array.from({length:14},(_,i)=>Array.from({length:8},(_,x)=>x).filter(x=>parity(x&(1+(i>>>1)))===(i&1)));
}

function shuffle(a,seed){
  a=a.slice();let x=seed>>>0;require(x!==0,"zero seed");
  for(let j=a.length-1;j>0;j--){x^=x<<13;x^=x>>>17;x^=x<<5;let k=(x>>>0)%(j+1);[a[j],a[k]]=[a[k],a[j]]}return a;
}

function makeTrials(families,selected,slot){
  const trials=[];
  for(const fi of selected)for(let c=0;c<2;c++)for(let t=0;t<6;t++){
    const f=families[fi], target=f.items[t],condition=["distributed","localized"][c];
    const correct=(t+fi+c)%6;
    const rivals=shuffle(f.items.filter(x=>x!==target),165001+fi*1009+c*101+t*17);
    rivals.splice(correct,0,target);
    const options=rivals.map((_,p)=>rivals[(p+slot)%6]);
    trials.push({id:JSON.stringify([f.id,condition,target]),family:f.id,condition,target,options});
  }
  return trials;
}

function packet(pilot,evaluation,kind,index){
  validateFamilies(pilot,evaluation);
  require(Number.isSafeInteger(index)&&index>=0,"nonnegative packet index");
  require(kind==="pilot"||kind==="evaluation","invalid split");
  const b=index%14,slot=kind==="pilot"?index%6:(b+Math.floor(index/14))%6;
  const selected=kind==="pilot"?[0,1]:blocks()[b];
  return {schema:"phase165-schedule-v1",kind,index,slot,trials:makeTrials(kind==="pilot"?pilot:evaluation,selected,slot)};
}

function countAtLeast(n,p,k){
  require(Number.isSafeInteger(n)&&n>=0&&p>0&&p<1&&Number.isSafeInteger(k)&&k>=1,"bad binomial input");
  if(k>n)return 0;
  let term=Math.pow(1-p,n),cdf=term;
  for(let j=1;j<k;j++){term*=((n-j+1)/j)*(p/(1-p));cdf+=term}
  return Math.max(0,Math.min(1,1-cdf));
}

function plan(){
  return [14,28,56,84,112,168,280].map(readers=>{
    const n=readers/2;
    return {readers,opportunitiesPerDirectedPairPerCondition:n,zeroCountUpper95:1-Math.pow(.05,1/n),risks:[.05,.10,.20].map(p=>({p,expected:n*p,atLeastOne:countAtLeast(n,p,1),atLeastFive:countAtLeast(n,p,5)}))};
  });
}

function audit(){
  const family=(prefix,n)=>Array.from({length:n},(_,i)=>({id:prefix+i,items:Array.from({length:6},(_,j)=>prefix+i+"/"+j)}));
  const p=family("P",2),e=family("E",8),bs=blocks();
  require(bs.every(b=>b.length===4&&new Set(b).size===4),"block cardinality");
  for(let i=0;i<8;i++){
    require(bs.filter(b=>b.includes(i)).length===7,"family replication");
    for(let j=i+1;j<8;j++)require(bs.filter(b=>b.includes(i)&&b.includes(j)).length===3,"family co-occurrence");
  }
  const seen=new Map(),positions=new Map(),offers=new Map();
  const add=(map,key)=>map.set(key,(map.get(key)||0)+1);
  for(let i=0;i<84;i++){
    const a=packet(p,e,"evaluation",i);
    require(a.trials.length===48&&new Set(a.trials.map(t=>t.id)).size===48,"48 unique trials");
    require(JSON.stringify(a)===JSON.stringify(packet(p,e,"evaluation",i)),"determinism");
    const correctCounts=Array(6).fill(0);
    for(const t of a.trials){
      require(t.options.length===6&&new Set(t.options).size===6&&t.options.includes(t.target),"valid alternatives");
      correctCounts[t.options.indexOf(t.target)]++;
      add(seen,t.id);
      for(let j=0;j<6;j++){
        add(positions,JSON.stringify([t.id,t.options[j],j]));
        if(t.options[j]!==t.target)add(offers,JSON.stringify([t.id,t.options[j]]));
      }
    }
    require(correctCounts.every(x=>x===8),"within-packet correct-position balance");
  }
  require(seen.size===96&&[...seen.values()].every(v=>v===42),"each target-condition occurs 42 times");
  require(positions.size===3456&&[...positions.values()].every(v=>v===7),"each option-position occurs seven times");
  require(offers.size===480&&[...offers.values()].every(v=>v===42),"every directed pair offered 42 times per condition");
  for(let i=0;i<6;i++){
    const a=packet(p,e,"pilot",i);require(a.trials.length===24&&a.trials.every(t=>t.family.startsWith("P")),"pilot disjoint");
  }
  const invalid=JSON.parse(JSON.stringify(e));invalid[0].items[0]=p[0].items[0];let rejected=false;
  try{packet(p,invalid,"evaluation",0)}catch{rejected=true}
  require(rejected,"reject overlapping stimulus IDs");
  for(const n of [1,5,20,42]){
    require(Math.abs(countAtLeast(n,.1,1)-(1-Math.pow(.9,n)))<1e-12,"binomial check");
  }
  require(Math.abs(countAtLeast(5,.2,5)-Math.pow(.2,5))<1e-12,"exact all-success check");
  return {status:"passed",syntheticOnly:true,blocks:bs,packets:84,trialRows:84*48,targetConditions:seen.size,directedPairConditions:offers.size,optionPositionCells:positions.size,offersPerCell:42,positionCount:7,pilotTrials:24,plan:plan()};
}

export {packet,plan,audit};
