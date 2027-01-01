"""Small synthetic children exercise the real runner, not the paper's solvers."""
import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

module_path = Path(__file__).resolve().parents[1] / 'code/tools/run_e2e.py'
spec = importlib.util.spec_from_file_location('run_e2e', module_path)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class EvidenceTest(unittest.TestCase):
    def exercise(self, child, expect, relative=False):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pkg = root / 'code'
            pkg.mkdir()
            for f in ('air.xlsx', 'radius.xlsx'):
                (root / f).touch()
            (pkg / 'child.py').write_text(child, encoding='utf-8')
            argv = ['run_e2e.py', '--air', 'air.xlsx' if relative else str(root / 'air.xlsx'),
                    '--radius', 'radius.xlsx' if relative else str(root / 'radius.xlsx')]
            with contextlib.chdir(root), patch.object(runner, 'PKG', str(pkg)), \
                    patch.object(runner, 'STEPS', [('prob4', 'child.py')]), \
                    patch.object(sys, 'argv', argv), contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(SystemExit) as ex:
                    runner.main()
                self.assertEqual(ex.exception.code, expect)
            return (pkg / 'review/e2e_reproduce.md').read_text(encoding='utf-8')

    def test_successful_child_without_results_is_not_a_pass(self):
        report = self.exercise("print('done')", 1)
        self.assertIn('results.json', report)
        self.assertNotIn('5/5 键逐位一致', report)

    def test_relative_input_paths_survive_child_cwd_and_real_comparison(self):
        data = {}
        for k, value in runner.EXPECTED.items():
            section, key = k.split('.')
            data.setdefault(section, {})[key] = value
        child = ("import pathlib, sys\n"
                 "assert all(pathlib.Path(p).is_file() for p in (sys.argv[2],sys.argv[4]))\n"
                 "pathlib.Path('results.json').write_text(" + repr(json.dumps(data)) + ")")
        self.assertIn('5/5 键逐位一致', self.exercise(child, 0, relative=True))
