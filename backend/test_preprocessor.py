from preprocessor import preprocess_text

print("=" * 60)
print("PREPROCESSING TEST")
print("=" * 60)

phishing_email = """
<html>
<body>
Dear Customer,<br>
Your <b>SBI Bank Account</b> has been SUSPENDED!!!<br>
Click HERE IMMEDIATELY to verify your account details:<br>
<a href="http://sbi-secure-fake.xyz/login">CLICK NOW</a><br>
Act NOW or your account will be DELETED within 24 hours!!
</body>
</html>
"""

print("\n TEST1: Phishing Email")
print("-" * 40)
print("RAW INPUT:")
print(phishing_email[:200])
print("\nCLEAN OUTPUT: ")
result1 = preprocess_text(phishing_email)
print(result1)


safe_email = """
Hi Sarah,

Hope you're doing well! Just wanted to confirm our meeting 
scheduled for Tuesday at 3:00 PM in the conference room.

Could you please bring the Q3 reports we discussed?

Best regards,
John
"""

print("\n TEST 2: Safe Email")
print("-" * 40)
print("RAW INPUT: ")
print(safe_email[:200])
print("\nCLEAN OUTPUT: ")
result2 = preprocess_text(safe_email)
print(result2)

print("\n TEST 3: Edge Cases")
print("-" * 40)

# Fixed the tuple definitions and commas cleanly here
edge_cases = [
    ("Empty string", ""),
    ("Only HTML", "<html><body></body></html>"),
    ("Only URL", "https://www.google.com"),
    ("Mixed case", "CLICK HERE to Verify YOUR Account NOW"),
    ("None value", None),
] 

for case_name, case_input in edge_cases:
    # Adding a quick check in case your preprocessor crashes on None values
    if case_input is None:
        print(f"{case_name:20} -> Skipped or handled specifically")
        continue
        
    result = preprocess_text(case_input)
    print(f"{case_name:20} -> '{result}'")
    
print("\n TEST 4: Key Word Preservation")
print("-" * 40)

test_text = "click verify urget suspend login confirm update free win prize"
result4 = preprocess_text(test_text)
print(f"Input: {test_text}")
print(f"Output: {result4}")
print("All key phishing words should be present ")

print("\n" + "=" * 60)
print("TEST COMPLETE")
print("=" * 60)