# Projects (Canvases) — API reference

Source of truth: the Next.js route handlers under `src/app/api/canvas/…`, `src/app/api/canvases/[canvasId]/…`, and `src/app/api/organizations/[orgId]/…`. **When this file and a handler disagree, trust the handler** and update this file.

## How to call (harness tools)

- `read(endpoint, activity, params)` → GET. `params` is the query object.
- `create(endpoint, payload, activity, params)` → POST. `payload` is the JSON body (must be non-empty).
- `update(endpoint, payload, activity, method, params)` → PATCH by default; pass `method="PUT"` where the route requires PUT.
- `delete(endpoint, activity, payload, params)` → DELETE. `payload` is optional; send it for routes that read the id — or a list of ids — from the DELETE body.

`endpoint` always starts with `/`. Auth (the user's session) is attached automatically from runtime context. There is **no** `/api/users/me` — your caller `user_id` is provided in the **Current Context** section of the system prompt; pass that exact UUID (never `self`/`me`).

Two URL families:
- **Singular `/api/canvas`** — root operations on canvases (create, list, rename, share-toggle, delete). For writes, identifiers go in the **body**, not the path.
- **Plural `/api/canvases/{canvasId}/…`** — resources scoped to one canvas (sections, members, permissions, invitations). The canvas id is in the **path**.

Mixing them up returns the Next.js 404 HTML page, which looks like the API "broke."

---

## 1. Canvas root operations — `/api/canvas`

| Operation | Method | Path | Identifiers | Body / Query |
| --- | --- | --- | --- | --- |
| **Create project** | POST | `/api/canvas` | — | body `{ name: string, organization_id?: string, space_id?: string }` |
| **List my projects** | GET | `/api/canvas` | — | query `?user_id=<self, required>&page=1&limit=20` |
| **Rename project** | PUT | `/api/canvas` | id in **body** | body `{ id: string, name: string }` |
| **Toggle public share link** | PUT | `/api/canvas` | id in **body** | body `{ id: string, shared: boolean }` |
| **Delete project** | DELETE | `/api/canvas` | id in **body** | body `{ id: string }` — pass as the `delete` tool's `payload` |

- **Create:** if `organization_id` is supplied the caller must be a member of that org and have create rights (else `403`). **Always resolve and include a `space_id` for org projects** (see §3) — without it the canvas is orphaned. Standalone personal projects (no org) can omit both. Returns `{ message, canvas }`.
- **List:** `user_id` is required and must equal the caller (`403` otherwise; `400` if missing). Each returned canvas **embeds its `splotches`** (with version/text/diagram details), so this doubles as "open my projects and see their contents." Returns `{ canvases: [...], pagination: { page, limit, total, hasMore } }`.
- **Rename / share:** only `name` and `shared` are writable; PUT (not PATCH). Call `update("/api/canvas", { id, name }, activity, method="PUT")`.
- **Delete:** the id goes in the **body** — `delete("/api/canvas", activity, payload={ "id": <canvasId> })`. Hard cascade — removes the canvas's splotches, versions, texts, diagrams. Irreversible; confirm with the user first.

Tool examples:
```
read("/api/canvas", "List the user's projects", { user_id: <ctx.user_id>, page: 1, limit: 20 })
create("/api/canvas", { name: "Q3 Onboarding", organization_id: <orgId>, space_id: <companySpaceId> }, "Create project 'Q3 Onboarding'")
update("/api/canvas", { id: <canvasId>, name: "New name" }, "Rename project", method="PUT")
update("/api/canvas", { id: <canvasId>, shared: true }, "Turn on the public share link", method="PUT")
delete("/api/canvas", "Delete project", payload={ id: <canvasId> })
```

---

## 2. Listing projects — which endpoint

| Goal | Method | Path | Notes |
| --- | --- | --- | --- |
| Caller's own projects (+ splotches) | GET | `/api/canvas?user_id=<self>` | Default listing. Filter the result by `organization_id` client-side when you need "my projects in org X." |
| Projects in a specific org space | GET | `/api/organizations/{orgId}/canvases?space_id=<id>` | `space_id` effectively **required** — without it returns `{ canvases: [] }` silently, and it drops `space_id IS NULL` rows. |
| Projects shared with the caller in an org | GET | `/api/organizations/{orgId}/shared-canvases?page&limit` | Canvases the caller has explicit access to outside their usual visibility. |
| Integration-sourced projects | GET | `/api/organizations/{orgId}/integration-canvases` | Filtered to integration sources (e.g. `fireflies`). |
| One **public** project by id | GET | `/api/canvas/shared?id=<canvasId>` | No auth; works only if the project's share link is on (`shared === true`), else `403`. Returns `{ canvas, splotches, sections }`. |

There is **no authenticated get-one-canvas-by-id endpoint**. To open a specific project for the signed-in user, list with `/api/canvas?user_id=` and match by id or name.

---

## 3. Spaces — `/api/organizations/{orgId}/spaces`

| Operation | Method | Path | Returns |
| --- | --- | --- | --- |
| List the caller's spaces in an org | GET | `/api/organizations/{orgId}/spaces` | `{ spaces: [{ id, organization_id, space_type: "company" \| "personal", user_id }] }` |

At most two entries: the org's single **company** space (shared by all members) and the caller's **personal** space (auto-created if missing). Resolve a `space_id` here **before** creating an org project:
1. `read("/api/organizations/{orgId}/spaces", …)`
2. Pick `space_type === "company"` for org-visible projects (the default), or `"personal"` only if the user asked for private/just-me.
3. Include that `space_id` in the create body.

Spaces aren't in the workspace context; the list is cheap — call it once per org and reuse.

---

## 4. Sections — `/api/canvases/{canvasId}/sections`

Sections organize splotches within a project. `canvasId` is in the **path**. All writes require edit rights on the canvas.

| Operation | Method | Path | Body |
| --- | --- | --- | --- |
| List sections | GET | `/api/canvases/{canvasId}/sections` | — |
| Add section | POST | `/api/canvases/{canvasId}/sections` | `{ name, layout, display_order }` — also sets `has_sections = true` |
| Delete sections (batch) | DELETE | `/api/canvases/{canvasId}/sections` | `{ sectionIds: string[] }` — pass as the `delete` tool's `payload` |
| Update a section | PATCH | `/api/canvases/{canvasId}/sections/{sectionId}` | `{ name?, layout?, splotches?, display_order? }` (selective) |
| Delete one section | DELETE | `/api/canvases/{canvasId}/sections/{sectionId}` | — (id in path; callable) |

Sections are returned ordered by `display_order`. Single-section delete puts the id in the path; batch delete sends `{ sectionIds }` as the `delete` tool's `payload`.

---

## 5. Members — `/api/canvases/{canvasId}/members`

Who has project-level access. `canvasId` in path; target user id in path for writes.

| Operation | Method | Path | Body |
| --- | --- | --- | --- |
| List members | GET | `/api/canvases/{canvasId}/members` | — |
| Set/change a member's role | PUT | `/api/canvases/{canvasId}/members/{userId}` | `{ role: "viewer" \| "commenter" \| "editor" \| "owner" \| "no_access" }` |
| Remove a member | DELETE | `/api/canvases/{canvasId}/members/{userId}` | — (id in path; callable) |

- List returns each member with `role` plus org metadata (org owner/admin flags, space type, whether they have explicit project access).
- `role: "no_access"` removes the explicit grant rather than storing a role.
- **You cannot change or remove the canvas owner** (`400`). Removing the last member with no pending invitations also flips the canvas to `shared = false`.
- Use `update(..., method="PUT")` for role changes.

---

## 6. Permissions — resolved capabilities

| Operation | Method | Path | Returns |
| --- | --- | --- | --- |
| Caller's resolved permissions for one canvas | GET | `/api/canvases/{canvasId}/permissions` | `{ permissions: { canEdit, canMove, canComment, … }, isPersonalProject }` |
| Resolved permissions for many canvases | POST | `/api/canvases/batch-permissions` | body `{ canvasIds: string[] }` (max 50) → `{ permissions: { [canvasId]: {…} \| null } }` |

These return capability booleans for the **caller**, not a member roster (for that, use §5). Batch returns `null` for canvases the caller can't access rather than erroring. Use this to decide up front whether an action is even allowed before attempting it.

---

## 7. Invitations — `/api/canvases/{canvasId}/invitations`

Invite people (by email) to a project. `canvasId` in path. Requires guest-management rights on the canvas.

| Operation | Method | Path | Body |
| --- | --- | --- | --- |
| List pending invitations | GET | `/api/canvases/{canvasId}/invitations` | — (returns `status` in `pending`/`SENT`) |
| Send an invitation | POST | `/api/canvases/{canvasId}/invitations` | `{ email, name, role: "viewer" \| "commenter" \| "editor" \| "guest" }` |
| Resend / revoke an invitation | PATCH | `/api/canvases/{canvasId}/invitations` | `{ invitationId, action: "resend" \| "revoke" }` |

- **POST sends the email immediately** (no draft) and flips the canvas to `shared = true`. Validates that the email isn't already invited and doesn't already have access — duplicates return `400` with a clear message; pass it through.
- **Resend has a 5-minute cooldown** — within the window it returns `429` with `retryAfterSeconds`.
- Default role to `viewer` unless the user indicates review (`commenter`) or editing (`editor`).
- Acceptance is a separate public flow the human completes in-app (`/api/canvas-invitations/accept?token=…`); the agent normally does not call it.
- **Do not use the legacy `/api/canvas/invites` route** — weaker auth; this plural route is canonical.

---

## 8. Organization resolution — `/api/organizations`

Canvases live under orgs, so you sometimes need to resolve an `orgId` first.

| Operation | Method | Path | Returns |
| --- | --- | --- | --- |
| List visible orgs | GET | `/api/organizations` | `{ organizations: [{ id, name, org_name, domain, role, subscription_plan, … }] }` |
| Get one org | GET | `/api/organizations/{orgId}` | `{ organization: { id, display_name, domain, owner_user_id, role: "owner"\|"admin"\|"member"\|"collaborator", limits… } }` |
| Update org name/icon | PUT | `/api/organizations/{orgId}` | body `{ name: string, org_icon_url? }` — owner/admin only; updates the display name |

Each org carries the caller's `role`, which gates project creation and management within it.

---

## Gotchas (consolidated)

- **Some deletes read the id from the body.** `DELETE /api/canvas {id}` (delete a project) and batch section delete `{ sectionIds }` take their ids in the **body** — pass them as the `delete` tool's `payload`. Path-based deletes (one member, one section) put the id in the path and need no body.
- **Rename/share are PUT**, not PATCH — pass `method="PUT"` or you hit the 404 HTML page.
- **Org project create needs `space_id`** (resolve via §3) or the project is orphaned: invisible in the UI and absent from `GET /api/organizations/{orgId}/canvases`.
- **`/api/organizations/{orgId}/canvases` without `space_id` returns empty silently** and drops `space_id IS NULL` rows. Prefer `GET /api/canvas?user_id=` for a complete "my projects" list.
- **No get-one-canvas-by-id (authenticated)** — list and match.
- **`organization_id` is immutable** — projects can't be moved between orgs.
- **Singular vs plural URL noun** — root ops `/api/canvas`; per-canvas resources `/api/canvases/{canvasId}/…`.
- **Project delete cascades hard** — splotches, versions, texts, diagrams are destroyed.
- **Permission denials are `403` with a product message** — surface it verbatim; don't retry the same call.
