# Adapted from Hu-py/research-agent-lab 94845f3, contracts and feasibility_gate.
"""Evidence contracts and programmatic validation (not LLM self-attestation)."""
from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field, model_validator


class ResearchLine(BaseModel):
    id: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=160)
    problem: str = Field(min_length=1, max_length=1200)
    goals: str = Field(default="", max_length=1000)


class Paper(BaseModel):
    id: str = Field(min_length=1, max_length=120)
    title: str = Field(min_length=1, max_length=350)
    abstract: str = Field(default="", max_length=3000)
    doi: str = Field(default="", max_length=160)
    venue: str = Field(default="", max_length=180)


class Dataset(BaseModel):
    id: str = Field(min_length=1, max_length=120)
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=1200)
    fields: list[str] = Field(default_factory=list, max_length=80)
    sensitivity: Literal["public", "internal"] = "public"
    access_verified: bool = False


class Snapshot(BaseModel):
    """Only explicitly approved paper metadata and allowed dataset descriptions."""
    snapshot_id: str = Field(min_length=1, max_length=140)
    provenance: Literal["synthetic_demo", "approved_export", "openalex_discovered", "public_demo_profile"]
    research_line: ResearchLine
    papers: list[Paper] = Field(default_factory=list, max_length=80)
    datasets: list[Dataset] = Field(default_factory=list, max_length=100)

    @model_validator(mode="after")
    def unique_references(self) -> "Snapshot":
        paper_ids = [p.id for p in self.papers]
        data_ids = [d.id for d in self.datasets]
        if len(set(paper_ids)) != len(paper_ids):
            raise ValueError("Duplicate paper IDs")
        if len(set(data_ids)) != len(data_ids):
            raise ValueError("Duplicate dataset IDs")
        if set(paper_ids) & set(data_ids):
            raise ValueError("Paper and dataset IDs must not overlap")
        return self


PLAN_FIELDS = (
    "unit_of_analysis", "outcome_field", "baseline_method",
    "evaluation_metric", "split_strategy",
)

def check_candidate(candidate: dict, snapshot: Snapshot) -> dict:
    """Only independently registered and accessible fields count."""
    reasons = set()
    assets = {d.id: d for d in snapshot.datasets}
    papers = {p.id for p in snapshot.papers}
    cited = candidate.get("paper_ids") or []
    if not cited or not set(cited) <= papers:
        reasons.add("UNREGISTERED_PAPER")
    dataset_ids = candidate.get("dataset_ids") or []
    if not dataset_ids:
        reasons.add("NO_DATASET_REFERENCE")
    for did in dataset_ids:
        dataset = assets.get(did)
        if dataset is None:
            reasons.add("UNREGISTERED_DATASET")
        else:
            if not dataset.access_verified:
                reasons.add("DATASET_ACCESS_NOT_VERIFIED")
            if not dataset.fields:
                reasons.add("DATASET_FIELDS_NOT_VERIFIED")

    plan = candidate.get("execution_plan")
    if not isinstance(plan, dict):
        reasons.add("MISSING_EXECUTION_PLAN")
        plan = {}
    elif plan.get("study_type") != "empirical":
        reasons.add("UNSUPPORTED_RESEARCH_PROTOCOL")
    for field in PLAN_FIELDS:
        value = plan.get(field)
        if not isinstance(value, str) or not 2 <= len(value.strip()) <= 250:
            reasons.add("INCOMPLETE_EXECUTION_PLAN")
    steps = plan.get("steps")
    if (not isinstance(steps, list) or not 2 <= len(steps) <= 12 or
        any(not isinstance(s, str) or not 5 <= len(s.strip()) <= 350 for s in steps)):
        reasons.add("INSUFFICIENT_EXECUTION_STEPS")

    mappings = plan.get("dataset_field_map")
    matched = set()
    verified_fields = set()
    if not isinstance(mappings, list) or len(mappings) != len(dataset_ids):
        reasons.add("FIELD_MAPPING_MISSING")
    else:
        for mapping in mappings:
            if not isinstance(mapping, dict):
                reasons.add("FIELD_MAPPING_MISSING")
                continue
            did = mapping.get("dataset_id")
            if not isinstance(did, str) or did in matched or did not in dataset_ids:
                reasons.add("FIELD_MAPPING_UNKNOWN_DATASET")
                continue
            matched.add(did)
            fields = mapping.get("fields")
            if not isinstance(fields, list) or not fields or not all(
                isinstance(f, str) and f.strip() for f in fields
            ):
                reasons.add("FIELD_MAPPING_MISSING")
                continue
            dataset = assets.get(did)
            if dataset is None:
                reasons.add("UNREGISTERED_DATASET")
                continue
            registered = set(dataset.fields)
            if not set(fields) <= registered:
                reasons.add("FIELD_MAPPING_NOT_REGISTERED")
            verified_fields.update(registered.intersection(fields))
        if matched != set(dataset_ids):
            reasons.add("FIELD_MAPPING_MISSING")
    target = plan.get("outcome_field")
    if isinstance(target, str) and target.strip() and target not in verified_fields:
        reasons.add("OUTCOME_FIELD_NOT_REGISTERED")

    return {
        "candidate_id": str(candidate.get("id", "")),
        "status": "precheck_passed" if not reasons else "blocked",
        "reason_codes": sorted(reasons),
        "dataset_count": len(dataset_ids),
        "checked_without_running_data": True,
        "scientific_novelty_verified": False,
    }



