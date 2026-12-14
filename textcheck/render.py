"""HTML for the Text Check page, built on the server with Python."""

from __future__ import annotations

from html import escape
from typing import List, Optional

from .analyze import Analysis, CategoryResult
from .examples import EXAMPLES
from .rules import CATEGORIES

NEXT_STEPS = [
    (
        "Save the evidence",
        "Take screenshots of the messages and the profile. Keep the date, time "
        "and any replies. Do not delete the messages yet.",
    ),
    (
        "Block and report",
        "Use the app's block button, then report the account. Reporting is free "
        "and you can do it without telling the person.",
    ),
    (
        "Tell a trusted adult or moderator",
        "Show this page and the screenshots to a parent, carer, teacher, coach or "
        "the group's moderator. You do not have to handle it alone.",
    ),
    (
        "Contact support",
        "If this is happening at school, school staff have a duty to act. For "
        "online harm, the platform's safety centre and the helplines below can help.",
    ),
]

HELPLINES = [
    (
        "United States",
        "988 Suicide & Crisis Lifeline",
        "Call or text 988",
        "https://988lifeline.org/",
    ),
    (
        "United States",
        "Crisis Text Line",
        "Text HOME to 741741",
        "https://www.crisistextline.org/",
    ),
    (
        "United Kingdom",
        "Childline (under 19)",
        "Call 0800 1111 - free and private",
        "https://www.childline.org.uk/",
    ),
    (
        "United Kingdom",
        "Shout",
        "Text SHOUT to 85258 - free, 24/7",
        "https://giveusashout.org/",
    ),
    (
        "India",
        "Childline India",
        "Call 1098 - free, 24/7",
        "https://www.childlineindia.org/",
    ),
    (
        "Worldwide",
        "Find A Helpline",
        "Free, confidential lines in over 130 countries",
        "https://findahelpline.com/",
    ),
]


def _examples_html() -> str:
    parts: List[str] = []
    for example in EXAMPLES:
        parts.append(
            '<form class="example-form" method="post" action="/">'
            f'<input type="hidden" name="message" value="{escape(example.text, quote=True)}" />'
            '<button type="submit" class="example-button">'
            f'<span class="example-label">{escape(example.label)}</span>'
            f'<span class="example-note">{escape(example.note)}</span>'
            "</button></form>"
        )
    return "".join(parts)


def _checks_html() -> str:
    parts: List[str] = []
    for category in CATEGORIES:
        parts.append(
            "<li>"
            f'<span class="dot" data-cat="{category.id}" aria-hidden="true"></span>'
            f"<span><strong>{escape(category.label)}</strong> - {escape(category.blurb)}</span>"
            "</li>"
        )
    return "".join(parts)


def _highlight_html(analysis: Analysis) -> str:
    parts: List[str] = []
    for segment in analysis.segments:
        if segment.category_id:
            title = f"{segment.label}: {segment.text}"
            parts.append(
                f'<mark data-cat="{segment.category_id}" '
                f'title="{escape(title, quote=True)}">{escape(segment.text)}</mark>'
            )
        else:
            parts.append(escape(segment.text))
    return "".join(parts)


def _legend_html(flagged: List[CategoryResult]) -> str:
    return "".join(
        "<li>"
        f'<span class="dot" data-cat="{item.id}" aria-hidden="true"></span>'
        f"{escape(item.label)}</li>"
        for item in flagged
    )


def _category_bars_html(flagged: List[CategoryResult]) -> str:
    parts: List[str] = []
    for item in flagged:
        count = len(item.matches)
        word = "phrase" if count == 1 else "phrases"
        parts.append(
            '<div class="category-bar">'
            f'<span class="category-name"><span class="dot" data-cat="{item.id}" '
            f'aria-hidden="true"></span>{escape(item.label)}</span>'
            f'<span class="category-count">{count} {word}</span>'
            "</div>"
        )
    return "".join(parts)


def _findings_html(flagged: List[CategoryResult], analysis: Analysis) -> str:
    groups: List[str] = []
    for item in flagged:
        phrases: List[str] = []
        for match in item.matches:
            phrases.append(
                "<li>"
                f"<q>{escape(match.phrase)}</q>"
                f'<span class="phrase-reason">{escape(match.reason)}</span>'
                f'<span class="strength-tag">{escape(match.strength)}</span>'
                "</li>"
            )
        groups.append(
            f'<li class="finding-item" data-cat="{item.id}">'
            f'<h3 class="finding-heading">{escape(item.label)}</h3>'
            f'<ul class="phrase-list">{"".join(phrases)}</ul>'
            "</li>"
        )

    return f"""
      <section class="card findings" aria-labelledby="findings-heading">
        <h2 id="findings-heading">Flagged words</h2>
        <p class="section-intro">Each phrase is shown with its category and why it was flagged.</p>

        <div class="highlight-box">
          <h3 class="highlight-title">Your text</h3>
          <p class="highlight-text">{_highlight_html(analysis)}</p>
          <p class="legend-title">Colours by category</p>
          <ul class="legend">{_legend_html(flagged)}</ul>
        </div>

        <ul class="finding-list">{"".join(groups)}</ul>
      </section>
    """


def _reasons_html(analysis: Analysis, flagged: List[CategoryResult]) -> str:
    items: List[str] = [
        "<li>"
        f"<strong>Score {analysis.score} of 100 ({analysis.level}).</strong> "
        f"{escape(analysis.summary)}</li>"
    ]

    if flagged:
        for item in flagged:
            count = len(item.matches)
            verb = "phrase was" if count == 1 else "phrases were"
            first = item.matches[0]
            items.append(
                "<li>"
                f"<strong>{escape(item.label)}:</strong> {count} {verb} found. "
                f"For example <q>{escape(first.phrase)}</q> - "
                f"{escape(first.reason.lower())}</li>"
            )
    else:
        items.append(
            "<li><strong>No category matched.</strong> The lists are not complete, "
            "so a harmful message can still score low.</li>"
        )

    items.append(
        "<li><strong>How points add up.</strong> Mild words add few points. "
        "Threats, sexual requests and private details add many. Extra categories "
        "raise the total.</li>"
    )
    return "".join(items)


def _results_html(analysis: Analysis) -> str:
    flagged = [item for item in analysis.categories if item.matches]
    level_class = analysis.level.lower()

    if flagged:
        category_block = (
            '<div class="category-bars">' + _category_bars_html(flagged) + "</div>"
        )
    else:
        category_block = (
            '<p class="no-flags">No flagged words were found in this text. That is '
            "good news, but it is not proof that the message is kind. Read it in "
            "context.</p>"
        )

    findings = _findings_html(flagged, analysis) if flagged else ""

    return f"""
      <section class="card score-card" aria-labelledby="score-heading">
        <h2 id="score-heading">Result</h2>
        <div class="score-head level-{level_class}">
          <div class="score-number">
            <span class="score-value">{analysis.score}</span>
            <span class="score-max">/ 100</span>
          </div>
          <div class="score-side">
            <span class="level-badge level-{level_class}">{analysis.level} risk</span>
            <p class="score-caption">Cyberbullying risk score</p>
          </div>
        </div>

        <div class="meter" role="meter" aria-valuemin="0" aria-valuemax="100"
             aria-valuenow="{analysis.score}" aria-label="Cyberbullying risk score">
          <span class="meter-fill level-{level_class}" style="width: {analysis.score}%"></span>
        </div>
        <div class="meter-scale" aria-hidden="true">
          <span>0 - Low</span><span>30 - Medium</span><span>70 - High</span><span>100</span>
        </div>

        <p class="summary">{escape(analysis.summary)}</p>
        {category_block}
      </section>

      {findings}

      <section class="card reasons" aria-labelledby="reasons-heading">
        <h2 id="reasons-heading">Plain-English reasons</h2>
        <ul class="reason-list">{_reasons_html(analysis, flagged)}</ul>
      </section>
    """


def _steps_html() -> str:
    items = "".join(
        f"<li><h3>{escape(title)}</h3><p>{escape(body)}</p></li>"
        for title, body in NEXT_STEPS
    )
    return f"""
    <section class="card steps" aria-labelledby="steps-heading">
      <h2 id="steps-heading">What to do next</h2>
      <p class="section-intro">These steps are for the person who received the
      messages, or for someone helping them.</p>
      <ol class="step-list">{items}</ol>
    </section>
    """


def _help_html() -> str:
    items = "".join(
        "<li>"
        f'<span class="region">{escape(region)}</span>'
        f'<a href="{escape(href, quote=True)}" target="_blank" rel="noreferrer noopener">'
        f"{escape(name)}</a>"
        f'<span class="contact">{escape(contact)}</span>'
        "</li>"
        for region, name, contact, href in HELPLINES
    )
    return f"""
    <section class="card help" aria-labelledby="help-heading">
      <h2 id="help-heading">Get help</h2>
      <p class="section-intro">Free, real helplines. You can contact them about
      bullying, threats or how you feel. It is okay to ask for help even if the
      messages look small.</p>
      <ul class="helpline-list">{items}</ul>
      <p class="help-note">This page is not emergency or clinical advice. If
      someone is in immediate danger, call your local emergency number (for
      example 112 in much of Europe, 911 in the US, 999 in the UK).</p>
    </section>
    """


def render_page(
    text: str = "",
    analysis: Optional[Analysis] = None,
    error: str = "",
) -> str:
    """Return the full HTML page. Pass an analysis to show a result."""
    if analysis is not None:
        words, characters = analysis.words, analysis.characters
    else:
        words, characters = len(text.split()), len(text)

    if analysis is not None:
        result_block = _results_html(analysis)
    else:
        result_block = """
      <section class="card empty-state">
        <h2>Results</h2>
        <p>Your score, the exact words behind each flag and the next steps will
        appear here. Start with an example if you want to see how it works.</p>
      </section>
        """

    error_html = f'<p class="error" role="alert">{escape(error)}</p>' if error else ""

    return f"""<!doctype html>
<html lang="en" data-theme="light">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="color-scheme" content="light dark" />
    <meta name="description" content="A free, private text check for cyberbullying. Paste a message and see a risk score, plain-English reasons and next steps." />
    <title>Text Check - Cyberbullying Detector</title>
    <link rel="stylesheet" href="/static/styles.css" />
  </head>
  <body>
    <div class="page">
      <a class="skip-link" href="#main">Skip to the text check</a>

      <header class="site-header">
        <div class="header-row">
          <div>
            <p class="eyebrow">Private text check &middot; nothing is saved</p>
            <h1>Text Check<span class="header-sub">A cyberbullying detector</span></h1>
          </div>
          <button type="button" class="theme-toggle" id="theme-toggle" aria-pressed="false">
            &#9789; Dark mode
          </button>
        </div>

        <p class="lede">Paste a message or a whole conversation. Text Check looks for
        insults, threats, harassment, hate speech, exclusion, sexual harassment,
        shaming and shared private details. You get a risk score, the words that
        caused each flag, and what to do next.</p>
        <p class="privacy-note">The check runs on this local Python program. No sign-up,
        no account, no tracking, and the text is not stored. A rule-based check is a
        guide, not a final judgement.</p>
      </header>

      <main id="main" class="layout">
        <section class="card" aria-labelledby="input-heading">
          <h2 id="input-heading">Check a message</h2>

          <form method="post" action="/">
            <label class="field-label" for="message">Message or conversation</label>
            <textarea id="message" name="message" class="message-input" rows="9"
              placeholder="Paste the message here. You can include several messages from a chat."
              spellcheck="false" aria-describedby="message-help">{escape(text)}</textarea>
            <p id="message-help" class="help-text">{words} words &middot; {characters} characters.
            The text is used for this check only.</p>
            {error_html}

            <div class="button-row">
              <button type="submit" class="primary">Analyse text</button>
              <a class="secondary link-button" href="/">Clear</a>
            </div>
          </form>

          <div class="examples">
            <h3>Try an example</h3>
            <div class="example-row">{_examples_html()}</div>
          </div>

          <details class="checks">
            <summary>What it checks for</summary>
            <ul class="check-list">{_checks_html()}</ul>
          </details>
        </section>

        <div class="result-host" aria-live="polite">
          {result_block}
        </div>

        {_steps_html()}
        {_help_html()}

        <section class="disclaimer" aria-labelledby="disclaimer-heading">
          <h2 id="disclaimer-heading">Disclaimer</h2>
          <p>Text Check is an automated text check. It uses keyword and phrase lists
          plus simple patterns, so it can miss harm and it can flag harmless words.
          It is not a trained clinician, a counsellor or the police, and its score is
          not a final judgement about a person. Always use your own judgement and talk
          to a trusted adult, moderator or support service.</p>
        </section>
      </main>

      <footer class="site-footer">
        <p>Text Check - a cyberbullying text checker made for <strong>Mersal Rahul</strong>.
        Free to use, private by design.</p>
      </footer>
    </div>

    <script>
      (function () {{
        var root = document.documentElement;
        var button = document.getElementById("theme-toggle");
        var saved = null;
        try {{ saved = localStorage.getItem("textcheck-theme"); }} catch (error) {{ saved = null; }}
        if (saved !== "light" && saved !== "dark") {{
          saved = window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
        }}
        function apply(theme) {{
          root.dataset.theme = theme;
          button.textContent = theme === "dark" ? "\u2600 Light mode" : "\u263E Dark mode";
          button.setAttribute("aria-pressed", theme === "dark" ? "true" : "false");
        }}
        apply(saved);
        button.addEventListener("click", function () {{
          var next = root.dataset.theme === "dark" ? "light" : "dark";
          apply(next);
          try {{ localStorage.setItem("textcheck-theme", next); }} catch (error) {{}}
        }});
      }})();
    </script>
  </body>
</html>
"""
