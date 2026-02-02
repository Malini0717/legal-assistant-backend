import google.generativeai as genai
genai.configure(api_key="AIzaSyDRmWwbSHCPkRAxWI06buoZ3JaYw--r8-0")
for m in genai.list_models():
    print(m.name)