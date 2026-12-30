# Produce a finished vertical Reel

Protect originals. Keep takes, drafts, music, reviews, permissions and finished media in the authorized workspace, outside the skill. When only text is available, deliver a concrete timed edit plan and the missing inputs. A plan or a sampled contact sheet cannot certify a finished edit.

## Build

1. Ingest the supplied take or an explicitly designated Inbox file. Identify it by content, skip duplicate jobs, check disk space, orientation, variable frame rate, HDR and speech. Use a new working copy. The recorded audio governs the cut. Transcribe it, check ambiguous words against playback, align and verify every name, number and correction. Remove false starts, repeated takes, stray intros and dead air. Protect endings, breathing, humor and natural pace.
2. Map each clause to a real source or visible change. Lead with the useful result above an eye-level, seated Aki. Use movement from the actual interface. Show the tool name, action and result as they are spoken. Hold a readable shot long enough. In an interview, switch audio with the source and let Aki return between distinct pieces of evidence. Match the guest's first reply to the opening. No synthetic reenactment presented as a real event.
3. Use 9:16, typically 1080 × 1920, 30 fps H.264/AAC. Keep eyes, hands, text and the decisive action clear of platform controls and crop. For host-only footage use a subtly graded face with a softly blurred, dimmer background. Natural skin and fabric detail matter. Check hair, glasses, jacket, hood and collar for cutout halos and accidental transparency. When edges fail, use a clean crop with full-screen inserts. No wardrobe change carried from the cover into footage unless requested.
4. Use Black and brown people for illustrative casting, B-roll and covers. Actual subjects in genuine interviews, demos and news retain their identities. Keep representation visual in universal stories. Leave Vibe Code Philly footage out. Respect limits on likenesses and source material. Prefer real, matching product footage over generic animations, busy sets or mock interfaces.
5. Pentridge purple **#7C52FE** is the operative color. Captions use Bricolage Grotesque extra bold, near-white #FFFEFC, quiet shadow and an occasional purple keyword background. Usually 2–5 spoken words at a time. Keep captions between the evidence and face or near y=1290 on a 1920 frame. Avoid covering mouths, eyes and buttons. Check on a phone. No tiny annotations at the edges, corner flags, citations, source slides or generic section tags. A material correction must be clear at the exact phrase.
6. If the private memory folder includes visual references, open the nearest example listed in Archive.md before choosing a layout. Tutorial cover — sharp, flattering natural frame from Aki's take when available, high contrast, product logo immediately left of the name up top, one 3–6 word outcome with a bold purple treatment. Preserve identity. “Use it like its creator” and “Teach AI how you work” demonstrate the promise. For a cinematic interview, Aki above the actual speaker below, central headline. Check the full frame and grid crops. Variants get distinct portraits and headlines with the same promise strength. Log cover differences as a confound.
7. Sound — keep the familiar supplied instrumental when authorized and available. Switchback suits brisk demos, Daylight bright walkthroughs, Undercurrent slower reveals. Only use supplied or authorized local library audio. A bookmark or “original audio” label proves nothing about reuse. Keep music beneath speech. The familiar combined sting starts about 0.50 seconds before a reveal. Test at phone volume. Never retrieve commercial music or fabricate a match. If audio is missing, preserve a clear voice preview and name the missing cue.
8. Check the opening continuously with and without sound, every transition and the last shot. Verify the exported duration, audio sync, final words, compression, muted readability, clean background, sources, offer, cover and caption. Re-render to a new version if needed. For an offer also produce a clean ending with all giveaway language removed. Follow [release](release.md) for the private review.

## Optional local renderer included in this skill

Use when the platform can process video and the assets are present. Requires Python 3.11+, FFmpeg/ffprobe with libx264, NumPy, Pillow, opencv-python-headless and SciPy for tracking. The supplied Bricolage font includes its OFL. Instructions below assume the skill directory as the working directory. Store JOB outside the repo. All file names in the timeline resolve inside JOB. Use trusted local clips and an upright SDR constant 30 fps source. Inspect the crop before using landscape assets.

1. Put a working copy called take.mp4 in a fresh JOB. Run `python3 scripts/media.py JOB/take.mp4`. This writes the source fingerprint. Transcribe using available tools. This helper does not transcribe speech.
2. Write JOB/timeline.json. The following is a **timing example** only. Replace all values. End frames are exclusive. In keep_30fps a pair selects source frames and an object plays a second speaker with their own audio. Inserts replace the picture only, in output frames, with a source offset in frames. Keep captions and effects in finished seconds. A star on each selected word marks purple emphasis. Only mark verified_words true after checking playback.

```json
{
  "keep_30fps": [[0,90], {"clip":"guest.mp4","frames":[30,90]}, [135,225]],
  "inserts": [[150,210,"demo.mp4",0]],
  "portrait_mattes": false,
  "host_over": [],
  "captions": [[0,1.2,"Open *Claude",1290],[1.2,3,"and watch this",1290]],
  "verified_words": false,
  "music": false,
  "effects": []
}
```

3. For graded portrait blur or a host over the demo, set portrait_mattes true and put the insert's start frame in host_over for that cutout. On macOS the included Swift helper uses Apple Vision. Elsewhere supply 540 × 960 grayscale work/masks/N.png per retained source frame, white foreground, numbered from zero. Without masks use false and an empty host_over for full-frame cuts. This keeps the input background. Do not claim blur was applied.
4. Audio files go in JOB/audio. Music true uses Instrumental-clean.wav. A selection such as `{"track":"switchback","start_seconds":0,"level_db":-31}` uses Switchback.wav. Others are Daylight.wav, Undercurrent.wav or Licensed.wav with the lowercase key. An effect entry `[2.5,"Combined-sting",-30]` needs Combined-sting.wav. Supply enough audio. No recordings, tracks or third-party footage are bundled.
5. Run `python3 scripts/render.py JOB Cut-v1` for a new MP4 and QA sheet. Custom product graphics must be composed as actual inserts. Baked-in text cannot be removed just by dropping caption cues. For TikTok only, run `python3 scripts/tiktok_cover.py NEW_FOLDER CLEAN.mp4 APPROVED.jpg TikTok.txt tutorial`. Inspect the selected frame and cover-settings.json. This adds 0.20 s and picks the midpoint. Neither helper uploads anything.
