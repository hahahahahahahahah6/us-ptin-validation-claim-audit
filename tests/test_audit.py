import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from us_ptin_validation_claim_audit.audit import audit, claims, evidence, prose


class AuditTests(unittest.TestCase):
    def test_claims(self):
        for text in ('We validate PTINs.', 'Preparer tax identification number validation is supported.',
                     'Check PTIN', 'verify preparer tax identification numbers'):
            self.assertEqual(claims(text), (True, False), text)
        self.assertEqual(claims('We do not validate PTIN.'), (False, True))
        self.assertEqual(claims('No PTIN checking; verify PTIN.'), (True, True))
        self.assertEqual(claims(prose('```python\nvalidate PTIN\n```\n~~~\ncheck PTIN\n~~~')), (False, False))
        self.assertEqual(claims('Unrelated prose.'), (False, False))

    def test_evidence(self):
        for source in ('import stdnum.us.ptin\nstdnum.us.ptin.validate(x)',
                       'import stdnum.us.ptin as p\np.is_valid(x)',
                       'from stdnum.us import ptin as p\np.is_valid(x)',
                       'from stdnum.us.ptin import validate as check\ncheck(x)',
                       'from custom import is_valid_ptin\nis_valid_ptin(x)',
                       'obj.check_ptin(x)'):
            self.assertTrue(evidence(source), source)
        for source in ('from stdnum.us.ptin import validate\nvalidate = other\nvalidate(x)',
                       'from stdnum.us import ptin\nptin: object = other\nptin.validate(x)',
                       'from stdnum.us.ptin import validate as validate_ptin\nvalidate_ptin = other\nvalidate_ptin(x)',
                       'def validate(x): pass\nvalidate(x)', 'broken !'):
            self.assertFalse(evidence(source), source)

    def test_findings_and_cli(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'README.md').write_text('We validate PTINs.\n')
            self.assertEqual(audit(root)['findings'][0]['severity'], 'HIGH')
            (root / 'tests').mkdir()
            (root / 'tests/test_sample.py').write_text('from stdnum.us.ptin import validate\nvalidate(x)\n')
            self.assertEqual(audit(root)['findings'][0]['severity'], 'MEDIUM')
            cmd = [sys.executable, '-m', 'us_ptin_validation_claim_audit', 'audit', temp]
            env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
            def run(*args):
                return subprocess.run(cmd + list(args), env=env, text=True, capture_output=True)
            finding = 'documented-ptin-validation-claim-false'
            self.assertEqual(run().returncode, 2)
            self.assertEqual(run('--fail-on', finding).returncode, 1)
            self.assertEqual(run('--ignore', finding).returncode, 0)
            self.assertEqual(json.loads(run('--json', '--verbose').stdout)['findings'][0]['id'], finding)
            (root / 'app.py').write_text('from stdnum.us.ptin import is_valid\nis_valid(x)\n')
            (root / 'README.md').write_text('It does not validate PTIN.\n')
            self.assertEqual(audit(root)['findings'][0]['id'], 'documented-no-ptin-validation-claim-false')
            self.assertEqual(audit(root)['findings'][0]['severity'], 'HIGH')
            self.assertEqual(run().returncode, 2)
            self.assertEqual(run('--bad').returncode, 1)
            self.assertEqual(run(str(root / 'missing')).returncode, 1)

    def test_self_audit(self):
        self.assertFalse(audit(ROOT)['findings'])
        self.assertEqual(claims(prose((ROOT / 'README.md').read_text())), (False, False))

    def test_version(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        result = subprocess.run([sys.executable, '-m', 'us_ptin_validation_claim_audit', '--version'], env=env, text=True, capture_output=True)
        self.assertEqual((result.returncode, result.stdout.strip()), (0, '0.1.0'))


@unittest.skipUnless(importlib.util.find_spec('stdnum'), 'python-stdnum not installed')
class LiveFacts(unittest.TestCase):
    def test_ptin(self):
        from stdnum.us import ptin
        from stdnum.exceptions import InvalidFormat
        for name in ('validate', 'is_valid', 'compact'):
            self.assertTrue(callable(getattr(ptin, name)))
        for name in ('format', 'calc_check_digit'):
            self.assertFalse(hasattr(ptin, name))
        for value, expected in (('P-00634642', 'P00634642'), ('P01594846', 'P01594846'),
                                ('p01594846', 'P01594846'), ('  P01594846  ', 'P01594846'),
                                ('P-0159-4846', 'P01594846'), ('P00000000', 'P00000000'),
                                ('P99999999', 'P99999999')):
            with self.subTest(value=value):
                self.assertEqual(ptin.validate(value), expected)
                self.assertTrue(ptin.is_valid(value))
        self.assertEqual(ptin.compact('  p-0159-4846  '), 'p01594846')
        self.assertEqual(ptin.compact('P 01594846'), 'P 01594846')
        for value in ('P0159484', 'P015948460', '', '00634642', 'X01594846',
                      'P0159484A', 'P 01594846', 'PP01594846'):
            with self.subTest(value=value):
                with self.assertRaises(InvalidFormat):
                    ptin.validate(value)
                self.assertFalse(ptin.is_valid(value))


if __name__ == '__main__':
    unittest.main()
