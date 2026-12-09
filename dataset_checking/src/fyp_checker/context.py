"""Compile the nine audited research context YAML files into one normalized catalog.

Evolved from fyp_unified_checker v0.1 (context.py). Changes in v0.2:

* Smart Factory streams are identified by (pair, sensor URI, observation URI); v0.1 keyed them
  by observation URI only, which merged 90 per-pair stream definitions into 38 entries and mixed
  binary/continuous kinds of physically different sensors (e.g. several light barriers share the
  observation URI ``FTOnto#LightBarrierInterrupted``).
* Sensors carry a ``role`` and ``kind`` taxonomy (continuous / binary / circular / text / vector3)
  used by the screening engine to choose kind-appropriate checks.
* The normalized catalog is validated against ``normalized_catalog.schema.json`` (JSON Schema).
* ``scan_static_context_for_leakage`` checks that LLM-facing static files contain no event
  timestamps from the internal event registry and no screening/label vocabulary.

This module NEVER promotes descriptive source text to a hard exclusion rule. Screening rules live in
``configs/screening/<dataset>.yaml`` with explicit provenance.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import yaml

SCHEMA_VERSION = "tsdq-normalized-context-2"
# Datasets with a built-in context reader. Any other key listed in context_index.yaml is read
# with the generic layout (_generic_context); datasets are no longer limited to this list.
CANONICAL_KEYS = (
    "air_quality", "batadal", "bdg2", "etth1", "household_electric_power",
    "metropt3", "penmanshiel_wt08", "smart_factory_iot", "tennessee_eastman_process",
)
KINDS = ("continuous", "binary", "circular", "text", "vector3")


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def sha256_file(path: str | Path, chunk: int = 8 * 1024 * 1024) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fp:
        for block in iter(lambda: fp.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def _unit(v: Any) -> str | None:
    if isinstance(v, dict):
        return v.get("value") if isinstance(v.get("value"), str) else None
    return str(v) if v is not None else None


@dataclass(frozen=True)
class Sensor:
    name: str
    kind: str = "continuous"
    role: str = "measurement"
    unit: str | None = None
    description: str | None = None
    source: str | None = None
    sample_and_hold_minutes: float | None = None
    group: str | None = None


@dataclass
class Dataset:
    key: str
    dataset_id: str
    context_sha256: str
    llm_static_sha256: str
    context_source_path: str
    llm_source_path: str
    cadence_seconds: float | None
    time_column: str | None
    time_format: str | None
    timezone: str | None
    sensors: dict[str, Sensor] = field(default_factory=dict)
    scope_note: str = ""
    format: str = "wide"
    group_columns: list[str] = field(default_factory=list)
    parsing_notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def _sensor(name, kind="continuous", unit=None, desc=None, source=None, hold=None,
            role="measurement", group=None) -> Sensor:
    if kind not in KINDS:
        raise ValueError(f"Unknown sensor kind {kind!r} for {name}")
    return Sensor(str(name), kind, role, _unit(unit), None if desc is None else str(desc),
                  None if source is None else str(source), hold, group)


def smart_factory_stream_id(pair: int | str, sensor_uri: str, observation_uri: str) -> str:
    """Exact, unique stream identifier (no URI shortening, so identifiers stay exact)."""
    return f"pair{int(pair)}|{sensor_uri}|{observation_uri}"


ROLES = ("measurement", "reference_analyzer", "mox_sensor_response", "environmental_covariate",
         "digital_signal", "actuator_status", "hourly_mean", "hourly_derived_statistic",
         "building_meter", "control_variable", "sampled_analyzer", "context_state")


def _generic_context(k: str, d: dict):
    """Context of a dataset added later (any key not in CANONICAL_KEYS).

    Standard layout (see configs/contexts/TEMPLATE/TEMPLATE_context.yaml):
    ``time: {column, format, cadence_seconds, timezone, group_columns}`` and
    ``channels:`` as a list of ``{name, unit, description, kind, role, group, source}``
    (or a mapping name -> fields). Only ``name`` is required per channel.
    """
    chans = d.get("channels")
    if isinstance(chans, dict):
        items = [{"name": n, **(c or {})} for n, c in chans.items()]
    elif isinstance(chans, list):
        items = chans
    else:
        raise ValueError(f"{k}: the context file has no 'channels:' list. A new dataset's context needs "
                         "'time:' and 'channels:' (create it with: python -m fyp_checker new-dataset ...).")
    sensors: dict[str, Sensor] = {}
    for c in items:
        if "name" not in c:
            raise ValueError(f"{k}: a channel in the context has no 'name'")
        n = str(c["name"])
        role = c.get("role") or "measurement"
        if role not in ROLES:
            raise ValueError(f"{k}/{n}: role {role!r} unknown; use one of {', '.join(ROLES)}")
        if n in sensors:
            raise ValueError(f"{k}: channel {n!r} listed twice in the context")
        sensors[n] = _sensor(n, c.get("kind") or "continuous", c.get("unit"), c.get("description"),
                             c.get("source"), c.get("sample_and_hold_minutes"), role=role, group=c.get("group"))
    t = d.get("time") or {}
    cadence = t.get("cadence_seconds")
    return (sensors, t.get("column"), t.get("format"), t.get("timezone"),
            None if cadence is None else float(cadence), list(t.get("group_columns") or []),
            [str(x) for x in (d.get("parsing_notes") or [])])


def _normalize(k: str, id_: str, d: dict, stat: dict, path: str, llm: str, full_hash: str,
               llm_hash: str, scope: str) -> Dataset:
    sensors: dict[str, Sensor] = {}
    time_col, fmt, tz, cadence, groups, datatype, notes = None, None, None, None, [], "wide", []
    if k == "air_quality":
        role_map = {"reference_analyzer": "reference_analyzer",
                    "metal_oxide_sensor_response": "mox_sensor_response",
                    "environmental_covariate": "environmental_covariate"}
        for c in d["channels"]:
            sensors[c["name"]] = _sensor(c["name"], unit=c.get("unit"), desc=c.get("quantity"),
                                         source=c.get("source"), role=role_map.get(c.get("role"), "measurement"),
                                         group=c.get("role"))
        time_col, fmt, cadence = "Date+Time", "%d/%m/%Y %H.%M.%S", 3600
        notes = ["CSV: ';' separator, ',' decimals, documented -200 missing-value marker.",
                 "Time zone / DST semantics unknown (not assumed)."]
    elif k == "household_electric_power":
        for n, c in d["channels"].items():
            sensors[n] = _sensor(n, unit=c.get("units", c.get("units_as_published")),
                                 desc=(c.get("description") or {}).get("value"), source="UCI235",
                                 group="submetering" if n.startswith("Sub_metering") else "global_electrical")
        time_col, fmt, cadence = "Date+Time", "%d/%m/%Y %H:%M:%S", 60
        notes = ["'?' and empty numeric cells mean missing (observed in uploaded file)."]
    elif k == "etth1":
        for n, c in d["channels"].items():
            sensors[n] = _sensor(n, unit=c.get("unit"), desc=c.get("meaning"),
                                 source="official ETDataset README", group=c.get("category"))
        time_col, fmt, cadence = "date", "%Y-%m-%d %H:%M:%S", 3600
    elif k == "metropt3":
        for n, c in d["channels"].items():
            sensors[n] = _sensor(n, "binary" if c.get("kind") == "binary" else "continuous",
                                 c.get("unit"), c.get("meaning"), c.get("source"),
                                 role="digital_signal" if c.get("kind") == "binary" else "measurement",
                                 group=c.get("kind"))
        time_col, fmt, cadence = "timestamp", "%Y-%m-%d %H:%M:%S", 10
        notes = ["Nominal 10 s with observed 9-13 s jitter; COMP=1 means no air intake (off/offloaded)."]
    elif k == "batadal":
        for family, values in d["measured_channels"].items():
            if family not in ("L_T", "flow", "status", "pressure"):
                continue
            kind = "binary" if family == "status" else "continuous"
            unit = "m" if family in ("L_T", "pressure") else "L/s" if family == "flow" else "0/1"
            for n in values:
                sensors[n] = _sensor(n, kind, unit, source="BATADAL documentation",
                                     role="actuator_status" if kind == "binary" else "measurement",
                                     group=family)
        time_col, fmt, cadence = "DATETIME", "%d/%m/%y %H", 3600
        notes = ["Day-first dd/mm/yy HH timestamps (documented); never auto-inferred.",
                 "ATT_FLAG is benchmark label metadata: never a screening feature.",
                 "ATT_FLAG=-999 means unlabeled, not normal."]
    elif k == "penmanshiel_wt08":
        for c in d["channels"]:
            n = c["name"]
            low = n.lower()
            circ = ("direction" in low or "nacelle position" in low) and "standard deviation" not in low
            derived = any(s in low for s in (", minimum", ", maximum", ", max", ", min", "standard deviation"))
            sensors[n] = _sensor(n, "circular" if circ else "continuous", c.get("unit_from_header"),
                                 c.get("group"), c.get("evidence_source"),
                                 role="hourly_derived_statistic" if derived else "hourly_mean",
                                 group=c.get("group"))
        time_col, fmt, cadence = "datetime", "%Y-%m-%d %H:%M:%S", 3600
        notes = ["Publisher forward-filled shorter gaps in 10-min source before hourly aggregation.",
                 "No per-observation provenance mask for forward-filled values exists."]
    elif k == "bdg2":
        for c in d["selected_meters"]:
            n = c["meter_id"]
            sensors[n] = _sensor(n, unit=c.get("unit"),
                                 desc=f"Electricity meter, {c.get('primary_use')} / {c.get('sub_use')}, site {c.get('site_id')}",
                                 source="BDG2 metadata (selected pilot)", role="building_meter",
                                 group=c.get("site_id"))
        time_col, fmt, cadence = "timestamp", "%Y-%m-%d %H:%M:%S", 3600
        notes = ["Selected 15-meter electricity pilot only.",
                 "Meters are independent buildings: no cross-building multivariate intersection."]
    elif k == "tennessee_eastman_process":
        for n, c in d["channels"].items():
            role = {"manipulated_control_variable": "control_variable",
                    "sampled_composition_analyzer": "sampled_analyzer"}.get(c.get("role"), "measurement")
            sensors[n] = _sensor(n, "continuous", c.get("unit"), c.get("name"),
                                 ",".join(c.get("source_ids", [])),
                                 c.get("documented_analyzer_update_minutes"), role=role,
                                 group=c.get("process_group"))
        time_col, fmt, cadence, groups = "sample", None, 180, ["simulationRun"]
        notes = ["sample is a within-run index (not a calendar timestamp).",
                 "Never compare across simulationRun boundaries.",
                 "6/15-min composition analyzer sample-and-hold is expected."]
    elif k == "smart_factory_iot":
        for c in stat.get("channels", []):
            vk = c.get("value_kind")
            kind = {"numeric_scalar": "continuous", "binary": "binary", "discrete_text": "text",
                    "vector3_candidate": "vector3"}.get(vk)
            if kind is None:
                raise ValueError(f"Unknown Smart Factory value_kind {vk}")
            sid = smart_factory_stream_id(c["pair"], c["sensor_uri"], c["observation_uri"])
            if sid in sensors:
                raise ValueError(f"Duplicate Smart Factory stream definition {sid}")
            sensors[sid] = _sensor(sid, kind, c.get("units"), c.get("procedure"),
                                   "pair-level static context (XES stream metadata)",
                                   role="context_state" if kind == "text" else "measurement",
                                   group=f"pair{c['pair']}")
        time_col, datatype, groups = "stream:timestamp", "long", ["version", "pair", "stream"]
        notes = ["Five matched subprocess pairs only, not the whole XES release.",
                 "Hierarchical XES; streams keyed by (pair, sensor URI, observation URI).",
                 "Original vs cleaned comparison is a publisher-version artifact, never LLM input."]
    else:
        sensors, time_col, fmt, tz, cadence, groups, notes = _generic_context(k, d)
    return Dataset(k, id_, full_hash, llm_hash, path, llm, cadence, time_col, fmt, tz, sensors,
                   scope, datatype, groups, notes)


def load_catalog(context_root: str | Path, strict_hashes: bool = True) -> dict[str, Dataset]:
    root = Path(context_root)
    index_file = root / "context_index.yaml"
    if not index_file.exists():
        raise FileNotFoundError(f"Missing {index_file}. Pass the audited contexts folder.")
    index = yaml.safe_load(index_file.read_text(encoding="utf-8"))
    entries = index.get("datasets", [])
    keys = [e["key"] for e in entries]
    dup = sorted({x for x in keys if keys.count(x) > 1})
    if dup:
        raise ValueError(f"Context index declares these dataset keys twice: {dup}")
    out: dict[str, Dataset] = {}
    for entry in entries:
        k = entry["key"]
        fb = (root / entry["full_context_path"]).read_bytes()
        sb = (root / entry["llm_static_context_path"]).read_bytes()
        if strict_hashes and (entry["full_context_sha256"] != sha256_bytes(fb)
                              or entry["static_context_sha256"] != sha256_bytes(sb)):
            raise ValueError(f"SHA-256 does not match audited index: {k}. Rejecting modified context.")
        full, stat = yaml.safe_load(fb), yaml.safe_load(sb)
        if not isinstance(full, dict) or not isinstance(stat, dict):
            raise ValueError(f"Malformed contextual YAML: {k}")
        ds = _normalize(k, entry["dataset_id"], full, stat, entry["full_context_path"],
                        entry["llm_static_context_path"], sha256_bytes(fb), sha256_bytes(sb),
                        entry.get("verified_context_scope", ""))
        expected = entry.get("number_of_reported_channels_or_stream_definitions")
        if expected is not None and len(ds.sensors) != int(expected):
            raise ValueError(f"{k}: normalized {len(ds.sensors)} sensors but index declares {expected}")
        out[k] = ds
    return out


def catalog_payload(catalog: dict[str, Dataset]) -> dict:
    return {"schema_version": SCHEMA_VERSION,
            "non_guarantee": "Source context does not certify reference cleanliness or event labels.",
            "datasets": {k: v.to_dict() for k, v in catalog.items()}}


def validate_catalog(catalog: dict[str, Dataset], schema_path: str | Path) -> None:
    """Validate the normalized catalog against the JSON schema (raises on failure)."""
    import jsonschema
    schema = json.loads(Path(schema_path).read_text(encoding="utf-8"))
    jsonschema.validate(catalog_payload(catalog), schema)


def save_catalog(catalog: dict[str, Dataset], output: str | Path) -> None:
    dest = Path(output)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(catalog_payload(catalog), indent=2, ensure_ascii=False), encoding="utf-8")


def export_llm_static(context_root: str | Path, key: str, output: str | Path) -> None:
    """Copy only the exact audited NO_LABELS bytes; never build prompts from full context."""
    catalog = load_catalog(context_root)
    if key not in catalog:
        raise ValueError(f"Unknown dataset {key}")
    ctx = catalog[key]
    raw = (Path(context_root) / ctx.llm_source_path).read_bytes()
    if sha256_bytes(raw) != ctx.llm_static_sha256:
        raise ValueError("Label-free context has changed; abort")
    Path(output).parent.mkdir(parents=True, exist_ok=True)
    Path(output).write_bytes(raw)


LEAKAGE_VOCABULARY = (
    "ATT_FLAG", "attack interval", "air leak", "air_leak", "candidate_flags", "screening flag",
    "review_queue", "suspected_measurement_defect", "ground truth label", "injection mask",
    "2018-04-05", "official_attack_intervals",
)


def scan_static_context_for_leakage(text: str, event_timestamps: list[str]) -> list[str]:
    """Return problems found in an LLM-facing static context text (empty list = clean).

    Checks (a) every event start/end date from the internal registry, in several common date
    spellings, and (b) a vocabulary of label/screening terms that must not reach the evaluated LLM.
    """
    problems = []
    lines = text.splitlines()
    for term in LEAKAGE_VOCABULARY:
        for line in lines:
            if term.lower() in line.lower():
                problems.append(f"forbidden term: {term} | line: {line.strip()}")
    for ts in event_timestamps:
        m = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(ts))
        if not m:
            continue
        y, mo, d = m.groups()
        spellings = {f"{y}-{mo}-{d}", f"{d}/{mo}/{y}", f"{d}/{mo}/{y[2:]}", f"{int(mo)}/{int(d)}/{y}"}
        for s in spellings:
            if re.search(rf"(?<![\d/]){re.escape(s)}(?![\d])", text):
                problems.append(f"event date {s} (from {ts})")
    return sorted(set(problems))


def apply_leakage_allowlist(dataset: str, problems: list[str], allowlist: list[dict]):
    """Split scan problems into (open, pending_user_decision, accepted) using reviewed allowlist entries.

    An entry matches when dataset and term are equal and ``line_contains`` occurs in the reported line.
    Only meta-statements (e.g. "this file omits screening flags") should ever be accepted.
    """
    open_, pending, accepted = [], [], []
    for pr in problems:
        hit = None
        for a in allowlist:
            needle = a.get("line_contains")
            if (a.get("dataset") == dataset and needle
                    and f"forbidden term: {a.get('term')} |" in pr and needle in pr):
                hit = a
                break
        if hit is None:
            open_.append(pr)
        elif hit.get("status") == "accepted":
            accepted.append(f"{pr}  [accepted: {hit.get('justification', '')}]")
        else:
            pending.append(f"{pr}  [pending user decision: {hit.get('justification', '')}]")
    return open_, pending, accepted
