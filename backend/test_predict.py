from model import load_model, predict

load_model()
result = predict(
    "Dear Customer, your account has been SUSPENDED! Click here to verify: http://sbi-secure.xyz/login",
    url="http://sbi-secure.xyz/login"
)
print(result)