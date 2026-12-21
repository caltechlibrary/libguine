# 6. Show upcoming events from a scheduled job

- Status: accepted
- Date: 2026-12-21

## Context and Problem Statement

The Events & Workshops hub page (`template-web--events.html`) has a Coming Up
band with the next four events. The design shows each event's category, with a
color per category, and a month/day date block.

The LibCal events widget can't supply that:

- No output format includes the category: not the simple list, not the full
  table, not the RSS feed.
- The date is one string ("2:00pm - 3:30pm, Wednesday, January 13, 2027").
- Only one widget per calendar fits on a page. The container ID is built from
  the calendar and institution IDs only, so a second widget, even with a
  category filter, writes into the same element.
- The widget adds `body { font-family: Arial }` to the page.

## Decision Drivers

- Show the category and give each category its own color.
- Visitors download one small file.
- Follow a pattern the repository already uses.
- A failure leaves the last good list in place, not an empty band.

## Considered Options

1. The LibCal widget as it is, styled with CSS
2. Several LibCal widgets, one per category, held apart by JavaScript
3. A scheduled job reads the LibCal API and builds a small file

## Decision Outcome

**Chosen: Option 3.**

### Option 1: the widget as it is — replaced

Shipped first as a stopgap: four cards with a title and date line, one accent
color, no category.

### Option 2: one widget per category — rejected

Each widget would need JavaScript to load and render it into its own element.
Fragile, and it still has no month/day date.

### Option 3: scheduled job — chosen

The same pattern as the blog and notices
(`events.yml` ➜ `fragments/events/` ➜ GitHub Pages ➜ events widget).

- `.github/workflows/events.yml` runs `events.py` every 15 minutes during work
  hours Monday–Friday, once a day otherwise, and on demand.
- `events.py` gets a token from the LibCal API (v1.1, client credentials),
  reads upcoming events for the calendar, drops events that have started, and
  keeps the next four.
- It writes `fragments/events/coming-up.html`: one `<li>` per event with a
  `c3-category-<id>` class, a `<time>` date block, the category name, the title
  link, and the time range in Pacific time.
- `widget--events-coming-up.html`, in column 23 of the hub, loads that file and
  holds the "View Events & Workshop Calendar" button.
- Styles are in `scss/libguides/_events.scss`. Each category class sets
  `--c3-event-color`. Events without a mapped category use Caltech orange.
- The LibCal API application has read-only scopes: Calendars - Read and
  Events - Read. Its credentials are the repository secrets
  `LIBCAL_API_CLIENT_ID_UPCOMING_EVENTS` and
  `LIBCAL_API_CLIENT_SECRET_UPCOMING_EVENTS`.

## Consequences

Good:

- Category, category color, and a month/day date, as designed.
- Visitors download one small file, and the page keeps its own font.
- If the API or the job fails, the last good list stays published.

Bad, and accepted:

- **An event stays listed up to 15 minutes after it starts.**
- **Category colors are keyed on LibCal category IDs.** New or replaced
  categories need a line in `_events.scss`. The job log prints the ID and
  name of every category it sees.
- **Credentials to look after.** If the LibCal application is deleted or its
  secret is reset, update the two repository secrets.
