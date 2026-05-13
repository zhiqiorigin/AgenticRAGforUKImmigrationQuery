# Veridex Frontend Style Guide

## Product Position

Veridex is a UK visa policy and evidence assistant. The interface should be simple, professional, and focused on helping users ask questions, browse policy, prepare materials, and monitor system status.

The product should not feel like a complex command center. The main experience is a clean guided conversation.

## Core Design Direction

- Calm professional workspace.
- Chat-first assistant experience.
- Policy and evidence information should be easy to scan.
- Monitoring pages can use charts, but should stay simple.
- Avoid generic AI visuals such as purple gradients, floating blobs, and decorative glass cards.

## Visual System

```css
:root {
  --bg-canvas: #f3f1ea;
  --bg-panel: #ffffff;
  --ink: #17201d;
  --muted: #69736d;
  --line: #d8ddd5;
  --green: #24594c;
  --red: #b94332;
  --gold: #c49745;
  --blue: #2f5f8f;
}
```

Use:

- Green for primary actions and verified states.
- Blue for policy sources and citations.
- Gold for pending items.
- Red only for risks or missing evidence.
- Warm off-white for page background.

## Typography

Recommended:

```css
--font-display: "Fraunces", "Georgia", serif;
--font-ui: "IBM Plex Sans", "Aptos", sans-serif;
--font-mono: "IBM Plex Mono", monospace;
```

Use compact UI typography. Avoid oversized marketing text inside the app.

## App Structure

```text
Left navigation
Main page content
Optional right evidence panel
```

Navigation pages:

- Overview
- Assistant
- Materials
- Policy
- Review
- Operations

## Assistant Page

This is the most important page.

Goal: make it feel close to ChatGPT, but adapted for visa questions.

Layout:

- Simple top bar with product name, language, and mode.
- Centered chat column.
- Welcome prompt when empty.
- Suggested starter questions.
- Conversation messages.
- Sticky input composer at the bottom.
- Optional citation/evidence panel on the right.

Keep this page simple. Do not add dashboard widgets inside the conversation area.

Suggested starter questions:

- What documents do I need for a UK Student visa?
- How do I prove maintenance funds?
- Can my dependant apply with me?
- What evidence supports a visitor visa application?

## Overview Page

Goal: show the user's case status quickly.

Use simple cards:

- Case route
- Material readiness
- Citation coverage
- Missing facts
- Next action

## Materials Page

Goal: track application documents.

Layout:

- Evidence groups.
- Document rows.
- Status labels: Ready, Missing, Review.
- Progress bars.

Keep it closer to a checklist than a dashboard.

## Policy Page

Goal: browse policy sources.

Initial version:

- Search input.
- Route filters.
- Policy list.
- Source preview panel.

Future version:

- Add a graph view showing policy relationships.
- Nodes can represent route, policy document, section, requirement, evidence item, citation, and answer claim.

Relationships:

- requires
- supports
- cites
- depends on
- belongs to route

## Review Page

Goal: check whether an assistant answer is reliable.

Show:

- Citation coverage.
- Unsupported claims.
- Missing facts.
- Freshness.
- Final recommendation.

Keep the page audit-like and compact.

## Operations Page

Goal: monitor backend and assistant traffic.

Use ECharts-style visuals:

- Request volume line chart.
- Latency chart.
- Error rate gauge.
- Route traffic bar chart.
- Endpoint table.

Use muted colors. Red only means errors.

## Image Mockups

Create separate images for each interface instead of one complex all-in-one image:

- `assistant-chat.png`
- `overview-dashboard.png`
- `materials-checklist.png`
- `policy-browser.png`
- `review-audit.png`
- `operations-monitor.png`
