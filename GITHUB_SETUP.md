# Pushing this to GitHub

This should live in its **own** repo, separate from `kpbhuvi.github.io`
(that repo is your GitHub Pages static site and can't run Python — this one
needs to be a normal repo that Streamlit Community Cloud runs from).

You were given a ready-to-push local repo (`streamlit-ai-lab.zip`) — it
already has git initialized with a commit containing all the source code.

## 1. Unzip and check it

```bash
cd ~/Projects   # or wherever you keep code
unzip streamlit-ai-lab.zip
cd streamlit-ai-lab
git log --oneline    # should show the initial commit
git status            # should say "nothing to commit, working tree clean"
```

## 2. Create the empty repo on GitHub

1. Go to https://github.com/new.
2. Repository name: `ai-product-lab` (or anything you like — it does not
   need to be named `something.github.io` since this isn't a Pages site).
3. Public or private, your call.
4. Leave "Add a README" etc. unchecked — this repo already has one.
5. Click **Create repository**.

## 3. Connect and push

```bash
git remote add origin https://github.com/YOUR-USERNAME/ai-product-lab.git
git branch -M main
git push -u origin main
```

(Swap in the SSH URL instead if you have SSH keys set up with GitHub. If
HTTPS asks for a password and rejects it, GitHub needs a Personal Access
Token now instead of your account password — create one at
https://github.com/settings/tokens with the `repo` scope and paste that in
as the password.)

## 4. Deploy it

Once it's on GitHub, follow the "Deploying" section in `README.md` to spin
it up on Streamlit Community Cloud — that's the part that actually makes it
live and runnable, pushing to GitHub alone doesn't run the app anywhere.

## 5. Link it from your portfolio

After deploying you'll have a URL like `https://your-app.streamlit.app`.
Add that link wherever you're showcasing this project — the AI Lab section
of your portfolio, your résumé, LinkedIn, etc.
