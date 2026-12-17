"""Dataset loading, canonical fingerprinting, and multi-file split-isolation checks."""

import hashlib
import json
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from app.schemas.evaluation import DatasetSplit, EvaluationCase

_TOKEN_RE = re.compile(r"[a-z0-9]+")


@dataclass(frozen=True)
class NearDuplicatePair:
    """Deterministic near-duplicate match across dataset splits."""

    case_a_id: str
    split_a: DatasetSplit
    case_b_id: str
    split_b: DatasetSplit
    prompt_similarity: float


def _normalize_text(text: str) -> str:
    """Normalize whitespace and case for deterministic prompt comparison."""
    return " ".join(text.strip().casefold().split())


def _canonical_inputs_signature(case: EvaluationCase) -> str:
    """Return a deterministic canonical JSON string of a case's structured inputs."""
    canonical_inputs = {
        key: {
            "state": field.state.value,
            "value": field.value,
            "unit": field.unit,
            "required": field.required,
        }
        for key, field in sorted(case.inputs.items())
    }
    return json.dumps(canonical_inputs, sort_keys=True, separators=(",", ":"))


def canonical_case_fingerprint(case: EvaluationCase) -> str:
    """Compute a SHA-256 fingerprint from normalized prompt and structured inputs."""
    payload = f"{_normalize_text(case.prompt)}|{_canonical_inputs_signature(case)}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _prompt_token_jaccard(prompt_a: str, prompt_b: str) -> float:
    """Compute deterministic unigram Jaccard similarity on normalized prompts."""
    tokens_a = set(_TOKEN_RE.findall(_normalize_text(prompt_a)))
    tokens_b = set(_TOKEN_RE.findall(_normalize_text(prompt_b)))
    if not tokens_a and not tokens_b:
        return 1.0
    if not tokens_a or not tokens_b:
        return 0.0
    return len(tokens_a & tokens_b) / len(tokens_a | tokens_b)


def find_cross_split_near_duplicates(
    cases: Iterable[EvaluationCase],
    *,
    threshold: float = 0.90,
) -> list[NearDuplicatePair]:
    """Find cross-split near-duplicates sharing identical structured inputs and outcome.

    Requiring identical canonical inputs and expected_outcome prevents rejecting
    clinically distinct cases that share similar prompt template wording.
    """
    if not 0.0 < threshold <= 1.0:
        raise ValueError("threshold must be in (0.0, 1.0].")

    case_list = list(cases)
    matches: list[NearDuplicatePair] = []
    for idx, case_a in enumerate(case_list):
        sig_a = (_canonical_inputs_signature(case_a), case_a.expected_outcome)
        for case_b in case_list[idx + 1 :]:
            if case_a.split == case_b.split:
                continue
            sig_b = (_canonical_inputs_signature(case_b), case_b.expected_outcome)
            if sig_a != sig_b:
                continue
            similarity = _prompt_token_jaccard(case_a.prompt, case_b.prompt)
            if similarity >= threshold:
                matches.append(
                    NearDuplicatePair(
                        case_a_id=case_a.case_id,
                        split_a=case_a.split,
                        case_b_id=case_b.case_id,
                        split_b=case_b.split,
                        prompt_similarity=similarity,
                    )
                )
    return matches


def load_evaluation_cases(
    path: Path,
    split: DatasetSplit | None = None,
) -> list[EvaluationCase]:
    """Load and validate synthetic EvaluationCase records from a .json or .jsonl file."""
    if not path.exists():
        raise FileNotFoundError(f"Evaluation dataset file not found: {path}")

    raw_text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".jsonl":
        raw_items = [
            json.loads(line)
            for line in raw_text.splitlines()
            if line.strip()
        ]
    elif path.suffix.lower() == ".json":
        parsed = json.loads(raw_text)
        if not isinstance(parsed, list):
            raise ValueError("JSON evaluation dataset must be a list of case objects.")
        raw_items = parsed
    else:
        raise ValueError(f"Unsupported dataset file extension: {path.suffix}")

    cases: list[EvaluationCase] = []
    seen_ids: set[str] = set()
    for item in raw_items:
        case = EvaluationCase.model_validate(item)
        if case.case_id in seen_ids:
            raise ValueError(f"Duplicate case_id detected in dataset: {case.case_id}")
        seen_ids.add(case.case_id)
        if split is None or case.split == split:
            cases.append(case)

    return cases


def validate_disjoint_splits(
    cases: Iterable[EvaluationCase],
    *,
    check_canonical_duplicates: bool = True,
    near_duplicate_threshold: float | None = 0.90,
) -> None:
    """Ensure cases do not leak across splits by ID, canonical content, or near-duplicates."""
    case_list = list(cases)
    split_by_id: dict[str, DatasetSplit] = {}
    fingerprint_by_hash: dict[str, tuple[str, DatasetSplit]] = {}

    for case in case_list:
        existing_split = split_by_id.get(case.case_id)
        if existing_split is not None and existing_split != case.split:
            raise ValueError(
                f"Case '{case.case_id}' appears in multiple splits: "
                f"{existing_split.value} and {case.split.value}"
            )
        split_by_id[case.case_id] = case.split

        if check_canonical_duplicates:
            fp = canonical_case_fingerprint(case)
            existing_fp = fingerprint_by_hash.get(fp)
            if existing_fp is not None and existing_fp[1] != case.split:
                raise ValueError(
                    f"Canonical duplicate detected across splits: '{existing_fp[0]}' "
                    f"({existing_fp[1].value}) and '{case.case_id}' ({case.split.value})"
                )
            fingerprint_by_hash[fp] = (case.case_id, case.split)

    if near_duplicate_threshold is not None:
        near_dupes = find_cross_split_near_duplicates(
            case_list, threshold=near_duplicate_threshold
        )
        if near_dupes:
            first = near_dupes[0]
            raise ValueError(
                f"Cross-split near-duplicate detected: '{first.case_a_id}' "
                f"({first.split_a.value}) and '{first.case_b_id}' ({first.split_b.value}), "
                f"prompt_similarity={first.prompt_similarity:.2f}"
            )


def load_dataset_suite(
    split_paths: Mapping[DatasetSplit, Path],
    *,
    check_canonical_duplicates: bool = True,
    near_duplicate_threshold: float | None = 0.90,
) -> dict[DatasetSplit, list[EvaluationCase]]:
    """Load multiple split files, enforce per-file split matching, and verify split isolation."""
    suite: dict[DatasetSplit, list[EvaluationCase]] = {}
    all_cases: list[EvaluationCase] = []

    for expected_split, path in split_paths.items():
        loaded = load_evaluation_cases(path)
        mismatched = [c.case_id for c in loaded if c.split != expected_split]
        if mismatched:
            raise ValueError(
                f"Cases in {path.name} have split != '{expected_split.value}': "
                f"{', '.join(mismatched)}"
            )
        suite[expected_split] = loaded
        all_cases.extend(loaded)

    validate_disjoint_splits(
        all_cases,
        check_canonical_duplicates=check_canonical_duplicates,
        near_duplicate_threshold=near_duplicate_threshold,
    )
    return suite
