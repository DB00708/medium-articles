"""15 JSON prompts. Every prompt asks for JSON only. `check(obj)` tests the parsed content against a key written in code.
Groups: flat (5), tricky strings (5), big or nested (5)."""
RULE = "\n\nReturn only a JSON object with exactly these keys, no other text: "
P = []
def p(pid, group, text, check): P.append(dict(id=pid, group=group, prompt=text, check=check))

# ---- flat (5)
p("f1","flat",'Text: "Dev Patel, 34, lives in Leeds and works as a nurse."' + RULE + "name (string), age (integer), city (string), job (string).",
  lambda j: set(j)=={"name","age","city","job"} and j["name"]=="Dev Patel" and j["age"]==34 and j["city"]=="Leeds" and j["job"].lower()=="nurse")
p("f2","flat",'Text: "The meeting is on 12 March 2027 at 16:00 in Room B."' + RULE + "date (YYYY-MM-DD), time (HH:MM), room (string).",
  lambda j: set(j)=={"date","time","room"} and j["date"]=="2027-03-12" and j["time"]=="16:00" and "b" in j["room"].lower())
p("f3","flat",'Review: "Battery lasts two days but the screen scratches easily. 3 out of 5."' + RULE + "rating (integer), pros (list of strings), cons (list of strings).",
  lambda j: set(j)=={"rating","pros","cons"} and j["rating"]==3 and isinstance(j["pros"],list) and isinstance(j["cons"],list) and len(j["pros"])>=1 and len(j["cons"])>=1)
p("f4","flat",'Order: "5 apples at 20 rupees each and 2 melons at 90 rupees each."' + RULE + "total_rupees (integer, the sum of all items), item_count (integer, number of units).",
  lambda j: set(j)=={"total_rupees","item_count"} and j["total_rupees"]==280 and j["item_count"]==7)
p("f5","flat","List the three primary colours of light." + RULE + "colours (list of three lowercase strings).",
  lambda j: set(j)=={"colours"} and sorted(x.lower() for x in j["colours"])==["blue","green","red"])

# ---- tricky strings (5): quotes, newlines, backslashes, code, long text
p("t1","tricky",'Quote the sentence exactly, including its quotation marks, in a field.\nSentence: She said, "We leave at noon," and then "no later".' + RULE + "quote (string, the sentence exactly as written), speaker (string).",
  lambda j: set(j)=={"quote","speaker"} and j["quote"]=='She said, "We leave at noon," and then "no later".' and j["speaker"].lower()=="she")
p("t2","tricky","Put this Windows path in a field exactly as written: C:\\Users\\dev\\notes\\new.txt" + RULE + "path (string, exactly as written), extension (string, no dot).",
  lambda j: set(j)=={"path","extension"} and j["path"]=="C:\\Users\\dev\\notes\\new.txt" and j["extension"]=="txt")
p("t3","tricky","Put this two-line poem in a field, keeping the line break:\nRoses are red\nViolets are blue" + RULE + "poem (string, two lines separated by a newline), line_count (integer).",
  lambda j: set(j)=={"poem","line_count"} and j["poem"].strip()=="Roses are red\nViolets are blue" and j["line_count"]==2)
p("t4","tricky","Put this Python snippet in a field exactly as written, including the quotes and the newline:\nprint(\"hi\")\nx = 'a\\tb'" + RULE + "code (string, exactly as written), language (string).",
  lambda j: set(j)=={"code","language"} and j["code"].strip()=="print(\"hi\")\nx = 'a\\tb'" and j["language"].lower()=="python")
p("t5","tricky","Write a 120-word product description for a steel water bottle. Use at least two double-quoted phrases inside it." + RULE + "title (string), description (string, 100 to 140 words, contains at least two double-quoted phrases).",
  lambda j: set(j)=={"title","description"} and 100<=len(j["description"].split())<=140 and j["description"].count('"')>=4)

# ---- big or nested (5)
p("b1","big","List the 12 months of the year in order." + RULE + "months (list of 12 strings, English names).",
  lambda j: set(j)=={"months"} and [m.lower() for m in j["months"]]==["january","february","march","april","may","june","july","august","september","october","november","december"])
p("b2","big","Give the first 20 prime numbers in order." + RULE + "primes (list of 20 integers).",
  lambda j: set(j)=={"primes"} and j["primes"]==[2,3,5,7,11,13,17,19,23,29,31,37,41,43,47,53,59,61,67,71])
p("b3","big","Create a team of 3 people. Each has a name, a role, and a list of 2 skills." + RULE + "team (list of 3 objects, each with keys name (string), role (string), skills (list of 2 strings)).",
  lambda j: set(j)=={"team"} and len(j["team"])==3 and all(set(m)=={"name","role","skills"} and isinstance(m["skills"],list) and len(m["skills"])==2 for m in j["team"]))
p("b4","big","Make a weekly timetable: for each of the 5 weekdays Monday to Friday give 3 lesson names." + RULE + "timetable (object whose keys are the five weekday names and whose values are lists of 3 strings).",
  lambda j: set(j)=={"timetable"} and set(j["timetable"])=={"Monday","Tuesday","Wednesday","Thursday","Friday"} and all(isinstance(v,list) and len(v)==3 for v in j["timetable"].values()))
p("b5","big","Write a nested company structure: one company with 2 departments, each with 2 teams, each with 2 members (names only)." + RULE + "company (string), departments (list of 2 objects with keys name (string), teams (list of 2 objects with keys name (string), members (list of 2 strings))).",
  lambda j: set(j)=={"company","departments"} and len(j["departments"])==2 and all(len(d["teams"])==2 and all(len(t["members"])==2 for t in d["teams"]) for d in j["departments"]))
assert len(P)==15
