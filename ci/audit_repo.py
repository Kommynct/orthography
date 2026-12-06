"""Free local repository growth and ref inventory; no paid GitHub services."""
import argparse
import json
from run import ROOT, git
from collections import Counter


def main():
    p=argparse.ArgumentParser();p.add_argument('--remote',default=None);a=p.parse_args()
    tree=[]
    for line in git('ls-tree','-r','-l','HEAD').splitlines():
        metadata,path=line.split('\t',1)
        mode,typ,digest,size=metadata.split()
        if typ=='blob':tree.append({'path':path,'bytes':int(size)})
    refs=git('for-each-ref','--format=%(refname)').splitlines()
    result={'source_commit':git('rev-parse','HEAD'),'tracked_file_count':len(tree),'tracked_blob_bytes_in_current_tree':sum(x['bytes'] for x in tree),'largest_current_files':sorted(tree,key=lambda x:-x['bytes'])[:15],'local_object_store':git('count-objects','-v'),'local_ref_categories':dict(Counter('/'.join(ref.split('/')[:3]) for ref in refs))}
    if a.remote:
        result['remote_refs']=git('ls-remote','--refs',a.remote).splitlines()
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
