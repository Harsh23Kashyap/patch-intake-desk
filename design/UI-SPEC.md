# Patch Intake Desk

Audience: Professor Meiyappan Nagappan and researchers working on software-agent abstention. One job: let a reader inspect the reproduced BouncerBench results and the failed transfer of a static acceptance gate without reading the whole report.

Chosen direction: a rust-and-steel review workshop. A sheet travels through two angular inspection gates; actual confusion counts, not decorative code, explain the decision. Other considered directions were a neutral code-review tool and a dark operations console. The workshop gives this study a recognizable structure without copying the other professors' sites.

Use Barlow Condensed 600 for the main title and IBM Plex Sans 400/600 for the UI, self-hosted from Fontsource 5.2.6 with OFL notices. Steel surfaces #edf0f0/#dbe2e6, ink #243038, rust #963d25, muted text #526069. A quiet green #285e4e is reserved for known correct outcomes. Controls use a 4px radius; the large workshop drawing uses square joints. No gradients, noise, floating glass cards or emoji.

Spacing: 4/8/12/16/24/32/48/64/96px. Large title 96px desktop/56px phone, section headings 44/36, body 17, metadata 14. Maximum prose width 64ch. Desktop composition is asymmetric; phone stacks at 760px. Data tables scroll in their own container with a visible caption and sticky identity column. No clipped row labels or fixed-height case buttons.

Sections: study intro + gate drawing; held-out risk/retention comparison; Patch Intake Desk with searchable actual cases, repository/patch-type/outcome filters and policy buttons; paper replay + pipeline flow; protocol and downloads. Keep formulas and limitations in native details elements. Each chart has text/table equivalents. All case content is derived features, IDs, paths and source links; no full upstream patches, issue text, saved reasoning or downloaded repository source.

Motion: one short, user-triggered SVG pipeline replay, plus 160ms state opacity transitions. No automatic or infinite loops, scroll reveals or large blur. Reduced motion renders the final state immediately. A replay button remains disabled during the short sequence; state changes are announced in text. Keyboard interaction uses native buttons, inputs, selects and details.

States: initial load and fetch failure with retry; no filter matches with reset; empty/unknown accepted accuracy; selected case hidden by filters selects the first remaining case; outcome reveal toggles explicitly; long paths wrap. First Tab is a skip link. Charts and icons have useful text or are decorative.

Reference grammar checked 2026-11-28: [Primer segmented controls](https://primer.style/product/components/segmented-control/) for compact mutually exclusive choices; [GOV.UK form structure](https://www.gov.uk/service-manual/design/form-structure) for explicit labels; [Stripe color systems](https://stripe.com/blog/accessible-color-systems) for contrast roles; [MDN native table guidance](https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Roles/table_role) for real tables; [UI Skills](https://www.ui-skills.com/) via `npx ui-skills@0.2.4 get baseline-ui` for compositor-only motion and visible errors. No source UI/assets copied.

Current standalone `unslop/SKILL.md` is absent from the configured skill roots. Use the merged, attributed rubric in `ui/app/slop_check.md`. Browser pixel review, interactive screenshot coverage, axe, Lighthouse and spoken screen-reader checks remain pending root QA; do not assign scores from source inspection alone.

The owner requested the full inherited page editor and text-scale toolbar after the first build. The validated Dilek fragment was restyled for the workshop palette; controls use delegated listeners so source edit/cancel can restore the app. This adds local editing tools without changing the recorded research files.
