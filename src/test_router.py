import sys
from .router import classify

CASES = [
    # ---- FACTUAL -----------------------------------------------------------
    ("What is photosynthesis?", "factual"),
    ("Explain how a transformer neural network works.", "factual"),
    ("Define entropy in thermodynamics.", "factual"),
    ("Who was the first president of the United States?", "factual"),
    ("Why is the sky blue?", "factual"),
    ("Describe the water cycle.", "factual"),
    ("How does a vaccine train the immune system?", "factual"),
    ("What does the term 'inflation' mean in economics?", "factual"),
    ("Tell me about the causes of World War I.", "factual"),
    ("What is the function of the mitochondria in a cell?", "factual"),
    ("Give an overview of how blockchain achieves consensus.", "factual"),

    # ---- MATH --------------------------------------------------------------
    ("A shirt costs $40 and is discounted by 25%. What is the final price?", "math"),
    ("Calculate the sum of the first 100 positive integers.", "math"),
    ("If a train travels 60 miles in 1.5 hours, what is its average speed?", "math"),
    ("What is 17 * 23?", "math"),
    ("A population grows 3% per year. Project its size after 5 years from 10000.", "math"),
    ("How many minutes are there in 3.5 days?", "math"),
    ("Round 3.14159 to two decimal places.", "math"),
    ("What percent of 250 is 45?", "math"),
    ("Compute the total cost of 12 items at $7.50 each.", "math"),
    ("Solve for x: 2x + 5 = 17.", "math"),

    # ---- SENTIMENT ---------------------------------------------------------
    ("Classify the sentiment of this review: 'The food was cold and the service was terrible.'", "sentiment"),
    ("Is the following tweet positive or negative? 'Best day of my life!'", "sentiment"),
    ("Label the sentiment and justify: 'I guess it was okay, nothing special.'", "sentiment"),
    ("Determine the emotional tone of this comment.", "sentiment"),
    ("What is the sentiment of: 'This product exceeded all my expectations.'", "sentiment"),
    ("Classify the tone of this message as positive, negative, or neutral.", "sentiment"),

    # ---- SUMMARISATION -----------------------------------------------------
    ("Summarise the following text in one sentence: ...", "summarisation"),
    ("Give me a TL;DR of this article.", "summarisation"),
    ("Condense this paragraph into 20 words.", "summarisation"),
    ("Provide a summary of the key points below.", "summarisation"),
    ("Shorten this passage to three sentences.", "summarisation"),
    ("What is the main idea of the following text? Summarise it briefly.", "summarisation"),
    ("In two sentences, describe what this report is about.", "summarisation"),

    # ---- NER ---------------------------------------------------------------
    ("Extract all named entities from: Tim Cook visited Paris in June 2021.", "ner"),
    ("Identify the person, organization, and location in this sentence.", "ner"),
    ("List all the people and organizations mentioned in the passage.", "ner"),
    ("Extract the dates and locations from the following text.", "ner"),
    ("Find all named entities and label them person/org/location/date.", "ner"),

    # ---- CODE_DEBUG --------------------------------------------------------
    ("Fix this code:\n```python\ndef add(a, b):\n    return a - b\n```", "code_debug"),
    ("Why doesn't this function return the right value?", "code_debug"),
    ("There is a bug in the following snippet. Find and fix it.", "code_debug"),
    ("This code throws an exception. What's wrong with it?", "code_debug"),
    ("Debug my program:\nfor i in range(10) print(i)", "code_debug"),
    ("Provide a corrected implementation of the sort function below.", "code_debug"),
    ("Here is a traceback and the code that caused it. Fix the error.", "code_debug"),

    # ---- LOGIC -------------------------------------------------------------
    ("Three friends sit in a row. Alice is not next to Bob. Carol is on the left end. Who sits in the middle?", "logic"),
    ("Solve this logic puzzle using the clues below.", "logic"),
    ("Five houses in a row, each a different color. Deduce who owns the fish.", "logic"),
    ("Given the following constraints, determine the correct ordering.", "logic"),
    ("Exactly one of the three statements is true. Who is lying?", "logic"),

    # ---- CODE_GEN ----------------------------------------------------------
    ("Write a function that returns the nth Fibonacci number.", "code_gen"),
    ("Implement a binary search over a sorted list.", "code_gen"),
    ("Create a program that reverses a string.", "code_gen"),
    ("Write a Python function that checks if a number is prime.", "code_gen"),
    ("Generate code to parse a CSV file into a list of dicts.", "code_gen"),
    ("Write a function that takes two integers and returns their GCD.", "code_gen"),

    # ---- HELD-OUT ADVERSARIAL CASES ----------------------------------------
    ("Tell me the difference between TCP and UDP.", "factual"),
    ("Explain, in plain terms, what causes tides.", "factual"),
    ("Briefly, how do black holes form?", "factual"),
    ("A recipe needs 2 cups of flour for 12 cookies. How many cups for 30 cookies?", "math"),
    ("If I invest $1000 at 5% annual interest, how much after 3 years?", "math"),
    ("The angles of a triangle are in ratio 2:3:4. Find the largest angle.", "math"),
    ("Would you say this customer message is happy or upset? 'Still waiting, three weeks now.'", "sentiment"),
    ("Rate the overall mood of this feedback: 'Loved the design, hated the price.'", "sentiment"),
    ("Boil the following report down to its three main takeaways.", "summarisation"),
    ("Give me the gist of this email in a single line.", "summarisation"),
    ("Who and what places are mentioned in this news snippet?", "ner"),
    ("Pull out every company name from the paragraph below.", "ner"),
    ("This loop runs forever. Can you tell me why?\nwhile x > 0:\n    y += 1", "code_debug"),
    ("The function below returns None instead of the sum. What did I do wrong?", "code_debug"),
    ("Anna, Ben and Cara each have a different pet: cat, dog, fish. Anna hates cats. Ben's pet lives in water. What pet does Cara have?", "logic"),
    ("If all Bloops are Lazzies and all Lazzies are Bloops, are all Bloops definitely Lazzies?", "logic"),
    ("Give me a function to convert Celsius to Fahrenheit.", "code_gen"),
    ("I need a script that renames all .txt files in a folder.", "code_gen"),
    ("Produce a method that flattens a nested list.", "code_gen"),
]

def main():
    failures = 0
    for prompt, expected in CASES:
        got = classify(prompt)
        if got != expected:
            print(f"FAILED | expected: {expected:<13} got: {got:<13} | prompt: {prompt[:60].replace('\n', ' ')}")
            failures += 1
            
    total = len(CASES)
    passed = total - failures
    print("=" * 60)
    print(f"Stress Test Results: {passed}/{total} Passed ({100 * passed / total:.1f}%)")
    print("=" * 60)
    return 1 if failures > 0 else 0

if __name__ == "__main__":
    sys.exit(main())
