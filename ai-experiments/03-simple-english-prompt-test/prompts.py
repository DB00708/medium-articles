import re
# 20 checkable prompts: (id, question, regex that must match the answer text (case-insensitive, commas removed), verified answer note)
CHECKED = [
 ("c01", "What is 17 * 23?", r"\b391\b", "17*23=391"),
 ("c02", "A train travels 180 km in 2.5 hours. What is its average speed in km/h?", r"\b72\b", "180/2.5=72"),
 ("c03", "What is 15% of 240?", r"\b36\b", "0.15*240=36"),
 ("c04", "What is the capital city of Australia?", r"canberra", "Canberra"),
 ("c05", "How many days are in a leap year?", r"\b366\b", "366"),
 ("c06", "What is the chemical symbol for gold?", r"\bAu\b", "Au (case-sensitive handled below)"),
 ("c07", "Who wrote the novel Pride and Prejudice?", r"austen", "Jane Austen"),
 ("c08", "At what temperature in degrees Fahrenheit does water boil at sea level?", r"\b212\b", "212 F"),
 ("c09", "What is the square root of 144?", r"\b12\b", "12"),
 ("c10", "I buy 3 notebooks at 45 rupees each and pay with a 200 rupee note. How much change do I get back?", r"\b65\b", "200-135=65"),
 ("c11", "How many minutes are in one week?", r"\b10080\b", "7*24*60=10080"),
 ("c12", "Which planet in our solar system is the largest?", r"jupiter", "Jupiter"),
 ("c13", "Convert the binary number 1011 to decimal.", r"\b11\b", "8+2+1=11"),
 ("c14", "What does the HTTP status code 404 mean?", r"not found", "Not Found"),
 ("c15", "How many bits are in one byte?", r"\b8\b|eight", "8"),
 ("c16", "What is the sum of all whole numbers from 1 to 100?", r"\b5050\b", "100*101/2=5050"),
 ("c17", "What date is 45 days after 1 January 2024?", r"february 15|15 february|feb 15|15 feb|2024-02-15|15/02/2024|02/15/2024", "2024 leap year: Jan has 31 -> Jan 1+30=Jan31, +15=Feb 15"),
 ("c18", "What is 2 to the power of 10?", r"\b1024\b", "1024"),
 ("c19", "Which gas do plants take in from the air for photosynthesis?", r"carbon dioxide|co2|co₂", "CO2"),
 ("c20", "A rectangle is 8 m long and 5 m wide. What is its perimeter in metres?", r"\b26\b", "2*(8+5)=26"),
]
OPEN = [
 ("o01", "Explain to a beginner what DNS is."),
 ("o02", "Explain to a beginner what an API is."),
 ("o03", "Explain to a beginner what inflation is."),
 ("o04", "Explain to a beginner how vaccines work."),
 ("o05", "Explain to a beginner what a neural network is."),
 ("o06", "Explain to a beginner what compound interest is."),
 ("o07", "Explain to a beginner what a database index is."),
 ("o08", "Explain to a beginner how GPS works."),
 ("o09", "Explain to a beginner what encryption is."),
 ("o10", "Explain to a beginner what a black hole is."),
]
STE_RULES = ("Answer using these writing rules. "
 "Use no more than 20 words in each sentence. "
 "Use the active voice. "
 "Use simple, common words. Use one word for one meaning. "
 "Put one idea in each sentence. "
 "Do not use filler words or polite openings. "
 "Give the answer first.")
VARIANTS = {
 "A": lambda q: q,
 "B": lambda q: q + "\n\nBe brief.",
 "C": lambda q: STE_RULES + "\n\n" + q,
 "D": lambda q: q + "\n\nExplain like I am 12.",
}
def check(pid, text):
    for p in CHECKED:
        if p[0] == pid:
            t = text.replace(",", "")
            if pid == "c06":
                return bool(re.search(r"\bAu\b", t))
            return bool(re.search(p[2], t, re.I))
    return None
