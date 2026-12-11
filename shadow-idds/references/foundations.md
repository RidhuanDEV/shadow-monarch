# Foundations

Summary of the foundation pages read on 2026-12-11. Colour values and token names are shown only as images there:
take them from the installed package's CSS, never from memory.

## Colour

- Brand colour carries institutional identity (header, primary button, core components). Sentiment colours mean
  success, error and warning. Neutrals serve background, text, icons and dividers. Blue also marks guidance.
- Keep text and icons within one colour family, use solid text colours, no gradient text.
- Light and dark must keep the same hierarchy. Choose the brand theme before tuning anything.
- Never signal status by colour alone; add text or an icon.

## Typography

Inter. Size / line height:

| Style | px | Style | px |
|---|---|---|---|
| Display Large | 52/56 | H4 | 28/36 |
| Display Small | 44/48 | H5 | 24/32 |
| H1 | 40/48 | Body Large | 20/28 |
| H2 | 36/44 | Body | 18/26 |
| H3 | 32/40 | Body Small | 16/24 |
| Caption | 14/20 | Caption Small | 12/16 |

An extra-small caption of 10/12 exists; do not use it for content people must read. Display styles use -2% letter
spacing. Aim for 50 to 60 characters per line and do not justify text.

## Spacing

Primitive scale: 2, 4, 8, 12, 16, 24, 32, 40, 48, 56, 64, 80, 128 px. Use the package's tokens or the matching
utility, not arbitrary values.

## Icons

Tabler. 24px with 2px stroke and 20px with 1.5px stroke are the primary sizes; 16px and 14px use 1.25px. One
colour per icon, no reshaping, no mixed icon styles.

## Accessibility

The documentation targets WCAG 2.2 Level AA with WAI-ARIA: semantic structure, labelled controls, keyboard
operation and managed focus. Its own audit lists open work on colour contrast, keyboard navigation and focus
visibility, so **test these in the built page** instead of assuming the components settle them. Numeric contrast and
target sizes are not stated: apply WCAG 2.2 AA (4.5:1 text, 3:1 large text and UI, 24px minimum target).
