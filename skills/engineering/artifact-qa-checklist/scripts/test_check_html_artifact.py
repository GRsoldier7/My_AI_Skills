#!/usr/bin/env python3
"""Tests for check_html_artifact.py"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class TestCheckHTMLArtifact(unittest.TestCase):
    """Test suite for HTML artifact checker."""

    @classmethod
    def setUpClass(cls):
        """Set up test fixtures."""
        cls.script_path = Path(__file__).resolve().parent / "check_html_artifact.py"
        cls.sample_artifact = Path(__file__).resolve().parent.parent / "examples" / "sample-artifact.html"

    def run_check(self, html_content=None, html_file=None, json_flag=False):
        """Helper to run the checker script."""
        if html_content is not None:
            with tempfile.NamedTemporaryFile(mode="w", suffix=".html", delete=False) as f:
                f.write(html_content)
                html_file = f.name
        
        cmd = [sys.executable, str(self.script_path), str(html_file)]
        if json_flag:
            cmd.append("--json")
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        return result.returncode, result.stdout, result.stderr

    def test_sample_artifact_passes(self):
        """Sample artifact should pass all checks."""
        code, stdout, stderr = self.run_check(html_file=self.sample_artifact)
        self.assertEqual(code, 0, f"Sample artifact should pass. stderr: {stderr}")
        self.assertIn("PASS", stdout)

    def test_missing_lang_fails(self):
        """HTML without lang attribute should fail."""
        html = """<!DOCTYPE html>
<html>
<head><title>Test</title>
<style>@media print{} @media(prefers-color-scheme:dark){}</style>
</head>
<body><h1>Test</h1><img src="data:," alt="x"></body>
</html>"""
        code, stdout, stderr = self.run_check(html_content=html)
        self.assertEqual(code, 1, "Should fail without lang")
        self.assertIn("FAIL", stdout)
        self.assertIn("lang", stdout)

    def test_missing_print_media_fails(self):
        """HTML without @media print should fail."""
        html = """<!DOCTYPE html>
<html lang="en">
<head><title>Test</title>
<style>@media(prefers-color-scheme:dark){color:red}</style>
</head>
<body><h1>Test</h1><img src="data:," alt="x"></body>
</html>"""
        code, stdout, stderr = self.run_check(html_content=html)
        self.assertEqual(code, 1, "Should fail without @media print")
        self.assertIn("FAIL", stdout)
        self.assertIn("print", stdout)

    def test_external_script_src_fails(self):
        """HTML with external script src should fail."""
        html = """<!DOCTYPE html>
<html lang="en">
<head><title>Test</title>
<style>@media print{} @media(prefers-color-scheme:dark){}</style>
</head>
<body>
<h1>Test</h1>
<img src="data:," alt="x">
<script src="https://example.com/x.js"></script>
</body>
</html>"""
        code, stdout, stderr = self.run_check(html_content=html)
        self.assertEqual(code, 1, "Should fail with external script src")
        self.assertIn("FAIL", stdout)
        self.assertIn("external", stdout)


    def test_css_font_url_fails(self):
        """CSS url(https://...) should exit 1."""
        html = """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Font</title>
<style>
body { color: #111; background-color: #fff; }
@media print { body { font-size: 12pt; } }
@media (prefers-color-scheme: dark) { body { color: #eee; background-color: #111; } }
@font-face { font-family: X; src: url(https://fonts.example/x.woff2); }
</style></head>
<body><h1>Font</h1></body></html>"""
        code, stdout, stderr = self.run_check(html_content=html)
        self.assertEqual(code, 1, "CSS url() should fail")
        self.assertIn("FAIL", stdout)

    def test_json_output(self):
        """JSON output should be valid."""
        code, stdout, stderr = self.run_check(html_file=self.sample_artifact, json_flag=True)
        self.assertEqual(code, 0)
        try:
            data = json.loads(stdout)
            self.assertIn("checks", data)
            self.assertIn("exit_code", data)
            self.assertEqual(data["exit_code"], 0)
            for check in data["checks"]:
                self.assertIn("name", check)
                self.assertIn("status", check)
                self.assertIn("message", check)
        except json.JSONDecodeError as e:
            self.fail(f"JSON output invalid: {e}\n{stdout}")


if __name__ == "__main__":
    unittest.main()
