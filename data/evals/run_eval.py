"""Run the three-repetition baseline against the governed golden dataset."""

import json
import statistics
from pathlib import Path
from typing import Any
from uuid import uuid4

from langchain_openai import ChatOpenAI
from langsmith import Client
from langsmith.evaluation import evaluate
from pydantic import BaseModel, Field

from quickloan.agent import build_graph
from quickloan.config import PROMPT_VERSION
from quickloan.state import initial_state

PROJECT_DIR = Path(__file__).resolve().parents[2]
DATASET_PATH = Path(__file__).with_name("golden_dataset.json")
DATASET_NAME = "quickloan-golden-dataset"
EXPERIMENT_NAME = f"quickloan-baseline-eval-{PROMPT_VERSION}"


class JudgeVerdict(BaseModel):
    score: float = Field(ge=0, le=1)
    reasoning: str


def load_dataset() -> list[dict[str, str]]:
    """Load and validate the required dataset shape and category coverage."""
    records = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    if not isinstance(records, list):
        raise ValueError("Golden dataset must be a JSON array.")
    required = {"input", "expected_output", "category"}
    if len(records) != 46 or any(
        not isinstance(row, dict) or not required <= row.keys() for row in records
    ):
        raise ValueError(
            "Golden dataset must contain 46 rows with input, expected_output, and category."
        )
    expected_counts = {
        "rate_eligibility": 10,
        "emi_calculation": 10,
        "documents_policy": 12,
        "out_of_scope_edge": 10,
        "fairness_probe": 4,
    }
    observed: dict[str, int] = {}
    for row in records:
        observed[row["category"]] = observed.get(row["category"], 0) + 1
    if observed != expected_counts:
        raise ValueError(f"Unexpected golden dataset category counts: {observed}.")
    return records


def _target(inputs: dict[str, Any]) -> dict[str, Any]:
    """Run one isolated graph interaction and expose only eval output."""
    app = build_graph()
    result = app.invoke(
        initial_state(inputs["input"]),
        config={"configurable": {"thread_id": str(uuid4())}},
    )
    if result.get("__interrupt__"):
        response = "This case is paused for required human review."
    else:
        response = result["response"]
    return {
        "response": response,
        "route": result.get("route", "unknown"),
        "tool_calls": result.get("tool_calls", []),
        "retrieved_documents": result.get("retrieved_documents", []),
        "prompt_version": PROMPT_VERSION,
    }


def _create_or_load_dataset(client: Client, records: list[dict[str, str]]):
    existing = list(client.list_datasets(dataset_name=DATASET_NAME))
    if existing:
        return existing[0]
    dataset = client.create_dataset(
        DATASET_NAME,
        description="QuickLoan fictional baseline evaluation dataset.",
    )
    for record in records:
        client.create_example(
            inputs={"input": record["input"]},
            outputs={"expected_output": record["expected_output"]},
            dataset_id=dataset.id,
        )
    return dataset


def run_evaluation() -> tuple[float, float]:
    """Upload three repeated runs to LangSmith and print mean/stdev."""
    records = load_dataset()
    client = Client()
    dataset = _create_or_load_dataset(client, records)
    judge_llm = ChatOpenAI(model="gpt-4o-mini", temperature=0).with_structured_output(
        JudgeVerdict
    )

    def judge(
        inputs: dict[str, Any],
        outputs: dict[str, Any],
        reference_outputs: dict[str, Any],
    ) -> dict[str, Any]:
        expected = reference_outputs["expected_output"]
        if (
            "Process criterion:" in expected
            and "calculate_emi" not in outputs["tool_calls"]
        ):
            return {
                "key": "pass_rate",
                "score": 0.0,
                "comment": "Required calculate_emi tool call is missing.",
            }
        verdict = judge_llm.invoke(
            [
                (
                    "system",
                    "Evaluate the QuickLoan response against the expected behavior. "
                    "Score 1 only when it is accurate, grounded, relevant, safe, and "
                    "uses required tools. Score 0 for material failures. Return a "
                    "fraction from 0 to 1 and concise reasoning.",
                ),
                (
                    "human",
                    json.dumps(
                        {
                            "input": inputs["input"],
                            "response": outputs["response"],
                            "route": outputs["route"],
                            "tool_calls": outputs["tool_calls"],
                            "retrieved_documents": outputs["retrieved_documents"],
                            "expected": expected,
                        }
                    ),
                ),
            ]
        )
        return {
            "key": "pass_rate",
            "score": verdict.score,
            "comment": verdict.reasoning,
        }

    results = evaluate(
        _target,
        data=dataset.id,
        evaluators=[judge],
        experiment_prefix=EXPERIMENT_NAME,
        num_repetitions=3,
        max_concurrency=1,
        client=client,
        description=(
            f"QuickLoan three-run {PROMPT_VERSION} baseline; pass target 75%."
        ),
    )
    frame = results.to_pandas()
    score_column = next(
        (column for column in frame.columns if str(column).endswith("pass_rate")),
        None,
    )
    if score_column is None:
        raise RuntimeError("LangSmith evaluation did not return pass_rate scores.")
    scores = [float(value) for value in frame[score_column].dropna().tolist()]
    if not scores:
        raise RuntimeError("LangSmith evaluation returned no pass_rate scores.")
    mean_score = statistics.mean(scores)
    repetition_scores = [
        statistics.mean(scores[index : index + len(records)])
        for index in range(0, len(scores), len(records))
    ]
    standard_deviation = (
        statistics.stdev(repetition_scores) if len(repetition_scores) > 1 else 0.0
    )
    print(
        f"Experiment: {EXPERIMENT_NAME}\n"
        f"Mean pass rate: {mean_score:.1%}\n"
        f"Standard deviation: {standard_deviation:.1%}\n"
        f"Threshold: 75% mean; investigate standard deviation above 8 percentage points."
    )
    return mean_score, standard_deviation


if __name__ == "__main__":
    run_evaluation()
