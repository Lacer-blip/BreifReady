import re

from app.schemas import AnalysisItem
from app.vague_words import VAGUE_WORDS, VagueWordSpec

# Matches month-name dates (e.g., "October 14th", "Oct 14", "14 October 2026")
# or numeric dates (e.g., "14/10/2026", "2026-10-14", "10-14-26")
DATE_PATTERN = re.compile(
    r"\b(?:"
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    r"jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
    r"\s+\d{1,2}(?:st|nd|rd|th)?(?:,?\s+\d{4})?"
    r"|\d{1,2}(?:st|nd|rd|th)?\s+"
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    r"jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
    r"(?:,?\s+\d{4})?"
    r"|\d{1,4}[/-]\d{1,2}[/-]\d{2,4}"
    r")\b",
    re.IGNORECASE,
)

# Clear deliverable nouns that indicate what is being built
DELIVERABLE_PATTERN = re.compile(
    r"\b(?:website|web\s*site|landing\s*page|mobile\s*app|app|application|"
    r"logo|brand\s*identity|brand\s*guidelines|style\s*guide|brochure|"
    r"marketing\s*site|e-?commerce\s*store|dashboard|prototype|mvp)\b",
    re.IGNORECASE,
)

# Checklist detectors: if a pattern matches, the item is NOT missing
CHECKLIST_PATTERNS: dict[str, tuple[str, re.Pattern[str], str]] = {
    "scope": (
        "scope",
        re.compile(
            r"\b(?:pages?|screens?|views?|features?|sections?|tabs?|blog|cms|"
            r"login|auth|checkout|payments?|dashboard|admin|form|forms|redesign|rebuild)\b",
            re.IGNORECASE,
        ),
        "No concrete pages, screens, or features are listed in the request.",
    ),
    "deadline": (
        "deadline",
        re.compile(
            r"\b(?:deadline|launch|due|by|before|target\s*date|launch\s*date|"
            r"week|weeks|month|months|quarter|q[1-4]|today|tomorrow|monday|tuesday|"
            r"wednesday|thursday|friday|saturday|sunday)\b|"
            + DATE_PATTERN.pattern,
            re.IGNORECASE,
        ),
        "No target launch date, milestone, or delivery timeframe is mentioned.",
    ),
    "content_owner": (
        "content_owner",
        re.compile(
            r"\b(?:copy|content|text|images?|photos?|videos?|assets?)\s+(?:from|by|provided\s+by|supplied\s+by)|"
            r"\b(?:we\s+will\s+provide|client\s+provides|team\s+will\s+supply|content\s+owner|"
            r"copywriter|our\s+team\s+writes|we\s+have\s+the\s+text|we\s+have\s+the\s+copy)\b",
            re.IGNORECASE,
        ),
        "It is unclear who provides or owns the final text, copy, images, or media.",
    ),
    "brand_assets": (
        "brand_assets",
        re.compile(
            r"\b(?:brand\s*kit|brand\s*guide|brand\s*guidelines|style\s*guide|"
            r"logo|logos|colours?|colors?|palette|typography|fonts?|"
            r"figma|design\s*system|brand\s*assets?)\b",
            re.IGNORECASE,
        ),
        "No existing logo, color palette, typography, or brand guidelines are mentioned.",
    ),
    "definition_of_done": (
        "definition_of_done",
        re.compile(
            r"\b(?:acceptance\s*criteria|definition\s*of\s*done|done\s+when|"
            r"sign-?off|approval|launch\s*checklist|requirements?|metrics?|kpi|kpis|"
            r"lighthouse|seo|responsive|accessibility)\b",
            re.IGNORECASE,
        ),
        "No clear completion criteria, sign-off conditions, or acceptance checks are defined.",
    ),
}


def find_vague_words(text: str) -> list[AnalysisItem]:
    """Find vague words in text as whole words (case-insensitive) with exact offsets."""
    items: list[AnalysisItem] = []
    for word, spec in VAGUE_WORDS.items():
        # Escape word in case a key contains hyphens like 'user-friendly'
        pattern = re.compile(rf"\b{re.escape(word)}\b", re.IGNORECASE)
        for match in pattern.finditer(text):
            items.append(
                AnalysisItem(
                    label="unclear",
                    category=spec.category,
                    quote=match.group(0),
                    start=match.start(),
                    end=match.end(),
                    reason=spec.reason,
                )
            )
    # Sort findings in order of appearance in the text
    items.sort(key=lambda item: (item.start if item.start is not None else -1))
    return items


def find_confirmed_items(text: str) -> list[AnalysisItem]:
    """Detect concrete dates and clear deliverable nouns as confirmed facts."""
    items: list[AnalysisItem] = []

    for match in DATE_PATTERN.finditer(text):
        items.append(
            AnalysisItem(
                label="confirmed",
                category="deadline",
                quote=match.group(0),
                start=match.start(),
                end=match.end(),
                reason="Concrete date mentioned in the client request.",
            )
        )

    for match in DELIVERABLE_PATTERN.finditer(text):
        items.append(
            AnalysisItem(
                label="confirmed",
                category="deliverable",
                quote=match.group(0),
                start=match.start(),
                end=match.end(),
                reason="Explicit deliverable type mentioned in the client request.",
            )
        )

    items.sort(key=lambda item: (item.start if item.start is not None else -1))
    return items


def find_missing_checklist_items(text: str) -> list[AnalysisItem]:
    """Check the five decision areas and emit a 'missing' item if no signal appears."""
    missing_items: list[AnalysisItem] = []
    for category, (_, pattern, reason) in CHECKLIST_PATTERNS.items():
        if not pattern.search(text):
            missing_items.append(
                AnalysisItem(
                    label="missing",
                    category=category,
                    quote=None,
                    start=None,
                    end=None,
                    reason=reason,
                )
            )
    return missing_items


def run_rules_engine(text: str) -> list[AnalysisItem]:
    """Run all deterministic rule detectors on the input text."""
    return (
        find_confirmed_items(text)
        + find_vague_words(text)
        + find_missing_checklist_items(text)
    )