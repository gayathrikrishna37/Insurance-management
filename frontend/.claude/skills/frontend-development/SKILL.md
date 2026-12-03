---
name: frontend-development
description: React development guidelines for the Insurance Management System frontend — a single Vite + React app with a Client module and an Admin module, role-based routing, shared components, Axios API integration with the FastAPI backend, and coding standards. Use whenever creating or changing anything under frontend/.
---

# Frontend Development Guide

The developer is a beginner: explain each component, hook and file you create, in plain language.
Read existing files before editing them — never overwrite without checking.

## 1. One app, two modules

- There is **one** React application (one `package.json`, one router, one set of shared components).
- **Client module** (`src/client/`) — for customers, URLs under `/client/...`
- **Admin module** (`src/admin/`) — for administrators, URLs under `/admin/...`
- **Public website** (`src/public/` + `src/plans/`) — home page, plan catalogue, plan details, compare. No login.
- Login and registration (`src/auth/`) are shared. After login, the user's `role` decides where they go
  (`landingFor(user, search)` in `routes/ProtectedRoute.jsx`, which also honours a safe `?next=` link).

## 2. Folder organization

```
src/
├── main.jsx, App.jsx (providers: Theme → Toast → Auth → routes), index.css
├── assets/      # SVG artwork: courthouse.svg (hero/sidebar/login), justice-pattern.svg (page background)
├── public/      # HomePage (hero, plan finder, categories, claims process, FAQ)
├── plans/       # Shared by public site AND client portal: PlanCatalog, PlanDetails, ComparePlans,
│                #   QuoteCalculator (live price), usePlanNavigation (right links + "Buy now" behaviour)
├── auth/        # AuthShell (split-screen frame), LoginPage, RegisterPage
├── client/      # Client pages + client-only pieces: BuyWizardPage (steps: price → nominee → review → documents →
│                #   pay → done), KycUpload (KYC document upload + AI check result; used by the wizard and by
│                #   My Policies for "Upload documents" / retry after rejection), PaymentForm, PayModal, usePayment,
│                #   CoverageCheckerPage ("Policy Help" AI chat, /client/policy-help: bubbles, follow-ups via
│                #   history, answer first then policy cards; conversation kept in sessionStorage),
│                #   ClaimsPage (My Claims + "Track" pop-up: add documents per kind, run the AI check) and
│                #   ClaimForm (new claim: policy details, claim type, personal info, affected person, one upload
│                #   box per document kind, earlier claims, then the AI check and its result)
├── admin/       # Admin pages + admin-only helpers: charts.jsx (Recharts), loadStats.js,
│                #   KnowledgeBasePage (upload documents for Policy Help, /admin/knowledge),
│                #   VerificationsPage (KYC queue: what the AI read, each check, approve/reject override, /admin/verifications),
│                #   ClaimsPage (claims desk: "Needs action" / "Decided by AI" tabs, AI assessment, client history,
│                #   approve/reject and "Change this decision" override until settled)
├── components/  # Generic UI: PageHeader, HeroBanner, DataTable, StatusBadge, StatCard, Icon, Modal, Alert,
│                #   Loader (skeleton), FormField, Tabs, StepIndicator, ClaimTimeline, KycResult (KYC decision + checks),
│                #   ClaimAssessment (AI claim result: who decided, reasons, checks, payout, sources, what the AI read)
├── layouts/     # AppLayout (sidebar + top bar), NotificationBell, UserMenu, ClientLayout, AdminLayout, PublicLayout
├── routes/      # AppRoutes (all URLs) + ProtectedRoute (role check, homeFor, landingFor)
├── services/    # api.js (Axios setup) + one file per backend service
├── context/     # AuthContext, ThemeContext (light/dark), ToastContext (pop-up messages)
├── hooks/       # useAuth, useFetch, useToast, useTheme, useUnreadCount (polls every 15 s),
│                #   useElapsedSeconds (seconds counter while waiting for the AI)
└── utils/       # format.js (money/dates), csv.js (Export CSV), pdf.js (certificate + receipt)
```

Rules:
- `components/` are generic: no API calls, data comes in through props. Reuse before creating new ones.
- Pages live in `client/` or `admin/`. A page fetches data through `services/` and composes components.
- Code used by **both** modules goes in the shared folders, never inside `client/` or `admin/`.
- The client module must never import from `admin/` and vice versa.
- One component per file; PascalCase file names for components, camelCase for others.

## 3. Components

- Function components and hooks only.
- Keep components small; split when a component does more than one job.
- Every data page handles **loading** (`<Loader />` skeleton), **error** (`<Alert>`), and **empty** (`DataTable` `emptyText`).
- Use semantic HTML: `<label htmlFor>` (via `FormField`), real `<button type="button|submit">`s, `alt` text.
- Lists of records use `<DataTable>` with `searchKeys`, `filters`, `exportName` (CSV) — sorting and paging are built in.
  The column key `action` is reserved for button columns (not sorted or exported).
- Success/failure of an action → `useToast()` (`toast.success(...)` / `toast.error(...)`). Form validation errors → `<Alert>`.
- Prefer a confirmation `<Modal>` over `window.confirm` for destructive actions (refunds, etc.).

## 4. Routing (React Router v6)

- All routes are defined in `src/routes/AppRoutes.jsx`.
- Public (inside `PublicLayout`): `/`, `/plans`, `/plans/:id`, `/plans/compare?ids=1,2`. Also `/login`, `/register`.
- The same plan pages appear in the client portal at `/client/policies/...`; `usePlanNavigation()` picks the right links.
- Not logged in → `/login?next=<page>`; after login the user returns there (only if it is inside their own area).
- `<ProtectedRoute role="client">` wraps `/client/*`; `<ProtectedRoute role="admin">` wraps `/admin/*`.
  Wrong role → redirected to their own module. No user → `/login`.
- To add a page: create it in `client/` or `admin/`, add a `<Route>` in `AppRoutes.jsx`, and add a link in
  `ClientLayout.jsx` or `AdminLayout.jsx`.
- Hiding a page in React is only for convenience — the backend always enforces permissions.

## 5. API integration

- `services/api.js` holds the single Axios instance:
  - base URL from `VITE_API_URL` (`.env`), default `http://localhost:8000/api`
  - request interceptor adds `Authorization: Bearer <token>`
  - response interceptor logs the user out on `401`
  - `getErrorMessage(err)` turns backend errors (`detail`) into readable text
- One service file per backend service: `userService`, `policyService`, `purchaseService`, `paymentService`,
  `claimService`, `notificationService`, `assistantService`. Each exports small async functions returning `response.data`.
- KYC uploads (`uploadKycDocuments`) take ~2–15 s because the AI reads each file: show elapsed seconds too.
  Purchase statuses before payment: `PENDING_VERIFICATION`, `MANUAL_REVIEW`, `KYC_REJECTED` (then `PENDING_PAYMENT`).
- Claims: build the form from `getClaimTypes()` (types per plan category + the document kinds each needs); upload with
  `uploadClaimDocuments(id, files, kind)` per box, then `assessClaim(id)` (~8–20 s, show elapsed seconds). Show the
  result with `ClaimAssessment`. Never compute payouts or decisions in React: the server returns them.
- Assistant calls can take 5–20 s: show a loading state with elapsed seconds, and treat HTTP 503
  (`isAssistantOffline(err)`) as "assistant offline" with a friendly message — never as a crash.
- Policy Help's "File claim" opens `/client/claims?purchase_id=<id>&description=<text>`; `ClaimsPage` pre-fills the
  new-claim form from these query params once, then clears them.
- Components never call Axios directly — always go through a service function.
- Load data with `useFetch(fn)`. `fn` must be a stable reference (module-level function or `useCallback`).

## 6. Authentication

- `AuthContext` stores `user` and exposes `login`, `logout`, `updateUser`; access it with `useAuth()`.
- The token and user are kept in `localStorage` (fine for this demo). Never store passwords.

## 7. Forms

- Controlled inputs (`value` + `onChange`), built with `FormField`.
- Validate simple rules on the client; the backend validates again.
- Disable the submit button while saving and show the backend's error with `<Alert>`.
- Convert numeric fields with `Number(...)` before sending.

## 8. Styling

- Theme: neutral "law & order" look — warm stone/charcoal colours with a muted brass accent (`--accent`).
  Headings use a serif font (Georgia); numbers stay in the sans-serif font so digits read clearly.
- Plain CSS in `src/index.css` using the CSS variables at the top. **Light and dark mode**: every colour must be a
  variable defined in both `:root` and `[data-theme="dark"]` — never hard-code `#fff` for a surface.
- Charts: use the wrappers in `admin/charts.jsx` (`RevenueChart`, `MonthlyBarChart`, `DonutChart`, `HorizontalBars`).
  Animations are off so charts always render (including in screenshots/PDF tools).
- PDFs: `utils/pdf.js` (jsPDF). Its built-in fonts cannot draw "₹", so PDFs print "Rs.".
- Icons: use `<Icon name="..." />` (scales, gavel, landmark, shield, users, wallet, ...). Do not add an icon library.
- Dashboards start with `<HeroBanner>`; summary numbers use `<StatCard icon="...">`.
- Reuse existing classes (`card`, `btn btn-primary`, `btn-accent`, `btn-ghost`, `btn-danger`, `btn-sm`, `btn-lg`, `stats`,
  `stats-3`, `dash-grid`, `report-grid`, `grid-2`, `chips`, `badge-*`, `details`, `alert-banner`, `text-link`).
- Payments: the full card number, expiry and CVV never leave the browser — only `card_last4` is sent.
- Do not add a UI library without asking.

## 9. Coding standards

- ES modules, `const`/`let`, arrow functions for callbacks.
- No unused imports, no leftover `console.log`.
- Format money/dates only via `utils/format.js`.
- List `key`s use record IDs, not array indexes.

## 10. Testing each change

1. `npx vite build` must succeed with no errors.
2. Run `npm run dev` (backend running on :8000) and check the page in the browser as both a client and an admin.
