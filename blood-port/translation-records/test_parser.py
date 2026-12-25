import os, unittest
from pathlib import Path
from translate import Parser,emit,pinned_slice
class ParserTests(unittest.TestCase):
    def setUp(self):
        self.s=pinned_slice(Path(os.environ.get('KASPA_UPSTREAM', Path(__file__).resolve().parents[2])))
    def test_methods_and_typed_fields(self):
        r=Parser(self.s).parse()
        self.assertEqual(r.fields,['target_blue_score','min_blue_score'])
        self.assertEqual([x.name for x in r.methods],['new','for_pov'])
    def test_explicit_and_shorthand_agree(self):
        s=self.s.replace('Self { target_blue_score, min_blue_score }','Self { min_blue_score: min_blue_score, target_blue_score: target_blue_score }')
        self.assertNotEqual(s,self.s)
        self.assertEqual(emit(Parser(s).parse()),emit(Parser(self.s).parse()))
    def test_does_not_guess(self):
        for a,b in [('pub min_blue_score: u64','pub min_blue_score: u32'),
            ('target_blue_score, min_blue_score }','target_blue_score }'),
            ('target_blue_score, min_blue_score }','target_blue_score, target_blue_score }'),
            ('.saturating_sub(','.wrapping_sub('),
            ('Self { target_blue_score, min_blue_score }','Self { ..other }'),
            ('min_blue_score: pov_blue_score.saturating_sub','min_blue_score: missing.saturating_sub'),
            ('min_blue_score: pov_blue_score.saturating_sub(inactivity_threshold)','min_blue_score: 18446744073709551616'),
            ('min_blue_score: pov_blue_score.saturating_sub(inactivity_threshold)','min_blue_score: read_key()'),
            ('fn for_pov','fn new'),('pub const fn','pub async fn'),('Debug, PartialEq','CustomTrait, PartialEq')]:
            with self.subTest(b=b):
                mutated=self.s.replace(a,b)
                self.assertNotEqual(self.s,mutated)
                with self.assertRaises(ValueError): Parser(mutated).parse()
    def test_reject_suffix(self):
        with self.assertRaises(ValueError): Parser(self.s+'\nfn x() {}').parse()
if __name__=='__main__':unittest.main()
