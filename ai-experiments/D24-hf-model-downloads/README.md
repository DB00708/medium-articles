# D24: Who gets the downloads on Hugging Face, personal accounts or organizations?

Run date: 2026-12-03. Everything below is MEASURED from the public Hugging Face API. No login, no key.

## Question
Among the most-downloaded models, what share of downloads goes to models uploaded from a personal account, and what share to organizations?

## Data
- Models: `https://huggingface.co/api/models?sort=downloads&direction=-1&limit=1000`, three pages (cursor from the `Link` header) = the 3,000 most-downloaded models. `downloads` is the API's 30-day count at fetch time (2026-12-03). The 3,000th model had 82,056 downloads.
- Owner type: for each of the 761 owners, `GET /api/organizations/<name>/overview` (200 = organization, with `numUsers` = members); otherwise `GET /api/users/<name>/overview` (200 = personal account).
- Raw answers stay in `data/` (local, git-ignored). `results/` holds aggregates only: no model ids, no owner names.

## Run (about 15 minutes, because the API answers 429 if asked fast)
```
python3 -I fetch.py 3000        # writes data/models.json and data/owners.json (needs curl)
python3 -I analyze.py           # writes results/summary.json
python3 -I try_it.py            # prints where two example models sit; pass your own owner/model ids
```
`make_charts.py` and `make_thumb.py` (in `articles-v3/img/D24/`) need pillow and read `results/summary.json` only.

## Definitions
- Personal account: owner is a user. Organization: owner is an organization (any size). Small / large organization (fewer than 10 members / 10 or more) is in `summary.json` only; the post uses personal vs organization.
- Builds on another model: the model has a tag `base_model:finetune:`, `base_model:quantized:`, `base_model:adapter:` or `base_model:merge:` (set by the uploader). Models without such a tag count as original.
- 95% range: 1,000 bootstrap resamples of owners (seed 7).

## What this cannot tell you
- Only the top 3,000 (at least 82,056 downloads in 30 days). Models that never got that far are not in the data.
- Descriptive. Download counts include automated pulls (CI jobs, mirrors); not tested.
- Account type is not team size: a one-person company is an organization. Member-count cuts (5, 10, 20, 50) move the large-organization share between 57.3% and 28.3% (`sensitivity_member_cut`), so the post does not split organizations.
- One snapshot, one 30-day window.

## Where each number lives
| What | File / key |
|---|---|
| Counts, owners | `summary.json` -> `n_models`, `n_owners`, `owners_by_group`, `two_way.*.owners_in_sample` |
| Shares of owners, models, downloads | `owners_in_sample_share_personal`, `two_way.*.share_of_models`, `two_way.*.share_of_downloads` |
| Medians | `two_way.*.median_downloads` |
| Rank bands | `bands`, `two_way_band_download_share`, `downloads_at_rank` |
| Builds on another model | `two_way.*.share_derived`, `two_way.*.original_share_of_all_downloads` |
| Concentration, ranges | `top1_owner_share`, `top10_owner_share`, `ci95_share_of_downloads`, `sensitivity_member_cut` |
