# Publish IncidentIQ to GitHub

## Before publishing

Use the clean v0.2.0 ZIP, not the folder you have already used for local registration. Extract it into a new directory. Do not copy `.env`, database files, `.venv`, personal logs or private documents into the repository. The dashboard screenshot and datasets shipped here are synthetic. The included `.gitignore` excludes common credentials and runtime artifacts; inspect staged files regardless.

Suggested repository name: `IncidentIQ`.

Suggested description: Local-first incident investigation sandbox with hybrid retrieval, evidence-linked RCA, simulated telemetry and human-approved remediation.

Suggested topics: `fastapi`, `python`, `rag`, `observability`, `incident-management`, `sqlalchemy`, `sre`, `playwright`, `docker`.

## Publish from a terminal

1. Sign into https://github.com/new and create a repository named `IncidentIQ`. Choose public if you want recruiters to access the source. Do not initialize it with another README, license or .gitignore.
2. In VS Code open the freshly extracted `IncidentIQ` folder. Run these commands, replacing `YOUR_USERNAME` with your actual GitHub username:

```sh
git init -b main
git add .
git status --short
git diff --cached --stat
```

Check that `.env`, local database files, virtual environments and secrets are not staged. Then:

```sh
git commit -m "Release IncidentIQ v0.2.0"
git remote add origin https://github.com/YOUR_USERNAME/IncidentIQ.git
git push -u origin main
```

If Git asks for identity, configure your own `user.name` and `user.email`. Authenticate through Git Credential Manager or GitHub CLI, not by pasting a token into the repository. If GitHub already has commits, clone that repo and copy the clean source files into it instead of force pushing.

3. Open the Actions tab. Verify that CI actually passes on GitHub; local tests do not guarantee hosted CI success. Tag the verified commit with `git tag -a v0.2.0 -m "Portfolio release"` and `git push origin v0.2.0` if desired. Add the release ZIP in the GitHub Releases interface if desired.
4. Pin the repository on your GitHub profile. Use its actual public URL in your resume. GitHub hosts the source and README; it does not run this Python backend as a live website. GitHub Pages is not a suitable backend host.

## Resume-ready project entry

**IncidentIQ — AI-assisted Incident Investigation Platform | Python, FastAPI, SQLAlchemy, RAG, JavaScript, Docker**

- Developed a local-first incident investigation platform with a nine-stage evidence workflow, hybrid dense/keyword retrieval, reciprocal rank fusion, source-linked root cause hypotheses and human-approved sandbox remediation.
- Implemented JWT authentication, role-based permissions, versioned document ingestion and audit trails; tested cross-user isolation and concurrent remediation approval and log upload handling.
- Generated reproducible synthetic telemetry across seven services and ten failure categories; built a 50-case known-signature evaluation and verified 21 backend tests plus a Chromium DOM/API workflow.

These bullets describe the implemented portfolio MVP. The default retrieval and RCA are deterministic, not a running neural LLM. Do not claim real-world production deployment, enterprise scale, calibrated root cause certainty, 100% real-world AI accuracy or unverified advanced integrations. Be ready to explain your contributions and use of AI-assisted development accurately. See `PORTFOLIO.md` for interview preparation.
