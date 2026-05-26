# Projects — worked examples

End-to-end walkthroughs of the common (and easy-to-get-wrong) project flows. Each shows the user request, the steps, the exact tool calls, and what to tell the user. Tool-call notation matches the harness API tools: `read(endpoint, activity, params)`, `create(endpoint, payload, activity)`, `update(endpoint, payload, activity, method=…)`, `delete(endpoint, activity, payload=…)`. Placeholders like `<ctx.user_id>`, `<orgId>`, `<canvasId>` are values you already hold from runtime context or a prior read.

---

## 1. Create a project inside an organization

**User:** "Create a project called *Q3 Onboarding* in Acme."

The footgun: a canvas created with an org but no `space_id` is orphaned (invisible in the UI). Always resolve a space first.

1. Resolve the org id (skip if Acme is already the active org in context):
   ```
   read("/api/organizations", "Find the Acme organization")
   # → match { name: "Acme" } → <orgId>
   ```
2. Resolve the space — default to the company space:
   ```
   read("/api/organizations/<orgId>/spaces", "Get spaces for Acme")
   # → pick the entry with space_type === "company" → <companySpaceId>
   ```
3. Create with both ids:
   ```
   create("/api/canvas",
          { name: "Q3 Onboarding", organization_id: "<orgId>", space_id: "<companySpaceId>" },
          "Create the 'Q3 Onboarding' project in Acme")
   # → { canvas: { id, name, ... } }
   ```
4. **Report:** "Created the *Q3 Onboarding* project in Acme. It's empty — want me to add a first splotch?"

> If the user said "private" / "just for me", pick `space_type === "personal"` in step 2 instead.

---

## 2. Open a project by name (and see what's in it)

**User:** "What's in my *Billing Revamp* project?"

There is no get-one-canvas-by-id endpoint — list and match. Splotches come embedded in the list response.

1. ```
   read("/api/canvas", "List the user's projects", { user_id: "<ctx.user_id>", limit: 50 })
   # → { canvases: [ { id, name, splotches: [...] }, ... ] }
   ```
2. Match `name === "Billing Revamp"` (if two match, ask which). Read its `splotches` array straight from the response — no second call needed.
3. **Report:** "*Billing Revamp* has 4 splotches: Invoice Intake, Approval Routing, Dunning, and Refunds. Which one do you want to work on?"

---

## 3. Rename a project and turn on its public share link

**User:** "Rename *Untitled* to *Vendor Onboarding* and make it shareable."

Both `name` and `shared` are written through `PUT /api/canvas` with the id **in the body** — and only those two fields are writable. Use `method="PUT"` (the default PATCH 404s here).

1. Resolve `<canvasId>` (from context, or list as in example 2).
2. Rename:
   ```
   update("/api/canvas", { id: "<canvasId>", name: "Vendor Onboarding" },
          "Rename the project to 'Vendor Onboarding'", method="PUT")
   ```
3. Turn on the public link (this is the *public share link*, not inviting a person):
   ```
   update("/api/canvas", { id: "<canvasId>", shared: true },
          "Enable the public share link", method="PUT")
   ```
4. **Report:** "Renamed it to *Vendor Onboarding* and turned on its public share link. Anyone with the link can now view it."

---

## 4. Invite a teammate to a project

**User:** "Invite alice@acme.com to the *Vendor Onboarding* project so she can edit."

Inviting a person is different from the public link. The email sends immediately (no draft), so confirm the address and role first. "so she can edit" → `editor`; default to `viewer` when the user doesn't say.

1. Resolve `<canvasId>` for *Vendor Onboarding*.
2. Confirm with the user: "Invite **alice@acme.com** as an **editor** of *Vendor Onboarding*? The invite email goes out right away." → on yes:
   ```
   create("/api/canvases/<canvasId>/invitations",
          { email: "alice@acme.com", name: "Alice", role: "editor" },
          "Invite alice@acme.com as editor of Vendor Onboarding")
   # → { invitation: { ..., status: "SENT" } }
   ```
3. **Report:** "Invited alice@acme.com as an editor — the invitation email is on its way. If she doesn't get it, I can resend after 5 minutes, or you can share the project link directly."

> Resend/revoke later: `update("/api/canvases/<canvasId>/invitations", { invitationId: "<id>", action: "resend" }, "Resend the invite")` — `resend` is rate-limited to once every 5 minutes (429 otherwise).

---

## 5. Delete a project

**User:** "Delete the *Old Draft* project."

Destructive and irreversible — it cascades to every splotch, version, text, and diagram in the project. The id goes in the **body**, so pass it as `payload`. Confirm by name first.

1. Resolve `<canvasId>` for *Old Draft* (and note its splotch count from the listing).
2. Confirm: "Deleting *Old Draft* will permanently remove the project and its 3 splotches. This can't be undone — go ahead?" → on yes:
   ```
   delete("/api/canvas", "Delete the 'Old Draft' project", payload={ id: "<canvasId>" })
   ```
3. Verify it's gone:
   ```
   read("/api/canvas", "Confirm the project was deleted", { user_id: "<ctx.user_id>", limit: 50 })
   # → 'Old Draft' no longer present
   ```
4. **Report:** "Deleted *Old Draft* and its 3 splotches."

> If the user is unsure or the project has many splotches, surface the count and pause — don't delete on a vague "clean up my projects."
