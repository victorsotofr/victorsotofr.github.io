# State machines

The site is one static page (`index.html` + `style.css`) with **no JavaScript**. It has no explicit state machine: no stored state, no requests, no retries, no concurrency in the browser. State is implicit in three places: what CSS selects from the environment, what the content says about time (current role, project status), and where a change sits on its way to the live site. Each machine below lists its states, its invariants, the transitions, and the test that enforces it (`tests/test_site.py`, run with `python3 -m unittest discover tests`).

Last audited 2026-11-29 against `b9ceb7a` plus the fixes below.

## 1. Theme (CSS media state)

States are combinations of `prefers-color-scheme` and print. Print wins: `@media print` comes last at equal specificity.

| State | Selected by | Tokens from |
|---|---|---|
| Light | default | `:root` |
| Dark | `prefers-color-scheme: dark` | dark `@media` block |
| Print | `@media print` (either scheme) | print block (`--background`, `--foreground`, `--secondary`); `--focus`, `--link-rule`, `--current-rule` stay from the screen scheme |

| From → To | Trigger |
|---|---|
| Light ↔ Dark | OS appearance changes (live, no reload) |
| Light/Dark → Print | print dialog opens; back when it closes |

**Invariants**
- T1. Dark redefines every token `:root` defines (otherwise a light value leaks into dark). Test: `test_dark_mode_redefines_every_light_token`. ✅ holds.
- T2. Print sets the surface tokens to black on white. Test: `test_print_overrides_surface_tokens`. ✅ holds.
- T3. `::selection` uses fixed colors (#ffff00 / #151516), legible in both schemes. Checked by reading. ✅

## 2. Cursor animation

| State | Condition |
|---|---|
| Blinking | default: `blink 1.1s step-end infinite`, visible 0–49 %, hidden 50–100 % |
| Steady | `prefers-reduced-motion: reduce` → `animation: none` (stays visible) |
| Hidden | print → `display: none` |

Transitions follow the OS setting live. Invariant: the glyph is `aria-hidden`, so no state is announced to screen readers. ✅

## 3. Focus and navigation

| Element | States | Transition |
|---|---|---|
| Skip link | off-screen (`translateY(-200%)`) → on-screen | gains `:focus` (first Tab) / loses it |
| Skip target `#about` (`<main>`) | unfocused → focused | activating the skip link; `tabindex="-1"` makes it focusable without entering the Tab order |
| Links | rest → hover (dotted underline) → focus (2px outline); context links in Experience/Education move from a muted rule to `currentColor` on hover/focus | pointer / keyboard |

**Invariant**
- F1. The skip link's `href` names an element with `tabindex="-1"`. Test: `test_skip_link_target_is_focusable`. ✅ holds.

## 4. Content lifecycle (time-dependent state written into the HTML)

### Experience entry

| State | Markup |
|---|---|
| Current | `li.current-role`, `Current` label, date `… –present` |
| Past | plain `li`, closed date range |

Transition Current → Past (on leaving a role) means: remove `current-role` and the label, close the date, update the meta and OG descriptions and the About text. Promoting a new role does the reverse.

**Invariants**
- C1. Exactly one Current entry, and it says "present". Test: `test_exactly_one_current_role_and_it_is_open_ended`. ✅
- C2. No other entry is open-ended. Test: `test_only_current_role_is_open_ended`. ✅
- C3. The meta description names the current employer. Test: `test_meta_description_names_current_employer`. ✅

### Selected project

| State | Label | Source of truth |
|---|---|---|
| Ongoing | `/ Ongoing` | the repo README |
| Beta | `/ Beta` | the repo README "Status: beta" |
| Released / unlabelled | none | — |
| Archived | `/ Archived` | the repo README says stopped / archived |

Allowed transitions: (new) → Ongoing or Beta → unlabelled → Archived; Beta → unlabelled at public release. Any state → removed if the repo goes private: every project link must stay public.

**Invariants**
- P1. A label is one of `Ongoing`, `Beta`, `Archived`. Test: `test_project_statuses_are_from_known_set`. ✅
- P2. The label matches the repo. Checked by hand on 2026-11-29 (`gh repo view`, READMEs): ml-competitions active → Ongoing; open-chess-trainer "Status: beta" → Beta; predibronx "stopped on May 19, 2026" → **was unlabelled, fixed to Archived** (issue 1); glose and orianna-crm public, unlabelled. Regression test: `test_stopped_project_is_marked_archived`.

## 5. Publication pipeline

```
edited ─commit─▶ committed ─push─▶ on origin/main ─Pages build (~25 s)─▶ live ─CDN/browser cache (max-age=600)─▶ seen by visitors
```

| From | To | Trigger | Failure / retry behavior |
|---|---|---|---|
| edited | committed | `git commit` | — |
| committed | on origin/main | `git push` | rejected push leaves it local; retry is idempotent |
| on origin/main | live | `pages-build-deployment` workflow | failed build keeps the previous version live; re-run or a new push retries |
| live | seen | caches expire after ≤ 600 s | a visitor can see the previous version for up to 10 minutes |

**Concurrency.** Two pushes in quick succession start two builds. Observed: `a35db20` and `172945b` were pushed 2½ minutes apart (2026-11-17), both built, and the later one ended live. No overlap problem found.

**Mixed-version state.** HTML and CSS are cached separately, so for up to 600 s a visitor can get new HTML with old CSS. The `?v=` token on `style.css` and the favicon bounds this only when bumped with every change.
- D1. Local assets exist and carry a `?v=` token. Test: `test_local_assets_exist_and_are_versioned`. ✅
- D2. The token changes whenever `style.css` changes. Checked against history: every CSS commit since `0b437b5` changed the token (navy → midnight → charcoal → hierarchy). Not automated: changing the token is a manual step before pushing.
- D3. Live = `origin/main` = local `main`. Checked 2026-11-29: `index.html`, `style.css` and `favicon-vs.svg` served by Pages are byte-identical to `b9ceb7a`; the last 8 Pages builds succeeded.

## Bugs found and fixed

Ranked by impact. Everything else above was checked and holds.

| # | Issue | Evidence | Fix | Regression test |
|---|---|---|---|---|
| 1 | **Project status out of date.** PrediBronx showed no status (reads as a running project) though it stopped on 2026-05-19 and the repo calls it archived. | predibronx README "Status: stopped on May 19, 2026"; repo description "Archived AI forecasting experiment…" | Added `/ Archived` | `test_stopped_project_is_marked_archived`, `test_project_statuses_are_from_known_set` |
| 2 | **README drifted from the page.** It named "INY World" (the page shows Private Admin Office) and said chess was a "local project mention only" (the page links the public Open Chess Trainer repo). | `README.md` Content notes vs `index.html` | Rewrote Content notes; added a Checks section | `test_readme_names_only_organisations_on_the_page` |
| 3 | **Inconsistent separator spacing.** The Baccalauréat line had no space before `/`, unlike every other line. | `index.html`: `Mathematics<span class="separator">` | Added the space | `test_every_separator_is_preceded_by_whitespace` |

Not bugs: `lyceeduparc.fr` timed out once with `www.` but answers 200; Rothschild (403) and LinkedIn (999) block scripted requests but open in a browser.
