# Pushing these to GitHub

Ten separate repos. The fastest path is the GitHub CLI.

## Install gh once

- **Windows**: `winget install GitHub.cli`
- **Mac**: `brew install gh`
- **Linux**: https://github.com/cli/cli#installation

Then authenticate:

```bash
gh auth login          # pick GitHub.com -> HTTPS -> login with browser
```

## Push all ten at once

From the folder that contains all ten project folders:

**Mac / Linux / Git Bash:**

```bash
for d in */; do
  name="${d%/}"
  [ -f "$name/main.py" ] || continue
  cd "$name"
  git init -b main
  git add .
  git commit -m "feat: $name"
  gh repo create "$name" --public --source=. --push
  cd ..
  echo "pushed $name"
done
```

**PowerShell:**

```powershell
Get-ChildItem -Directory | Where-Object { Test-Path "$($_.FullName)\main.py" } | ForEach-Object {
  Set-Location $_.FullName
  git init -b main
  git add .
  git commit -m "feat: $($_.Name)"
  gh repo create $_.Name --public --source=. --push
  Set-Location ..
}
```

## Before you push — check this

```bash
grep -rl "AIza" . --include="*.py" --include="*.md" --include=".env*"
```

If that returns anything other than `.env.example` placeholders, you are about to
commit a live key. Fix it first. `.env` is gitignored, but check anyway — GitHub's
secret scanner will catch it and email you, which is a fine safety net but an
embarrassing one.

## Add topics so the repos are findable

```bash
gh repo edit weather-agent --add-topic ai-agents,gemini,fastapi,function-calling
gh repo edit rag-from-scratch --add-topic rag,faiss,embeddings,fastapi
gh repo edit genai-tutor --add-topic llm,fastapi,education,gemini
```

## Pinning

You get six pins on your GitHub profile. Ten thin repos with nothing pinned
reads as noise. Pin the ones with the most depth:

- **08 rag-from-scratch** — the pipeline built by hand is the one that survives
  "walk me through how retrieval works"
- **10 genai-tutor** — the only one with a real state machine
- **01 weather-agent** — the agent loop, written out
- **09 domain-chatbot** — query rewriting is a detail most demos miss

## Making a repo actually count

A repo an interviewer will open needs three things the code alone does not give:

1. **A demo GIF at the top of the README.** Record with [ScreenToGif](https://www.screentogif.com)
   or Kap. Put it above the fold. Most people never scroll.
2. **A commit history that is not one commit.** Build it in stages and commit as
   you go. `Initial commit` on a finished project tells a reader you pasted it in.
3. **One paragraph on what you would do differently.** Every README here has a
   "how it works" section. Add a line about the tradeoff you made. That is the
   thing that gets asked about in the interview.

## Free hosting

These are FastAPI apps, so they need a real server, not GitHub Pages.

- **Hugging Face Spaces** — free, no card, does not sleep. Best for 04/05/06 which
  need the ML deps.
- **Render** free tier — sleeps after 15 min idle, cold start ~50s. Fine for a link
  in a README.
- **Railway** — $5 trial credit, no card.

For a Space, add a `Dockerfile` and set `app_port: 8000` in the Space README
frontmatter. Ask me when you get there and I will write it.
