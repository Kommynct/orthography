"""Source/family/reader isolation and exposed-outcome checks for benchmark records."""
from phase156.metrics import require

REQUIRED=('source','family','reader','stimulus_group','stage','outcomes_exposed','task')


def audit(rows,level='source',prospective=False):
    require(level in ('reader','family','source'),'unknown split level')
    require(len(rows)>0,'empty split manifest')
    groups={x:{k:set() for k in ('source','family','reader','stimulus_group')} for x in ('development','calibration','evaluation')}
    for row in rows:
        require(all(k in row for k in REQUIRED),'incomplete provenance')
        require(all(isinstance(row[k],str) and row[k].strip() for k in ('source','family','reader','stimulus_group','task')) and isinstance(row['outcomes_exposed'],bool),'unknown provenance')
        stage=row['stage'];require(stage in groups,'unknown stage')
        if prospective and stage=='evaluation':require(not row['outcomes_exposed'],'evaluation outcomes already exposed')
        for k in ('source','family','reader','stimulus_group'):groups[stage][k].add(row[k])
    require(all(groups[k]['reader'] for k in groups),'missing partition')
    # Reader isolation mandatory even across sources; caller provides globally stable
    # pseudonymous reader groups and family/variant lineage groups, not row IDs.
    levels=['reader'] if level=='reader' else ['reader','family','stimulus_group'] if level=='family' else ['reader','family','stimulus_group','source']
    for k in levels:
        for a,b in (('development','evaluation'),('calibration','evaluation')):require(not groups[a][k]&groups[b][k],f'{k} leakage: {a}/{b}')
    # Training and calibration must not share readers (stimulus sets may overlap).
    require(not groups['development']['reader']&groups['calibration']['reader'],'development/calibration reader leakage')
    return {x:{k:len(v) for k,v in g.items()} for x,g in groups.items()}


def test():
    r=[dict(source=s,family=f,reader=p,stimulus_group=g,stage=t,outcomes_exposed=False,task='visual_choice') for s,f,p,g,t in [('A','A','1','A1','development'),('A','A','2','A1','calibration'),('B','B','3','B1','evaluation')]]
    assert audit(r,'source',True)['evaluation']['source']==1
    for k,value in [('family','A'),('reader','1'),('stimulus_group','A1'),('source','A'),('outcomes_exposed',True)]:
        bad=[*r[:2],{**r[2],k:value}]
        try:audit(bad,'source',True)
        except ValueError:pass
        else:raise AssertionError('leakage admitted: '+k)
    print('PASS: held source, family, stimulus lineage, reader, and exposure integrity')

if __name__=='__main__':test()
