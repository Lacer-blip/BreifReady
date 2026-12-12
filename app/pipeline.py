from app.brief_builder import build_brief, build_questions
from app.llm_client import LLMClientError, propose_items_with_gemini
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
    """Run the stateless BriefReady pipeline with Gemini + Quote Verifier + Rules fallback."""
    # Step 2 & 3: Deterministic rules engine + quote verification
    raw_rule_items = run_rules_engine(text)
    verified_rule_items = verify_items(text, raw_rule_items)

    # Step 1 & 2: Try AI proposals, verify quotes against original text, fallback on error
    mode = "ai"
    notice: str | None = None
    verified_ai_items: list[AnalysisItem] = []

    try:
        proposed_ai_items = propose_items_with_gemini(text)
        verified_ai_items = verify_items(text, proposed_ai_items)
    except LLMClientError:
        mode = "basic"
        notice = "AI unavailable, running Basic mode"

    # Step 3d: Merge verified AI items and rule items without overwriting AI items
    final_items = merge_and_deduplicate(verified_ai_items, verified_rule_items)

    # Step 4 & 5: Build draft brief (confirmed only) and prioritised questions
    brief = build_brief(final_items)
    questions = build_questions(final_items)

    return AnalyzeResponse(
        mode=mode,  # type: ignore[arg-type]
        notice=notice,
        items=final_items,
        questions=questions,
        brief=brief,
    )