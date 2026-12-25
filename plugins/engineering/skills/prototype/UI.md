# UI Prototype

Build the smallest UI prototype that answers the design question. For logic or state models, use [LOGIC.md](LOGIC.md).

For an in-conversation design question, follow [SKILL.md](SKILL.md) and use the native visualization surface if selected. Use representative sanitized data, keep the comparison meaningful and present the result there. The route workflow below is for testing an actual project page; do not introduce a project route just to display an inline exploration. For a standalone UI concept without a project, use the smallest runnable HTML/CSS/JS artifact instead of adding a framework.

## Two sub-shapes — strongly prefer sub-shape A

Judge the design alongside the app's navigation, surrounding content and typical data density.

### Sub-shape A — adjustment to an existing page (preferred)

Use the existing page whenever it can host the design, including a new section or flow step. Render the prototype **on the same route in isolated local development**, not a shared or production instance. Keep the route shape and authentication behavior, using fake or sanitized data and isolated credentials. Only the rendering swaps. Never point the experiment at production mutations.

### Sub-shape B — a new page (last resort)

Only if no existing page fits, create a **throwaway route** following the project's routing conventions. Mark it clearly as a prototype in the path or filename.

## Process

### 1. State the question and pick N

Record the question, host route and planned variants with the prototype. Use the user's requested count. Otherwise start with one design and add alternatives only to resolve a concrete trade-off.

### 2. Build the prototype or chosen variants

Build the prototype or each chosen variant around:

- The page's purpose and the data it has access to.
- The project's existing components, tokens and styling defaults. Use the same representative fixture and viewport across variants; record the launch command and a representative user action.
- A clear exported component name, e.g. `VariantA`, `VariantB`, `VariantC`.

If motion is part of the question, describe the trigger and what viewers should see from start to finish. For example, expanding a row pushes the rows below it down smoothly while the selected row stays anchored.

Vary the design decision under comparison. Redo a variant only if it fails to test a needed alternative. For a single design, skip to step 5.

### 3. Wire multiple variants together (comparison only)

Keep all variants on one route. Select the rendered variant with `?variant=` and a single switcher component.

```tsx
// pseudo-code — adapt to the project's framework
const variants = ['A', 'B', 'C'];
const requested = searchParams.get('variant') ?? '';
const variant = variants.includes(requested) ? requested : 'A';
return (
  <>
    {variant === 'A' && <VariantA {...data} />}
    {variant === 'B' && <VariantB {...data} />}
    {variant === 'C' && <VariantC {...data} />}
    <PrototypeSwitcher variants={variants} current={variant} />
  </>
);
```

For sub-shape A (existing page): keep all the existing data fetching above the switcher; only the rendered subtree changes per variant.

For sub-shape B (new page): the throwaway route under `/prototype/<name>` mounts the same switcher.

### 4. Build the floating switcher (comparison only)

A small fixed-position bar at the bottom-centre of the screen with three pieces:

- **Left arrow** — cycles to the previous variant (wraps around).
- **Variant label** — shows the current variant key and, if the variant exports a name, that name too. e.g. `B — Sidebar layout`.
- **Right arrow** — cycles forward (wraps around).

Behaviour:

- Clicking an arrow updates the URL search param (use the framework's router — `router.replace` on Next, `navigate` on React Router, etc) so the variant is shareable and reload-stable.
- Use labeled native buttons. If supporting arrow-key cycling, scope it to the focused switcher; retain focus and announce the selected variant. Do not intercept other controls' keys.
- Visually distinct from the page (e.g. high-contrast pill, subtle shadow) so it's obviously not part of the design being evaluated.
- Keep the entire prototype render path, data and switcher out of production, not merely the bar. Verify that a direct variant URL selects the prototype in the isolated preview but not in the normal artifact. For static sites without a build gate, stage the prototype separately.

Put the switcher in a single shared component so both sub-shapes can reuse it. Locate it wherever shared UI lives in the project.

### 5. Hand it over

For a motion question, trigger the interaction in the rendered prototype when available. Watch between keyframes for jumps, overlap or drift against the intended movement. If you cannot observe playback, report motion as unverified. Endpoint screenshots alone cannot establish how it moves.

Give the local URL and, for a comparison, the `?variant=` keys. Check the representative action in the rendered page and report any unverified behavior.

### 6. Capture the answer and clean up

Once the prototype has answered the question, record the conclusion, why and runnable evidence location as [SKILL.md](SKILL.md) describes. Preserve the accessible inline reference when available; for file-based prototypes, keep the local artifact and compared variants. Only when integrating a project-page prototype into production is already authorized:

- **Sub-shape A** — fold the chosen design into the existing page; remove any unused variants and switcher from main.
- **Sub-shape B** — promote the chosen design to a real route; remove the throwaway route and any switcher from main.

When removing experiment code from production paths, preserve runnable local prototype evidence and record its path. Branch creation, publication and issue updates follow the main skill's authorization rules. A design choice alone does not authorize production integration or deleting the evidence.

## Anti-patterns

- **Shared code that prevents a useful comparison.** When comparing layouts, keep variants free to change structure; reuse shared code that does not constrain the dimension being compared.
- **Wiring variants to real mutations.** Read-only prototypes are fine. If a variant needs to mutate, point it at a stub — the question is "what should this look like", not "does the backend work".
- **Promoting the prototype directly to production.** The variant code was written under prototype constraints (no tests, minimal error handling). Rewrite it properly when you fold it in.
