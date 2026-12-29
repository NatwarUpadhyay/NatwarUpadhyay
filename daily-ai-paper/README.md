# Daily AI Paper Log

A small, honest automation: every day at **10:00 IST**, GitHub Actions looks
for a new paper on agentic AI, LLM systems, evaluation, or AI security
(from Hugging Face Daily Papers) and adds it to [`PAPERS.md`](PAPERS.md)
with a question to read it against.

Rules it follows:

- One paper a day, never a paper already logged.
- No new paper, no commit — the workflow exits quietly.
- Commits are authored by `github-actions[bot]`, because that is who did them.
- The notes section under each paper is for a human. That part is not automated.

Run it manually any time from the repository's **Actions** tab
(**Daily AI paper log → Run workflow**).
