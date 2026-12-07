// Phase160 schema-only amendment. One non-choice survey-text row had eight
// fields instead of the fourteen-column header. It is excluded by trial type
// already; preserve strict rectangular choice rows, and fail on missing trial type.
// Original frozen source and first aggregate shard remain unchanged.
function amended(source){
 const old='need.every(x=>h.includes(x))&&rows.every(x=>x.length===h.length)';
 const replacement='need.every(x=>h.includes(x))&&rows.every(x=>x.length===h.length||(x.length>h.indexOf("trial_type")&&x[h.indexOf("trial_type")]==="survey-text"))';
 if(source.split(old).length!==2)throw Error("unexpected frozen schema source");
 return Function(source.replace(old,replacement))().schema;
}
return {amended};
