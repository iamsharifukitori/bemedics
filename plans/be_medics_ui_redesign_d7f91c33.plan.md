---
name: Be Medics UI Redesign
overview: "Phased full-app UI redesign for Be Medics: establish a medical/trust design system on Bootstrap 5, refactor the app shell and shared components, then roll out consistent patterns across all ~48 pages—starting with foundation and navigation, ending with POS, print, and workflow screens."
todos:
  - id: design-tokens
    content: "Phase 1: Replace CSS tokens with medical/trust teal palette; add missing utilities and full Bootstrap overrides in custom.css"
    status: pending
  - id: template-partials
    content: "Phase 1: Create templates/components/ partials (page_header, stat_card, empty_state, form_field, form_actions, confirm_modal)"
    status: pending
  - id: app-shell
    content: "Phase 2: Redesign base.html shell — sidebar, navbar, mobile nav parity, theme fixes, expanded Reports/Catalog nav"
    status: pending
  - id: fix-missing-templates
    content: "Phase 2: Create branch_form.html, purchase_order_print.html, proforma_print.html"
    status: pending
  - id: page-patterns
    content: "Phase 3: Implement 4 page patterns (List, Form, Detail/Workflow, Report) using partials; migrate customer_list + customer_form as references"
    status: pending
  - id: dashboard-login
    content: "Phase 4/5: Redesign dashboard.html and login.html — remove inline styles, apply stat_card partial and medical auth card"
    status: pending
  - id: pos-redesign
    content: "Phase 5: Extract POS inline CSS to pages/pos.css; re-theme cart and payment UI with brand tokens"
    status: pending
  - id: module-rollout
    content: "Phase 4: Roll out patterns to all remaining modules (products, inventory, purchases, sales, reports, accounts, branches, suppliers)"
    status: pending
  - id: print-templates
    content: "Phase 5: Unify receipt, invoice, PO, and proforma print layouts with shared letterhead style"
    status: pending
  - id: qa-pass
    content: "Final QA: light/dark mode, mobile/desktop, critical user flows across all ~48 pages"
    status: pending
isProject: false
---

# Be Medics Full UI Redesign Plan

## Current State

Be Medics is a Django pharmacy POS with **~48 user-facing pages** across 11 modules, all extending [`templates/core/base.html`](templates/core/base.html). Styling lives mainly in [`static/css/custom.css`](static/css/custom.css) (slate/neutral tokens) with **heavy inline styles** on dashboard, POS, and login. Two unused scaffolds ([`templates/generic_list.html`](templates/generic_list.html), [`templates/generic_form.html`](templates/generic_form.html)) duplicate what every app template copies manually.

**Key pain points to fix:**
- Split visual identity: slate `--primary` vs blue `--info` vs POS/login one-off gradients
- Undefined utilities (`bg-tertiary`, `max-w-md`) in base template
- Incomplete navigation (7 reports exist; sidebar links to 1; mobile nav is a subset)
- 3 broken views with missing templates (`branch_form`, `purchase_order_print`, `proforma_print`)
- No shared template partials; dark-mode leaks (`text-dark` in navbar)

```mermaid
flowchart TB
  subgraph phase1 [Phase 1: Design System]
    tokens[CSS tokens medical/trust]
    components[Component CSS library]
    partials[Django template partials]
  end
  subgraph phase2 [Phase 2: App Shell]
    base[base.html redesign]
    nav[Unified navigation]
    search[Global search or remove]
  end
  subgraph phase3 [Phase 3: Page Patterns]
    listPattern[List page pattern]
    formPattern[Form page pattern]
    detailPattern[Detail and workflow pattern]
    reportPattern[Report and table pattern]
  end
  subgraph phase4 [Phase 4: Module Rollout]
    modules[All 11 app modules]
  end
  subgraph phase5 [Phase 5: Special Screens]
    pos[POS register]
    print[Print layouts]
    auth[Login and auth]
  end
  phase1 --> phase2 --> phase3 --> phase4 --> phase5
```

---

## Target Design Direction: Medical / Trust

| Token | Light | Dark | Role |
|-------|-------|------|------|
| `--brand-primary` | `#0d9488` (teal-600) | `#2dd4bf` (teal-400) | Primary actions, active nav |
| `--brand-secondary` | `#0284c7` (sky-600) | `#38bdf8` | Links, info states |
| `--bg-color` | `#f8fafc` | `#0f172a` | Page background |
| `--bg-surface` | `#ffffff` | `#1e293b` | Cards, sidebar |
| `--text-primary` | `#0f172a` | `#f1f5f9` | Body text |
| `--text-muted` | `#64748b` | `#94a3b8` | Secondary text |
| `--success` | `#059669` | same | Stock OK, paid |
| `--warning` | `#d97706` | same | Low stock, credit balance |
| `--danger` | `#dc2626` | same | Expired, over limit |

**Typography:** Keep Inter; add a slightly larger scale for page titles (`1.25rem` mobile / `1.5rem` desktop). **Shape:** Softer cards (`--radius-lg: 12px`), subtle shadows, no heavy gradients except POS payment buttons.

**Logo treatment:** Teal accent on [`static/img/logo.svg`](static/img/logo.svg) if needed; ensure contrast in both themes.

---

## Phase 1 — Design System Foundation (Week 1)

### 1.1 Restructure CSS

Split [`static/css/custom.css`](static/css/custom.css) into logical sections (single file initially, optional split later):

```
static/css/
  custom.css          # imports or contains all sections
  (future) tokens.css, layout.css, components.css, pages.css
```

**Deliverables:**
- Replace slate `--primary` with medical teal brand tokens
- Map Bootstrap overrides: `.btn-primary` → teal, `.btn-outline-*` full set, `.badge`, `.alert`, `.table`, `.list-group-item`
- Add missing utilities: `.bg-tertiary`, `.max-w-md`, `.text-brand`, toast positioning
- Fix dark-mode: remove hardcoded `text-dark`; use `var(--text-primary)` everywhere
- Standardize `.stat-card`, `.page-header`, `.empty-state`, `.action-bar` components

### 1.2 Shared Django Template Partials

Create [`templates/components/`](templates/components/) (new folder):

| Partial | Purpose |
|---------|---------|
| `page_header.html` | Title, icon, primary action button, optional breadcrumb |
| `list_item.html` | Configurable list-group row (title, subtitle, badge, actions) |
| `empty_state.html` | Icon + message + optional CTA |
| `stat_card.html` | Dashboard/report KPI tile |
| `form_field.html` | Single field with label, errors, help text |
| `form_actions.html` | Save / Cancel sticky footer on mobile |
| `confirm_modal.html` | Replace native `confirm()` for deletes |
| `messages.html` | Extract from base.html |

Update [`templates/generic_list.html`](templates/generic_list.html) and [`templates/generic_form.html`](templates/generic_form.html) to use partials and fix invalid Django syntax (`item.is_active is defined` → context flag).

### 1.3 JS Utilities

Extend [`static/js/custom.js`](static/js/custom.js):
- Position toast container (top-right, z-index)
- Wire `confirmAction()` into delete/toggle buttons
- Add `initPageHeader()` for sticky mobile action bars if needed

---

## Phase 2 — App Shell & Navigation (Week 1–2)

### 2.1 Redesign [`templates/core/base.html`](templates/core/base.html)

- **Sidebar:** Teal active indicator (left border + subtle bg), grouped sections with collapsible submenus on desktop
- **Top bar:** Branch name badge, functional global search (products + sales by invoice #) or remove placeholder until ready
- **Mobile:** Sync offcanvas menu with full desktop nav; bottom nav keeps POS FAB center
- **User menu:** Avatar initials circle with teal ring
- **Theme toggle:** Update meta `theme-color` dynamically

### 2.2 Navigation Information Architecture

Expand sidebar to cover all reachable pages:

```mermaid
flowchart LR
  overview[Overview: Dashboard]
  pos[POS Register]
  inventory[Inventory: Products, Stock, Alerts, Receive, Scan]
  catalog[Catalog: Brands, Categories, Manufacturers, Import]
  purchasing[Purchasing: Suppliers, POs]
  sales[Sales: History, Invoices, Customers]
  reports[Reports: Daily, Weekly, Monthly, P and L, Best Sellers, Expiring, Valuation]
  mgmt[Management: Branches, Users]
```

- Reports section: collapsible submenu (all 7 report URLs from [`apps/reports/urls.py`](apps/reports/urls.py))
- Product catalog links currently hidden from nav → add under Inventory or Catalog
- Mobile offcanvas mirrors desktop (no missing POS/branches/users)

### 2.3 Fix Broken Templates

Create missing templates as part of shell rollout:
- [`templates/branches/branch_form.html`](templates/branches/branch_form.html)
- [`templates/purchases/purchase_order_print.html`](templates/purchases/purchase_order_print.html)
- [`templates/sales/proforma_print.html`](templates/sales/proforma_print.html)

---

## Phase 3 — Unified Page Patterns (Week 2)

Define 4 page archetypes every screen maps to:

### Pattern A: List Page (mobile-first, desktop table option)

Used by: customers, suppliers, branches, users, POs, sales history, invoices, brands, categories, manufacturers, stock alerts.

Structure:
```
page_header (title + Add + optional filter/search)
→ filter bar (optional)
→ mobile: card/list-group rows
→ desktop (lg+): responsive table with same data
→ pagination footer
→ empty_state
```

Migrate [`templates/customers/customer_list.html`](templates/customers/customer_list.html) first as the reference implementation, then replicate across ~15 list templates.

### Pattern B: Form Page

Used by: all create/edit forms (~12 pages).

Structure:
```
page_header
→ card with form_fields partial loop
→ form_actions (sticky bottom on mobile: full-width Save)
```

Optional: use django-crispy-forms later; for now keep manual rendering via `form_field.html` partial for consistency without new dependency wiring.

### Pattern C: Detail / Workflow Page

Used by: product detail, sale detail, PO detail/receive, customer/supplier payments, stock transfer, receive stock, barcode scan, product import, sale edit, invoice builder.

Structure:
```
page_header with status badge
→ summary card (key metadata grid)
→ primary workflow area (formset, scanner, line items)
→ secondary actions sidebar or bottom sheet on mobile
```

### Pattern D: Report / Analytics Page

Used by: all 7 reports + dashboard widgets.

Structure:
```
page_header + date range filter
→ stat_card row
→ chart or table section
→ export/print action if applicable
```

Consolidate inline chart CSS from [`templates/reports/profit_loss.html`](templates/reports/profit_loss.html) into `custom.css` `.chart-bar` component.

---

## Phase 4 — Module-by-Module Rollout (Week 3–5)

Apply patterns in priority order (highest daily use first):

| Priority | Module | Pages | Pattern | Notes |
|----------|--------|-------|---------|-------|
| P0 | Core | dashboard | D | KPI cards, widget grid, expired modal |
| P0 | Sales | pos, sale_list, sale_detail, receipt | C + special | POS gets dedicated CSS file section |
| P1 | Products | list, detail, form, import, brand/category/manufacturer | A/B/C | Card grid on product list → unify with Pattern A desktop table |
| P1 | Inventory | stock_list, alerts, batch_form, transfer, receive, scan | A/B/C | Scanner pages share workflow partial |
| P2 | Purchases | PO list/form/detail/receive/print | A/B/C + print | |
| P2 | Customers | list/form/payments/invoices | A/B/C | |
| P2 | Suppliers | list/form/payments | A/B/C | |
| P3 | Reports | all 7 | D | Shared report filter partial |
| P3 | Accounts | login, profile, user list/form | B + auth | Login: teal/white medical card, theme-aware |
| P3 | Branches | list/form | A/B | |

**Per-page checklist:**
- [ ] Extends base with no inline `<style>` (move to CSS)
- [ ] Uses `page_header` partial
- [ ] Empty state component
- [ ] Consistent currency display via `formatCurrency()` or template filter
- [ ] Dark mode verified
- [ ] Mobile touch targets ≥ 44px (`btn-mobile` standardized)
- [ ] Action buttons use icon + aria-label

---

## Phase 5 — Special Screens (Week 5–6)

### POS ([`templates/sales/pos.html`](templates/sales/pos.html))

- Extract ~600 lines of inline CSS to `static/css/pages/pos.css` (loaded via `extra_head`)
- Re-theme payment buttons: keep distinct Cash/M-Pesa/Card colors but align scan/cart chrome with teal brand
- Improve cart readability: larger totals, clearer line-item delete
- Consider collapsible product search panel on mobile

### Print Layouts (standalone, no base.html)

- [`templates/sales/receipt.html`](templates/sales/receipt.html) — 80mm thermal: add Be Medics teal header stripe, keep monospace body
- [`templates/sales/invoice_print.html`](templates/sales/invoice_print.html) — A4: professional letterhead with logo + teal accent rule
- New PO/proforma prints: match invoice style

### Login ([`templates/accounts/login.html`](templates/accounts/login.html))

- Replace blue Bootstrap gradient with white/teal medical card
- Add subtle pharmacy imagery or icon pattern (CSS background, no new image assets required)
- Respect dark mode

### Dashboard ([`templates/core/dashboard.html`](templates/core/dashboard.html))

- Remove all inline styles; use `stat_card.html` partial
- Teal accent on primary KPI (today's revenue)
- Quick actions grid: uniform card size, teal hover border
- Widget cards: consistent header with "View all" links

---

## Architecture After Redesign

```mermaid
flowchart TB
  base[core/base.html]
  partials[templates/components/*]
  css[static/css/custom.css]
  js[static/js/custom.js]
  base --> partials
  base --> css
  base --> js
  listPages[List pages Pattern A]
  formPages[Form pages Pattern B]
  workflowPages[Workflow pages Pattern C]
  reportPages[Report pages Pattern D]
  listPages --> partials
  formPages --> partials
  workflowPages --> partials
  reportPages --> partials
  posPage[POS pos.css]
  printPages[Print templates]
  posPage --> css
```

---

## Files Changed (Summary)

| Area | Primary files |
|------|---------------|
| Design system | [`static/css/custom.css`](static/css/custom.css), new `static/css/pages/pos.css` |
| JS | [`static/js/custom.js`](static/js/custom.js) |
| Shell | [`templates/core/base.html`](templates/core/base.html) |
| Components | New `templates/components/*.html` (8 partials) |
| Generics | [`templates/generic_list.html`](templates/generic_list.html), [`templates/generic_form.html`](templates/generic_form.html) |
| All app templates | ~50 files under `templates/` |
| Missing fixes | 3 new print/form templates |
| Optional | Django template tag for currency formatting |

**Out of scope (unless requested later):** Tailwind migration, crispy-forms wiring, npm build pipeline, PWA/offline, accessibility audit (WCAG)—though touch targets and aria-labels will be improved inline.

---

## Testing Plan

- Visual regression pass: light + dark mode on every page
- Responsive breakpoints: 375px (phone), 768px (tablet), 1280px (desktop)
- Critical flows: login → POS sale → receipt print; PO create → receive; customer credit payment
- Cross-browser: Chrome + Safari mobile (iOS viewport-fit already in base)
- Verify 3 previously broken URLs render correctly

---

## Recommended Execution Order

1. CSS tokens + component classes (Phase 1)
2. Template partials + migrate one list + one form as references (Phase 1 + 3)
3. base.html + full navigation (Phase 2)
4. Dashboard + Login (high visibility, validates system)
5. POS (most complex, dedicated CSS)
6. Remaining modules in P0 → P3 order (Phase 4)
7. Print templates + polish pass (Phase 5)

Estimated effort: **4–6 weeks** for one developer doing incremental PRs per module; can ship Phase 1–2 as a visible milestone within the first week.
