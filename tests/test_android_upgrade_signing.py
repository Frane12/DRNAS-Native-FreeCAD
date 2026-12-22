"""Control-flow tests: mock Android tool output, not cryptographic APK validation."""
import os
import pathlib
import subprocess
import tempfile
import unittest

ROOT=pathlib.Path(__file__).resolve().parents[1]
SCRIPT=ROOT/'full-gui/integrated-apk/sign-compatible-apk.sh'
EXPECTED='96a794688fcb0d5ad48118ac75485a7b4654dde980e69bdb310a00d01a8a9f14'

class TestSigning(unittest.TestCase):
    def run_case(self,cert,configured=True,partial=False):
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td)
            sdk=p/'build-tools'/'35.0.0';sdk.mkdir(parents=True)
            tool=sdk/'apksigner'
            tool.write_text("""#!/usr/bin/env python3
import os,sys,shutil
if sys.argv[1]=='sign':
    shutil.copyfile(sys.argv[-1],sys.argv[sys.argv.index('--out')+1])
elif sys.argv[1]=='verify':
    print('Signer #1 certificate SHA-256 digest: '+os.environ['MOCK_CERT'])
else:
    raise SystemExit(1)
""");tool.chmod(0o755)
            home=p/'home';(home/'.android').mkdir(parents=True)
            (home/'.android'/'debug.keystore').write_bytes(b'diagnostic')
            apk=p/'out.apk';receipt=p/'receipt';input=p/'aligned.apk';input.write_bytes(b'APK MOCK')
            env={**os.environ,'ANDROID_HOME':str(p),'HOME':str(home),'RUNNER_TEMP':td,'MOCK_CERT':cert}
            for k in ('FREECAD_RELEASE_KEYSTORE_B64','FREECAD_RELEASE_STORE_PASS','FREECAD_RELEASE_KEY_PASS','FREECAD_RELEASE_KEY_ALIAS'):env.pop(k,None)
            if configured:
                env['FREECAD_RELEASE_KEYSTORE_B64']='YWJj'
                if not partial:env['FREECAD_RELEASE_STORE_PASS']='dummy-not-a-real-password'
            r=subprocess.run(['bash',str(SCRIPT),str(input),str(apk),str(receipt)],env=env,text=True,capture_output=True)
            self.assertNotIn('dummy-not-a-real-password',r.stdout+r.stderr)
            return r.returncode,apk.exists(),receipt.read_text() if receipt.exists() else ''
    def test_exact_fingerprint_required(self):
        code,exists,receipt=self.run_case(EXPECTED)
        self.assertEqual(code,0);self.assertTrue(exists);self.assertIn('NEW_RELEASE_CERTIFICATE_MATCH',receipt);self.assertIn('NOT_AN_UPDATE_TO_0.3.3',receipt)
    def test_wrong_cert_fails_closed(self):
        code,exists,receipt=self.run_case('00'*32)
        self.assertNotEqual(code,0);self.assertFalse(exists);self.assertFalse(receipt)
    def test_old_033_cert_fails_closed(self):
        code,exists,receipt=self.run_case('5a0a1097132a74c2d93ab63dc2d5eeb6904ecd274f6f2d974da263a7526c0daf')
        self.assertNotEqual(code,0);self.assertFalse(exists);self.assertFalse(receipt)
    def test_missing_is_diagnostic(self):
        code,exists,receipt=self.run_case('00'*32,configured=False)
        self.assertEqual(code,0);self.assertTrue(exists);self.assertIn('DIAGNOSTIC_ONLY',receipt)
    def test_partial_key_fails_closed(self):
        code,exists,receipt=self.run_case(EXPECTED,partial=True)
        self.assertNotEqual(code,0);self.assertFalse(exists);self.assertFalse(receipt)

if __name__=='__main__':unittest.main()
