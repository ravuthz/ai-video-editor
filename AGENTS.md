# Video editing workspace

- Preserve originals in `raw_footage/` and `style_reference/`; write finished videos to `export/` and editable compositions to `projects/`.
- Before creating or editing a production video, read `style_reference/master_style_sheet.md` and follow its typography, colors, captions, transitions, pacing, and sound rules.
- The user approved the master sheet after reviewing it. Apply it by default to future videos; its music and effect settings remain provisional until the references are auditioned.
- Read `style_reference/reference_analysis.md` for evidence and uncertainty. Approximate font matches and proposed sound settings are not exact recovered source settings.
- Use the free local pipeline documented in `README.md`; edge-tts requires internet access.
- Treat Whisper output as a draft. Current Khmer reference transcripts failed quality review and must not be burned into final videos without correction.
- Explain shell commands before running them, as requested by the user.
- Validate duration and dimensions with ffprobe, inspect decoded output frames, and audition the final mix before calling a production video finished.
