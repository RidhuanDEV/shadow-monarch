# Motion, performance and page basics

## Motion

### Endless Pulses and Loops

- **Tell:** elements that pulse, bounce, or float forever with no user trigger.
- **Why:** perpetual motion is noise. It competes with the content for attention and never stops to let the user rest.
- **Fix:** motion must have a clear UX purpose, written down (R-19). Animation guides attention to a moment; it does not run on a loop. If the MOTION dial is 1 (hover states only), an endless loop is a FAIL against the declared dial.

### Template Animations Stacked

- **Tell:** every element uses Fade Up + Fade In + Floating + Scale + Bounce simultaneously.
- **Why:** a page where everything animates has no focal point. Motion becomes wallpaper.
- **Fix:** choreograph motion to a purpose and to the MOTION dial (R-19). Not everything moves. The hero speaks, the supporting elements stay calm. Claimed "cinematic" pages must actually move; claimed "static" pages must not.

## Performance

A page that looks finished but shifts under the thumb or shows its main image last was built for the screenshot, not for use. R-40 gates what the code shows; the LCP, INP, and CLS thresholds are field data and live in [references/CORE-WEB-VITALS.md](CORE-WEB-VITALS.md), read when a real measurement exists. Never report a number that was not measured (R-36).

### Unsized Media That Shifts the Layout

- **Tell:** `<img>`, `<video>`, `<iframe>`, ads, or embeds with no `width`/`height` or `aspect-ratio`; a banner or late font that pushes content down.
- **Why:** the page jumps while people read or tap, and they hit the wrong control (R-40).
- **Fix:** give every media element intrinsic dimensions or `aspect-ratio`, reserve space for anything that loads late, and overlay banners instead of inserting them above content.

### Hero Image Loaded Like Any Other Image

- **Tell:** the largest above-the-fold image is `loading="lazy"`, set as a CSS background, or injected by JavaScript.
- **Why:** the browser discovers the most important pixel last, and the first impression is an empty box (R-40).
- **Fix:** an `<img>` in the HTML with `fetchpriority="high"`, never lazy; lazy-load only what is below the fold.

### Render-Blocking Third-Party Script

- **Tell:** synchronous analytics, chat, or tag-manager scripts in `<head>`.
- **Why:** nothing paints until someone else's server answers, which on a phone on a slow network is the whole first impression (R-40).
- **Fix:** `defer`/`async`, or load on interaction.

## Page Basics

Optional page-level checks. Not a gate.

### Web Baseline Checklist

- **Tell:** a page shipped with no doctype, mixed `http://` content, a secret in client code, or an unpinned third-party script.
- **Why:** none of it shows in a screenshot, so it is the first thing skipped, and each one is expensive to find after launch.
- **Fix:** run the checklist in [references/WEB-BASELINE.md](WEB-BASELINE.md) when the task asks for a production-ready page or a web-quality review.
