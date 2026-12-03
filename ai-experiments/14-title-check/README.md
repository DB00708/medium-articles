# 14-title-check: a checklist for your Medium title

`title_check.py` flags 6 simple features of a title (short, long, number, you/I/my, named rival or launch, question mark)
and prints the median claps of the 47 study articles with and without each feature, with n beside every median.
It does not predict claps. Stdlib only, offline, Python 3.8+.

## Run (from any folder that holds the two files)
```
python3 -I title_check.py "Your title here"
python3 -I title_check.py            # synthetic demo titles
python3 -I title_check.py --csv      # adds the flag table as CSV
```

## Files
- `title_check.py`: the tool. Edit `RIVALS`, `LAUNCH`, `SHORT_AT`, `LONG_AT` at the top.
- `winners_features.json`: one row per study article (48 rows, 47 with claps): topic group, published_year (all 48 filled: 45 from 2026, one each from 2023, 2024 and 2025), claps as displayed ("13.2K" read as 13,200), title length, and the six yes/no flags. No titles, no authors, no links. Built from `research/winners/*.json` in Dec 2026.
- `results/demo_output.txt`: exact output of `python3 -I title_check.py`.
- `results/flag_table.csv`: the flag table (from `--csv`).
- `results/your_title_example.txt`: output for one synthetic title.
- `group_adjusted.py` + `results/group_adjusted.txt`: each post's claps divided by its own group's median; with a number 0.99, without 1.06 (46% gap before, 6% after). Needs `winners_features.json` beside it.
- `results/clean_dir_test.txt`: proof it runs from a clean temp directory with `python3 -I`.
- `make_charts.py` (in `articles-v3/img/B14/`): builds the charts from the same data.

## What was NOT measured
- Whether any flag causes claps. The 48 were collected as popular posts of their topic groups (mostly top posts, some smaller ones), so the list holds no ignored posts and mixes ages (2023 to 2026).
- Our own posts: no control group yet.
- Reach, publication, author fame, topic timing. The topic groups differ by 50x in median claps (113 to 5,500), which muddies every overall flag.
- The rival/launch word list is hand-made and will miss some names.
- How the 48 were picked: 12 per topic group (mostly top posts plus a few from smaller writers); 45 of 48 posts are from 2026 and 3 are older (2023 to 2025), so claps are not age-comparable; 8 posts have under 150 claps (all in the inference group). Medians are rounded half up.
