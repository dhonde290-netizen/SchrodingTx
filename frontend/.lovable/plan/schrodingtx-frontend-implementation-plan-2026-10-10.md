# SchrodingTx frontend implementation plan

## Goal
Build the complete CRISPR design workspace described in `docs/latest_TX_frontend.md` as a polished, responsive frontend in the current Lovable project. The experience will prioritize clarity, guided decisions, and actionable safety signals rather than dense enterprise tooling.

## Visual direction
- Create a clean clinical workspace using off-white surfaces, deep teal/blue actions, and restrained green/amber/red scientific status colors.
- Use crisp sans-serif typography, compact data presentation, subtle boundaries, and minimal shadows.
- Add purposeful sequence and editing visuals, smooth state transitions, and accessible focus/contrast states.
- Design desktop-first for researchers while ensuring every workflow remains usable on tablet and mobile.

## Screens and flows
1. **Workspace home**
   - Minimal greeting, new-project and import actions, recent CRISPR projects, and concise project status.
2. **Guided target setup**
   - Progressive workflow for NCBI/NLM gene search, manual FASTA/raw sequence entry, and `.fasta`/`.gb` upload.
   - Nuclease selection, PAM context, editing application, organism, and relevant configuration controls.
3. **Guide analysis workspace**
   - Interactive linear sequence viewer with PAM and target-region highlighting.
   - Ranked sgRNA table with efficiency, off-target risk, safety states, filtering, sorting, selection, and expandable details.
   - Selecting or hovering a guide links the table and sequence visualization.
4. **Digital edit simulator**
   - Compare editing configurations, visualize predicted NHEJ/HDR outcomes and edited sequence, and show confidence clearly.
5. **AI research assistant**
   - Contextual warning and recommendation panel tied to the selected guide.
   - Functional demo conversation, suggested questions, and generated protocol preview.
6. **Primer and export workflow**
   - Primer design summary and polished export controls for PDF, CSV, and GenBank-ready outputs.

## Interaction and demo behavior
- Use coherent scientific sample data so the complete workflow can be exercised without a live backend.
- Implement working navigation, validation, uploads, search suggestions, configuration changes, guide selection, comparisons, filters, assistant interactions, and export feedback.
- Clearly distinguish simulated results from live NCBI or production analysis; no backend or external API integration is included in this frontend scope.
- Include realistic empty, loading, success, warning, and invalid-input states.

## Technical approach
- Keep the existing TanStack Start architecture and create dedicated routes for major workspaces.
- Build reusable shell, workflow, sequence viewer, scoring, table, simulation, assistant, and export components.
- Define all styling through semantic design tokens in the global design system; use Lucide icons and accessible design-system controls.
- Add unique metadata for every content route and preserve the generated route tree workflow.
- Record the frontend architecture decision in `AGENTS.md` during implementation.

## Validation
- Check the main end-to-end project flow with realistic input and interactions.
- Verify desktop and mobile layouts with screenshots, including dense table and sequence states.
- Confirm keyboard/focus behavior, reduced-motion handling, no overlapping text or controls, clean console output, and a successful preview build.
