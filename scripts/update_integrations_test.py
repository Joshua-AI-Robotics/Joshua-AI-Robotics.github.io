import copy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import update_integrations as generator


class CatalogGenerationTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        root = Path(self.temporary.name)
        self.repository = root / "joshua"
        self.site = root / "site"
        self.repository.mkdir()
        (self.site / "data").mkdir(parents=True)
        self.git("init", "-q")
        self.device = {
            "schema_version": 2,
            "id": "vendor-board",
            "kind": "board",
            "manufacturer": "Vendor",
            "model": "Board",
            "aliases": ["Original board"],
            "integration": {
                "status": "integrated",
                "implementations": ["robot/board.cc"],
            },
        }
        self.targets = {
            "schema_version": 1,
            "snapshot_date": "2026-11-18",
            "hardware": [
                {
                    "id": "legacy-board",
                    "catalog_id": "vendor-board",
                    "name": "Board",
                    "vendor": "Vendor",
                    "category": "Compute & boards",
                    "source_url": "https://example.test/board",
                    "aliases": [],
                }
            ],
            "software": [
                {
                    "id": "capture-library",
                    "name": "Capture",
                    "vendor": "Vendor",
                    "category": "Sensor capture",
                    "source_url": "https://example.test/capture",
                    "aliases": [],
                    "joshua_source": "robot/capture.cc",
                }
            ],
        }
        self.write_targets()
        self.write("docs/hardware_catalog/catalog.schema.json", "{}")
        self.write_device(self.device)
        self.write("robot/board.cc", "int board_driver;\n")
        self.write("robot/capture.cc", "int capture_driver;\n")
        self.commit()

    def git(self, *args):
        return subprocess.check_output(
            [
                "git",
                "-c",
                "user.name=Catalog test",
                "-c",
                "user.email=catalog-test@example.test",
                "-c",
                "commit.gpgsign=false",
                "-c",
                "core.hooksPath=/dev/null",
                "-C",
                str(self.repository),
                *args,
            ]
        )

    def write(self, path, content):
        destination = self.repository / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(content)

    def write_device(self, device):
        self.write(
            "docs/hardware_catalog/" + device["id"] + ".json", json.dumps(device)
        )

    def write_targets(self):
        (self.site / "data/integration-targets.json").write_text(
            json.dumps(self.targets)
        )

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-qm", "Catalog fixture")

    def build(self):
        with patch.object(generator, "SITE", self.site):
            return generator.build(self.repository, "HEAD")

    def test_committed_snapshot_aliases_and_determinism(self):
        result = self.build()
        self.assertEqual(result, self.build())
        self.assertEqual(len(result["hardware"]), 1)
        board = result["hardware"][0]
        self.assertEqual(board["status"], "candidate")
        self.assertFalse(board["integrated"])
        self.assertFalse(result["software"][0]["integrated"])
        self.assertEqual(result["qualification_policy_version"], 0)
        self.assertTrue(board["counts_toward_coverage"])
        self.assertIn("Original board", board["aliases"])
        repository = (
            "https://github.com/joshuarobotics/Joshua/blob/"
            + result["joshua_revision"]
            + "/"
        )
        self.assertEqual(
            board["implementation_url"],
            repository + "docs/hardware_catalog/vendor-board.json",
        )
        self.assertEqual(
            result["software"][0]["implementation_url"], repository + "robot/capture.cc"
        )
        self.device["integration"]["status"] = "retired"
        self.write_device(self.device)
        self.assertEqual(self.build(), result)

    def test_new_catalog_device_appears_without_website_edit(self):
        original = (self.site / "data/integration-targets.json").read_bytes()
        device = copy.deepcopy(self.device)
        device.update(id="new-camera", kind="camera", model="New camera")
        self.write_device(device)
        self.commit()
        result = self.build()
        camera = next(e for e in result["hardware"] if e["id"] == "new-camera")
        self.assertEqual(camera["category"], "Cameras")
        self.assertFalse(camera["integrated"])
        self.assertTrue(camera["counts_toward_coverage"])
        self.assertEqual(
            (self.site / "data/integration-targets.json").read_bytes(), original
        )

    def enable_policy(self):
        self.write(
            "docs/hardware_catalog/qualification/policy.json",
            json.dumps(generator.QUALIFICATION_POLICY),
        )
        self.device["integration"].update(status="candidate", implemented=True)
        self.write_device(self.device)

    def qualification_record(self, record):
        # Entirely synthetic acceptance fixture, not a real qualification.
        from hashlib import sha256

        record = copy.deepcopy(record)
        record["integration"].update(status="integrated", implemented=True)
        record["validation_history"] = [
            {
                "id": "fixture-run",
                "validation_context": (
                    "joshua_software"
                    if record["kind"] == "software"
                    else "joshua_hardware"
                ),
                "provenance": "complete",
                "result": "passed",
                "review_status": "reviewed",
                "started_at": "2026-11-18T00:00:00Z",
                "completed_at": "2026-11-18T00:01:00Z",
                "executed_by": "Synthetic operator",
                "validated_at": "2026-11-18T00:02:00Z",
                "validated_by": "Synthetic reviewer",
                "review_reference": "fixture",
                "software": {"joshua_commit": "0" * 40},
                "setup": {"configuration": [{"sha256": "1" * 64}]},
                "checks": [
                    {
                        "check_id": "check",
                        "outcome": "passed",
                        "evidence_ids": ["fixture"],
                    }
                ],
                "evidence": [
                    {
                        "id": "fixture",
                        "availability": "inline",
                        "notes": "synthetic fixture",
                        "sha256": sha256(b"synthetic fixture").hexdigest(),
                    }
                ],
                "specification": {
                    "checks": [{"id": "check", "capability": "fixture-capability"}]
                },
            }
        ]
        record["support_history"] = [
            {
                "id": "fixture-assessment",
                "status": "supported",
                "capabilities": ["fixture-capability"],
                "run_ids": ["fixture-run"],
                "validated_at": "2026-11-18T00:03:00Z",
                "validated_by": "Synthetic reviewer",
                "review_reference": "fixture",
                "supersedes": None,
            }
        ]
        return record

    def software_record(self, ident="capture-library"):
        return {
            "schema_version": 2,
            "id": ident,
            "kind": "software",
            "manufacturer": "Vendor",
            "model": "Capture",
            "aliases": ["Record alias"],
            "capabilities": ["fixture-capability"],
            "category_details": {
                "category": "Sensor capture",
                "description": "Synthetic device software",
            },
            "integration": {
                "status": "candidate",
                "implemented": True,
                "implementations": ["robot/capture.cc"],
            },
        }

    def write_software(self, record):
        self.write(
            "docs/hardware_catalog/software/" + record["id"] + ".json",
            json.dumps(record),
        )

    def test_legacy_attestation_requires_exact_existing_model_and_scope(self):
        record = copy.deepcopy(self.device)
        record.update(id="pjrc-teensy-41", capabilities=["usb-serial"])
        record["integration"].update(
            implemented=True,
            legacy_attestation=dict(
                generator.LEGACY_ATTESTATION, capabilities=["usb-serial"]
            ),
        )
        self.assertTrue(generator.qualified(record, set()))
        record["id"] = "unlisted-board"
        self.assertFalse(generator.qualified(record, set()))
        record["id"] = "pjrc-teensy-41"
        record["kind"] = "software"
        self.assertFalse(generator.qualified(record, set()))

    def test_software_owner_attestation_exact_scope_and_conflict(self):
        self.enable_policy()
        for ident, caps in generator.LEGACY_SOFTWARE_SCOPE.items():
            with self.subTest(ident=ident):
                record = self.software_record(ident)
                record["capabilities"] = caps
                record["integration"].update(
                    status="integrated",
                    legacy_attestation=dict(
                        generator.LEGACY_SOFTWARE_ATTESTATION, capabilities=caps
                    ),
                )
                self.assertTrue(generator.qualified(record, set()))
                self.write_software(record)
                invalid = copy.deepcopy(record)
                invalid["id"] = "new-software"
                self.assertFalse(generator.qualified(invalid, set()))
                invalid = copy.deepcopy(record)
                invalid["integration"]["legacy_attestation"]["reference"] = (
                    generator.LEGACY_ATTESTATION["reference"]
                )
                self.assertFalse(generator.qualified(invalid, set()))
                invalid = copy.deepcopy(record)
                invalid["integration"]["legacy_attestation"]["capabilities"] = [
                    "unrelated"
                ]
                self.assertFalse(generator.qualified(invalid, set()))
                invalid = copy.deepcopy(record)
                invalid["integration"]["implemented"] = False
                self.assertFalse(generator.qualified(invalid, set()))
                for status in ("limited", "unsupported", "regression"):
                    contradictory = copy.deepcopy(record)
                    contradictory["support_history"] = [
                        {
                            "id": "unresolved-negative",
                            "status": status,
                            "capabilities": caps,
                        }
                    ]
                    self.assertFalse(generator.qualified(contradictory, set()))
        self.commit()
        result = self.build()
        qualified = [entry for entry in result["software"] if entry["integrated"]]
        self.assertEqual(len(qualified), 5)
        self.assertTrue(
            all(
                entry["qualification_basis"] == "owner-attested historical validation"
                for entry in qualified
            )
        )
        self.assertNotIn("hsmoon5458", json.dumps(result))

    def test_policy_imports_and_qualifies_only_authoritative_records(self):
        self.enable_policy()
        self.write_device(self.qualification_record(self.device))
        self.write_software(self.qualification_record(self.software_record()))
        self.write_software(self.software_record("another-candidate"))
        self.commit()
        result = self.build()
        self.assertEqual(result["qualification_policy_version"], 2)
        self.assertTrue(result["hardware"][0]["integrated"])
        software = {entry["id"]: entry for entry in result["software"]}
        self.assertEqual(set(software), {"capture-library", "another-candidate"})
        self.assertTrue(software["capture-library"]["integrated"])
        self.assertFalse(software["another-candidate"]["integrated"])
        self.assertIn("Record alias", software["capture-library"]["aliases"])
        self.assertTrue(
            software["capture-library"]["implementation_url"].endswith(
                "/software/capture-library.json"
            )
        )
        self.assertNotIn("Synthetic reviewer", json.dumps(result))

    def test_policy_legacy_mapping_never_positive(self):
        self.enable_policy()
        self.commit()
        result = self.build()
        self.assertFalse(result["hardware"][0]["integrated"])
        self.assertFalse(result["software"][0]["integrated"])
        self.assertTrue(
            result["software"][0]["implementation_url"].endswith("/robot/capture.cc")
        )

    def test_integrated_record_requires_current_reviewed_evidence(self):
        self.enable_policy()
        fixture = self.qualification_record(self.device)
        for failure in (
            "status",
            "context",
            "provenance",
            "review",
            "evidence",
            "configuration",
            "support",
            "conflict",
        ):
            with self.subTest(failure=failure):
                record = copy.deepcopy(fixture)
                run = record["validation_history"][0]
                if failure == "status":
                    record["integration"]["implemented"] = False
                elif failure == "context":
                    run["validation_context"] = "joshua_software"
                elif failure == "provenance":
                    run["provenance"] = "historical"
                elif failure == "review":
                    run["review_status"] = "unreviewed"
                elif failure == "evidence":
                    run["evidence"][0]["availability"] = "not_retained"
                elif failure == "configuration":
                    run["setup"]["configuration"] = []
                elif failure == "support":
                    record["support_history"][0]["capabilities"] = ["untested"]
                else:
                    negative = dict(
                        record["support_history"][0],
                        id="regression",
                        status="regression",
                    )
                    record["support_history"].append(negative)
                self.write_device(record)
                self.commit()
                with self.assertRaisesRegex(ValueError, "qualifying evidence"):
                    self.build()

    def test_unsupported_policy_is_rejected(self):
        self.enable_policy()
        self.write("docs/hardware_catalog/qualification/policy.json", '{"version": 99}')
        self.commit()
        with self.assertRaisesRegex(ValueError, "qualification policy"):
            self.build()

    def test_candidates_and_catalog_statuses_are_preserved(self):
        candidate = copy.deepcopy(self.targets["hardware"][0])
        candidate.update(
            id="vendor-future", catalog_id="vendor-future", name="Future board"
        )
        candidate.pop("catalog_id")
        self.targets["hardware"].append(candidate)
        self.write_targets()
        self.device["integration"]["status"] = "unsupported"
        self.write_device(self.device)
        self.commit()
        result = self.build()
        self.assertEqual(
            [e["status"] for e in result["hardware"]], ["unsupported", "candidate"]
        )
        self.assertFalse(any(e["integrated"] for e in result["hardware"]))

    def test_excluded_family_remains_searchable(self):
        extra = copy.deepcopy(self.targets["hardware"][0])
        extra.update(id="vendor-future", name="Future board")
        extra.pop("catalog_id")
        self.targets["hardware"].append(extra)
        self.targets["coverage_exclusions"] = {
            "vendor-board": "Family overlaps named variants"
        }
        self.write_targets()
        entry = self.build()["hardware"][0]
        self.assertFalse(entry["counts_toward_coverage"])
        self.assertEqual(entry["coverage_exclusion"], "Family overlaps named variants")

    def test_invalid_target_snapshots_are_rejected(self):
        original = copy.deepcopy(self.targets)
        for invalid in ("identity", "mapping", "category", "source", "implementation"):
            with self.subTest(invalid=invalid):
                self.targets = copy.deepcopy(original)
                if invalid == "identity":
                    self.targets["software"].append(
                        copy.deepcopy(self.targets["software"][0])
                    )
                elif invalid == "mapping":
                    entry = copy.deepcopy(self.targets["hardware"][0])
                    entry["id"] = "duplicate-alias"
                    self.targets["hardware"].append(entry)
                elif invalid == "category":
                    self.targets["software"][0]["category"] = "Simulation"
                elif invalid == "source":
                    self.targets["software"][0]["source_url"] = "javascript:alert(1)"
                else:
                    self.targets["software"][0]["joshua_source"] = "missing.cc"
                self.write_targets()
                with self.assertRaises(ValueError):
                    self.build()

    def test_missing_catalog_and_false_support_fail_closed(self):
        self.device["integration"]["implementations"] = []
        self.write_device(self.device)
        self.commit()
        with self.assertRaises(ValueError):
            self.build()
        self.git("rm", "docs/hardware_catalog/catalog.schema.json")
        self.commit()
        with self.assertRaisesRegex(ValueError, "version 2 hardware catalog"):
            self.build()


if __name__ == "__main__":
    unittest.main()
