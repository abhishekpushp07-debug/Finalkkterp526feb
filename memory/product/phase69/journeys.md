# Phase 69 journeys

- id: JRN-1040
  steps: Open any report with Site + From/To set.
  expected: Chips "Site: …", "1 Apr – 18 Dec" in one line under header; tap chip opens that filter; × clears where allowed.
- id: JRN-1041
  steps: Open Company Insights (many headings).
  expected: "Hisse" jump row; tapping a section scrolls to it; website block order unchanged.
- id: JRN-1042
  steps: Open a report on slow network.
  expected: Skeleton in report shape within 200 ms; then content.
- id: JRN-1043
  steps: Answer fails (forced 500 twice).
  expected: Website message (or "Thodi der baad dobara kholiye") + "Dobara kholiye"; filters kept.
- id: JRN-1044
  steps: Scroll down then up on a long report.
  expected: Header shrinks to compact bar with name; restores on scroll up; pin/files still reachable.
- id: JRN-1045
  steps: 360×740 screen, 147 screens.
  expected: No overlap of header/filter/ⓘ/pin/files.
- id: JRN-1046
  steps: Regression phases 64–68 checks + offline suite.
  expected: All pass.
