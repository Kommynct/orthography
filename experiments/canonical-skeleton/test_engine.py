from __future__ import annotations
import copy
import json
import random
import re
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
from scipy import ndimage as ndi

import engine

C = json.loads((engine.HERE/'config.json').read_text())


def glyph(paths):
    g=ET.Element(engine.Q('g'), {'data-label':'fixture'})
    for d,w in paths:
        ET.SubElement(g,engine.Q('path'),{'d':d,'fill':'none','stroke':'#111111','stroke-width':str(w),'stroke-linecap':'round','stroke-linejoin':'round'})
    return g


class BaselineTests(unittest.TestCase):
    def test_integrity(self):
        self.assertEqual(engine.main(['verify']),0)

    def test_all_pairs_and_reproducible(self):
        base=engine.load_svg(engine.HERE/'baseline'/'T021_G6_approved_123.svg.gz')
        sig=engine.signatures(base,C)
        pairs=engine.pair_scores(sig,C)
        self.assertEqual(len(pairs),630)
        self.assertEqual(pairs,engine.pair_scores(sig,C))
        self.assertGreater(max(pairs.values()),.76)
        self.assertLessEqual(max(pairs.values()),1)

    def test_only_approved_baseline_changes(self):
        old=engine.load_svg(engine.HERE/'baseline'/'T021_G6_original.svg.gz')
        new=engine.load_svg(engine.HERE/'baseline'/'T021_G6_approved_123.svg.gz')
        before=engine.groups(old);after=engine.groups(new)
        for c in engine.CHARS:
            self.assertEqual(ET.tostring(before[c])==ET.tostring(after[c]),c not in '123')
        self.assertEqual(len(after['1'].findall(engine.Q('circle'))),1)
        self.assertEqual(len(after['2'].findall(engine.Q('circle'))),2)
        self.assertEqual(sum(el.get('d','').count('M') for el in after['3']),3)


class SimilarityTests(unittest.TestCase):
    def test_displayed_canonical_skeletons_equal_scoring_input(self):
        baseline=engine.load_svg(engine.HERE/'baseline'/'T021_G6_approved_123.svg.gz')
        for label in ("m","0","c","7","i"):
            mask=engine.render(engine.groups(baseline)[label],C["analysis_px"])
            skeletons=engine.canonical_skeleton_masks(mask,C)
            described=engine.describe(mask,C)
            self.assertEqual(len(skeletons),len(C["simplification_blurs"]))
            for skeleton,vector,count in zip(skeletons,
                                            described["original"],described["pixels"]):
                self.assertEqual(int(skeleton.sum()),count)
                reference=ndi.gaussian_filter(skeleton.astype(np.float32),
                                              C["skeleton_softness"]).ravel()
                reference/=max(1e-10,np.linalg.norm(reference))
                np.testing.assert_allclose(reference,vector,atol=1e-7)

    def test_exact_mirror_and_rotation_clones(self):
        a=np.zeros((80,80),dtype=np.float32)
        a[18:62,21:26]=1
        a[55:61,26:56]=1
        candidates=[a,np.fliplr(a),np.flipud(a),np.rot90(a),np.rot90(a,2)]
        ref=engine.describe(a,C)
        for b in candidates:
            self.assertGreater(engine.similarity(ref,engine.describe(b,C),C),.96)

    def test_scaled_clone(self):
        a=np.zeros((80,80),dtype=np.float32)
        a[15:65,17:22]=1
        a[54:60,20:60]=1
        b=ndi.zoom(a,(1.07,.92),order=1)
        self.assertGreater(engine.similarity(engine.describe(a,C),engine.describe(b,C),C),.86)

    def test_tiny_decorative_change_does_not_make_distinct_identity(self):
        a=np.zeros((88,88),dtype=np.float32)
        a[12:72,32:37]=1
        b=a.copy()
        b[13:16,37:40]=1
        self.assertGreater(engine.similarity(engine.describe(a,C),engine.describe(b,C),C),C['collision_threshold'])

    def test_known_w_v_regression(self):
        w=glyph([('M101 552 Q132 417 165 282 Q187 193 198 193 Q209 193 231 282 Q264 417 295 552',48)])
        v=glyph([('M74 567 C102 320 159 102 197 -25 C235 109 293 330 324 567',51)])
        score=engine.similarity(engine.describe(engine.render(w),C),engine.describe(engine.render(v),C),C)
        self.assertGreater(score,C['collision_threshold'])

    def test_cubic_handles_do_not_escape_source_envelope(self):
        # Sparse least-squares knots once created a -744-unit handle on glyph i.
        points=np.asarray([[288.,648.],[277.,47.],[277.,26.],
                           [267.,15.],[69.,10.],[64.,4.],[59.,4.]])
        commands,_=engine.svg_commands(points,7.0)
        self.assertNotIn("-744",commands)
        import re
        for match in re.finditer(r"C(-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?)",commands):
            values=[float(s) for s in match.groups()]
            self.assertGreaterEqual(min(values),-170)
            self.assertLessEqual(max(values),820)

    def test_known_w_z_regression(self):
        w=glyph([('M89 368 C43 482 129 566 208 451 C275 583 353 476 307 376 C278 308 197 288 173 201',51),('M173 201 Q130 105 218 4',49.98)])
        z=glyph([('M80 577 L324 577 L324 345 L171 345 L171 103 Q172 36 314 -24',51)])
        score=engine.similarity(engine.describe(engine.render(w),C),engine.describe(engine.render(z),C),C)
        self.assertGreater(score,C['collision_threshold'])


class MinimumDescriptionTests(unittest.TestCase):
    def test_visible_terminal_flourish_reduces_to_a_single_line(self):
        import description_models
        # A sideways cap can be visible, yet has no independent geometric role.
        path=[(8,23),(9,21),(10,18),(11,19),(12,20)]
        path += [(y,20) for y in range(13,42)]
        models=description_models.describe_chain(path,True,True,4.0,4.0)
        self.assertEqual(len(models),1,models)
        self.assertEqual(models[0].kind,"line")
        self.assertLessEqual(models[0].max_error,4.0)

    def test_robust_axis_ignores_large_optional_terminal_flourish(self):
        import description_models
        chain=[(8,25),(9,24),(10,17),(11,21),(12,20)]
        chain += [(y,20) for y in range(13,48)]
        choices=description_models.describe_chain(
            chain,True,False,max_deviation=2.5,max_terminal_move=2.,
            terminal_run=15.,terminal_tolerance=5.)
        self.assertTrue(choices)
        self.assertEqual(choices[0].kind,"line")
        self.assertGreaterEqual(choices[0].end,18)
        self.assertLessEqual(abs(choices[0].coordinates[0,1]-20),1.5)


    def test_large_smooth_bowl_cannot_be_flattened(self):
        import description_models
        angles=np.linspace(0,np.pi,39)
        chain=[tuple(np.rint(p).astype(int)) for p in
               np.stack((25+18*np.sin(angles),32+17*np.cos(angles)),axis=1)]
        models=description_models.describe_chain(chain,False,False,3.5,1.0)
        self.assertTrue(any(m.kind=="quadratic" for m in models),models)
        restored=description_models.rasterize(chain,models,(64,64))
        self.assertGreaterEqual(np.argwhere(restored)[:,0].max(),40)

    def test_terminal_ornament_exception_cannot_flatten_major_arc(self):
        import description_models
        angles=np.linspace(0,np.pi,61)
        chain=[tuple(np.rint(point).astype(int)) for point in
               np.stack((24+18*np.sin(angles),32+16*np.cos(angles)),axis=1)]
        models=description_models.describe_chain(
            chain,True,True,max_deviation=4.5,max_terminal_move=3.0,
            terminal_run=25.0,terminal_tolerance=9.0)
        self.assertTrue(any(p.kind=="quadratic" for p in models),
                        f"broad terminal-to-terminal arc collapsed into lines: {models}")


    def test_broad_quarter_arc_retained_with_permissive_terminal_tolerance(self):
        import description_models
        angles=np.linspace(0,np.pi/2,39)
        curve=np.stack((20+18*np.sin(angles),20+18*np.cos(angles)),axis=1)
        chain=[tuple(np.rint(p).astype(int)) for p in curve]
        steps=description_models.describe_chain(
            chain,True,False,max_deviation=4.5,max_terminal_move=3.,
            terminal_run=23.,terminal_tolerance=10.)
        self.assertTrue(any(s.kind=="quadratic" for s in steps),
                        f"quarter circle polygonized: {steps}")

    def test_real_three_branch_cup_remains_curved_at_14px(self):
        import engine
        baseline=engine.load_svg(engine.HERE/'baseline'/'T021_G6_approved_123.svg.gz')
        glyph=engine.groups(baseline)['q']
        trace=[]
        engine.observer_skeleton_stages(
            engine.render(glyph,C['analysis_px']),C,model_traces=trace)
        curved=[step for chain in trace[0]['chains']
                for step in chain['steps']
                if step['accepted'] and step['kind']=='quadratic']
        self.assertTrue(curved,
                        f"three-branch rounded cup became straight fork: {trace[0]['chains']}")


    def test_junction_branch_tangent_is_not_rotated_into_an_angular_fork(self):
        import skeleton_geometry
        import description_models
        chain=[(34,32),(34,31),(34,30),(34,29),(34,28),
               (34,27),(30,27),(25,27),(20,27),(15,27)]
        piece=description_models.Primitive(
            0,len(chain)-1,"line",
            np.asarray([chain[0],chain[-1]],dtype=float),1.,3.5)
        angle=skeleton_geometry._junction_direction_error(
            chain,piece,terminal_start=False,terminal_end=True)
        self.assertGreater(angle,np.deg2rad(32))


    def test_minimum_description_skeleton_preserves_cross_and_counter(self):
        import skeleton_geometry
        from skimage.draw import circle_perimeter
        images=[]
        ring=np.zeros((64,64),dtype=bool)
        rr,cc=circle_perimeter(32,32,13,shape=ring.shape)
        ring[rr,cc]=True
        images.append(ring)
        crossing=np.zeros((64,64),dtype=bool)
        crossing[31,7:57]=True
        crossing[9:56,31]=True
        images.append(crossing)
        for before in images:
            after=skeleton_geometry.minimum_description_skeleton(
                before,max_deviation=4.0,terminal_move=2.0)
            self.assertEqual(skeleton_geometry.topology(before),
                             skeleton_geometry.topology(after))
            self.assertTrue(after.any())

    def test_reject_missing_long_stem_even_if_topology_is_unchanged(self):
        import skeleton_geometry
        from unittest import mock
        raw=np.zeros((64,64),dtype=bool)
        raw[7:54,24]=True
        damaged=np.zeros_like(raw)
        damaged[30:54,24]=True
        self.assertEqual(skeleton_geometry.topology(raw),
                         skeleton_geometry.topology(damaged))
        with mock.patch("description_models.rasterize",return_value=damaged):
            result=skeleton_geometry.minimum_description_skeleton(
                raw,max_deviation=5.,terminal_move=2.)
        np.testing.assert_array_equal(result,raw)


    def test_identity_blind_geometry_and_d4_equivariance(self):
        import skeleton_geometry
        form=np.zeros((64,64),dtype=bool)
        form[8:41,19]=True
        form[40,19:39]=True
        form[10:40,38]=True
        original=skeleton_geometry.equivariant_thinning(
            form,1.0,model_max_deviation=5.0,model_terminal_move=2.0)
        for flip in (False,True):
            for turns in range(4):
                transformed=np.rot90(np.fliplr(form) if flip else form,turns)
                compared=skeleton_geometry.equivariant_thinning(
                    transformed,1.0,model_max_deviation=5.0,model_terminal_move=2.0)
                for expected,actual in zip(original,compared):
                    np.testing.assert_array_equal(
                        np.rot90(np.fliplr(expected) if flip else expected,turns),
                        actual)


class CrossViewConsensusTests(unittest.TestCase):
    def test_refuses_different_connected_and_counter_structure(self):
        import consensus
        from skimage.draw import circle_perimeter
        line=np.zeros((64,64),dtype=bool)
        line[9:54,30]=True
        loop=np.zeros((64,64),dtype=bool)
        rr,cc=circle_perimeter(32,32,14,shape=loop.shape)
        loop[rr,cc]=True
        result=consensus.choose(
            [line,loop,line],[line,loop,line],[{}, {}, {}],
            [14,18,24],48,2.25)
        self.assertIsNone(result["chosen"])

    def test_refuses_low_complexity_model_when_core_is_displaced(self):
        import consensus
        reference=np.zeros((64,64),dtype=bool)
        reference[10:54,28]=True
        shifted=np.zeros_like(reference)
        shifted[10:54,41]=True
        trace={"chains":[{"steps":[{"accepted":True,"cost":1.0}]}]}
        result=consensus.choose(
            [reference]*3,[shifted]*3,[trace]*3,
            [14,18,24],48,2.25)
        self.assertIsNone(result["chosen"])

    def test_one_scale_tiny_spur_not_a_new_identity(self):
        import consensus
        base=np.zeros((64,64),dtype=bool)
        base[8:54,30]=True
        optical=base.copy()
        optical[30,31:35]=True
        trace={"chains":[{"steps":[{"accepted":True,"cost":1.0}]}]}
        chosen=consensus.choose(
            [base,base,optical],[base]*3,[trace]*3,
            [14,18,24],48,2.25,graph_spur_native_px=2.25)
        self.assertIsNotNone(chosen["chosen"],chosen)

    def test_large_terminal_branch_never_pruned_to_force_consensus(self):
        import consensus
        base=np.zeros((64,64),dtype=bool)
        base[8:54,30]=True
        different=base.copy()
        different[30,31:42]=True
        trace={"chains":[{"steps":[{"accepted":True,"cost":1.0}]}]}
        chosen=consensus.choose(
            [base,base,different],[base]*3,[trace]*3,
            [14,18,24],48,2.25,graph_spur_native_px=2.25)
        self.assertIsNone(chosen["chosen"],chosen)


    def test_prefers_simplest_valid_cross_view_model(self):
        import consensus
        reference=np.zeros((64,64),dtype=bool)
        reference[10:54,28]=True
        first={"chains":[{"steps":[{"accepted":True,"cost":3.0}]}]}
        second={"chains":[{"steps":[{"accepted":True,"cost":1.0}]}]}
        third={"chains":[{"steps":[{"accepted":True,"cost":2.0}]}]}
        result=consensus.choose(
            [reference]*3,[reference]*3,[first,second,third],
            [14,18,24],48,2.25)
        self.assertEqual(result["chosen"],1)


class ObserverScaleSkeletonTests(unittest.TestCase):
    def test_one_pixel_boundary_squiggle_is_not_an_independent_feature(self):
        clean=np.zeros((140,75),dtype=np.float32)
        clean[18:121,30:43]=1
        small=clean.copy()
        small[30:36,29]=1   # An analysis-space pixel is subpixel at 18px.
        import skeleton_geometry
        first=engine.canonical_skeleton_masks(clean,C)
        second=engine.canonical_skeleton_masks(small,C)
        self.assertTrue(all(skeleton_geometry.topology(a)==skeleton_geometry.topology(b)
                            for a,b in zip(first,second)))
        self.assertGreater(engine.similarity(engine.describe(clean,C),
                                             engine.describe(small,C),C),.975)

    def test_large_crossbar_survives_optical_filter(self):
        straight=np.zeros((140,75),dtype=np.float32)
        straight[18:121,30:43]=1
        cross=straight.copy()
        cross[23:37,30:65]=1
        plain=engine.canonical_skeleton_masks(straight,C)
        feature=engine.canonical_skeleton_masks(cross,C)
        self.assertTrue(any(not np.array_equal(a,b) for a,b in zip(plain,feature)))

    def test_single_pixel_centerline_wiggles_become_a_straight_segment(self):
        import skeleton_geometry
        points=[(20+(i%2),5+i) for i in range(22)]
        mask=np.zeros((64,64),dtype=bool)
        for y,x in points: mask[y,x]=True
        simplified=skeleton_geometry.simplify(mask,2.0)
        ink=np.argwhere(simplified)
        self.assertTrue(len(ink)>10)
        # Terminals can move by at most the permitted visibility tolerance.
        for endpoint in (points[0],points[-1]):
            nearest=np.linalg.norm(ink-np.asarray(endpoint),axis=1).min()
            self.assertLessEqual(float(nearest),2.0)
        self.assertTrue(np.all(ink[:,0]>=19))
        self.assertTrue(np.all(ink[:,0]<=22))
        self.assertEqual(skeleton_geometry.topology(mask),
                         skeleton_geometry.topology(simplified))

    def test_orientation_consistent_canonical_medial_thinning(self):
        import skeleton_geometry
        image=np.zeros((64,64),dtype=bool)
        image[10:52,18:26]=True
        image[10:18,20:53]=True
        image[25:33,22:41]=True
        original=skeleton_geometry.equivariant_thinning(image,2.5)
        for mirrored in (False,True):
            base=np.fliplr(image) if mirrored else image
            for turns in range(4):
                trans=np.rot90(base,turns)
                measured=skeleton_geometry.equivariant_thinning(trans,2.5)
                for before,after in zip(original,measured):
                    expected=np.rot90(np.fliplr(before) if mirrored else before,turns)
                    np.testing.assert_array_equal(expected,after)

    def test_rounded_u_bowl_survives_centerline_smoothing(self):
        import skeleton_geometry
        from skimage.draw import line
        bowl=np.zeros((64,64),dtype=bool)
        angle=np.linspace(0,np.pi,100)
        curve=np.rint(np.stack([40+15*np.sin(angle),
                                30+15*np.cos(angle)],axis=1)).astype(int)
        for (y0,x0),(y1,x1) in zip(curve,curve[1:]):
            rr,cc=line(y0,x0,y1,x1)
            bowl[rr,cc]=True
        bowl[10:41,15]=True
        bowl[10:41,45]=True
        reduced=skeleton_geometry.simplify(bowl,3.5)
        self.assertGreaterEqual(int(np.nonzero(reduced)[0].max()),52)
        self.assertEqual(skeleton_geometry.topology(bowl),
                         skeleton_geometry.topology(reduced))


    def test_line_collapsed_before_terminal_fitting(self):
        import skeleton_geometry
        mask=np.zeros((64,64),dtype=bool)
        mask[26,8:55]=True
        result=skeleton_geometry.simplify(mask,3.0,terminal_deviation=4.0,terminal_run=15.0)
        self.assertTrue(result[26,8] and result[26,54])
        self.assertEqual(skeleton_geometry.topology(mask),
                         skeleton_geometry.topology(result))


    def test_terminal_squiggle_replaced_with_coherent_axis(self):
        import skeleton_geometry
        chain=[(y,20+offset) for y,offset in
               zip(range(8,27),[0,-1,2,3,2,1,0,-1,0,1,0,-1,0,1,0,0,0,0,0])]
        chain += [(27+i,20) for i in range(17)]
        degree={chain[0]:1,chain[-1]:2}
        original=np.asarray(chain,dtype=float)
        result=skeleton_geometry._straighten_terminal_wiggle(
            original,chain,degree,maximum_deviation=4.,maximum_run=22.)
        self.assertLess(float(np.ptp(result[:13,1])),
                        float(np.ptp(original[:13,1])))
        np.testing.assert_array_equal(result[17:],original[17:])


    def test_short_terminal_spur_removed_without_losing_main_branch(self):
        import skeleton_geometry
        trunk=np.zeros((64,64),dtype=bool)
        trunk[30,8:57]=True
        trunk[27:31,32]=True
        old=skeleton_geometry.topology(trunk)
        reduced=skeleton_geometry.simplify(trunk,1.0,spur_tolerance=4.1)
        self.assertFalse(reduced[27,32])
        self.assertTrue(reduced[30,8])
        self.assertTrue(reduced[30,56])
        self.assertEqual(skeleton_geometry.topology(reduced),old)

    def test_substantial_branch_not_pruned(self):
        import skeleton_geometry
        trunk=np.zeros((64,64),dtype=bool)
        trunk[30,8:57]=True
        trunk[16:31,32]=True
        reduced=skeleton_geometry.simplify(trunk,1.0,spur_tolerance=4.1)
        self.assertTrue(reduced[16,32])


    def test_closed_counter_and_crossing_remain_connected(self):
        import skeleton_geometry
        from skimage.draw import circle_perimeter, line
        ring=np.zeros((64,64),dtype=bool)
        rr,cc=circle_perimeter(32,32,15,shape=ring.shape)
        ring[rr,cc]=True
        crossed=np.zeros((64,64),dtype=bool)
        for y0,x0,y1,x1 in ((30,8,30,55),(10,32,55,32)):
            rr,cc=line(y0,x0,y1,x1)
            crossed[rr,cc]=True
        for original in (ring,crossed):
            revised=skeleton_geometry.simplify(original,3.5)
            self.assertEqual(skeleton_geometry.topology(original),
                             skeleton_geometry.topology(revised))
            self.assertGreater(np.count_nonzero(revised),10)

    def test_real_reference_rounded_bowl_not_replaced_with_long_flat_bottom(self):
        baseline=engine.load_svg(engine.HERE/'baseline'/'T021_G6_approved_123.svg.gz')
        glyph=engine.groups(baseline)['u']
        middle=engine.canonical_skeleton_masks(
            engine.render(glyph,C['analysis_px']),C)[1]
        ys,xs=np.nonzero(middle)
        width=int(xs.max()-xs.min()+1)
        bottom=int(ys.max())
        line=np.sort(xs[ys==bottom])
        run=0
        longest=0
        previous=None
        for x in line:
            run=run+1 if previous is not None and x==previous+1 else 1
            longest=max(longest,run)
            previous=int(x)
        # A squared-off box can be cheaper in a naive line-only model,
        # but the source's curved bowl must remain rounded.
        self.assertLess(longest/width,.55,
                        f"flattened u bottom: {longest} of {width} columns")


    def test_real_reference_minimizer_must_change_surviving_flourish(self):
        baseline=engine.load_svg(engine.HERE/'baseline'/'T021_G6_approved_123.svg.gz')
        glyph=engine.groups(baseline)['u']
        raw,modeled=engine.observer_skeleton_stages(
            engine.render(glyph,C['analysis_px']),C)[1]
        self.assertGreater(np.count_nonzero(raw^modeled),0,
                           "all-or-nothing geometry rejection left the ornamental hook unchanged")


    def test_reference_upper_ornament_reduces_in_complexity(self):
        baseline=engine.load_svg(engine.HERE/'baseline'/'T021_G6_approved_123.svg.gz')
        glyph=engine.groups(baseline)['u']
        traces=[]
        source,modeled=engine.observer_skeleton_stages(
            engine.render(glyph,C['analysis_px']),C,model_traces=traces)[1]
        yy=np.nonzero(source)[0]
        upper=int(yy.min()+.30*(yy.max()-yy.min()))
        def straightness(skeleton):
            points=np.argwhere(skeleton[:upper+1]).astype(float)
            self.assertGreater(len(points),5)
            origin=points.mean(axis=0)
            _,_,axes=np.linalg.svd(points-origin,full_matrices=False)
            direction=axes[0]
            residual=points-origin-((points-origin)@direction)[:,None]*direction
            return float(np.sqrt(np.mean(np.sum(residual**2,axis=1))))
        before,after=straightness(source),straightness(modeled)
        self.assertLess(after,before,
                        f"u terminal RMS {before:.3f}->{after:.3f}; "
                        f"fallback={traces[1].get('fallback')}; "
                        f"model={traces[1].get('chains')}")


    def test_u_observer_stages_drive_the_score(self):
        import skeleton_geometry
        baseline=engine.load_svg(engine.HERE/'baseline'/'T021_G6_approved_123.svg.gz')
        u=engine.groups(baseline)['u']
        mask=engine.render(u,C['analysis_px'])
        stages=engine.observer_skeleton_stages(mask,C)
        final=engine.canonical_skeleton_masks(mask,C)
        self.assertEqual(len(stages),3)
        for (before,after),scored in zip(stages,final):
            np.testing.assert_array_equal(after,scored)
            self.assertEqual(skeleton_geometry.topology(before),
                             skeleton_geometry.topology(after))


class FittingTests(unittest.TestCase):
    def sample_commands(self, points, tolerance):
        commands, _ = engine.svg_commands(points, tolerance)
        tokens = iter(re.findall(r"[LC]|[-+]?\d+(?:\.\d+)?", commands))
        current = points[0]
        samples = [current[None, :]]
        for token in tokens:
            if token == "L":
                current = np.array([float(next(tokens)), float(next(tokens))])
                samples.append(current[None, :])
            elif token == "C":
                a, b, end = np.array([float(next(tokens)) for _ in range(6)]).reshape(3, 2)
                u = np.linspace(0, 1, 1001)[:, None]
                samples.append((1-u)**3*current+3*(1-u)**2*u*a+3*(1-u)*u**2*b+u**3*end)
                current = end
            else:
                self.fail("unexpected fitted command")
        return np.concatenate(samples)

    def test_sparse_sample_fit_cannot_overshoot_between_samples(self):
        points = np.array([[0., 0.], [1., 0.], [1., 1.], [0., 1.]])
        samples = self.sample_commands(points, .01)
        self.assertTrue(np.all(samples >= -.01))
        self.assertTrue(np.all(samples <= 1.01))

    def test_collinear_backtracking_retains_extremum(self):
        points = np.array([[0., 0.], [2., 0.], [1., 0.]])
        samples = self.sample_commands(points, .01)
        self.assertAlmostEqual(float(samples[:, 0].max()), 2.)

    def test_recorded_clipped_i_is_rejected(self):
        baseline = engine.load_svg(engine.HERE/'baseline'/'T021_G6_approved_123.svg.gz')
        path = ('M288 647.83 C140.44 507.05 424.90 188.02 277.33 47.25 '
                'L277.33 25.80 L266.67 15.07 '
                'C191.48 35.92 449.32 -744.17 69.33 9.71 L64 4.35 L58.67 4.35')
        trial = engine.replace_glyph(baseline, 'i', [path], 65)
        with self.assertRaisesRegex(engine.InvalidGeometry, "added clipped ink"):
            engine.validate_ink_bounds(engine.groups(trial)['i'], engine.groups(baseline)['i'], C)

    def test_stroke_caps_checked_before_scoring(self):
        source = glyph([('M100 500 L200 100', 40)])
        clipped = glyph([('M10 500 L10 100', 40)])
        engine.validate_ink_bounds(source, source, C)
        with self.assertRaisesRegex(engine.InvalidGeometry, "added clipped ink"):
            engine.validate_ink_bounds(clipped, source, C)

    def test_dense_unperturbed_i_does_not_add_clipped_ink(self):
        baseline = engine.load_svg(engine.HERE/'baseline'/'T021_G6_approved_123.svg.gz')
        source = engine.groups(baseline)['i']
        commands, width, _ = engine.synthesize(engine.render(source, C['analysis_px']),
                                               random.Random(1), C, 0)
        trial = engine.replace_glyph(baseline, 'i', commands, width)
        engine.validate_ink_bounds(engine.groups(trial)['i'], source, C)


class ContourPreservationTests(unittest.TestCase):
    def test_all_existing_svg_paths_roundtrip_without_raster_change(self):
        import vector_proposals
        base = engine.load_svg(engine.HERE/'baseline'/'T021_G6_approved_123.svg.gz')
        for label, original in engine.groups(base).items():
            clone = copy.deepcopy(original)
            for path in clone.findall(engine.Q('path')):
                path.set('d', vector_proposals.format_path(
                    vector_proposals.parse_path(path.get('d'))))
            a = engine.render(original, C['analysis_px'])
            b = engine.render(clone, C['analysis_px'])
            self.assertLess(float(np.abs(a-b).max()), .015, label)

    def test_original_i_not_replaced_by_scored_centerline(self):
        base = engine.load_svg(engine.HERE/'baseline'/'T021_G6_approved_123.svg.gz')
        original = engine.groups(base)['i']
        broken = engine.replace_glyph(base, 'i',
            ['M288 647.83 C140.44 507.05 424.90 188.02 277.33 47.25 '
             'L277.33 25.80 L266.67 15.07 '
             'C191.48 35.92 449.32 -744.17 69.33 9.71 L64 4.35 L58.67 4.35'], 65)
        with self.assertRaisesRegex(engine.InvalidGeometry, 'source fill, stroke'):
            engine.validate_contour_shape(engine.groups(broken)['i'], original, C)

    def test_existing_counters_cannot_disappear(self):
        base = engine.load_svg(engine.HERE/'baseline'/'T021_G6_approved_123.svg.gz')
        source = engine.groups(base)['m']
        changed = copy.deepcopy(source)
        path = changed.find(engine.Q('path'))
        path.set('d', path.get('d').split(' Z M200')[0] + ' Z')
        with self.assertRaisesRegex(engine.InvalidGeometry, 'subpaths changed'):
            engine.validate_contour_shape(changed, source, C)

    def test_clean_straight_edges_and_existing_fill_are_preserved(self):
        import vector_proposals
        base = engine.load_svg(engine.HERE/'baseline'/'T021_G6_approved_123.svg.gz')
        for name in ('i', 'z', 'm', '0', 't'):
            original = engine.groups(base)[name]
            clone = copy.deepcopy(original)
            vector_proposals.propose(clone, random.Random(17), C, 0)
            self.assertEqual([dict(p.attrib, d='') for p in original],
                             [dict(p.attrib, d='') for p in clone], name)
            self.assertEqual(len(original), len(clone), name)
        square = engine.Q('g')
        g = ET.Element(square)
        p = ET.SubElement(g, engine.Q('path'), {'d':'M10 10 H100 V100 H10 Z'})
        vector_proposals.propose(g, random.Random(3), C, 0)
        segments = vector_proposals.parse_path(p.get('d'))
        self.assertAlmostEqual(segments[0][1][1], segments[1][1][1])
        self.assertAlmostEqual(segments[1][1][0], segments[2][1][0])
        self.assertAlmostEqual(segments[2][1][1], segments[3][1][1])

    def test_i_edit_keeps_contour_and_arc_endpoints(self):
        import vector_proposals
        base = engine.load_svg(engine.HERE/'baseline'/'T021_G6_approved_123.svg.gz')
        source = engine.groups(base)['i']
        trial = copy.deepcopy(source)
        original = vector_proposals.parse_path(source.find(engine.Q('path')).get('d'))
        safe_cfg = dict(C, perturbation=5.0)
        vector_proposals.propose(trial, random.Random(1), safe_cfg, 0)
        revised = vector_proposals.parse_path(trial.find(engine.Q('path')).get('d'))
        self.assertEqual([op for op, _ in original], [op for op, _ in revised])
        for (op, before), (_, after) in zip(original, revised):
            if op == 'A':
                self.assertEqual(before[:5], after[:5])
        self.assertGreater(revised[-2][1][0], original[-2][1][0])
        preservation = engine.validate_contour_shape(trial, source, C)
        self.assertGreaterEqual(preservation['min_direct_overlap'], C['min_direct_overlap'])

    def test_curve_controls_change_without_replacing_contour(self):
        import vector_proposals
        g = ET.Element(engine.Q('g'))
        p = ET.SubElement(g, engine.Q('path'), {
            'd':'M0 0 C0 80 100 80 100 0 Z', 'fill':'#111111'})
        vector_proposals.propose(g, random.Random(0), C, 3)
        parsed = vector_proposals.parse_path(p.get('d'))
        self.assertEqual([op for op, _ in parsed], ['M','C','Z'])
        self.assertEqual(parsed[1][1][-2:], [100, 0])
        self.assertGreater(parsed[1][1][1], 80)
        self.assertGreater(parsed[1][1][3], 80)

    def test_resumption_of_broken_i_is_rejected(self):
        base = engine.load_svg(engine.HERE/'baseline'/'T021_G6_approved_123.svg.gz')
        broken = engine.replace_glyph(base, 'i', ['M100 500 L200 100'], 45)
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(engine.InvalidGeometry, 'source fill, stroke'):
                engine.run(broken, C, None, 1, 1, 1, Path(d))


class AcceptanceTests(unittest.TestCase):
    def test_reject_new_collision_despite_aggregate_improvement(self):
        result=engine.assess_transaction({'ab':.90,'ac':.73},{'ab':.80,'ac':.75},C)
        self.assertGreater(result['collision_excess_reduction'],C['min_improvement'])
        self.assertFalse(result['accepted'])
        self.assertEqual(result['new_collisions'],['ac'])

    def test_reject_worsened_existing_collision(self):
        result=engine.assess_transaction({'ab':.90,'ac':.75},{'ab':.80,'ac':.76},C)
        self.assertGreater(result['collision_excess_reduction'],C['min_improvement'])
        self.assertFalse(result['accepted'])
        self.assertEqual(result['worsened_collisions'],['ac'])

    def test_raw_worst_regression_is_not_hidden_by_rounding(self):
        before={'ab':.8800001,'ac':.87}
        after={'ab':.8800002,'ac':.75}
        self.assertEqual(engine.global_metrics(before,C)['worst'],engine.global_metrics(after,C)['worst'])
        result=engine.assess_transaction(before,after,C)
        self.assertFalse(result['accepted'])
        self.assertGreater(result['worst_delta'],0)
        self.assertIn('worst-pair regression exceeds configured limit',result['reasons'])

    def test_retains_valid_incremental_improvement(self):
        result=engine.assess_transaction({'ab':.90,'ac':.80,'bc':.60},
                                        {'ab':.85,'ac':.73,'bc':.65},C)
        self.assertTrue(result['accepted'])
        self.assertEqual(result['new_collisions'],[])
        self.assertEqual(result['worsened_collisions'],[])

    def test_collision_threshold_boundary(self):
        result=engine.assess_transaction({'ab':.90,'ac':.739999},
                                        {'ab':.80,'ac':C['collision_threshold']},C)
        self.assertFalse(result['accepted'])
        self.assertEqual(result['new_collisions'],['ac'])

    def test_reject_changed_pair_inventory(self):
        with self.assertRaises(ValueError):
            engine.assess_transaction({'ab':.9},{'ac':.8},C)


class RiskQueueTests(unittest.TestCase):
    def test_pair_order_and_threshold_are_identity_blind(self):
        pairs={"iz":.881445,"m0":.877869,"t1":.790078,
               "at":.788501,"p4":.788055,"c7":.692518}
        cfg=dict(C,risk_tail_fraction=.50,risk_similarity_floor=.70)
        self.assertEqual(engine.priority_pairs(pairs,cfg)[:3],["iz","m0","t1"])
        self.assertEqual(engine.risk_ranking(pairs,cfg)[-1]["grade"],"screen")
        plan=engine.plan_pair_trials(pairs,cfg,4)
        self.assertEqual([p["pair"] for p in plan],["iz","m0","iz","m0"])
        self.assertEqual([p["label"] for p in plan],["i","m","z","0"])

    def test_explicit_target_selects_its_most_relevant_pair(self):
        pairs={"iz":.88,"m0":.877,"at":.78,"c7":.69}
        plan=engine.plan_pair_trials(pairs,C,4,target="7")
        self.assertEqual([p["pair"] for p in plan], ["c7"]*4)
        self.assertEqual([p["label"] for p in plan], ["7"]*4)

    def test_auto_risk_below_old_threshold_can_improve(self):
        cfg=dict(C,risk_tail_fraction=1.0,risk_similarity_floor=.70)
        old={"m0":.88,"f7":.73,"at":.78}
        new={"m0":.88,"f7":.71,"at":.78}
        result=engine.assess_focused_transaction(old,new,cfg,"f7")
        self.assertTrue(result["accepted"],result["reasons"])
        self.assertEqual(result["collision_excess_reduction"],0)
        self.assertTrue(result["focus_auto_risk"])
        self.assertFalse(result["focus_reviewed"])

    def test_unrelated_easy_win_does_not_count_as_target_progress(self):
        old={"m0":.88,"f7":.73,"at":.79}
        new={"m0":.88,"f7":.73,"at":.73}
        result=engine.assess_focused_transaction(old,new,C,"m0")
        self.assertFalse(result["accepted"])
        self.assertIn("selected pair not sufficiently improved",result["reasons"])

    def test_automatic_risk_cannot_worsen_below_machine_threshold(self):
        cfg=dict(C,risk_tail_fraction=1.0,risk_similarity_floor=.70)
        old={"m0":.88,"f7":.73,"at":.79}
        new={"m0":.86,"f7":.74,"at":.75}
        result=engine.assess_focused_transaction(old,new,cfg,"m0")
        self.assertFalse(result["accepted"])
        self.assertEqual(result["risk_regressions"],["f7"])

    def test_f7_is_failed_without_pair_override_on_reference_scores(self):
        scores={"x"+str(i): .30+i*.001 for i in range(99)}
        scores["f7"] = .7302495837211609
        scores["ab"] = .90
        cfg=dict(C,risk_tail_fraction=.10,risk_similarity_floor=.70)
        record=next(row for row in engine.risk_ranking(scores,cfg)
                    if row["pair"]=="f7")
        self.assertEqual(record["grade"],"fail")

    def test_candidate_order_not_early_accept(self):
        def record(trial,gain,excess,native,count=9):
            return {"trial":trial,"new_collision_count":count,
                    "assessment":{"focus_improvement":gain,
                                  "collision_excess_reduction":excess},
                    "contour_preservation":{"max_native_pixel_change":native}}
        first=record(1,.015,.003,.02)
        second=record(4,.045,.002,.05)
        self.assertGreater(engine.candidate_rank(first),engine.candidate_rank(second))
        self.assertGreater(engine.candidate_rank(record(7,.01,.001,.05,8)),
                           engine.candidate_rank(first))

    def test_optimizes_m0_before_smaller_global_c7_gain(self):
        def candidate(trial,count,excess,gain,ink):
            return {"trial":trial,"new_collision_count":count,
                    "assessment":{"collision_excess_reduction":excess,
                                  "focus_improvement":gain},
                    "contour_preservation":{"max_native_pixel_change":ink}}
        m0=candidate(0,9,.011210724,.049567461,.0548639)
        c7=candidate(1,9,0,.051453292,.0809709)
        self.assertGreater(engine.candidate_rank(m0),engine.candidate_rank(c7))

    def test_grade_is_not_assigned_by_identity(self):
        cfg=dict(C,risk_tail_fraction=.5,risk_similarity_floor=.70)
        a={"f7":.80,"xy":.60}
        b={"xy":.80,"f7":.60}
        self.assertEqual(engine.risk_ranking(a,cfg)[0]["grade"],"fail")
        self.assertEqual(engine.risk_ranking(b,cfg)[0]["grade"],"fail")



class TransactionTests(unittest.TestCase):
    def test_no_identity_reassignment_or_case_change(self):
        old=engine.load_svg(engine.HERE/'baseline'/'T021_G6_approved_123.svg.gz')
        trial=engine.replace_glyph(old,'w',['M80 500 L200 100 L310 500'],38)
        engine.verify_identity(trial,old)
        a=engine.groups(old); b=engine.groups(trial)
        self.assertEqual([c for c in engine.CHARS if ET.tostring(a[c])!=ET.tostring(b[c])],['w'])

    def test_blank_input_rejected(self):
        old=engine.load_svg(engine.HERE/'baseline'/'T021_G6_approved_123.svg.gz')
        g=engine.groups(old)['w']
        for child in list(g):g.remove(child)
        with self.assertRaises(engine.InvalidGeometry):engine.render(g)

    def test_locked_glyphs_and_bounded_failure(self):
        old=engine.load_svg(engine.HERE/'baseline'/'T021_G6_approved_123.svg.gz')
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(engine.InvalidGeometry):
                engine.run(old,C,'3',10,1,1,Path(d))
            self.assertFalse((Path(d)/'provisional.svg').exists())

    def test_one_change_attempt_preserves_others(self):
        old=engine.load_svg(engine.HERE/'baseline'/'T021_G6_approved_123.svg.gz')
        with tempfile.TemporaryDirectory() as d:
            report=engine.run(old,C,'i',12,4,1,Path(d))
            self.assertLessEqual(len(report['attempts']),4)
            self.assertLessEqual(len(report['accepted_steps']),1)
            self.assertFalse(report['human_validated'])
            candidate=Path(d)/'provisional.svg'
            if candidate.exists():
                t=engine.load_svg(candidate)
                engine.verify_identity(t,old)
                a=engine.groups(old); b=engine.groups(t)
                self.assertEqual([c for c in engine.CHARS if ET.tostring(a[c])!=ET.tostring(b[c])],['i'])
                self.assertLess(report['final']['collision_excess'],report['original']['collision_excess'])


if __name__=='__main__':
    unittest.main()
