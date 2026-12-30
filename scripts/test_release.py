"""Regression tests for release validation and package contents (no Rust build)."""

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tarfile
import tempfile
import time
import unittest
from unittest.mock import patch
import zipfile
import plistlib
from xml.dom import minidom

SCRIPTS = Path(__file__).resolve().parent


def manifest(root, version="0.1.0"):
    (root / "core").mkdir(exist_ok=True)
    (root / "ui").mkdir(exist_ok=True)
    (root / "core/Cargo.toml").write_text(f'[workspace.package]\nversion = "{version}"\n')
    (root / "ui/Cargo.toml").write_text(f'[package]\nversion = "{version}"\n')


class ReleaseValidation(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        manifest(self.root)
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Release Test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("add", ".")
        self.git("commit", "-m", "fixture")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.git("tag", "v0.1.0")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, stderr=subprocess.DEVNULL)

    def validate(self, tag):
        return subprocess.run(
            [sys.executable, str(SCRIPTS / "validate-release.py"), tag],
            cwd=self.root, env={**os.environ, "GITHUB_OUTPUT": str(self.root / "output")},
            text=True, capture_output=True,
        )

    def test_matching_tag(self):
        result = self.validate("v0.1.0")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("tag=v0.1.0\nsha=", (self.root / "output").read_text())

    def test_rejects_invalid_tag(self):
        self.assertNotEqual(self.validate("v0.1.0; echo injected").returncode, 0)

    def test_rejects_version_mismatch(self):
        self.git("tag", "v2.0.0")
        self.assertNotEqual(self.validate("v2.0.0").returncode, 0)

    def test_rejects_wrong_checkout(self):
        self.git("commit", "--allow-empty", "-m", "new head")
        self.assertNotEqual(self.validate("v0.1.0").returncode, 0)

    def test_rejects_commit_outside_main(self):
        self.git("commit", "--allow-empty", "-m", "unmerged")
        self.git("tag", "v0.1.1")
        manifest(self.root, "0.1.1")
        self.assertNotEqual(self.validate("v0.1.1").returncode, 0)


class LinuxPackage(unittest.TestCase):
    def test_archive_contains_binary_notices_and_matching_checksum(self):
        spec = importlib.util.spec_from_file_location("package_linux", SCRIPTS / "package-linux.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest(root)
            target = root / "target/release"
            target.mkdir(parents=True)
            (target / "minmark").write_bytes(b"test executable")
            (target / "minmark").chmod(0o755)
            (target / "minmark_export").write_bytes(b"test executable")
            (target / "minmark_export").chmod(0o755)
            for filename in ["LICENSE", "NOTICE", "README.md", "BUILDING.md", "CHANGELOG.md"]:
                (root / filename).write_text(filename)
            dep = root / "font-dependency"
            dep.mkdir()
            (dep / "NOTICE").write_text("font license and copyright")
            metadata = {"packages": [{"name": "typst-assets", "version": "0.13.1",
                        "source": "registry", "manifest_path": str(dep / "Cargo.toml"),
                        "license": "Apache-2.0"}]}
            with patch.object(module, "ROOT", root), \
                 patch.dict(os.environ, clear=True), \
                 patch.object(module.platform, "system", return_value="Linux"), \
                 patch.object(module.platform, "machine", return_value="x86_64"), \
                 patch.object(module.subprocess, "check_output",
                              side_effect=["libc found\n", "libc found\n",
                                           json.dumps(metadata)]):
                module.main()
            archive = root / "dist/minmark-0.1.0-linux-x86_64.tar.gz"
            self.assertEqual((root / "dist/SHA256SUMS").read_text(),
                             f"{hashlib.sha256(archive.read_bytes()).hexdigest()}  {archive.name}\n")
            with tarfile.open(archive) as tar:
                prefix = "minmark-0.1.0-linux-x86_64/"
                self.assertEqual(tar.getmember(prefix + "minmark").mode & 0o111, 0o111)
                self.assertEqual(tar.getmember(prefix + "minmark_export").mode & 0o111, 0o111)
                self.assertEqual(tar.extractfile(prefix + "third-party/typst-assets-0.13.1/NOTICE").read(),
                                 b"font license and copyright")
                self.assertIn(prefix + "INSTALL.txt", tar.getnames())
                install = tar.extractfile(prefix + "INSTALL.txt").read().decode()
                self.assertIn("minmark_export", install)
                libraries = tar.extractfile(prefix + "shared-libraries.txt").read().decode()
                self.assertIn("== minmark_export ==", libraries)


def load_script(name, filename):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def notices_fixture(root):
    """Dependencias falsas (con licencias) y su metadata de cargo."""
    dep = root / "dependency"
    dep.mkdir()
    (dep / "LICENSE").write_text("dependency license")
    typst = root / "typst-assets"
    typst.mkdir()
    (typst / "NOTICE").write_text("font license and copyright")
    metadata = {"packages": [
        {"name": "dependency", "version": "1.0.0",
         "source": "registry+https://example.invalid",
         "manifest_path": str(dep / "Cargo.toml"), "license": "MIT",
         "repository": "https://example.invalid/dependency"},
        {"name": "typst-assets", "version": "0.13.1",
         "source": "registry+https://example.invalid",
         "manifest_path": str(typst / "Cargo.toml"),
         "license": "Apache-2.0"},
        {"name": "minmark-ui", "version": "0.1.0", "source": None,
         "manifest_path": str(root / "ui" / "Cargo.toml"),
         "license": "Apache-2.0"},
    ]}
    return metadata


def minimal_pe():
    """PE x64 mínimo con una tabla de importaciones y otra de delay-import."""
    e_lfanew = 0x80
    coff = e_lfanew + 4
    opt = coff + 20
    size_opt = 240
    header = opt + size_opt
    raw_ptr, raw_size, va = 0x200, 0x400, 0x1000
    data = bytearray(0x600)
    data[0:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, e_lfanew)
    data[e_lfanew:e_lfanew + 4] = b"PE\0\0"
    struct.pack_into("<HHIIIHH", data, coff, 0x8664, 1, 0, 0, 0, size_opt, 0x22)
    struct.pack_into("<H", data, opt, 0x20B)
    struct.pack_into("<I", data, opt + 108, 16)
    struct.pack_into("<II", data, opt + 120, va, 0x60)
    struct.pack_into("<II", data, opt + 112 + 13 * 8, va + 0x40, 0x40)
    data[header:header + 8] = b".rdata\0\0"
    struct.pack_into("<IIII", data, header + 8, raw_size, va, raw_size, raw_ptr)
    struct.pack_into("<IIIII", data, 0x200, 0, 0, 0, 0x1100, 0)
    struct.pack_into("<IIIII", data, 0x214, 0, 0, 0, 0x1110, 0)
    struct.pack_into("<IIIIIIII", data, 0x240, 1, 0x1120, 0, 0, 0, 0, 0, 0)
    data[0x300:0x30D] = b"TESTDLL1.dll\0"
    data[0x310:0x31D] = b"TESTDLL2.dll\0"
    data[0x320:0x32B] = b"DELAY1.dll\0"
    return bytes(data)


class PeImportParsing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_script("package_windows", "package-windows.py")

    def test_reads_import_and_delay_import_tables(self):
        with tempfile.TemporaryDirectory() as temp:
            pe = Path(temp) / "fake.exe"
            pe.write_bytes(minimal_pe())
            self.assertEqual(set(self.module.parse_pe_imports(pe)),
                             {"TESTDLL1.dll", "TESTDLL2.dll", "DELAY1.dll"})

    def test_rejects_non_pe_file(self):
        with tempfile.TemporaryDirectory() as temp:
            plain = Path(temp) / "plain.bin"
            plain.write_bytes(b"not an executable")
            with self.assertRaises(ValueError):
                self.module.parse_pe_imports(plain)


class WindowsPackage(unittest.TestCase):
    def test_gtk_schemas_are_included_and_compiled(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            prefix = root / "gtk"
            schemas = prefix / "share/glib-2.0/schemas"
            schemas.mkdir(parents=True)
            (schemas / "org.gtk.gtk4.Settings.FileChooser.gschema.xml").write_text("schema")
            (prefix / "bin").mkdir()
            compiler = prefix / "bin/glib-compile-schemas.exe"
            compiler.write_bytes(b"fixture")
            stage = root / "paquete con espacios á"
            stage.mkdir()
            destination = stage / "share/glib-2.0/schemas"

            def compile_schemas(command, **kwargs):
                self.assertEqual(command, [str(compiler), "--strict", str(destination)])
                self.assertTrue(kwargs["check"])
                (destination / "gschemas.compiled").write_bytes(b"compiled")

            with patch.object(self.module.subprocess, "run", side_effect=compile_schemas):
                self.module.stage_gtk_resources(stage, {"gtk-4-1.dll": prefix / "bin/gtk-4-1.dll"})
            self.assertEqual((destination / "gschemas.compiled").read_bytes(), b"compiled")
            self.assertTrue((destination / "org.gtk.gtk4.Settings.FileChooser.gschema.xml").is_file())

    def test_missing_gtk_resources_stop_packaging(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with self.assertRaises(SystemExit):
                self.module.stage_gtk_resources(root, {"gtk-4-1.dll": root / "bin/gtk-4-1.dll"})
            with self.assertRaises(SystemExit):
                self.module.stage_gtk_resources(root, {})

    def test_package_checks_do_not_inherit_build_resources(self):
        with patch.dict(os.environ, {"GSETTINGS_SCHEMA_DIR": "build/schemas",
                                    "GTK_PATH": "build/gtk", "XDG_DATA_DIRS": "build/share",
                                    "PATH": "build/bin", "SystemRoot": "Windows"}):
            env = self.module.isolated_environment(Path("package/minmark.exe"))
        self.assertNotIn("GSETTINGS_SCHEMA_DIR", env)
        self.assertNotIn("GTK_PATH", env)
        self.assertNotIn("XDG_DATA_DIRS", env)
        self.assertNotIn("build/bin", env["PATH"])
        self.assertIn("package", env["PATH"])

    @classmethod
    def setUpClass(cls):
        cls.module = load_script("package_windows", "package-windows.py")

    def test_msi_wxs_is_valid_xml_with_expected_authoring(self):
        source = self.module.msi_wxs(
            "0.1.0", Path(r"C:\stage\minmark-0.1.0-windows-x86_64"))
        minidom.parseString(source)
        self.assertIn('UpgradeCode="{39C00825-AAA6-5B48-9A1E-76E2B66F043C}"', source)
        self.assertIn('Scope="perMachine"', source)
        self.assertIn('Include="C:\\stage\\minmark-0.1.0-windows-x86_64\\**"', source)
        self.assertIn('Target="[INSTALLFOLDER]minmark.exe"', source)
        self.assertIn('<MediaTemplate EmbedCab="yes" />', source)

    def test_bundle_wxs_detects_webview2_and_embeds_payloads(self):
        source = self.module.bundle_wxs(
            "0.1.0", Path(r"C:\stage\minmark-0.1.0-windows-x86_64.msi"),
            Path(r"C:\cache\MicrosoftEdgeWebView2RuntimeInstallerX64.exe"))
        minidom.parseString(source)
        self.assertIn('UpgradeCode="{1B534783-AC47-59D1-9C70-FE73D65FDEB5}"', source)
        self.assertIn("{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}", source)
        self.assertIn('DetectCondition="WebView2RuntimeInstalled"', source)
        self.assertIn('InstallArguments="/silent /install"', source)
        self.assertIn('Permanent="yes"', source)
        self.assertIn('Theme="hyperlinkLicense"', source)
        self.assertIn('Compressed="yes"', source)

    def test_system_dll_classification(self):
        with tempfile.TemporaryDirectory() as temp:
            system32 = Path(temp)
            (system32 / "kernel32.dll").write_bytes(b"")
            (system32 / "vcruntime140.dll").write_bytes(b"")
            self.assertTrue(self.module.is_system_dll("kernel32.dll", system32))
            self.assertTrue(
                self.module.is_system_dll("api-ms-win-core-l1-1-0.dll", system32))
            # El runtime de VC++ se empaqueta aunque exista en System32.
            self.assertFalse(self.module.is_system_dll("vcruntime140.dll", system32))
            self.assertFalse(self.module.is_system_dll("libgtk-4-1.dll", system32))

    def test_install_text_documents_requirements_and_privacy(self):
        text = self.module.install_text("0.1.0")
        self.assertIn("Windows 10 or 11", text)
        self.assertIn("WebView2", text)
        self.assertIn("no telemetry", text)
        self.assertIn("minmark-0.1.0-windows-x86_64.exe", text)
        self.assertIn("minmark_export.exe", text)

    def test_collect_dlls_for_merges_closures_and_rejects_conflicts(self):
        exes = [Path("minmark.exe"), Path("minmark_export.exe")]
        closures = [{"libgtk-4-1.dll": Path("gtk/libgtk-4-1.dll")},
                    {"libgcc_s_seh-1.dll": Path("gtk/libgcc_s_seh-1.dll")}]
        with patch.object(self.module, "collect_dlls", side_effect=closures):
            merged = self.module.collect_dlls_for(exes)
        self.assertEqual(merged, {
            "libgtk-4-1.dll": Path("gtk/libgtk-4-1.dll"),
            "libgcc_s_seh-1.dll": Path("gtk/libgcc_s_seh-1.dll")})
        # Un mismo nombre con dos orígenes distintos detendría el paquete.
        conflicting = [{"shared.dll": Path("a/shared.dll")},
                       {"shared.dll": Path("b/shared.dll")}]
        with patch.object(self.module, "collect_dlls", side_effect=conflicting):
            with self.assertRaises(SystemExit):
                self.module.collect_dlls_for(exes)

    def test_smoke_export_requires_usage_and_exit_zero(self):
        good = subprocess.CompletedProcess([], 0,
                                           stdout="uso: minmark_export <carpeta> ...\n",
                                           stderr="")
        with patch.object(self.module, "isolated_environment", return_value={}), \
             patch.object(self.module.subprocess, "run", return_value=good):
            self.module.smoke_export(Path("minmark_export.exe"), Path("."))
        broken = subprocess.CompletedProcess([], 1, stdout="",
                                             stderr="0xC0000135 DLL ausente")
        with patch.object(self.module, "isolated_environment", return_value={}), \
             patch.object(self.module.subprocess, "run", return_value=broken):
            with self.assertRaises(SystemExit):
                self.module.smoke_export(Path("minmark_export.exe"), Path("."))

    def test_stage_notices_inventory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            metadata = notices_fixture(root)
            stage = root / "stage"
            stage.mkdir()
            self.module.stage_notices(stage, metadata)
            self.assertEqual(
                (stage / "third-party/dependency-1.0.0/LICENSE").read_text(),
                "dependency license")
            self.assertEqual(
                (stage / "third-party/typst-assets-0.13.1/NOTICE").read_text(),
                "font license and copyright")
            inventory = json.loads(
                (stage / "third-party/inventory.json").read_text())
            self.assertEqual([entry["name"] for entry in inventory],
                             ["dependency", "typst-assets"])

    def test_stage_notices_requires_font_notice(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            dep = root / "dependency"
            dep.mkdir()
            (dep / "LICENSE").write_text("dependency license")
            metadata = {"packages": [
                {"name": "dependency", "version": "1.0.0",
                 "source": "registry+https://example.invalid",
                 "manifest_path": str(dep / "Cargo.toml"), "license": "MIT"},
            ]}
            stage = root / "stage"
            stage.mkdir()
            with self.assertRaises(SystemExit):
                self.module.stage_notices(stage, metadata)


    def test_zip_member_clamps_pre_1980_timestamps(self):
        # El formato ZIP no admite fechas anteriores a 1980 y los LICENSE del
        # registro de crates las traen: se acotan sin romper el empaquetado.
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "raro.dll"
            path.write_bytes(b"contenido")
            os.utime(path, (0, 0))
            info, data = self.module.zip_member(path, "pkg/raro.dll")
        self.assertEqual(info.date_time, (1980, 1, 1, 0, 0, 0))
        self.assertEqual(info.compress_type, zipfile.ZIP_DEFLATED)
        self.assertEqual(data, b"contenido")

    def test_zip_member_keeps_current_timestamps(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "normal.dll"
            path.write_bytes(b"ok")
            info, _ = self.module.zip_member(path, "pkg/normal.dll")
            self.assertEqual(info.date_time,
                             time.localtime(path.stat().st_mtime)[:6])


class MacosPackage(unittest.TestCase):
    def test_preview_timeout_preserves_diagnostic_phase(self):
        failure = subprocess.TimeoutExpired("minmark", 1,
                                            output=b"preview-check: fase fichero/selector-guardar\n",
                                            stderr=b"native dialog blocked\n")
        with patch.object(self.module.subprocess, "run", side_effect=failure):
            with self.assertRaises(SystemExit) as result:
                self.module.check_preview(Path("minmark"), Path("."), 1)
        self.assertIn("selector-guardar", str(result.exception))
        self.assertIn("native dialog blocked", str(result.exception))

    @classmethod
    def setUpClass(cls):
        cls.module = load_script("package_macos", "package-macos.py")

    def test_parse_otool_deps(self):
        text = ("minmark.o:\n"
                "\t/opt/homebrew/opt/gtk4/lib/libgtk-4.1.dylib "
                "(compat version 804.0.0, current version 804.0.0)\n"
                "\t/usr/lib/libSystem.B.dylib "
                "(compat version 1.0.0, current version 1400.0.0)\n"
                "\t@executable_path/../Frameworks/libglib-2.0-0.dylib "
                "(compat version 0.0.0, current version 0.0.0)\n")
        self.assertEqual(self.module.parse_otool_deps(text), [
            "/opt/homebrew/opt/gtk4/lib/libgtk-4.1.dylib",
            "/usr/lib/libSystem.B.dylib",
            "@executable_path/../Frameworks/libglib-2.0-0.dylib",
        ])

    def test_rewrite_plan_keeps_system_paths(self):
        deps = ["/opt/homebrew/opt/gtk4/lib/libgtk-4.1.dylib",
                "/usr/lib/libSystem.B.dylib",
                "/System/Library/Frameworks/Foundation.framework/Foundation",
                "@executable_path/../Frameworks/libyaud.dylib",
                "@rpath/libfoo.dylib"]
        self.assertEqual(
            self.module.rewrite_plan(deps, "@executable_path/../Frameworks/"),
            [("/opt/homebrew/opt/gtk4/lib/libgtk-4.1.dylib",
              "@executable_path/../Frameworks/libgtk-4.1.dylib"),
             ("@rpath/libfoo.dylib",
              "@executable_path/../Frameworks/libfoo.dylib")])
        self.assertEqual(
            self.module.rewrite_plan(deps, "@loader_path/"),
            [("/opt/homebrew/opt/gtk4/lib/libgtk-4.1.dylib",
              "@loader_path/libgtk-4.1.dylib"),
             ("@rpath/libfoo.dylib", "@loader_path/libfoo.dylib")])

    def test_parse_otool_rpaths(self):
        text = """\
minmark:
Load command 8
      cmd LC_RPATH
  cmdsize 48
         path /opt/homebrew/lib (offset 12)
Load command 9
      cmd LC_LOAD_DYLIB
  cmdsize 56
         name /usr/lib/libSystem.B.dylib (offset 24)
"""
        self.assertEqual(self.module.parse_otool_rpaths(text),
                         ["/opt/homebrew/lib"])

    def test_info_plist_round_trips(self):
        plist = self.module.info_plist("0.1.0")
        self.assertEqual(plist["CFBundleExecutable"], "minmark")
        self.assertEqual(plist["CFBundleIdentifier"], "app.minmark")
        self.assertEqual(plist["CFBundleShortVersionString"], "0.1.0")
        restored = plistlib.loads(plistlib.dumps(plist))
        self.assertEqual(restored, plist)

    def test_install_text_notes_ad_hoc_signing(self):
        text = self.module.install_text("0.1.0")
        self.assertIn("Apple Silicon", text)
        self.assertIn("ad-hoc signed in CI", text)
        self.assertIn("Developer ID signing and notarization", text)
        self.assertIn("Gatekeeper", text)
        self.assertIn("WKWebView", text)
        self.assertIn("minmark_export", text)

    def test_stage_notices_inventory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            metadata = notices_fixture(root)
            stage = root / "stage"
            stage.mkdir()
            self.module.stage_notices(stage, metadata)
            self.assertEqual(
                (stage / "third-party/typst-assets-0.13.1/NOTICE").read_text(),
                "font license and copyright")
            inventory = json.loads(
                (stage / "third-party/inventory.json").read_text())
            self.assertEqual([entry["name"] for entry in inventory],
                             ["dependency", "typst-assets"])

    def test_bundle_layout_matches_executable_prefix(self):
        # Las dylibs deben quedar donde resuelve el install name reescrito
        # (@executable_path/../Frameworks visto desde Contents/MacOS) y donde
        # dice INSTALL.txt: minmark.app/Contents/Frameworks. Ambos binarios
        # (editor y CLI) cuelgan de Contents/MacOS.
        app = Path("/tmp/package/minmark.app")
        contents, frameworks, binary, export = self.module.bundle_layout(app)
        self.assertEqual(frameworks, app / "Contents" / "Frameworks")
        self.assertEqual(contents, app / "Contents")
        self.assertEqual(binary, contents / "MacOS" / "minmark")
        self.assertEqual(export, contents / "MacOS" / "minmark_export")
        for exe in (binary, export):
            resolved = Path(os.path.normpath(
                exe.parent /
                self.module.EXECUTABLE_PREFIX[len("@executable_path/"):]))
            self.assertEqual(resolved, frameworks)

    def test_smoke_export_requires_usage_and_exit_zero(self):
        good = subprocess.CompletedProcess([], 0,
                                           stdout="uso: minmark_export <carpeta> ...\n",
                                           stderr="")
        with patch.object(self.module.subprocess, "run", return_value=good):
            self.module.smoke_export(Path("minmark_export"), Path("."))
        broken = subprocess.CompletedProcess([], 1, stdout="",
                                             stderr="dyld: library not loaded")
        with patch.object(self.module.subprocess, "run", return_value=broken):
            with self.assertRaises(SystemExit):
                self.module.smoke_export(Path("minmark_export"), Path("."))


if __name__ == "__main__":
    unittest.main()
