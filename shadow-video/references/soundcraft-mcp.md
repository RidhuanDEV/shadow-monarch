# SoundCraft MCP production

Use this to edit and mix narration, podcasts, music beds and video sound with the `soundcraft` MCP server. For a simple loudness pass on a finished file, `ffmpeg loudnorm` in [Multi-mode video workflows](multi-mode-video-workflows.md) is enough.

Observed on SoundCraft, headless, on 2026-12-22: track creation, test signal, plug-in list and mix bounce. No real speech or music was mixed. An agent cannot listen: report listening checks as `NOT_RUN` unless a person did them.

## Before the first edit

1. Write down the delivery target: platform, loudness, peak limit, format, sample rate, stereo or mono.
2. Copy source files; never process the only original. Confirm rights for music and effects, and consent for voices.
3. Inspect the session. Name tracks by role: Voice, Music, Effects, Ambience.

## Loudness targets

The platform's written specification always wins.

| Delivery | Loudness | True peak |
|---|---|---|
| Podcast (Apple) | −16 LKFS, ±1 dB | −1 dBFS or lower |
| European broadcast (EBU R 128) | −23.0 LUFS; ±1.0 LU when exact is impractical, such as live | −1 dBTP or lower |
| Web and social video, this project's default | −14 or −16 LUFS | −1.5 dBTP |

LUFS and LKFS are the same unit. Measure the whole programme, not only the loud part.

## Mixing order

1. **Edit:** remove mistakes and long gaps, keep natural breaths, add short fades at every cut.
2. **Clean:** high-pass voice around 70 to 100 Hz when there is rumble. Keep noise reduction gentle.
3. **Level:** use clip gain so phrases are already close before any compressor.
4. **Shape:** cut problem frequencies before boosting. Keep changes small.
5. **Control:** compress voice lightly, roughly 2:1 to 4:1 with 3 to 6 dB reduction, then de-ess if needed.
6. **Balance:** set the voice first. Start music about 15 to 20 dB below it and lower it further under speech.
7. **Space:** keep reverb minimal on narration.
8. **Finish:** adjust total gain to the loudness target, then limit peaks. Bounce, measure, correct, and bounce again.

Steps 2 to 6 are common starting values, not measurements from this tool. Compare processing at equal loudness, because louder almost always seems better.

## Traps

| Trap | What happens | Do instead |
|---|---|---|
| `normalize: true` on bounce | It raised a test tone to −0.1 dBTP and −0.1 LUFS. It is peak normalisation and breaks every target above | Leave it off. Set level with gain and `maximizer`, then measure |
| Searching for a loudness meter | `list_commands` found nothing for "loud" | Read `lufs`, `peak_db` and `true_peak_db` in the `bounce_mix` reply |
| Plug-in names | Plug-ins are not commands | Call `engine.plugins` for ids and parameters: `eq_7band`, `compressor`, `de_esser`, `maximizer` |
| Commands appear disabled | Most need a selection or a track | Pass `tracks` or `clips` explicitly |
| Positions are samples | An integer is a sample count, so 5 is not five seconds | Use `{"seconds": 5}` |

## Verify before delivery

- [ ] Final bounce measured: loudness and true peak recorded in the report
- [ ] Encoded file measured again, because lossy encoding can raise peaks
- [ ] Start, end, every cut and every music change checked for clicks and missing words
- [ ] A person listened on headphones and a phone speaker, or `NOT_RUN`
- [ ] Mono playback checked when phone speakers matter
- [ ] Narration matches the subtitles and video timing

## Sources

- [EBU R 128, version 5 (2023)](https://tech.ebu.ch/docs/r/r128v5_0.pdf): programme loudness, tolerance and true peak
- [Apple Podcasts audio requirements](https://podcasters.apple.com/support/893-audio-requirements): −16 LKFS and −1 dBFS
- [NPR Training: how to mix](https://www.npr.org/sections/npr-training/2025/05/31/g-s1-67442/how-to-mix-8-steps-to-master-the-art-of-mixing-audio-stories): organise, set levels, then EQ and compression (order read through search results; the page timed out)
