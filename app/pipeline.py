from app.brief_builder import build_brief, build_questions
from app.rules import run_rules_engine
from app.schemas import AnalysisItem, AnalyzeResponse
from app.verifier import verify_items


def merge_and_deduplicate(
    ai_items: list[AnalysisItem],
    rule_items: list[AnalysisItem],
) -> list[AnalysisItem]:
    """Merge verified AI items with rule items without letting rules overwrite AI items."""
    merged: list[AnalysisItem] = []
    seen_spans: set[tuple[int, int]] = set()
    seen_missing_categories: set[str] = set()

    # Add verified AI items first so they take priority
    for item in ai_items:
        if item.quote is not None and item.start is not None and item.end is not None:
            span = (item.start, item.end)
            if span in seen_spans:
                continue
            seen_spans.add(span)
        elif item.label == "missing":
            cat_key = item.category.strip().lower()
            if cat_key in seen_missing_categories:
                continue
            seen_missing_categories.add(cat_key)
        merged.append(item)

    # Add rule items only where the span or missing category is not already flagged
    for item in rule_items:
        if item.quote is not None and item.start is not None and item.end is not None:
            span = (item.start, item.end)
            if span in seen_spans:
                continue
            seen_spans.add(span)
        elif item.label == "missing":
            cat_key = item.category.strip().lower()
            if cat_key in seen_missing_categories:
                continue
            seen_missing_categories.add(cat_key)
        merged.append(item)

    return merged


def run_analysis_pipeline(text: str) -> AnalyzeResponse:
    """Run the stateless BriefReady pipeline (currently Basic rules-only mode)."""
    # Step 2 & 3: Deterministic rules engine + quote verification
    raw_rule_items = run_rules_engine(text)
    verified_rule_items = verify_items(text, raw_rule_items)

    # Merge (empty AI list until Phase 7 wires Gemini)
    final_items = merge_and_deduplicate([], verified_rule_items)

    # Step 4 & 5: Build draft brief (confirmed only) and prioritised questions
    brief = build_brief(final_items)
    questions = build_questions(final_items)

    return AnalyzeResponse(
        mode="basic",
        notice="AI unavailable, running Basic mode",
        items=final_items,
        questions=questions,
        brief=brief,
    )