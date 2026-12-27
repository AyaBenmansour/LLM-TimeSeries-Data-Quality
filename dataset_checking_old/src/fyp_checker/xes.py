"""Streaming parser for DataStream/SensorStream XES subprocess logs (Smart Factory dataset).

Handles BOTH encodings observed in the release:
* "cleaned" files: ``<date key="stream:timestamp" value="..."/>`` / ``<string key="stream:value" value="..."/>``
* "issues" files: ``<date stream:timestamp="..."/>`` / ``<string stream:value="..."/>``

The parser is event-driven (lxml.iterparse) and clears processed elements, so memory stays bounded
for large XES files. Values are returned as raw strings: typing is the adapter's job.
"""
from __future__ import annotations

import io
from typing import IO, Iterator

from lxml import etree

XES_NS = "http://code.deckfour.org/xes"
STREAM_NS = "https://cpee.org/datastream/datastream.xesext"


def _q(tag: str) -> str:
    return f"{{{XES_NS}}}{tag}"


def _sattr(el, name: str) -> str | None:
    return el.get(f"{{{STREAM_NS}}}{name}")


def iter_points(source: bytes | IO[bytes]) -> Iterator[dict]:
    """Yield one dict per stream:point with its event context.

    Keys: subprocess_id, event_index, activity, resource, event_start, event_end, system,
    system_type, observation, procedure_type, interaction_type, timestamp, value,
    encoding ('key_value' or 'namespaced_attribute').
    """
    fp = io.BytesIO(source) if isinstance(source, (bytes, bytearray)) else source
    subprocess_id = None
    event_index = -1
    ev: dict = {}
    for action, el in etree.iterparse(fp, events=("start", "end"), huge_tree=True):
        tag = el.tag
        if action == "start":
            if tag == _q("event"):
                event_index += 1
                ev = {"activity": None, "resource": None, "event_start": None, "event_end": None}
            continue
        # end events
        if tag == _q("string") and el.get("key") == "SubProcessID" and el.getparent() is not None \
                and el.getparent().tag == _q("trace"):
            subprocess_id = el.get("value")
        elif el.getparent() is not None and el.getparent().tag == _q("event"):
            key = el.get("key")
            if key == "concept:name":
                ev["activity"] = el.get("value")
            elif key == "org:resource":
                ev["resource"] = el.get("value")
            elif key == "time:timestamp":
                ev["event_start"] = el.get("value")
            elif key == "operation_end_time":
                ev["event_end"] = el.get("value")
        if tag == _q("list") and el.get("key") == "stream:point":
            ts = val = None
            encoding = None
            for child in el:
                if child.get("key") == "stream:timestamp":
                    ts, encoding = child.get("value"), "key_value"
                elif _sattr(child, "timestamp") is not None:
                    ts, encoding = _sattr(child, "timestamp"), "namespaced_attribute"
                elif child.get("key") == "stream:value":
                    val = child.get("value")
                elif _sattr(child, "value") is not None:
                    val = _sattr(child, "value")
            yield {"subprocess_id": subprocess_id, "event_index": event_index, **ev,
                   "system": _sattr(el, "system"), "system_type": _sattr(el, "system_type"),
                   "observation": _sattr(el, "observation"),
                   "procedure_type": _sattr(el, "procedure_type"),
                   "interaction_type": _sattr(el, "interaction_type"),
                   "timestamp": ts, "value": val, "encoding": encoding}
            el.clear()
        elif tag == _q("event"):
            el.clear()
