# Release and deployment guide (GitHub + Streamlit Community Cloud + Groq free tier)

Placeholders: `<NOREPLY>` = your GitHub noreply address, `<USER>` = your GitHub username, `<NAME>` = the author name for commits.
Never paste a real API key into this file, the repository, a terminal transcript or a chat.

## 1. Get your GitHub noreply address
1. Sign in to github.com, then open **Settings > Emails**.
2. Tick **Keep my email addresses private**. GitHub shows your address in the form `<id>+<USER>@users.noreply.github.com`; that is `<NOREPLY>`.
3. Also tick **Block command line pushes that expose my email**, so a push containing your private address is refused.

## 2. Build a sanitized publishing copy (the original repository is never modified)
Run in PowerShell. Every command works only inside the copy.
```powershell
cd "D:\Gen AI Projects"
git clone --no-local --no-hardlinks "Insureai-motor-copilot" "insureai-motor-copilot-public"
cd "insureai-motor-copilot-public"
git checkout -B main origin/m3.3.2-demo          # the public main = the approved release commit
git remote remove origin                          # no link back to the private repository
git branch -a; git tag -l                         # expect: only 'main'; restore/* tags are deliberately NOT published
git tag -d restore/stable-app restore/tier1-demo  # local restore points stay in the original repository only
git log --reverse --format=%H main > ..\hash_before.txt   # kept OUTSIDE the repository
```
Rewrite the author and committer identity of every commit on `main`. This uses Git's built-in `filter-branch`; the commit content and the tree stay identical.
```powershell
$env:FILTER_BRANCH_SQUELCH_WARNING = 1
git filter-branch --env-filter 'export GIT_AUTHOR_NAME="<NAME>" GIT_AUTHOR_EMAIL="<NOREPLY>" GIT_COMMITTER_NAME="<NAME>" GIT_COMMITTER_EMAIL="<NOREPLY>"' -- main
git log --reverse --format=%H main > ..\hash_after.txt
```
Remove every trace of the unsanitized commits from the copy:
```powershell
git for-each-ref --format="%(refname)" refs/original refs/remotes | ForEach-Object { git update-ref -d $_ }
git reflog expire --expire=now --all
git gc --prune=now --aggressive
```

## 3. Verify before publishing
```powershell
git log --all --format="%ae%n%ce" | Sort-Object -Unique       # expect ONLY <NOREPLY>
git for-each-ref                                               # expect ONLY refs/heads/main
git rev-parse "main^{tree}"                                    # must equal the original release tree:
git -C "D:\Gen AI Projects\Insureai-motor-copilot" rev-parse "m3.3.2-demo^{tree}"
(Get-Content ..\hash_before.txt).Count; (Get-Content ..\hash_after.txt).Count   # same number of commits
```
Then run the full-history credential and privacy scan in the copy. Search the entire history and every file for API-key patterns, `.env` files, private paths and the private email address, and expect zero real hits; the only `gsk_` strings should be the fake test fixtures.

**Commit hash mapping.** The rewrite gives every commit a new hash, and the hashes quoted in `PROJECT_STATUS.md` and `docs/` refer to the original private history. Do not edit those historical documents. Instead, generate `docs/COMMIT_HASH_MAP.md` in the copy by pairing line *n* of `hash_before.txt` with line *n* of `hash_after.txt` (old short hash -> new short hash), and add it as one new commit made with the noreply identity.

**Future commits** (in both repositories):
```powershell
git config user.name "<NAME>"; git config user.email "<NOREPLY>"
```
Optionally create a release tag in the copy only after this setting: `git tag -a v1.0.0 -m "Portfolio release"`.

## 4. Publish to GitHub
1. On github.com select **New repository**, name it `insureai-motor-copilot`, choose **Public**, and add **no** README, licence or .gitignore (the repository must be empty).
2. From the **sanitized copy only**:
```powershell
git remote add origin https://github.com/<USER>/insureai-motor-copilot.git
git push -u origin main
git push origin v1.0.0      # only if you created the tag
```

## 5. Deploy on Streamlit Community Cloud (free)
1. Go to share.streamlit.io, select **Continue with GitHub**, and authorise access to the public repository.
2. Select **Create app**, then **Deploy a public app from GitHub**: repository `<USER>/insureai-motor-copilot`, branch `main`, main file `app.py`.
3. Under **Advanced settings**, choose **Python 3.11**, and paste these secrets (TOML; enter the key only here):
```toml
GROQ_API_KEY = "<your-groq-api-key>"
PUBLIC_DEMO = "true"
PUBLIC_SESSION_LIMIT = "5"
PUBLIC_HOURLY_LIMIT = "20"
```
4. Select **Deploy**. The first start installs the pinned packages and, on the first knowledge-base load, downloads the MiniLM model (about 80 MB), so allow a few minutes.
5. Copy the app URL (`https://<name>.streamlit.app`) into the README placeholder.

**Done (2026-12-02):** the app is deployed from `main` at https://insureai-motor-copilot-kes8fsuls6kqnt9nymf8hz.streamlit.app/.

## 6. Groq free tier: verify quotas and avoid charges
- In console.groq.com open **Settings > Limits**. It shows your organisation's real request and token limits per model (requests and tokens per minute and per day) for `openai/gpt-oss-120b`. Keep `PUBLIC_HOURLY_LIMIT` comfortably below them.
- In **Settings > Billing**, confirm the account is on the **Free** plan with no payment method and no paid tier upgrade.
- Create a **dedicated API key** for the public demo (**API Keys > Create**), so it can be revoked or rotated without affecting local use. Rotate it immediately if it is ever exposed.

## 7. Cloud verification status (2026-12-02)
The author deployed the app and reported the results below (manual checks in a single session; not an accuracy, load or security test). No fallback from section 9 was needed and no code was changed for the deployment.

| Item | Status |
|---|---|
| Initial cloud verification | 6/6 passed (owner-reported) |
| Live RAG verification | 6/6 passed (owner-reported): INR 3,500 total deductible; waterlogged-engine restart exclusion; safe fallback for the annual premium; citation navigation, Evidence inspector, safety notices and questions-processed counter |
| SQLite version, wheels | the pinned packages installed and ChromaDB indexed the knowledge base, so both requirements were met (inferred from the working deployment) |
| Memory | sufficient for the 5-document knowledge base in the verified session; headroom not measured |
| Cold start | the free app sleeps when idle; wake-up and first-load time not measured |
| Source offer | the **Source code on GitHub** link is part of the deployed `main` (section 8) |

## 8. Licence and source offer (AGPL-3.0)
The project is licensed under `AGPL-3.0-only` because it uses PyMuPDF (AGPL-3.0 or commercial; no commercial licence is used). The deployed app shows a **Source code on GitHub** link to the public repository on every screen, which offers network users the complete corresponding source. After deployment, check that the link is visible and that the deployed commit is the repository's `main`. If you deploy a modified version, publish its source first.

## 9. Fallback plan (free options only; each code change needs approval)
1. **SQLite too old** (error mentions `sqlite3`): add `pysqlite3-binary` to `requirements.txt` and swap the module at the very top of `app.py` before ChromaDB is imported (the standard 3-line workaround). No architecture change.
2. **Out of memory or installation fails:** deploy the same repository on **Hugging Face Spaces** (free CPU tier, more memory) with its Docker/Streamlit template, using the same `app.py`, `requirements.txt` and secrets.
3. **The live AI quota is exhausted:** the app keeps working with its **Archived examples** view (zero AI calls). The README explains this.
