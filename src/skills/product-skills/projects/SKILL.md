---
name: projects
description: Use when the user wants to work with projects (the app's name for canvases) in Splotch — create, list, open, rename, share, or delete a project; organize it into sections; manage who can access it (members, roles, invitations, resolved permissions); or figure out which organization/space a project belongs to. Triggers include "create a project", "new canvas", "list my projects", "open the X project", "rename this project", "share this canvas", "delete the project", "invite someone to the project", "add a section", "who has access", "change their role", "make this public".
---

# Projects (Canvases)

## Purpose

Everything the agent needs to operate on **projects** — the user-facing name for **canvases**, the workspace that holds a user's splotches. This skill owns project lifecycle (create / list / open / rename / share / delete), the structures inside a project (sections), and who can reach it (members, roles, invitations, permissions). It encodes the exact endpoints, where each identifier goes, and the footguns that make these calls silently fail.

## Key concepts

- **A "project" is a `canvas`.** The product calls it a project in the UI; every API path and field calls it a canvas. Use "project" when talking to the user, "canvas" when reasoning about the API.
- **Hierarchy:** `organization` → `space` (one shared **company** space + each user's **personal** space) → `canvas` (project) → `splotches`. A canvas belongs to an org *and* a space, or to a user with no org (a standalone personal canvas).
- **Roles** (project-level access): `owner` > `editor` > `commenter` > `viewer`. Org-level roles are `owner` / `admin` / `member` / `collaborator` / `invitee`.
- **Identity comes from runtime context.** There is no "current user" endpoint. Your `user_id` is given in the **Current Context** section of your system prompt — pass that exact UUID (never a placeholder like `self` or `me`). `GET /api/canvas` *requires* `user_id` and it must equal the caller.

## How you call the Splotch API

All project operations go through the harness API tools (they hit the Splotch app; base URL comes from the `API_BASE_URL` env). Every `endpoint` starts with `/`. Every call takes a short human-readable `activity`.

| Tool | HTTP | Signature | Body? |
|---|---|---|---|
| `read` | GET | `read(endpoint, activity, params)` | no — `params` is the query string |
| `create` | POST | `create(endpoint, payload, activity, params)` | yes — `payload` is the JSON body (required) |
| `update` | PATCH/PUT | `update(endpoint, payload, activity, method, params)` | yes — pass `method="PUT"` for the canvas root route |
| `delete` | DELETE | `delete(endpoint, activity, payload, params)` | optional — `payload` sends a JSON body for endpoints that read the id from the body |

## Workflow

1. **Orient before acting.** Establish which org/space/canvas the user means. If the active canvas/org is already in your runtime context, use it. Otherwise list to resolve a name → id (see step 2). Do not invent ids.
2. **Resolve scope when creating inside an org.** A canvas created with an `organization_id` but no `space_id` is **orphaned** — invisible in the UI and absent from the org listing. Before creating an org project: `read("/api/organizations/{orgId}/spaces", …)`, pick the **company** space by default (`space_type === "company"`), or the **personal** space only if the user says "private"/"just me", then create with both `organization_id` and `space_id`.
3. **Act.** Use the matching endpoint from `references/api.md`. Read that file before any create/update/delete you have not run this conversation — it has the exact path, identifier location, body, and per-endpoint gotchas.
4. **Confirm consequential changes first.** Deleting a project, removing a member, toggling a public share link, and sending invitations are meaningful. State what will happen in plain language and get a yes before calling. (Destructive actions also pass through the approval interrupt.)
5. **Verify, then report.** Re-list or re-read to confirm the change landed (e.g. after create, the new canvas appears in `GET /api/canvas`). Tell the user the outcome in product language — no ids, paths, or tool names unless they ask.

## Decision rules

- **Which list endpoint?**
  - The caller's own projects (with splotches embedded): `GET /api/canvas?user_id=<self>`.
  - Projects in a specific org space: `GET /api/organizations/{orgId}/canvases?space_id=<id>`.
  - Projects shared with the caller across an org: `GET /api/organizations/{orgId}/shared-canvases`.
  - A single public project by id (no auth): `GET /api/canvas/shared?id=<canvasId>` (only when its share link is on).
  - There is **no authenticated "get one canvas by id"** endpoint — to "open" a project, list and match by id/name; its splotches come embedded in the list response.
- **Singular vs plural path** — get this right or you get a 404 HTML page (not a JSON error):
  - Root canvas ops (create / list / rename / share / delete) → **`/api/canvas`** (singular), identifiers in the **body** for writes.
  - Everything scoped to one canvas (sections, members, permissions, invitations) → **`/api/canvases/{canvasId}/…`** (plural), canvasId in the **path**.
- **Default space = company** unless the user signals private/personal.
- **Default invite role = `viewer`.** Escalate to `commenter` only for "to review/comment", `editor` only for "to edit/co-author".
- **Sharing ≠ inviting.** "Make this public / share link" = `PUT /api/canvas {id, shared:true}`. "Invite Alice" = `POST /api/canvases/{canvasId}/invitations`.

## Gotchas

- **Deleting a project needs the id in the request body.** `DELETE /api/canvas` reads `id` from the **body**, not the path or query — pass it as the `delete` tool's `payload`: `delete("/api/canvas", "Delete project", payload={"id": <canvasId>})`. (Batch section delete is the same shape: `{ sectionIds: [...] }` in the body.) Single member/section deletes instead put the id in the path.
- **Canvas delete is a hard cascade.** It destroys the project's splotches, versions, text, and diagrams irreversibly. Always confirm with the user (echo the project name) before attempting.
- **`GET /api/organizations/{orgId}/canvases` returns `{ canvases: [] }` silently without `space_id`.** No error — it just looks empty. It also drops canvases whose `space_id` is null. To list "all my org projects" reliably, prefer `GET /api/canvas?user_id=<self>` and filter by `organization_id`.
- **Rename/share use PUT, not PATCH.** `PUT /api/canvas` with `{id, name?}` or `{id, shared?}` — only `name` and `shared` are writable. Call `update(..., method="PUT")`; the default PATCH will 404 here.
- **`organization_id` is immutable.** No endpoint reassigns a project to another org — you can't "move" a project between orgs.
- **Invitations send the email immediately** — there is no draft. Confirm the email address and role with the user before `POST`. Sending an invite also flips the canvas to `shared = true`.
- **Don't use `/api/canvas/invites`.** It's the legacy guest route (service-role, weaker auth). Use the plural nested route `/api/canvases/{canvasId}/invitations`.
- **`/api/canvases/{canvasId}/permissions` returns the caller's resolved capabilities** (booleans like `canEdit`, `canMove`), not a member list. For the member list use `/api/canvases/{canvasId}/members`.
- **Permission failures come back as 403** with a product message — pass that message through to the user untouched rather than retrying.

## References Map

- Read **`references/api.md`** before any create/update/delete, or whenever you need the exact endpoint, identifier location, body/query shape, role enums, or response shape. It is the per-endpoint source of truth (organized by resource: root ops, listing, spaces, sections, members, permissions, invitations, org resolution).
- Read **`examples/common-flows.md`** when you want a worked pattern for a common request — creating a project in an org (space resolution), opening a project by name, renaming / sharing, inviting a teammate, or deleting a project. Each shows the exact tool-call sequence and what to tell the user.

## Completion criteria

- The requested project action is confirmed against a read — the new/renamed/shared project appears in a fresh `GET /api/canvas` listing (or the member/section/invitation list reflects the change), not merely a `200` from the write.
- For any consequential action (delete, public-share toggle, member removal, invitation) the user explicitly confirmed beforehand.
- The user has been told the outcome in plain product language, with the project named and any follow-up step called out.
