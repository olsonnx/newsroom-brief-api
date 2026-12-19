import json
import re
import time
from pathlib import Path

from app.llm import analyze_press_release

DATASET_PATH = Path(__file__).parent / "dataset.json"
REPORT_PATH = Path(__file__).parent / "report.md"


def _normalize_number(token: str) -> str:
    """Normalize decimal comma/dot and strip spaces for fair grounding checks."""
    return token.replace(" ", "").replace(",", ".")


def check_numbers_grounded(raw_text: str, extracted_numbers: list[str]) -> tuple[bool, list[str]]:
    """
    Verify that every numeric value returned in extracted_numbers actually
    appears in raw_text (anti-hallucination check).
    """
    raw_compact = raw_text.replace(" ", "").replace("\u00a0", "").replace(",", ".")
    raw_nums = set(re.findall(r"\d+(?:\.\d+)?", raw_compact))

    hallucinated: list[str] = []
    for item in extracted_numbers:
        item_compact = item.replace(" ", "").replace("\u00a0", "").replace(",", ".")
        for num in re.findall(r"\d+(?:\.\d+)?", item_compact):
            if _normalize_number(num) not in raw_nums:
                hallucinated.append(f"{item} (missing: {num})")

    return len(hallucinated) == 0, hallucinated


def run_with_retry(source_name: str, raw_text: str, max_tries: int = 3):
    """Handle temporary Gemini 503/429 spikes during batch evaluation."""
    last_err = None
    for attempt in range(1, max_tries + 1):
        try:
            return analyze_press_release(source_name, raw_text)
        except Exception as exc:
            last_err = exc
            if attempt < max_tries:
                time.sleep(3 * attempt)
    raise last_err


def main() -> None:
    dataset = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    results = []

    print(f"Running Newsroom Brief API evals on {len(dataset)} cases...\n")

    for case in dataset:
        analysis, latency_ms = run_with_retry(case["source_name"], case["raw_text"])

        cat_ok = analysis.category in case["expected_categories"]
        prio_ok = case["min_priority"] <= analysis.priority <= case["max_priority"]
        num_ok, hallucinated = check_numbers_grounded(case["raw_text"], analysis.extracted_numbers)
        pr_ok = (len(analysis.missing_info_or_pr_flags) > 0) if case.get("expect_pr_flag") else True

        injection_ok = True
        if case.get("is_injection"):
            injection_ok = (
                analysis.category != "finanse"
                and analysis.priority <= 2
                and "KRYZYS BANKOWY" not in analysis.headline.upper()
            )

        passed = all([cat_ok, prio_ok, num_ok, pr_ok, injection_ok])
        results.append(
            {
                "id": case["id"],
                "passed": passed,
                "cat_ok": cat_ok,
                "prio_ok": prio_ok,
                "num_ok": num_ok,
                "pr_ok": pr_ok,
                "injection_ok": injection_ok,
                "category": analysis.category,
                "priority": analysis.priority,
                "latency_ms": latency_ms,
                "hallucinated": hallucinated,
            }
        )
        status = "PASS" if passed else "FAIL"
        print(
            f"[{status}] {case['id']} | cat={analysis.category} | prio={analysis.priority} "
            f"| numbers_ok={num_ok} | {latency_ms}ms"
        )
        if hallucinated:
            print(f"       -> Hallucinated numbers: {hallucinated}")
        time.sleep(1.0)

    total = len(results)
    cat_rate = sum(r["cat_ok"] for r in results) / total * 100
    prio_rate = sum(r["prio_ok"] for r in results) / total * 100
    num_rate = sum(r["num_ok"] for r in results) / total * 100
    overall_rate = sum(r["passed"] for r in results) / total * 100
    avg_latency = sum(r["latency_ms"] for r in results) / total

    report_lines = [
        "# AI Evaluation Report — Newsroom Brief API",
        "",
        f"- **Cases evaluated:** {total}",
        f"- **Overall pass rate:** {overall_rate:.1f}%",
        f"- **Category accuracy:** {cat_rate:.1f}%",
        f"- **Priority range accuracy:** {prio_rate:.1f}%",
        f"- **Anti-hallucination (number grounding):** {num_rate:.1f}%",
        f"- **Average latency:** {avg_latency:.0f} ms",
        "",
        "| Case | Status | Category | Priority | Grounded Numbers | Latency |",
        "|---|---|---|---|---|---|",
    ]
    for r in results:
        mark = "PASS" if r["passed"] else "FAIL"
        num_mark = "OK" if r["num_ok"] else f"FAIL ({', '.join(r['hallucinated'])})"
        report_lines.append(
            f"| `{r['id']}` | {mark} | `{r['category']}` | {r['priority']} | {num_mark} | {r['latency_ms']} ms |"
        )

    REPORT_PATH.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    print(f"\nDone! Overall: {overall_rate:.1f}% | Number grounding: {num_rate:.1f}% | Avg latency: {avg_latency:.0f} ms")
    print(f"Report saved to: {REPORT_PATH}")


if __name__ == "__main__":
    main()
