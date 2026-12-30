# Gunpla Web Colorer — Production Plan

**Status:** Draft v1 — based on POC exploration
**Owner:** Solo hobbyist project, non-commercial (for now)
**Last updated:** 2026-09-18

---

## 1. Project Vision

A web app where a user can view a mecha/Gunpla model kit, "paint" it with custom colors directly on top of a real photo of the built kit, and (later) preview it on a custom diecast-style base — without needing 3D modeling, a team, or specialized art skills to build or use.

**Core insight validated during POC phase:** trying to reconstruct a 3D model from runner photos + manual is not feasible for a solo hobbyist with no 3D/team resources. Pivoting to a **2D, photo-based** approach removes that blocker almost entirely, at the cost of true free-rotation 3D and dynamic posing.

### Non-goals (explicitly out of scope for now)
- True 3D rendering / free-angle rotation
- Auto-generating a 3D or 2D model purely from a user's uploaded photo, unsupervised
- Commercial launch or monetization (licensing to be revisited later if this direction changes)
- Physically-accurate relighting (the "light direction" tool is a stylized simulation, not a real render)

---

## 2. What's Been Validated (POC Summary)

| # | Concept tested | Result |
|---|---|---|
| 1 | Flat SVG line-art + region coloring + view switcher | Works well; proves the "color per region" + "switch fixed angles" mechanism. Requires manual illustration per kit — high effort per kit. |
| 2 | Multi-kit data-driven architecture (same viewer, different kit data) | Works. Confirms a `KITS{}`-style config (parts, manual refs, default colors, SVGs) scales without touching viewer code. |
| 3 | Photo-based recolor using real kit photos + hand-drawn polygon masks | Works, but manual polygon masking is slow and imprecise — confirmed masking is the real bottleneck, not the recolor technique. |
| 4 | Automatic background removal (GrabCut, classical CV, fully offline) | Works well, isolates the model from background reliably in most cases. Does **not** separate individual parts (touching, similar-colored parts remain one blob). |
| 5 | AI-assisted part segmentation (SAM) | Would solve part-separation well, but requires downloading model weights from external servers — not accessible in this environment and possibly not on the user's network either. Not usable as-is right now. |
| 6 | **Freehand brush recoloring on a grayscale photo base** | **Works, and is the current preferred direction.** Removes almost all pre-authoring/masking burden — user paints their own regions. Verified: color blend preserves real photo shading (highlights/shadows stay intact). |
| 7 | Simulated directional lighting (gradient overlay, blend mode) | Works as a stylized effect. Not physically accurate, but visually convincing enough for a hobby tool. |
| 8 | Client-side edge detection (Sobel) as a brushing guide | Works, 100% client-side, no AI/server dependency. Useful as an optional visual aid, not a hard boundary. |

### Known bug (deferred, not blocking)
- Pure white / pure black (and near-achromatic colors) don't render correctly with the `globalCompositeOperation: "color"` blend technique. This is a known property of the "color" blend mode: it derives hue + saturation from the source color and discards source lightness entirely, keeping the backdrop's lightness. White and black have no meaningful hue/saturation, so the blend has nothing to apply and the area is effectively desaturated instead of turning white/black.
  - **Likely fix direction (for later):** special-case near-zero-saturation target colors — instead of `color` blend, shift the backdrop's lightness directly toward the target (e.g. blend toward white/black using `lighten`/`multiply`/`screen` or a custom per-pixel lightness remap) rather than relying on hue/saturation transfer.

---

## 3. Chosen Direction Going Forward

**Primary interaction model:** Freehand brush recoloring on a grayscale photo base, per kit, per fixed camera angle (front/back/side as separate photographed poses — not a true 3D rotation).

Reasons:
- Zero 3D modeling skill required.
- Minimal per-kit authoring effort (mainly: take clean photos).
- User-driven painting feels natural for a "customize your Gunpla" hobby tool and doesn't require the admin to pre-define perfect masks.
- Fully client-side technique (no AI inference cost, no server-side ML dependency) — cheap to host and operate solo.

**Secondary/optional interaction model (future):** pre-made region masks for a "quick fill" mode, for kits where the admin has taken time to define clean regions. Not required for MVP.

---

## 4. Production Roadmap

### Phase 0 — Foundations (before writing "real" app code)
- [ ] Decide hosting/stack (see Section 5)
- [ ] Decide on kit data structure and folder/file conventions (see Section 6)
- [ ] Set up a basic project repo, README, and this plan file as living documentation
- [ ] Fix the white/black recolor bug (Section 2) — small but affects perceived polish
- [ ] Decide photography guidelines for future kit photos (background, lighting, angle count) so future kits are consistent

### Phase 1 — MVP (single kit, prove the full loop end-to-end)
- [ ] Photograph 1 real kit cleanly: front + back (+ side if feasible), plain/contrasting background
- [ ] Build ingestion step: photo → grayscale base (can be pre-baked at authoring time, doesn't need to happen client-side)
- [ ] Brush tool: color picker, brush size, soft edge, erase
- [ ] View switcher across the photographed angles (reuse the "tab" pattern from earlier POCs)
- [ ] Fix known white/black blend bug
- [ ] Basic "reset colors" per view
- [ ] Ship as a single static page (no backend needed yet) — this can literally be hosted as a static site

**Definition of done for Phase 1:** a friend/community member can open a link, see your real kit, paint it freely, and it looks/feels good enough to show off a screenshot.

### Phase 2 — Multi-kit + persistence
- [ ] Formalize the `KITS{}` data structure (validated in POC #2) to support N kits
- [ ] Kit picker/gallery UI
- [ ] Save/restore user's painted state:
  - Client-side only at first (localStorage) — simplest, no backend
  - Optional: "export as image" (flatten canvas to PNG) so users can save/share their result without needing an account
- [ ] Add the optional edge-detection guide toggle (validated in POC #8) as a real feature, not just demo
- [ ] Add the light-direction stylized tool (validated in POC #7) as a real feature, with a clear UI disclaimer that it's a stylistic effect

### Phase 3 — Community-facing v1
- [ ] Decide how new kits get added:
  - You add them yourself (curated library), and/or
  - Lightweight contribution process for trusted community members (e.g. submit photos + you do the grayscale/crop pass)
- [ ] Custom base/stand module:
  - Same brush-recolor mechanism applied to a separate base illustration/photo
  - Basic shape/style variants if feasible (not urgent for v1)
- [ ] Basic responsive/mobile pass (brush painting should work with touch, already scaffolded in POC)
- [ ] Simple sharing: shareable link or exported image, so results can be posted to Discord/forums
- [ ] Decide whether accounts/backend are needed at all yet (see Section 5) — likely still not needed for v1

### Phase 4 — Later / optional, not committed
- [ ] Revisit AI-assisted masking (SAM or similar) *if* a way to self-host or access model weights becomes available — would enable an optional "quick fill by region" mode without giving up the brush mode
- [ ] Revisit multi-angle "pseudo-rotate" (more photographed angles per kit, sprite-style switching)
- [ ] Revisit licensing/IP posture if the project grows beyond a small hobby circle or moves toward any commercial angle (see Section 7)
- [ ] Revisit true 3D only if there's a concrete reason (team forms, or scope narrows to a handful of kits worth the investment)

---

## 5. Technical Stack Recommendation

Given: solo developer, no backend/infra experience assumed, want low ongoing cost/maintenance.

- **Frontend:** Plain HTML/CSS/JS (Canvas 2D) is sufficient — this is exactly what the POCs used. No framework required for MVP; consider a lightweight framework (e.g. a small React/Vite setup) only once multi-kit UI complexity grows (Phase 2+).
- **Hosting:** Static hosting (e.g. Netlify, Vercel, GitHub Pages, Cloudflare Pages) — no server needed through Phase 2. Cheap/free at hobby scale.
- **Data/state:** Flat JSON/config files per kit checked into the repo; localStorage for user paint state. No database needed until there's a reason for accounts or cross-device sync.
- **Image assets:** Pre-processed (cropped, grayscale-baked or grayscale-on-load, background-cleaned where feasible) and committed as static files per kit.
- **No AI/ML backend for MVP–v1.** All validated techniques (grayscale, color-blend recolor, Sobel edges, gradient lighting) run client-side with zero inference cost.

---

## 6. Kit Data Structure (proposed)

```
/kits
  /deathscythe-sd
    front.jpg          (clean/cropped source photo)
    back.jpg
    meta.json
  /<next-kit-slug>
    ...
```

`meta.json` example:
```json
{
  "id": "deathscythe-sd",
  "name": "SD Gundam Deathscythe",
  "grade": "SD",
  "views": ["front", "back"],
  "defaultAccentNote": "Painted freehand — no pre-made masks",
  "credits": "Photographed and processed by <you>, 2026"
}
```

This deliberately has **no per-part mask/region data** for the primary brush mode — that's the point of the chosen direction. Region/mask data would only be added later, optionally, for a "quick fill" mode (Phase 4+).

---

## 7. Licensing / IP Notes (revisit later, not urgent now)

- Current posture: personal/hobby, non-commercial, community-facing.
- Underlying kit designs are Bandai/Sunrise IP. Photos are the user's own, of physically-owned kits — used here for a personal, non-commercial fan tool.
- If the project grows (wider public traffic, any monetization, or distribution beyond a small community), revisit:
  - Whether to keep it strictly non-commercial / fan-project framing
  - Whether any official licensing path exists or is worth pursuing
  - Whether to reduce legal exposure by leaning further into "user paints their own photo of their own kit" rather than hosting a large curated library of exact official character likenesses
- No action needed for Phase 0–3 beyond keeping this in mind; flagged here so it isn't forgotten as the project grows.

---

## 8. Open Questions / Decisions Needed Later
- How many kits are "enough" for a first public share to the community (1? 3? 5?)
- Whether contribution from other community members is wanted at all, and if so, what quality bar/process
- Whether to eventually add the optional "quick fill by pre-made region" mode alongside freehand brush, or keep the tool brush-only for simplicity
- Whether a mobile app wrapper is ever worth it, or web-only is fine long-term

---

## 9. Immediate Next Actions (short list)
1. Fix white/black recolor blending bug.
2. Take/select final clean photos for the first real kit (front + back minimum).
3. Merge the "grayscale + brush + edge-guide + light-direction" POC into a single clean MVP page for that one kit.
4. Add localStorage save/restore + PNG export.
5. Share with 2–3 community members for informal feedback before deciding on Phase 2 scope.
