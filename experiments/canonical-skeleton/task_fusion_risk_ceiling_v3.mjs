// Exposed aggregate diagnostic only. No network or raw human data reads.
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";

function riskCeiling(v2, v3, p164) {
  const check=(ok,msg)=>{if(!ok) throw Error(msg)};
  check(v2.status==="EXPOSED_ONLY_SHARED_PARAMETER_HYPOTHESIS"&&v3.status==="EXPOSED_ONLY_MATCHED_GEOMETRY_CONTROL","unexpected result schemas");
  check(v3.protected_outcomes_read===false&&v3.independent_qualified===false&&v3.alphabet_synthesis_paused===true,"not exposed-only");
  check(p164.n===3400&&p164.wrong===65,"wrong exposed Sable inventory");
  const sigmoid=x=>1/(1+Math.exp(-x));
  const coef=v2.fold_parameters.map(x=>x.task_specific_error_coefficients[1]);
  check(coef.length===5&&JSON.stringify(coef)===JSON.stringify(v3.fold_parameters.map(x=>x.task_error[1])),"task-error parity changed");
  check(coef.every(c=>c.length===2&&c.every(Number.isFinite)&&c[1]>=0),"no bound with negative slope");
  const limits=coef.map(c=>sigmoid(c[0])), bound=Math.max(...limits);
  let obsTotal=0,wrongTotal=0;
  const idx=k=>{const n=+k;check(Number.isInteger(n)&&n>=0&&n<68*68,"invalid directed-pair index");return [Math.floor(n/68),n%68]};
  for(const [k,n] of Object.entries(p164.observed)){const [i,j]=idx(k);check(Number.isInteger(n)&&n>=0,"invalid response count");obsTotal+=n;if(i!==j){wrongTotal+=n;check(p164.offers[k]>=n,"observed unoffered rival")}}
  check(obsTotal===3400&&wrongTotal===65,"wrong actual outcomes");
  const pairs=[];
  for(const [key,n] of Object.entries(p164.offers)){
    const [target,rival]=idx(key),k=p164.observed[key]||0;
    check(Number.isInteger(n)&&n>0&&k<=n,"invalid offer count");
    if(target===rival||n<10)continue;
    const p=k/n,z=1.96,den=1+z*z/n;
    const wilsonLower=Math.max(0,(p+z*z/(2*n))/den-z*Math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den);
    pairs.push({target,rival,observed:k,opportunities:n,observed_rate:p,
                maximum_model_expected_count:n*bound,maximum_model_probability:bound,
                descriptive_wilson_lower95:wilsonLower});
  }
  const nonzero=pairs.filter(x=>x.observed>0).sort((a,b)=>b.descriptive_wilson_lower95-a.descriptive_wilson_lower95||a.target-b.target||a.rival-b.rival);
  return {schema:1,status:"EXPOSED_POSTHOC_STRUCTURAL_BOUND_NOT_INDEPENDENT",
    scope:"Every conditional rival distribution paired with the unchanged task-fusion v1-v3 Sable error event. Does not bound other models or true human probability.",
    proof:"For d_min>=0 and slope>=0, P(chosen j|target i,offered)=sigmoid(intercept-slope*d_min)*P(j|error,offered)<=sigmoid(intercept). Max across five fixed reader folds bounds every actual offer and every rival. Counts bound is opportunities*maximum; no independence assumption for expectation.",
    coefficients:coef,max_error_probability_by_fold:limits,maximum_possible_wrong_probability:bound,
    supported_pairs_min_opportunities:10,supported_pairs:pairs.length,
    supported_nonzero_wrong_pairs:nonzero.length,
    empirical_pair_rate_above_model_bound:pairs.filter(x=>x.observed_rate>bound).length,
    descriptive_wilson_lower_above_model_bound:pairs.filter(x=>x.descriptive_wilson_lower95>bound).length,
    uncertainty:"Observed rates are finite-sample estimates. Wilson lower bands are descriptive only; ignore reader clustering, prior fitting and selection/multiplicity. Not a confidence proof of true pair probability or independent qualification.",
    nonzero_supported_pairs:nonzero,protected_outcomes_read:false,independent_qualified:false,alphabet_synthesis_paused:true};
}

const paths=[
  "experiments/canonical-skeleton/results/task-fusion-v2/fusion-v2-exposed-iqr-20261211/results.json",
  "experiments/canonical-skeleton/results/task-fusion-v3/fusion-v3-matched-20261211/results.json",
  "phase164/results.json"
];
const blobs=[
  "8a1312ac265c5b32efd6ad2d6f25bb23361a05a2",
  "e353d8c6d247552c5c66cb7f017a72576fb7add5",
  "d8040017c847eb15df99dc5e9997c2998f301c99"
];
const data=paths.map((p,i)=>{
  const raw=readFileSync(new URL("../../"+p,import.meta.url));
  const h=createHash("sha1").update("blob "+raw.length).update(Buffer.from([0])).update(raw).digest("hex");
  if(h!==blobs[i])throw Error("pinned exposed input blob mismatch: "+p);
  return JSON.parse(raw.toString("utf8"));
});
const result=riskCeiling(...data);
result.provenance=Object.fromEntries(paths.map((p,i)=>[p,blobs[i]]));
result.verification="Pure computation and fail-closed check executed in ChatGPT connector ECMAScript against exact fetched exposed result blobs; Node CLI wrapper not separately run.";
process.stdout.write(JSON.stringify(result,null,2)+"\n");
