from code_runner import run_python_code

code = """
print("A" * 50000)
"""

result = run_python_code(code)

print("Status:", result["status"])
print("Output characters:", len(result["output"]))
print("Error:", result["error"])