from db import get_db_connection

# This script imports the 25 original competition questions.
# Run it only once unless you intentionally want duplicate question records.

questions = [
    {
        "title": "Q1. Area of a Circle", "topic": "Geometry", "difficulty": "Easy", "marks": 1,
        "task_description": "Find the area of a circle of radius 7.",
        "buggy_code": """import math
r=7
area = math.pi * r ^ 2
print("Area of circle:", round(area, 2))""",
        "expected_code": """import math
r = 7
area = math.pi * r ** 2
print("Area of circle:", round(area, 2))""",
        "expected_output": "Area of circle: 153.94",
        "bug_type": "Runtime error",
        "explanation": "In Python, ^ is the bitwise XOR operator, not power. The power operator is **."
    },
    {
        "title": "Q2. Area of a Triangle", "topic": "Geometry", "difficulty": "Easy", "marks": 1,
        "task_description": "Find the area of a triangle with base 10 and height 6 using (1/2) x base x height.",
        "buggy_code": """base = 10
height = 6
area = 0.5 * base + height
print("Area of triangle:", area)""",
        "expected_code": """base = 10
height = 6
area = 0.5 * base * height
print("Area of triangle:", area)""",
        "expected_output": "Area of triangle: 30.0",
        "bug_type": "Logical error",
        "explanation": "+ was used instead of * between base and height."
    },
    {
        "title": "Q3. Area of a Rectangle", "topic": "Geometry", "difficulty": "Easy", "marks": 1,
        "task_description": "Define a function that returns the area of a rectangle and call it for length 8 and breadth 5.",
        "buggy_code": """def rectangle_area(length, breadth)
    return length * breadth

print("Area of rectangle:", rectangle_area(8, 5))""",
        "expected_code": """def rectangle_area(length, breadth):
    return length * breadth

print("Area of rectangle:", rectangle_area(8, 5))""",
        "expected_output": "Area of rectangle: 40",
        "bug_type": "Syntax error",
        "explanation": "The function header is missing the colon (:) at the end of the def line."
    },
    {
        "title": "Q4. Area of a Trapezium", "topic": "Geometry", "difficulty": "Easy", "marks": 1,
        "task_description": "Find the area of a trapezium with parallel sides 6 and 10 and height 4.",
        "buggy_code": """a=6
b = 10
height = 4
area = 0.5 * (a + b) * h
print("Area of trapezium:", area)""",
        "expected_code": """a = 6
b = 10
height = 4
area = 0.5 * (a + b) * height
print("Area of trapezium:", area)""",
        "expected_output": "Area of trapezium: 32.0",
        "bug_type": "Runtime error (NameError)",
        "explanation": "The variable is defined as height but used as h, which was never defined."
    },
    {
        "title": "Q5. Heron's Formula", "topic": "Geometry", "difficulty": "Medium", "marks": 2,
        "task_description": "Find the area of a triangle with sides 13, 14 and 15 using Heron's formula.",
        "buggy_code": """import math
a, b, c = 13, 14, 15
s=a+b+c/2
area = math.sqrt(s * (s - a) * (s - b) * (s - c))
print("Area of triangle:", area)""",
        "expected_code": """import math
a, b, c = 13, 14, 15
s = (a + b + c) / 2
area = math.sqrt(s * (s - a) * (s - b) * (s - c))
print("Area of triangle:", area)""",
        "expected_output": "Area of triangle: 84.0",
        "bug_type": "Logical error",
        "explanation": "Operator precedence: a + b + c / 2 divides only c by 2. The semi-perimeter must be (a + b + c) / 2."
    },
    {
        "title": "Q6. Area of a Sector", "topic": "Geometry", "difficulty": "Medium", "marks": 2,
        "task_description": "Find the area of a sector of radius 6 and central angle 60 degrees using (1/2) r^2 theta (theta in radians).",
        "buggy_code": """import math
r=6
theta = 60 # angle in degrees
area = 0.5 * r ** 2 * theta
print("Area of sector:", round(area, 2))""",
        "expected_code": """import math
r = 6
theta = 60 # angle in degrees
area = 0.5 * r ** 2 * math.radians(theta)
print("Area of sector:", round(area, 2))""",
        "expected_output": "Area of sector: 18.85",
        "bug_type": "Logical error",
        "explanation": "The formula needs the angle in radians, but the angle was given in degrees. Convert with math.radians(theta)."
    },
    {
        "title": "Q7. Volume of a Cylinder", "topic": "Geometry and Mensuration", "difficulty": "Easy", "marks": 1,
        "task_description": "Find the volume of a cylinder with radius 3 and height 10 (V = pi r^2 h).",
        "buggy_code": """import math
r=3
h = 10
volume = math.pi * r * h ** 2
print("Volume of cylinder:", round(volume, 2))""",
        "expected_code": """import math
r = 3
h = 10
volume = math.pi * r ** 2 * h
print("Volume of cylinder:", round(volume, 2))""",
        "expected_output": "Volume of cylinder: 282.74",
        "bug_type": "Logical error",
        "explanation": "r and h are swapped in the powers. The square belongs to the radius, not the height."
    },
    {
        "title": "Q8. Volume of a Sphere", "topic": "Geometry and Mensuration", "difficulty": "Easy", "marks": 1,
        "task_description": "Find the volume of a sphere of radius 5 (V = 4/3 pi r^3).",
        "buggy_code": """import math
r=5
volume = 4 / 3 * math.pi * r ** 2
print("Volume of sphere:", round(volume, 2))""",
        "expected_code": """import math
r = 5
volume = 4 / 3 * math.pi * r ** 3
print("Volume of sphere:", round(volume, 2))""",
        "expected_output": "Volume of sphere: 523.6",
        "bug_type": "Logical error",
        "explanation": "The radius was squared (r ** 2) instead of cubed (r ** 3)."
    },
    {
        "title": "Q9. Volume of a Cone", "topic": "Geometry and Mensuration", "difficulty": "Medium", "marks": 2,
        "task_description": "Find the volume of a cone with radius 4 and height 9 (V = 1/3 pi r^2 h).",
        "buggy_code": """import math
r=4
h=9
volume = (1 // 3) * math.pi * r ** 2 * h
print("Volume of cone:", round(volume, 2))""",
        "expected_code": """import math
r = 4
h = 9
volume = (1 / 3) * math.pi * r ** 2 * h
print("Volume of cone:", round(volume, 2))""",
        "expected_output": "Volume of cone: 150.8",
        "bug_type": "Logical error",
        "explanation": "1 // 3 is floor division and equals 0, so the whole volume becomes 0. Use 1 / 3."
    },
    {
        "title": "Q10. Surface Area of a Cuboid", "topic": "Geometry and Mensuration", "difficulty": "Easy", "marks": 1,
        "task_description": "Find the total surface area of a cuboid with l = 5, b = 4, h = 3 using 2(lb + bh + hl).",
        "buggy_code": """l, b, h = 5, 4, 3
surface_area = 2 * l * b + b * h + h * l
print("Total surface area:", surface_area)""",
        "expected_code": """l, b, h = 5, 4, 3
surface_area = 2 * (l * b + b * h + h * l)
print("Total surface area:", surface_area)""",
        "expected_output": "Total surface area: 94",
        "bug_type": "Logical error",
        "explanation": "Missing brackets: the factor 2 multiplies only l*b. The whole sum must be inside brackets."
    },
    {
        "title": "Q11. Matrix Addition", "topic": "Matrices", "difficulty": "Medium", "marks": 2,
        "task_description": "Add two 2x2 matrices A and B element by element.",
        "buggy_code": """A = [[1, 2], [3, 4]]
B = [[5, 6], [7, 8]]
C = [[0, 0], [0, 0]]
for i in range(2):
    for j in range(2):
        C[i][j] = A[i][j] + B[j][i]
print("A + B =", C)""",
        "expected_code": """A = [[1, 2], [3, 4]]
B = [[5, 6], [7, 8]]
C = [[0, 0], [0, 0]]
for i in range(2):
    for j in range(2):
        C[i][j] = A[i][j] + B[i][j]
print("A + B =", C)""",
        "expected_output": "A + B = [[6, 8], [10, 12]]",
        "bug_type": "Logical error",
        "explanation": "B[j][i] swaps the indices of B (it uses the transpose). It should be B[i][j]."
    },
    {
        "title": "Q12. Matrix Multiplication", "topic": "Matrices", "difficulty": "Easy", "marks": 1,
        "task_description": "Find the matrix product A x B using NumPy.",
        "buggy_code": """import numpy as np
A = np.array([[1, 2], [3, 4]])
B = np.array([[2, 0], [1, 2]])
C=A*B
print("A x B =")
print(C)""",
        "expected_code": """import numpy as np
A = np.array([[1, 2], [3, 4]])
B = np.array([[2, 0], [1, 2]])
C = A @ B
print("A x B =")
print(C)""",
        "expected_output": "A x B =\n[[ 4  4]\n [10  8]]",
        "bug_type": "Logical error",
        "explanation": "* in NumPy multiplies element by element. Matrix multiplication needs @ (or np.dot / np.matmul)."
    },
    {
        "title": "Q13. Determinant of a 2x2 Matrix", "topic": "Matrices", "difficulty": "Easy", "marks": 1,
        "task_description": "Find the determinant of [[4, 3], [6, 3]] using ad - bc.",
        "buggy_code": """a, b, c, d = 4, 3, 6, 3
det = a * d + b * c
print("Determinant =", det)""",
        "expected_code": """a, b, c, d = 4, 3, 6, 3
det = a * d - b * c
print("Determinant =", det)""",
        "expected_output": "Determinant = -6",
        "bug_type": "Logical error",
        "explanation": "The sign is wrong: determinant is a*d - b*c, not a*d + b*c."
    },
    {
        "title": "Q14. Transpose of a Matrix", "topic": "Matrices", "difficulty": "Hard", "marks": 3,
        "task_description": "Find the transpose of the 2x3 matrix M without using any library.",
        "buggy_code": """M = [[1, 2, 3], [4, 5, 6]]
T = [[0] * 2] * 3
for i in range(2):
    for j in range(3):
        T[j][i] = M[i][j]
print("Transpose:", T)""",
        "expected_code": """M = [[1, 2, 3], [4, 5, 6]]
T = [[0] * 2 for _ in range(3)]
for i in range(2):
    for j in range(3):
        T[j][i] = M[i][j]
print("Transpose:", T)""",
        "expected_output": "Transpose: [[1, 4], [2, 5], [3, 6]]",
        "bug_type": "Logical error (aliasing)",
        "explanation": "[[0] * 2] * 3 makes three references to the same row list, so writing to one row changes all rows. Use a list comprehension."
    },
    {
        "title": "Q15. Inverse of a 2x2 Matrix", "topic": "Matrices", "difficulty": "Medium", "marks": 2,
        "task_description": "Find the inverse of [[4, 7], [2, 6]] using (1/det) x [[d, -b], [-c, a]].",
        "buggy_code": """import numpy as np
det = 4 * 6 - 7 * 2
inverse = (1 / det) * np.array([[6, 7], [2, 4]])
print("Inverse =")
print(inverse)""",
        "expected_code": """import numpy as np
det = 4 * 6 - 7 * 2
inverse = (1 / det) * np.array([[6, -7], [-2, 4]])
print("Inverse =")
print(inverse)""",
        "expected_output": "Inverse =\n[[ 0.6 -0.7]\n [-0.2  0.4]]",
        "bug_type": "Logical error",
        "explanation": "The adjoint matrix has wrong signs. The off-diagonal elements b and c must be negated: [[6, -7], [-2, 4]]."
    },
    {
        "title": "Q16. Partial Derivatives (SymPy)", "topic": "Calculus", "difficulty": "Easy", "marks": 1,
        "task_description": "Find df/dx and df/dy for f = x^2 y + 3 x y^2.",
        "buggy_code": """from sympy import symbols, diff
x = symbols('x')
f = x**2 * y + 3 * x * y**2
print("df/dx =", diff(f, x))
print("df/dy =", diff(f, y))""",
        "expected_code": """from sympy import symbols, diff
x, y = symbols('x y')
f = x**2 * y + 3 * x * y**2
print("df/dx =", diff(f, x))
print("df/dy =", diff(f, y))""",
        "expected_output": "df/dx = 2*x*y + 3*y**2\ndf/dy = x**2 + 6*x*y",
        "bug_type": "Runtime error (NameError)",
        "explanation": "Only x was declared as a symbol; y is undefined. Declare both: x, y = symbols('x y')."
    },
    {
        "title": "Q17. Numerical Partial Derivative", "topic": "Calculus", "difficulty": "Hard", "marks": 3,
        "task_description": "Estimate the partial derivative of f(x, y) = x^2 y with respect to x at (2, 3) using a small step h.",
        "buggy_code": """def f(x, y):
    return x ** 2 * y

x0, y0, h = 2, 3, 1e-6
dfdx = (f(x0 + h, y0) - f(x0, y0 + h)) / h
print("df/dx at (2, 3) =", round(dfdx, 3))""",
        "expected_code": """def f(x, y):
    return x ** 2 * y

x0, y0, h = 2, 3, 1e-6
dfdx = (f(x0 + h, y0) - f(x0, y0)) / h
print("df/dx at (2, 3) =", round(dfdx, 3))""",
        "expected_output": "df/dx at (2, 3) = 12.0",
        "bug_type": "Logical error",
        "explanation": "For a partial derivative with respect to x, y must stay fixed. The second term changes y instead; it should be f(x0, y0)."
    },
    {
        "title": "Q18. Laplace Transform of e^(-2t)", "topic": "Laplace Transforms", "difficulty": "Medium", "marks": 2,
        "task_description": "Find the Laplace transform of f(t) = e^(-2t) using SymPy.",
        "buggy_code": """from sympy import symbols, laplace_transform, exp
t, s = symbols('t s', positive=True)
f = exp(-2 * t)
F = laplace_transform(f, s, t, noconds=True)
print("L{e^(-2t)} =", F)""",
        "expected_code": """from sympy import symbols, laplace_transform, exp
t, s = symbols('t s', positive=True)
f = exp(-2 * t)
F = laplace_transform(f, t, s, noconds=True)
print("L{e^(-2t)} =", F)""",
        "expected_output": "L{e^(-2t)} = 1/(s + 2)",
        "bug_type": "Runtime / logical error",
        "explanation": "Argument order is wrong. SymPy needs laplace_transform(f, t, s): function, time variable, then s."
    },
    {
        "title": "Q19. Laplace Transform by Integration", "topic": "Laplace Transforms", "difficulty": "Hard", "marks": 3,
        "task_description": "Find L{t} using the definition: integral from 0 to infinity of f(t) e^(-st) dt.",
        "buggy_code": """from sympy import symbols, integrate, exp, oo
t, s = symbols('t s', positive=True)
f=t
F = integrate(f * exp(s * t), (t, 0, oo))
print("L{t} =", F)""",
        "expected_code": """from sympy import symbols, integrate, exp, oo
t, s = symbols('t s', positive=True)
f = t
F = integrate(f * exp(-s * t), (t, 0, oo))
print("L{t} =", F)""",
        "expected_output": "L{t} = s**(-2)",
        "bug_type": "Logical error",
        "explanation": "The kernel must be e^(-st). Using exp(s*t) makes the integral diverge."
    },
    {
        "title": "Q20. Binomial Probability (Coin)", "topic": "Probability", "difficulty": "Easy", "marks": 1,
        "task_description": "Find the probability of exactly 3 heads in 5 tosses of a fair coin: C(5,3) / 2^5.",
        "buggy_code": """import math
n, k = 5, 3
prob = math.comb(n, k) / 2 * n
print("P(3 heads in 5 tosses) =", prob)""",
        "expected_code": """import math
n, k = 5, 3
prob = math.comb(n, k) / 2 ** n
print("P(3 heads in 5 tosses) =", prob)""",
        "expected_output": "P(3 heads in 5 tosses) = 0.3125",
        "bug_type": "Logical error",
        "explanation": "Operator precedence: comb / 2 * n is (comb/2)*n. The denominator must be 2 ** n."
    },
    {
        "title": "Q21. Union of Events", "topic": "Probability", "difficulty": "Medium", "marks": 2,
        "task_description": "A die is thrown. Find P(even or greater than 4).",
        "buggy_code": """sample = {1, 2, 3, 4, 5, 6}
A = {x for x in sample if x % 2 == 0}
B = {x for x in sample if x > 4}
p = len(A) / 6 + len(B) / 6
print("P(even or >4) =", round(p, 4))""",
        "expected_code": """sample = {1, 2, 3, 4, 5, 6}
A = {x for x in sample if x % 2 == 0}
B = {x for x in sample if x > 4}
p = len(A | B) / 6
print("P(even or >4) =", round(p, 4))""",
        "expected_output": "P(even or >4) = 0.6667",
        "bug_type": "Logical error",
        "explanation": "The overlapping outcome 6 is counted twice. Use P(A or B) = P(A) + P(B) - P(A and B), or len(A | B) / 6."
    },
    {
        "title": "Q22. Combinations nCr", "topic": "Combinatorics", "difficulty": "Medium", "marks": 2,
        "task_description": "Find 6C2 using a factorial function.",
        "buggy_code": """n, r = 6, 2

def factorial(k):
    result = 0
    for i in range(1, k + 1):
        result *= i
    return result

ncr = factorial(n) / (factorial(r) * factorial(n - r))
print("6C2 =", ncr)""",
        "expected_code": """n, r = 6, 2

def factorial(k):
    result = 1
    for i in range(1, k + 1):
        result *= i
    return result

ncr = factorial(n) / (factorial(r) * factorial(n - r))
print("6C2 =", ncr)""",
        "expected_output": "6C2 = 15.0",
        "bug_type": "Runtime error (ZeroDivisionError)",
        "explanation": "The factorial result starts at 0, so every product is 0. It must start at 1."
    },
    {
        "title": "Q23. Bayes' Theorem", "topic": "Probability", "difficulty": "Hard", "marks": 3,
        "task_description": "1% of people have a disease. A test is positive for 90% of sick people and 5% of healthy people. Find P(disease | positive).",
        "buggy_code": """p_a = 0.01
p_b_given_a = 0.9
p_b_given_not_a = 0.05
p_b = p_b_given_a * p_a + p_b_given_not_a * p_a
posterior = p_b_given_a * p_a / p_b
print("P(A|B) =", round(posterior, 4))""",
        "expected_code": """p_a = 0.01
p_b_given_a = 0.9
p_b_given_not_a = 0.05
p_b = p_b_given_a * p_a + p_b_given_not_a * (1 - p_a)
posterior = p_b_given_a * p_a / p_b
print("P(A|B) =", round(posterior, 4))""",
        "expected_output": "P(A|B) = 0.1538",
        "bug_type": "Logical error",
        "explanation": "In the total probability P(B), the second term must use P(not A) = 1 - P(A), not P(A)."
    },
    {
        "title": "Q24. Sample Variance", "topic": "Statistics", "difficulty": "Medium", "marks": 2,
        "task_description": "Find the mean and the SAMPLE variance of the data.",
        "buggy_code": """data = [4, 8, 6, 5, 3, 7]
n = len(data)
mean = sum(data) / n
variance = sum((x - mean) ** 2 for x in data) / n
print("Mean =", mean)
print("Sample variance =", round(variance, 2))""",
        "expected_code": """data = [4, 8, 6, 5, 3, 7]
n = len(data)
mean = sum(data) / n
variance = sum((x - mean) ** 2 for x in data) / (n - 1)
print("Mean =", mean)
print("Sample variance =", round(variance, 2))""",
        "expected_output": "Mean = 5.5\nSample variance = 3.5",
        "bug_type": "Logical error",
        "explanation": "Sample variance divides by (n - 1), not n."
    },
    {
        "title": "Q25. Median", "topic": "Statistics", "difficulty": "Medium", "marks": 2,
        "task_description": "Find the median of the data (for an even number of values, take the average of the two middle values).",
        "buggy_code": """data = [7, 3, 9, 1, 5, 8]
n = len(data)
if n % 2 == 0:
    median = (data[n // 2 - 1] + data[n // 2]) / 2
else:
    median = data[n // 2]
print("Median =", median)""",
        "expected_code": """data = sorted([7, 3, 9, 1, 5, 8])
n = len(data)
if n % 2 == 0:
    median = (data[n // 2 - 1] + data[n // 2]) / 2
else:
    median = data[n // 2]
print("Median =", median)""",
        "expected_output": "Median = 6.0",
        "bug_type": "Logical error",
        "explanation": "The data must be sorted before picking the middle values."
    }
]

connection = get_db_connection()
try:
    with connection.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) AS total FROM questions")
        existing = cursor.fetchone()["total"]

        if existing:
            print(f"Import stopped: the questions table already contains {existing} row(s).")
            print("No questions were inserted, to avoid accidental duplicates.")
        else:
            sql = """
                INSERT INTO questions
                (title, topic, difficulty, marks, task_description,
                 buggy_code, expected_code, expected_output, bug_type,
                 explanation, version, is_active)
                VALUES
                (%(title)s, %(topic)s, %(difficulty)s, %(marks)s, %(task_description)s,
                 %(buggy_code)s, %(expected_code)s, %(expected_output)s, %(bug_type)s,
                 %(explanation)s, 1, TRUE)
            """
            cursor.executemany(sql, questions)
            connection.commit()
            print(f"Successfully imported {cursor.rowcount} questions.")
finally:
    connection.close()
