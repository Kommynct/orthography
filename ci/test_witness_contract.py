"""Property, metamorphic, independent oracle and mutation checks of exact toy fixtures."""
import unittest
import fixture_contract as f


class WitnessContract(unittest.TestCase):
    def test_properties(self):
        for seed in range(100):
            data=f.generate(seed,4,'development')
            for r in data['rows']:
                self.assertEqual(f.canonical(r['a'])==f.canonical(r['b']),r['same_native_graph'])
                if r['relation']=='subdivision':
                    self.assertEqual(len(r['b']['edges']),len(r['a']['edges'])+1)
                if r['relation']=='attachment-change':
                    self.assertEqual(len(r['b']['edges']),len(r['a']['edges']))

    def test_holdout_and_mutants(self):
        dev=f.generate(5,5,'development');held=f.generate(997,5,'holdout')
        f.disjoint(dev,held)
        with self.assertRaises(ValueError):f.disjoint(dev,f.generate(5,5,'holdout'))
        perfect={r['id']:r['same_native_graph'] for r in held['rows']}
        self.assertEqual(f.evaluate(held,perfect)['errors'],[])
        self.assertTrue(f.evaluate(held,{k:True for k in perfect})['errors'])
        self.assertTrue(f.evaluate(held,{k:False for k in perfect})['errors'])
        self.assertTrue(f.evaluate(held,{k:not v for k,v in perfect.items()})['errors'])
        with self.assertRaises(ValueError):f.evaluate(held,{})


if __name__=='__main__':unittest.main()
