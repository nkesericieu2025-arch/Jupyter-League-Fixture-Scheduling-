"""Regression tests for the independent verifier and optimality guard.
Run: python -m unittest -v test_verification.py
"""
import csv
import itertools
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from verify_independent import ROOT, MatrixModel, evaluate, load_data, validate


class VerificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=load_data()
        inverse={v:k for k,v in cls.data['names'].items()}
        with (ROOT/'results'/'usecase_schedule.csv').open(newline='') as f:
            cls.matches=[(inverse[r['home']],inverse[r['away']],int(r['round'])) for r in csv.DictReader(f)]

    def test_complete_schedule_satisfies_structural_rules(self):
        self.assertEqual(validate(self.matches,self.data),[])
        self.assertEqual(len(self.matches),56)

    def test_fixture_evaluation_matches_reported_objectives(self):
        penalty,breaks,viol,_=evaluate(self.matches,self.data)
        self.assertEqual((penalty,breaks,len(viol)),(29,18,4))
        self.assertEqual(sum(v['penalty'] for v in viol),29)
        self.assertTrue(all(v['level']>=3 for v in viol))

    def test_missing_fixture_is_rejected(self):
        self.assertTrue(validate(self.matches[:-1],self.data))

    def test_two_round_shift_is_not_mirroring(self):
        corrupted=[(i,j,8 if r==9 else 9 if r==8 else r) for i,j,r in self.matches]
        self.assertIn('mirror',validate(corrupted,self.data))

    def test_primary_timeout_does_not_start_break_optimization(self):
        m=MatrixModel(self.data)
        result=SimpleNamespace(status=1,x=np.zeros(len(m.keys)),fun=29,mip_gap=.1)
        with patch('verify_independent.milp',return_value=result) as solver:
            r=m.solve(min_breaks=True)
        self.assertEqual(solver.call_count,1)
        self.assertFalse(r['primary_optimal'])
        self.assertIsNone(r['breaks_optimal'])

    def test_same_venue_pattern_cannot_allow_pair_to_meet(self):
        _,_,_,h=evaluate(self.matches,self.data)
        first=self.data['teams'][0];second=self.data['teams'][1]
        fixed={(i,r):h[first,r] for i in [first,second] for r in range(1,15)}
        m=MatrixModel(self.data,fixed_home=fixed)
        self.assertEqual(m.solve(min_breaks=False)['status'],'infeasible')

    def test_stage_one_optimum_is_proved(self):
        m=MatrixModel(self.data);r=m.solve(min_breaks=False)
        self.assertTrue(r['primary_optimal'])
        self.assertEqual(r['primary_gap'],0)
        self.assertEqual(r['penalty'],29)


    def test_random_inputs_only_reference_selected_clubs(self):
        teams=set(self.data['teams'])
        for path in (ROOT/'data'/'random').glob('*.csv'):
            with path.open(newline='') as f:
                for row in csv.DictReader(f):
                    self.assertTrue(all(not row[k] or row[k] in teams for k in ['team_i','team_j']),path.name)
                    self.assertTrue(1<=int(row['round'])<=14)

    def test_random_generator_is_independent_of_previous_match_mix(self):
        from generate_random_wishes import generate
        teams=self.data['teams']
        before=generate(teams,40,5)
        generate(teams,40,5,match_share=.7)
        self.assertEqual(before,generate(teams,40,5))


if __name__=='__main__':unittest.main()
