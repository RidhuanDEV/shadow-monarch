# Video playback

## Default

Start with `<video controls>`: it is the recorded native exception. Build a custom player only for a product reason, and then own keyboard, captions, seeking and focus yourself.

## HLS

- Safari on iOS, iPadOS and macOS plays HLS from the `<video>` source directly. Browsers with Media Source Extensions can use [hls.js](https://github.com/video-dev/hls.js).
- Follow the library's detection order: `Hls.isSupported()` first, then `video.canPlayType('application/vnd.apple.mpegurl')`. If neither works, show an explanation, not a blank box.
- Destroy the hls instance when the component unmounts or the source changes.
- Check the installed version's README and API before relying on an event or option.

## Captions and controls

- Provide WebVTT through `<track kind="subtitles" srclang label>`; set CORS for cross-origin caption files.
- Keyboard: play/pause, seek, volume, captions, fullscreen. Visible focus.
- Do not autoplay with sound. Keep playback position per user and episode when the product needs resume.

## States

Loading, buffering, network error with retry, unsupported format, expired signed URL, no captions available.

## Security and cost

Signed, short-lived URLs for private media; authorization on the server before issuing them. Never place storage keys in the client. Large poster images get explicit dimensions to avoid layout shift.
