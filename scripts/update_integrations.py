import argparse
import datetime
import hashlib
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit


SITE = Path(__file__).resolve().parents[1]


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args])


CATALOG = "docs/hardware_catalog/"
SOFTWARE_CATEGORIES = (
    "Device drivers and SDKs",
    "Sensor capture",
    "Hardware control",
    "Device communication",
)
STATUSES = ("candidate", "integrated", "unsupported", "retired")
QUALIFICATION_POLICY = {
    "version": 2,
    "integrated_status": "implemented_validated_reviewed",
}
LEGACY_HARDWARE_SCOPE = {
    "espressif-esp32-devkitc": ["uart"],
    "feetech-sts3215": ["position-command", "position-feedback"],
    "hlds-lds-01": ["range-scan"],
    "nvidia-jetson-orin-nano-devkit": ["digital-io"],
    "pjrc-teensy-41": ["usb-serial"],
    "raspberry-pi-5": ["digital-io"],
    "sunplus-spca2281-xwf-1080p": ["image-capture"],
    "ti-lp-am243": ["uart"],
}
LEGACY_ATTESTATION = {
    "basis": "Project owner confirmed existing integrated hardware; historical validation "
    "attestation, not a newly executed or independently reviewed test.",
    "date": "2026-12-25",
    "reference": "https://github.com/joshuarobotics/Joshua/pull/213",
    "reviewed_by": "hsmoon5458",
}


LEGACY_SOFTWARE_SCOPE = {
    "alsa-project-alsa-lib": ["audio-capture"],
    "opencv-opencv": ["image-capture"],
    "openethercatsociety-soem": ["ethercat-host"],
    "openethercatsociety-soes": ["ethercat-device"],
    "pybricks-pybricksdev": ["ble-tooling"],
}
LEGACY_SOFTWARE_ATTESTATION = {
    "basis": "Project owner confirmed existing integrated device software as verified "
    "and integrated; historical validation attestation, not a newly executed "
    "or independently reviewed test.",
    "date": "2026-12-25",
    "reference": "https://github.com/joshuarobotics/Joshua/pull/214",
    "reviewed_by": "hsmoon5458",
}


def reviewed_at(record):
    """Require attributed, ordered review evidence; keep identities out of output."""
    if not all(
        record.get(key) for key in ("validated_at", "validated_by", "review_reference")
    ):
        return None
    value = record["validated_at"]
    if not isinstance(value, str) or not value.endswith("Z"):
        return None
    return datetime.datetime.fromisoformat(value[:-1] + "+00:00")


def qualified(record, paths):
    """A conservative display gate; Joshua's catalog validator owns full schema checks."""
    if record["integration"].get("implemented") is not True:
        return False
    runs = {}
    contexts = {"joshua_hardware"}
    if record["kind"] == "software":
        contexts.add("joshua_software")
    for run in record.get("validation_history", []):
        review_time = reviewed_at(run)
        if not (
            run.get("validation_context") in contexts
            and run.get("provenance") == "complete"
            and run.get("result") == "passed"
            and run.get("review_status") in ("reviewed", "independently_reproduced")
            and review_time
            and all(
                run.get(key) for key in ("started_at", "completed_at", "executed_by")
            )
            and run.get("software", {}).get("joshua_commit")
        ):
            continue
        started = datetime.datetime.fromisoformat(
            run["started_at"].replace("Z", "+00:00")
        )
        completed = datetime.datetime.fromisoformat(
            run["completed_at"].replace("Z", "+00:00")
        )
        if not started <= completed <= review_time:
            continue
        configurations = run.get("setup", {}).get("configuration", [])
        if not any(
            re.fullmatch(r"[0-9a-f]{64}", item.get("sha256") or "")
            for item in configurations
        ):
            continue
        evidence = {
            item["id"]
            for item in run.get("evidence", [])
            if re.fullmatch(r"[0-9a-f]{64}", item.get("sha256") or "")
            and (
                (
                    item.get("availability") == "inline"
                    and isinstance(item.get("notes"), str)
                    and hashlib.sha256(item["notes"].encode()).hexdigest()
                    == item["sha256"]
                )
                or (
                    item.get("availability") == "retained" and item.get("path") in paths
                )
                or (
                    item.get("availability") == "external"
                    and urlsplit(item.get("path", "")).scheme == "https"
                    and urlsplit(item.get("path", "")).netloc
                )
            )
        }
        checks = run.get("checks", [])
        if not checks or any(
            check.get("outcome") != "passed"
            or not check.get("evidence_ids")
            or not set(check["evidence_ids"]) <= evidence
            for check in checks
        ):
            continue
        expected = {
            check["id"]: check["capability"]
            for check in run.get("specification", {}).get("checks", [])
        }
        if set(expected) != {check["check_id"] for check in checks}:
            continue
        runs[run["id"]] = (review_time, set(expected.values()))

    reviews = record.get("support_history", [])
    by_id = {review["id"]: review for review in reviews}
    superseded = set()
    for review in reviews:
        old = by_id.get(review.get("supersedes"))
        if old:
            old_time, new_time = reviewed_at(old), reviewed_at(review)
            if (
                old_time
                and new_time
                and new_time >= old_time
                and set(old["capabilities"]) == set(review["capabilities"])
            ):
                superseded.add(old["id"])
    active = [review for review in reviews if review["id"] not in superseded]
    conflicts = {
        cap
        for review in active
        if review["status"] in ("limited", "unsupported", "regression")
        for cap in review["capabilities"]
    }
    legacy = record["integration"].get("legacy_attestation")
    if record["kind"] == "software":
        legacy_caps = LEGACY_SOFTWARE_SCOPE.get(record["id"])
        legacy_template = LEGACY_SOFTWARE_ATTESTATION
    else:
        legacy_caps = LEGACY_HARDWARE_SCOPE.get(record["id"])
        legacy_template = LEGACY_ATTESTATION
    if legacy:
        if (
            not legacy_caps
            or legacy != dict(legacy_template, capabilities=legacy_caps)
            or not set(legacy_caps) <= set(record.get("capabilities", []))
        ):
            return False
        if not set(legacy_caps) & conflicts:
            return True
    for review in active:
        review_time = reviewed_at(review)
        ids = review.get("run_ids", [])
        capabilities = set(review.get("capabilities", []))
        if (
            review["status"] == "supported"
            and review_time
            and ids
            and capabilities
            and all(ident in runs and runs[ident][0] <= review_time for ident in ids)
            and not capabilities & conflicts
            and capabilities <= set().union(*(runs[ident][1] for ident in ids))
        ):
            return True
    return False


def read_records(root, revision, paths, directory, software, policy):
    records = {}
    for path in sorted(paths):
        if not path.startswith(directory) or not path.endswith(".json"):
            continue
        relative = path[len(directory) :]
        if "/" in relative or relative == "catalog.schema.json":
            continue
        record = json.loads(git(root, "show", revision + ":" + path))
        if (
            record["schema_version"] != 2
            or relative != record["id"] + ".json"
            or (record["kind"] == "software") != software
        ):
            raise ValueError("Invalid catalog device identity: " + path)
        integration = record["integration"]
        if integration["status"] not in STATUSES:
            raise ValueError("Invalid integration status: " + path)
        if policy and not isinstance(integration.get("implemented"), bool):
            raise ValueError("Missing implementation state: " + path)
        implementations = integration.get("implementations", [])
        if integration["status"] == "integrated" or (
            policy and integration["implemented"]
        ):
            if not implementations:
                raise ValueError(
                    "Implemented catalog record needs source paths: " + path
                )
            if any(item not in paths for item in implementations):
                raise ValueError("Missing catalog implementation source: " + path)
        if (
            policy
            and integration["status"] == "integrated"
            and not qualified(record, paths)
        ):
            raise ValueError(
                "Integrated record lacks current qualifying evidence: " + path
            )
        records[record["id"]] = record
    return records


def build(root, revision):
    revision = (
        git(root, "rev-parse", "--verify", revision + "^{commit}").decode().strip()
    )
    targets = json.loads((SITE / "data/integration-targets.json").read_text())
    if targets["schema_version"] != 1:
        raise ValueError("Unsupported target snapshot version")
    datetime.date.fromisoformat(targets["snapshot_date"])
    paths = set(
        git(root, "ls-tree", "-r", "--name-only", revision).decode().splitlines()
    )
    catalog_directory = CATALOG
    if catalog_directory + "catalog.schema.json" not in paths:
        raise ValueError(
            "The selected Joshua revision needs the version 2 hardware catalog"
        )
    marker = catalog_directory + "qualification/policy.json"
    policy = marker in paths
    if policy:
        manifest = json.loads(git(root, "show", revision + ":" + marker))
        if manifest != QUALIFICATION_POLICY or type(manifest["version"]) is not int:
            raise ValueError("Unsupported catalog qualification policy")
    devices = read_records(root, revision, paths, catalog_directory, False, policy)
    software_records = (
        read_records(
            root, revision, paths, catalog_directory + "software/", True, policy
        )
        if policy
        else {}
    )
    if not devices:
        raise ValueError("The hardware catalog must not be empty")
    mapped = set()
    for entry in targets["hardware"]:
        ident = entry.get("catalog_id", entry["id"])
        if ident in mapped:
            raise ValueError("Repeated catalog mapping: " + ident)
        mapped.add(ident)
    exclusions = targets.get("coverage_exclusions", {})
    categories = {
        "board": "Compute & boards",
        "host": "Compute & boards",
        "camera": "Cameras",
        "actuator": "Actuators",
        "sensor": "Sensors",
        "motor_driver": "Motor controllers",
        "assembly": "Robot assemblies",
        "transport_adapter": "Communication adapters",
        "power": "Power",
        "other": "Other hardware",
    }
    for ident, device in sorted(devices.items()):
        if ident not in mapped:
            targets["hardware"].append(
                {
                    "id": ident,
                    "name": device["model"],
                    "vendor": device["manufacturer"],
                    "category": categories[device["kind"]],
                    "source_url": "https://github.com/joshuarobotics/Joshua/blob/"
                    + revision
                    + "/"
                    + catalog_directory
                    + ident
                    + ".json",
                    "aliases": device["aliases"],
                    "catalog_id": ident,
                }
            )
    software_ids = {entry["id"] for entry in targets["software"]}
    for ident, record in sorted(software_records.items()):
        if ident not in software_ids:
            details = record["category_details"]
            targets["software"].append(
                {
                    "id": ident,
                    "name": record["model"],
                    "vendor": record["manufacturer"],
                    "category": details["category"],
                    "description": details["description"],
                    "source_url": "https://github.com/joshuarobotics/Joshua/blob/"
                    + revision
                    + "/"
                    + catalog_directory
                    + "software/"
                    + ident
                    + ".json",
                    "aliases": record["aliases"],
                }
            )
    result = {
        "snapshot_date": targets["snapshot_date"],
        "joshua_revision": revision,
        "qualification_policy_version": 2 if policy else 0,
    }
    repository = "https://github.com/joshuarobotics/Joshua/blob/" + revision + "/"
    for kind in ("hardware", "software"):
        entries = []
        identities = set()
        implementations = set()
        for target in targets[kind]:
            entry = dict(target)
            ident = entry["id"]
            if (
                not re.fullmatch(r"[a-z][a-z0-9_-]{0,127}", ident)
                or ident in identities
            ):
                raise ValueError("Invalid or repeated target identity: " + ident)
            identities.add(ident)
            if any(
                not isinstance(entry[k], str) or not entry[k].strip()
                for k in ("name", "vendor", "category")
            ):
                raise ValueError("Missing target name, vendor or category: " + ident)
            source = urlsplit(entry["source_url"])
            if source.scheme != "https" or not source.netloc:
                raise ValueError("A target needs an HTTPS primary source: " + ident)
            if not isinstance(entry["aliases"], list) or any(
                not isinstance(alias, str) for alias in entry["aliases"]
            ):
                raise ValueError("Invalid aliases: " + ident)
            entry["integrated"] = False
            entry["status"] = "candidate"
            entry["counts_toward_coverage"] = True
            entry["implementation_url"] = None
            if kind == "hardware":
                catalog_id = entry.get("catalog_id", ident)
                if not re.fullmatch(r"[a-z][a-z0-9_-]{0,127}", catalog_id):
                    raise ValueError("Invalid catalog identity: " + ident)
                path = "docs/hardware_catalog/" + catalog_id + ".json"
                if entry.get("catalog_id") and path not in paths:
                    raise ValueError(
                        "Catalog mapping is missing at the selected revision: " + path
                    )
                if path in paths:
                    device = devices[catalog_id]
                    if device["schema_version"] != 2 or device["id"] != catalog_id:
                        raise ValueError("Unsupported device record: " + path)
                    entry["capabilities"] = device.get("capabilities", [])
                    entry["status"] = device["integration"]["status"]
                    if not policy and entry["status"] == "integrated":
                        entry["status"] = "candidate"
                    entry["integrated"] = entry["status"] == "integrated"
                    if entry["integrated"] and device["integration"].get(
                        "legacy_attestation"
                    ):
                        entry["qualification_basis"] = (
                            "owner-attested historical validation"
                        )
                    if catalog_id in exclusions:
                        if (
                            not isinstance(exclusions[catalog_id], str)
                            or not exclusions[catalog_id].strip()
                        ):
                            raise ValueError(
                                "A coverage exclusion needs a reason: " + catalog_id
                            )
                        entry["counts_toward_coverage"] = False
                        entry["coverage_exclusion"] = exclusions[catalog_id]
                    entry["implementation_url"] = repository + path
                    entry["aliases"] = sorted(set(entry["aliases"] + device["aliases"]))
            else:
                record = software_records.get(ident)
                if record:
                    details = record["category_details"]
                    entry["name"] = record["model"]
                    entry["vendor"] = record["manufacturer"]
                    entry["category"] = details["category"]
                    entry["description"] = details["description"]
                    entry["aliases"] = sorted(set(entry["aliases"] + record["aliases"]))
                    entry["capabilities"] = record.get("capabilities", [])
                    entry["status"] = record["integration"]["status"]
                    entry["integrated"] = entry["status"] == "integrated"
                    if entry["integrated"] and record["integration"].get(
                        "legacy_attestation"
                    ):
                        entry["qualification_basis"] = (
                            "owner-attested historical validation"
                        )
                    entry["implementation_url"] = (
                        repository + catalog_directory + "software/" + ident + ".json"
                    )
                else:
                    path = entry.get("joshua_source")
                    if path:
                        if path not in paths:
                            raise ValueError(
                                "Software mapping is missing at the selected revision: "
                                + path
                            )
                        entry["implementation_url"] = repository + path
                if entry["category"] not in SOFTWARE_CATEGORIES:
                    raise ValueError(
                        "Software must directly serve device I/O: " + ident
                    )
            if entry["integrated"]:
                if entry["implementation_url"] in implementations:
                    raise ValueError(
                        "Two targets count the same implementation: " + ident
                    )
                implementations.add(entry["implementation_url"])
            entries.append(entry)
        if not entries or not any(e["counts_toward_coverage"] for e in entries):
            raise ValueError("The coverage target set must not be empty: " + kind)
        result[kind] = entries
    return result


def main():
    parser = argparse.ArgumentParser(
        description="Build the site's catalog from a committed Joshua revision"
    )
    parser.add_argument("--joshua-root", type=Path, required=True)
    parser.add_argument("--revision", default="HEAD")
    args = parser.parse_args()
    data = build(args.joshua_root, args.revision)
    output = SITE / "js/integrations-data.js"
    output.write_text(
        "window.JOSHUA_INTEGRATIONS = "
        + json.dumps(data, ensure_ascii=False, indent=2)
        + ";\n"
    )
    for kind in ("hardware", "software"):
        entries = data[kind]
        counted = [entry for entry in entries if entry["counts_toward_coverage"]]
        print(
            f"{kind}: {sum(entry['integrated'] for entry in counted)}/{len(counted)}; {len(entries)} searchable"
        )


if __name__ == "__main__":
    main()
