# How we work

1. Never commit straight to `main`. Make a branch: `feature/<short-name>` or `fix/<short-name>`.
2. Keep each pull request small and focused, with a clear description.
3. Every pull request needs **one review from another team member** before merging.
4. Run the checks before you push: `npm run build` in `web/` and `pytest` in `services/ai/`.
5. Link the issue the pull request addresses, if there is one.
6. Never commit secrets, child data, or Akoma Global content (see README).

## Commit messages

Short and in the present tense, for example: `Add lesson player for Days 1-15`.

## Owners (proposed, confirm in the team chat)

| Area | Owner |
|---|---|
| Lead, lesson player, content structure | Abubakar |
| Supabase, deployment, speech feedback | Peter |
| AI service, content drafting, testing | Jonathan |
| UI design, research, Ghana pilot | Benjamin |
| Pricing, impact measurement, survey, pitch | Nneka |
