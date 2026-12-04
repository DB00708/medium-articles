"""first_check.py: which of the five checks do you run first? Python 3, standard library only, no internet.
Run: python3 -I first_check.py --platform devto --age 20 --per-group 8
  --platform  devto, hn, github, devpost or other (where your post lives)
  --age       days since you posted (default 14)
  --per-group posts in each of the two groups you compare; 0 if you compare none (default 0)"""
import argparse
p = argparse.ArgumentParser()
p.add_argument("--platform", default="other", choices=["devto", "hn", "github", "devpost", "other"])
p.add_argument("--age", type=int, default=14)
p.add_argument("--per-group", type=int, default=0)
a = p.parse_args()
ROW = {"devto": "python3 -I rank.py <tag> <your reactions>",
       "hn": "python3 -I hn_domain_check.py <yoursite.com> 180",
       "github": "python3 -I try_it.py   (compares repos made in one month only)",
       "devpost": "python3 -I try_it.py <event gallery address>",
       "other": "list 100 posts like yours from the same month and find your place"}
n = a.per_group
if n == 0:   luck = "no two groups yet. Label each post when you publish, then compare."
elif n < 8:  luck = "keep logging. The noise test needs 8 posts in each group."
else:        luck = "python3 -I noise_test.py \"<group A>\" \"<group B>\". Check 2 shows how many posts a gap needs."
steps = [("ROW ", ROW[a.platform]), ("LUCK", luck),
         ("TOPIC", "python3 -I check_topic.py \"<Wikipedia_page_title>\""),
         ("COVER", "python3 -I thumb_test.py cover.png"),
         ("DAYS ", "python3 -I streak_log.py my_posts.txt")]
if a.age < 14:
    print(f"Your post is {a.age} days old. Votes were counted at 14 days in most of this month's studies.")
    print("Not yet: checks 1 and 2 need numbers that have settled. Run 3, 4 and 5 now.")
    steps = steps[2:]
for i, (name, what) in enumerate(steps, 1 if a.age >= 14 else 3):
    print(f"{i} {name.strip():5} {what}")
