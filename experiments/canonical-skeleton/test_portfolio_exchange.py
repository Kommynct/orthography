import unittest

import portfolio_exchange as e
import whole_path_restoration as w

def profile(worst,count,axis=0,legacy=0):
    return {"physical":(0,0),"topology":(0,0),"phase":(worst,count),
            "axis":(0,axis,int(axis>0)),"legacy":(0,legacy),
            "cohesion":(1,0),"coherence":(0,0,0,0,0,0),"center":(.1,),
            "persistence":(.1,.2),"nominal":(worst,int(worst>0)),
            "phase_worst":.74+worst,"phase_excess":worst*count}

def item(i,record):
    return {"id":i,"profile":record,"residual":.2}

def group(i,states):
    return {"id":i,"group":[{"record":{"identity":j,"number":1,"operation":"birth",
             "state":{"shape":state}}} for j,state in enumerate(states)]}

class Tests(unittest.TestCase):
    def test_count_and_worst_are_independent(self):
        low_count=profile(.05,10)
        low_worst=profile(.03,100)
        self.assertFalse(e.dominates(low_worst,low_count))
        self.assertFalse(e.dominates(low_count,low_worst))
        self.assertLess(e.order(low_count,"count"),e.order(low_worst,"count"))
        self.assertLess(e.order(low_worst,"balanced"),e.order(low_count,"balanced"))
        keep,front=e.representatives([item(1,low_count),item(2,low_worst)])
        self.assertEqual({z["id"] for z in keep},{1,2})
        self.assertEqual(len(front),2)

    def test_exchange_only_current_retained_distinct_states(self):
        parent=group(1,["a","b","c","d"])
        same=group(2,["a","f","g","h"])
        other=group(3,["i","j","k","l"])
        opts,skipped=e.exchange_options([parent,same,other],parent,0,1,e.EXCHANGE_SLOTS)
        self.assertEqual(len(opts),1)
        self.assertEqual(len(skipped),1)
        self.assertEqual(opts[0]["record"]["constructive_guide"]["retained_source_state"],3)
        self.assertEqual(opts[0]["record"]["state"],other["group"][0]["record"]["state"])
        self.assertEqual(other["group"][0]["record"]["operation"],"birth")

    def test_complete_group_first_in_every_focus(self):
        good=profile(0,0)
        bad=profile(.02,3)
        for focus in e.FOCI:self.assertLess(e.order(good,focus),e.order(bad,focus))
        self.assertTrue(e.dominates(good,bad))

    def test_measured_product_accepts_joint_exchange_not_independent_admission(self):
        def rec(kind):
            return {"operation":kind,"physical":{"bad":[],"legacy":[],"generated_axis_present":True,
                    "cohesion":(1,0.),"radial":.1},
                    "coherence":{"axis":{"unsupported_length_fraction":0.,"sweep_discrepancy":0.,
                                  "correspondence":{"14/raw":{"a_to_b":{"rms":0.},"b_to_a":{"rms":0.}}}},
                                 "raw_minimized":{"14":{"a_to_b":{"rms":0.},"b_to_a":{"rms":0.}}},
                                 "morphology":{"opening_loss_fraction":0.,"closing_fill_fraction":0.}},
                    "phase_topology":{"mismatches":0},
                    "phase_persistence":{"14/raw":{"worst_rms":0.,"worst_distance":0.}}}
        q=e.q
        options=[[{"record":rec("birth")},{"record":rec("portfolio_exchange")}],
                 [{"record":rec("birth")},{"record":rec("portfolio_exchange")}],
                 [{"record":rec("birth")}],[{"record":rec("birth")}]]
        nominal={};robust={}
        for i,j in q.PAIRS:
            for u in range(len(options[i])):
                for v in range(len(options[j])):
                    score=.60 if (i,j)!=(0,1) or u==v==1 else .85 if u==v==0 else .95
                    key=i,j,u,v
                    nominal[key]=[{"channel":name,"pair":[i,j],"similarity":score if name!="axis" else .60}
                                  for name in q.a.CHANNELS]
                    robust[key]=[{"channel":name,"pair":[i,j],"similarity":score,
                                  "flags":25 if score>.74 else 0,"excess_sum":25*max(0.,score-.74)}
                                 for name in q.VISIBLE]
        before=w.profile(q.group_rows(nominal,(0,0,0,0)),q.group_rows(robust,(0,0,0,0)),
                         [z[0]["record"] for z in options])
        selected,stats=e.shortlist(options,nominal,robust,before)
        self.assertEqual(selected[0]["choice"],(1,1,0,0))
        self.assertEqual(stats["simultaneously_feasible_before_affine"],1)
        self.assertGreater(stats["eligible_exchange_combinations"],0)

if __name__=="__main__":
    unittest.main()
