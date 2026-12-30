# Sir AkinB Reel Studio

One portable skill for making short-form AI and technology videos with Aki. It covers the work from the first story lead through the next creative decision.

**[Download the skill](https://github.com/sirakinb/aki-reel-studio/raw/refs/heads/main/aki-reel-studio.zip)** · [Read the playbook](Project.md) · [Browse the source](skills/aki-reel-studio/SKILL.md)

## Start in Claude

Upload **aki-reel-studio.zip** once through **Customize → Skills → + → Create skill → Upload a skill**. Enable it. Use the packaged download above. GitHub’s full source archive has extra folders. See [Claude’s skill instructions](https://support.claude.com/en/articles/12512180-use-skills-in-claude).

For a project connected to this repository, add **Project.md** from **Project knowledge → + → GitHub**. Use Sync when the repo changes. That file is also the text-only fallback for another assistant. The [GitHub integration](https://support.claude.com/en/articles/10167454-use-the-github-integration) and an installed ZIP are separate. Install a rebuilt ZIP when you need new bundled code. A sync does not commit your conversations.

Paste this into your project instructions.

> Use Aki Reel Studio for this project. Before starting, read the newest private handoff and decisions. Tell me which lesson affects this request. If I only want the script or caption, give me that alone. Prepare work privately until I approve a specific release. End meaningful work with a compact private handoff, including what to test next. Never write personal project data to public GitHub.

## Try one request

- “Run the scout manually. Give me three ranked ideas, the first shot for each, and one script I can record.”
- “Here’s my take. Make the fast tutorial version, cover and caption. Stop at one review.”
- “Review this trial against similar posts at the same age. What can we actually conclude, and what would you change?”

## Make the work compound

The public repo stores the method. Keep **NOW.md**, **Decisions.md** and **Results.csv** in private project knowledge. The empty templates are [here](skills/aki-reel-studio/memory). At a handoff, update the current state and one decision. At the next brief, use that decision or explain why it does not transfer. Only promote a lesson into the public playbook after removing private details and getting authorization. The skill does not install a scheduler, connect accounts or enable posting.

## Portability and checks

A platform with only text access can prepare briefs, scripts, shot lists, captions, release plans and analysis. With source files, Python 3.11+, FFmpeg and the [render dependencies](skills/aki-reel-studio/references/production.md), the optional scripts can cut video, composite inserts, mix supplied audio, render captions and prepare TikTok covers. The Apple Vision helper needs a compatible Mac. A cloud runner can use supplied mattes or full-frame cuts.

Edit the [skill folder](skills/aki-reel-studio), then run these commands from the repo root.

```sh
python3 -B tools/test_review.py
python3 -B tools/test_render.py
python3 -B tools/build.py
```

The build creates the single upload ZIP and a text view from the same sources. Store personal assets and filled data **outside** the checkout. A private copy can be built locally with `python3 tools/build.py --private ../private --dest ../personal` where ../private/memory contains your three private files and optionally Archive.md. This replaces the memory in the same skill. No cloud credentials, raw recordings, commercial music, private correspondence or live performance data are included in the public package.

For the original local analytics format, tools/import_studio.py takes an archive, a private selection CSV and a new output file. Give the selection columns file, episode, family, mode and hours. Use space-separated checkpoint numbers, a stable slug for each episode and the same family for alternate openings. Split the selection by mode if distribution changed. Review the staged rows before updating private memory.

The bundled Bricolage Grotesque font is provided under its [SIL Open Font License](skills/aki-reel-studio/assets/OFL.txt).
