# Reference analysis

Measured and visually reviewed on 2026-12-05: five source videos, all 1080×1920 at 30 fps; no standalone source images. Generated images under `_analysis/` are evidence, not additional source references. Total duration: 199.296 seconds. All 397 half-second frames were reviewed through contact sheets, with full-resolution text samples and 0.1-second transition strips for closer inspection.

## Evidence and limits

- `_analysis/inventory.json` maps IDs to exact filenames and SHA-256 hashes.
- `_analysis/refXX/frames/` contains fresh FFmpeg `fps=2` extracts.
- `_analysis/refXX/measurements.json` records duration, resolution, cut candidates, and complete-mix loudness.
- `_analysis/refXX/transition_detail/sheet.jpg` shows representative transitions at 0.1-second intervals.
- `_analysis/refXX/whisper_small_full/audio.*` contains fresh full-source Whisper small TXT/SRT/VTT/TSV/JSON outputs; all failed quality review.
- Earlier `_analysis/refXX/audio.*` text files were preserved but remain unverified; ref01's prior transcript ended at 13.44 seconds.
- Font names, sizes, weights, opacity, and layout are visual reconstruction estimates; flattened video does not preserve editor settings.
- Colors below are representative decoded pixels, not recovered source design tokens.
- Dissolve durations are approximately 0.3 seconds, with about 0.1-second sampling uncertainty; direct cuts occur at a single frame boundary.
- Music and sound effects are mixed with narration. Separate music volume and effect identities could not be established; audio audition was unavailable through this session's interface. This does not establish an absence of music or effects.

## Shared fonts and caption layout — applies to every reference

The closest inspected free font match is [Kantumruy Pro](https://fonts.google.com/specimen/Kantumruy+Pro). [Google Fonts metadata](https://github.com/google/fonts/blob/main/ofl/kantumruypro/METADATA.pb) confirms Khmer support, an OFL license, and weights 100–700. This is a visual substitution, not proof of the original font. Samples of Battambang, Noto Sans Khmer, Moul, Suwannaphum, and Bayon were also inspected.

| Role | Reconstructed size at 1080×1920 | Weight | Placement |
| --- | --- | --- | --- |
| Headline | 90–100 px; target 96 px | 700 | Left aligned, approximately x=84/y=1220 |
| Boxed captions | 60–66 px; target 64 px | 700 | Centered, two lines, 1.25 line height |
| Supporting text | 42–46 px; target 44 px | 500 | Below headline, approximately y=1360 |
| Section labels | 28–32 px; target 30 px | 600 | Above headline; small top labels also recur |

All five use full-bleed portrait footage, a dark lower gradient, a left-aligned headline, and a two-line caption panel around x=80/y=1500/w=920/h=220. Panel corners are slightly rounded, with a faint border. White upper text is paired with a theme-colored second line. Small section counters and a thin progress line near y=1800 recur. Captions replace whole phrases rather than highlighting individual words. The low panel must be checked against the target platform's controls before delivery.

## Measurements

| ID | Filename identifier / subject | Duration | Half-second frames | Mix LUFS-I | True peak dBTP | LRA LU |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| ref01 | `1571668724230174` / kindness and boundaries | 124.075 s | 248 | −14.17 | −0.20 | 3.20 |
| ref02 | `1392531736360753` / relationship and sincerity | 16.085 s | 32 | −14.09 | −1.32 | 1.40 |
| ref03 | `1628910848958732` / single life and freedom | 18.219 s | 36 | −14.30 | +0.04 | 2.10 |
| ref04 | `844714598697760` / salary and spending | 23.595 s | 47 | −14.16 | +0.07 | 1.70 |
| ref05 | `961456539718701` / bluntness and kindness | 17.323 s | 34 | −13.91 | −1.89 | 2.10 |

Average mix loudness is approximately −14.13 LUFS-I. The proposed −14 LUFS-I target follows that evidence; a −1 dBTP ceiling adds headroom rather than reproducing positive peaks in two references.

## ref01 — kindness and boundaries

- Fonts: shared Kantumruy Pro reconstruction; headline 96/700, captions 64/700, support 44/500, labels 30/600 (px/weight).
- Colors: near-white `#FCFFFF`, cool blue-gray secondary text around `#B8CAD5`, sampled dark panel `#0C1117`; warm skin/wood against blue-gray city and office scenes.
- Captions: fixed lower two-line box, cool secondary line, headline and small section markers above; phrase changes also occur within held shots.
- Transitions: topic dissolves around 0.3 s, including the face-to-rooftop change at approximately 9.0–9.3 s; direct cuts for hands, objects, and reverse angles.
- Pacing: slower than the shorts; many scene changes about 3–6 s apart, with faster inserts and longer holds. The entire 124 s was inspected.
- Sound effects: identities and timing unverified without audition.
- Music volume: isolated music level unknown; complete mix −14.17 LUFS-I, −0.20 dBTP.
- Transcript: rejected; fresh last segment ends at 139.8 s, beyond the source. The earlier transcript covers only 13.44 s.

## ref02 — relationship and sincerity

- Fonts: same shared reconstruction, 96/700 headline, 64/700 captions, 44/500 support, 30/600 labels.
- Colors: `#FCFFFF`, warm gold sample `#F0D4A4`, panel sample `#0E1118`; warm interiors and cream clothing.
- Captions: fixed two-line panel, white first line and gold second line; changing expressions and numbered points reinforce each idea.
- Transitions: approximately 0.3 s dissolve at 4.5–4.8 s; further dissolves between emotional beats; direct sunset cut near 14.6 s.
- Pacing: major picture changes usually about 2–4 s apart, with a quicker final montage; expressions continue moving within shots.
- Sound effects: unverified; a visible dissolve does not establish an audible swoosh.
- Music volume: isolated level unknown; complete mix −14.09 LUFS-I, −1.32 dBTP.
- Transcript: rejected; unrelated English and a final timestamp of 18.32 s. An 8 s SDPA-disabled comparison produced unrelated repeated characters and was also rejected.

## ref03 — single life and freedom

- Fonts: same shared family substitute and 96/700, 64/700, 44/500, 30/600 hierarchy.
- Colors: `#FCFFFF`, pale sage sample `#D4E0B2`, panel sample `#0B1016`; daylight, subdued greens, warm gray interiors, natural skin.
- Captions: lower two-line panel with sage emphasis and numbered benefits; headlines span several supporting shots.
- Transitions: direct cuts between bed, kitchen, coffee, shopping, phone, and walking shots; a dissolve at approximately 2.5–2.8 s followed by a direct cut near 2.97 s.
- Pacing: supporting shots typically change every 1–2 s; topic text holds longer. Cut candidates include 1.47, 2.97, 4.43, 5.97, 7.57, and 9.10 s.
- Sound effects: unverified; a visible mug lift or phone tap does not prove a matching effect exists.
- Music volume: isolated level unknown; complete mix −14.30 LUFS-I, +0.04 dBTP.
- Transcript: rejected; unrelated characters and a 27.0 s final timestamp.

## ref04 — salary and spending

- Fonts: same shared reconstruction; headlines about 90–100 px/700, boxed captions 60–66 px/700, support about 44 px/500, labels about 30 px/600.
- Colors: `#FCFFFF`, muted sand sample `#D5CDA8`, panel sample `#11161C`; cool offices/night streets alternate with warm desk scenes.
- Captions: fixed lower panel; point headlines persist across multiple shots; occasional stacked picture panels emphasize contrasting choices.
- Transitions: frequent direct cuts, plus a roughly 0.3 s dissolve at 9.0–9.3 s; some picture changes are stacked-panel layouts, not full-screen wipes.
- Pacing: fastest reference; many 0.4–1.6 s inserts, interspersed with roughly 2 s holds; headline ideas change about every 3–4 s.
- Sound effects: unverified; counting money, phone use, and transit are visible but the effect track was not auditioned.
- Music volume: isolated level unknown; complete mix −14.16 LUFS-I, +0.07 dBTP.
- Transcript: rejected; unrelated multilingual text and a 29.14 s end time.

## ref05 — bluntness and kindness

- Fonts: same shared reconstruction, 96/700 headline, 64/700 captions, 44/500 support, 30/600 labels.
- Colors: `#FCFFFF`, warm gold sample `#F3D4A6`, panel sample `#101018`; neutral street imagery moves into warm sunset lighting.
- Captions: two centered lines with gold emphasis and numbered points; large headline above; summary statements can change while the numbered point remains.
- Transitions: roughly 0.3 s dissolve at 4.0–4.3 s; direct cuts for close-ups and reverse angles; further dissolves introduce new points.
- Pacing: typically 1–3 s supporting shots; broader point changes near 4, 8, and 13.5 s; the sunset ending holds roughly 1.6 s.
- Sound effects: unverified; the mixed waveform alone cannot reliably identify or time effects.
- Music volume: isolated level unknown; complete mix −13.91 LUFS-I, −1.89 dBTP.
- Transcript: rejected; unrelated text and a final timestamp of 10.82 s in a 17.323 s clip.

## Proposed sound settings, pending listening review

Keep narration dominant. Begin music approximately 20 dB below narration after accounting for source loudness, then adjust by ear; this is a production starting point, not a recovered fader setting. Duck music another 3–6 dB when needed. Use restrained effects motivated by visible actions. Target the complete mix near −14 LUFS-I with true peaks at or below −1 dBTP. Instruments, specific effects, and actual music-to-voice balance still require audition of the reference media.
