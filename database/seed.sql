-- ============================================================================
-- LMS - INITIAL CURRICULUM & PLATFORM SEED DATA (Oracle SQL)
-- ============================================================================
SET DEFINE OFF;

-- Settings
INSERT INTO LMS_SETTINGS (SETTING_KEY, SETTING_VALUE, DESCRIPTION) VALUES ('MAX_ONGOING_COURSES', '5', 'Maximum ongoing courses allowed per student');
INSERT INTO LMS_SETTINGS (SETTING_KEY, SETTING_VALUE, DESCRIPTION) VALUES ('DAILY_TEST_LIMIT', '3', 'Maximum randomized test attempts per course per day');
INSERT INTO LMS_SETTINGS (SETTING_KEY, SETTING_VALUE, DESCRIPTION) VALUES ('SITE_NAME', 'LMS – Learning Management System', 'Platform brand name');
INSERT INTO LMS_SETTINGS (SETTING_KEY, SETTING_VALUE, DESCRIPTION) VALUES ('SITE_TAGLINE', 'Learn. Practice. Achieve.', 'Platform tagline');

-- Categories
INSERT INTO LMS_CATEGORIES (CATEGORY_ID, NAME, SLUG, DESCRIPTION, ICON_NAME)
VALUES (1, 'Python & Backend', 'python-backend', 'Master Python programming, backend APIs, and automation from zero to industry level.', 'Terminal');

INSERT INTO LMS_CATEGORIES (CATEGORY_ID, NAME, SLUG, DESCRIPTION, ICON_NAME)
VALUES (2, 'Web Development', 'web-development', 'Build modern responsive web apps with React, TypeScript, and Tailwind CSS.', 'Globe');

INSERT INTO LMS_CATEGORIES (CATEGORY_ID, NAME, SLUG, DESCRIPTION, ICON_NAME)
VALUES (3, 'Databases & Oracle SQL', 'databases-oracle-sql', 'Learn relational modeling, Oracle SQL queries, PL/SQL, and performance tuning.', 'Database');

INSERT INTO LMS_CATEGORIES (CATEGORY_ID, NAME, SLUG, DESCRIPTION, ICON_NAME)
VALUES (4, 'Data Structures & Algorithms', 'dsa', 'Crack coding interviews with algorithmic problem solving and complexity analysis.', 'Cpu');

-- Courses
INSERT INTO LMS_COURSES (COURSE_ID, CATEGORY_ID, TITLE, SLUG, SHORT_DESC, FULL_DESC, THUMBNAIL_URL, DIFFICULTY, ESTIMATED_HOURS, XP_REWARD, IS_PUBLISHED, IS_FEATURED)
VALUES (
    1, 1, 'Python Programming: Zero to Industry', 'python-programming',
    'Complete structured Python course covering basics, OOP, file handling, and advanced patterns with coding labs and interview prep.',
    'Start from zero programming knowledge and master Python step by step through 10 structured modules: Introduction, Variables, Operators, Conditionals, Loops, Functions, Data Structures, OOP, File Handling, and Advanced Python.',
    'https://images.unsplash.com/photo-1526379095098-d400fd0bf935?auto=format&fit=crop&w=800&q=80',
    'BEGINNER', 28, 1200, 1, 1
);

INSERT INTO LMS_COURSES (COURSE_ID, CATEGORY_ID, TITLE, SLUG, SHORT_DESC, FULL_DESC, THUMBNAIL_URL, DIFFICULTY, ESTIMATED_HOURS, XP_REWARD, IS_PUBLISHED, IS_FEATURED)
VALUES (
    2, 2, 'Full-Stack React & TypeScript', 'react-typescript',
    'Build production-ready web interfaces using React hooks, TypeScript types, Tailwind CSS, and REST APIs.',
    'Learn component architecture, state management, type-safe API integration, responsive UI design, and performance optimization.',
    'https://images.unsplash.com/photo-1633356122544-f134324a6cee?auto=format&fit=crop&w=800&q=80',
    'INTERMEDIATE', 24, 1000, 1, 1
);

INSERT INTO LMS_COURSES (COURSE_ID, CATEGORY_ID, TITLE, SLUG, SHORT_DESC, FULL_DESC, THUMBNAIL_URL, DIFFICULTY, ESTIMATED_HOURS, XP_REWARD, IS_PUBLISHED, IS_FEATURED)
VALUES (
    3, 3, 'Oracle SQL & Database Architecture', 'oracle-sql-architecture',
    'Master relational database design, Oracle SQL joins, subqueries, analytic functions, sequences, triggers, and indexing.',
    'Comprehensive Oracle Database course covering normalization, constraints, query optimization, and enterprise backend integration.',
    'https://images.unsplash.com/photo-1544383835-bda2bc66a55d?auto=format&fit=crop&w=800&q=80',
    'BEGINNER', 20, 950, 1, 1
);

INSERT INTO LMS_COURSES (COURSE_ID, CATEGORY_ID, TITLE, SLUG, SHORT_DESC, FULL_DESC, THUMBNAIL_URL, DIFFICULTY, ESTIMATED_HOURS, XP_REWARD, IS_PUBLISHED, IS_FEATURED)
VALUES (
    4, 4, 'Data Structures & Algorithms Mastery', 'dsa-mastery',
    'Master arrays, linked lists, trees, graphs, dynamic programming, and Big-O analysis for technical interviews.',
    'Structured problem-solving curriculum designed for coding competitions and top engineering interviews.',
    'https://images.unsplash.com/photo-1515879218367-8466d910aaa4?auto=format&fit=crop&w=800&q=80',
    'ADVANCED', 36, 1500, 1, 1
);

-- Course 1 Modules (Python 10 Modules)
INSERT INTO LMS_MODULES (MODULE_ID, COURSE_ID, TITLE, DESCRIPTION, MODULE_ORDER, LEVEL_STAGE) VALUES (1, 1, 'Module 1: Introduction to Python', 'Python history, runtime model, syntax philosophy, and environment setup.', 1, 'BEGINNER');
INSERT INTO LMS_MODULES (MODULE_ID, COURSE_ID, TITLE, DESCRIPTION, MODULE_ORDER, LEVEL_STAGE) VALUES (2, 1, 'Module 2: Variables and Data Types', 'Dynamic typing, numbers, strings, booleans, and type conversion.', 2, 'BEGINNER');
INSERT INTO LMS_MODULES (MODULE_ID, COURSE_ID, TITLE, DESCRIPTION, MODULE_ORDER, LEVEL_STAGE) VALUES (3, 1, 'Module 3: Operators', 'Arithmetic, comparison, logical, bitwise, and membership operators.', 3, 'BEGINNER');
INSERT INTO LMS_MODULES (MODULE_ID, COURSE_ID, TITLE, DESCRIPTION, MODULE_ORDER, LEVEL_STAGE) VALUES (4, 1, 'Module 4: Conditional Statements', 'Decision making with if, elif, else, and ternary expressions.', 4, 'BEGINNER');
INSERT INTO LMS_MODULES (MODULE_ID, COURSE_ID, TITLE, DESCRIPTION, MODULE_ORDER, LEVEL_STAGE) VALUES (5, 1, 'Module 5: Loops', 'Iteration with for, while, break, continue, and range.', 5, 'INTERMEDIATE');
INSERT INTO LMS_MODULES (MODULE_ID, COURSE_ID, TITLE, DESCRIPTION, MODULE_ORDER, LEVEL_STAGE) VALUES (6, 1, 'Module 6: Functions', 'Parameters, return values, scope, lambda functions, and recursion.', 6, 'INTERMEDIATE');
INSERT INTO LMS_MODULES (MODULE_ID, COURSE_ID, TITLE, DESCRIPTION, MODULE_ORDER, LEVEL_STAGE) VALUES (7, 1, 'Module 7: Data Structures', 'Lists, tuples, sets, dictionaries, and comprehensions.', 7, 'INTERMEDIATE');
INSERT INTO LMS_MODULES (MODULE_ID, COURSE_ID, TITLE, DESCRIPTION, MODULE_ORDER, LEVEL_STAGE) VALUES (8, 1, 'Module 8: Object-Oriented Programming', 'Classes, objects, inheritance, polymorphism, and encapsulation.', 8, 'ADVANCED');
INSERT INTO LMS_MODULES (MODULE_ID, COURSE_ID, TITLE, DESCRIPTION, MODULE_ORDER, LEVEL_STAGE) VALUES (9, 1, 'Module 9: File Handling', 'Reading, writing, context managers, CSV and JSON processing.', 9, 'ADVANCED');
INSERT INTO LMS_MODULES (MODULE_ID, COURSE_ID, TITLE, DESCRIPTION, MODULE_ORDER, LEVEL_STAGE) VALUES (10, 1, 'Module 10: Advanced Python', 'Decorators, generators, error handling, and async workflows.', 10, 'ADVANCED');

-- Course 2, 3, 4 Modules
INSERT INTO LMS_MODULES (MODULE_ID, COURSE_ID, TITLE, DESCRIPTION, MODULE_ORDER, LEVEL_STAGE) VALUES (11, 2, 'Module 1: React & TypeScript Foundations', 'JSX, components, props, and strict TypeScript interfaces.', 1, 'BEGINNER');
INSERT INTO LMS_MODULES (MODULE_ID, COURSE_ID, TITLE, DESCRIPTION, MODULE_ORDER, LEVEL_STAGE) VALUES (12, 2, 'Module 2: Hooks & State Architecture', 'useState, useEffect, custom hooks, and context API.', 2, 'INTERMEDIATE');
INSERT INTO LMS_MODULES (MODULE_ID, COURSE_ID, TITLE, DESCRIPTION, MODULE_ORDER, LEVEL_STAGE) VALUES (13, 3, 'Module 1: Relational Modeling & DDL', 'Tables, primary keys, foreign keys, sequences, and triggers in Oracle.', 1, 'BEGINNER');
INSERT INTO LMS_MODULES (MODULE_ID, COURSE_ID, TITLE, DESCRIPTION, MODULE_ORDER, LEVEL_STAGE) VALUES (14, 3, 'Module 2: Joins, Aggregations & Analytics', 'INNER/LEFT joins, GROUP BY, HAVING, and analytic window functions.', 2, 'INTERMEDIATE');
INSERT INTO LMS_MODULES (MODULE_ID, COURSE_ID, TITLE, DESCRIPTION, MODULE_ORDER, LEVEL_STAGE) VALUES (15, 4, 'Module 1: Complexity & Arrays', 'Big-O notation, two pointers, and sliding window techniques.', 1, 'INTERMEDIATE');
INSERT INTO LMS_MODULES (MODULE_ID, COURSE_ID, TITLE, DESCRIPTION, MODULE_ORDER, LEVEL_STAGE) VALUES (16, 4, 'Module 2: Trees, Graphs & DP', 'BFS, DFS, shortest paths, and memoized dynamic programming.', 2, 'ADVANCED');

-- Structured Lessons
INSERT INTO LMS_LESSONS (
    LESSON_ID, MODULE_ID, COURSE_ID, TITLE, LESSON_ORDER, DURATION_MIN, XP_REWARD,
    DEFINITION_TXT, EXPLANATION_TXT, FEATURES_TXT, ADVANTAGES_TXT, DISADV_TXT, TYPES_TXT,
    EXAMPLES_TXT, CODE_SNIPPET, EXPECTED_OUTPUT, IMPORTANT_PTS, INTERVIEW_QS, YOUTUBE_URL, RELATED_TOPICS, IS_PUBLISHED
) VALUES (
    1, 1, 1, 'What is Python & How It Works', 1, 15, 30,
    'Python is a high-level, interpreted, general-purpose programming language known for clean readability and rapid development.',
    'Created by Guido van Rossum in 1991, Python executes source code by compiling it to bytecode (.pyc) which runs inside the Python Virtual Machine (PVM). It emphasizes developer productivity using indentation-based blocks instead of curly braces.',
    '1. Readable English-like syntax\n2. Dynamically typed\n3. Rich standard library ("batteries included")\n4. Cross-platform portability\n5. Multi-paradigm (OOP, functional, procedural)',
    'Fast prototyping, massive ecosystem for AI/Web/Data Science, beginner-friendly syntax, strong community support.',
    'Slower raw CPU execution compared to C/C++, Global Interpreter Lock (GIL) limits CPU-bound multithreading, higher memory footprint.',
    'CPython (standard C implementation), PyPy (JIT compiled), Jython (JVM), MicroPython (embedded devices).',
    'Printing formatted greeting and inspecting Python runtime version.',
    'import sys\nname = "LMS Learner"\nprint(f"Welcome, {name}!")\nprint("Runtime:", sys.version.split()[0])',
    'Welcome, LMS Learner!\nRuntime: 3.12.0',
    '- Python uses 4 spaces for indentation.\n- Everything in Python is an object.\n- Use virtual environments (venv) for project isolation.',
    'Q1: Is Python compiled or interpreted?\nA: Both—source is compiled into bytecode and interpreted by the PVM.\nQ2: What is PEP 8?\nA: The official style guide for Python code.',
    'https://www.youtube.com/watch?v=_uQrJ0TkZlc',
    'Variables, Bytecode, PVM, PEP 8', 1
);

INSERT INTO LMS_LESSONS (
    LESSON_ID, MODULE_ID, COURSE_ID, TITLE, LESSON_ORDER, DURATION_MIN, XP_REWARD,
    DEFINITION_TXT, EXPLANATION_TXT, FEATURES_TXT, ADVANTAGES_TXT, DISADV_TXT, TYPES_TXT,
    EXAMPLES_TXT, CODE_SNIPPET, EXPECTED_OUTPUT, IMPORTANT_PTS, INTERVIEW_QS, YOUTUBE_URL, RELATED_TOPICS, IS_PUBLISHED
) VALUES (
    2, 2, 1, 'Variables, Dynamic Typing & Core Types', 1, 20, 35,
    'A variable in Python is a named reference bound to an object in memory, where the type belongs to the object rather than the variable name.',
    'Unlike statically typed languages (C, Java), you do not declare types explicitly. Reassigning a variable simply points the name to a new object in memory.',
    '1. Dynamic type binding\n2. Strong typing (no implicit str + int)\n3. Built-in type() and isinstance() inspection',
    'Concise code, flexible refactoring, rapid iteration.',
    'Type errors surface at runtime unless using type hints with tools like mypy.',
    'int (arbitrary precision), float (64-bit IEEE 754), str (immutable Unicode), bool (True/False), NoneType.',
    'Creating student stats variables and checking their runtime types.',
    'xp = 250\naccuracy = 92.5\nstudent_id = "LMS-2026-10001"\nis_active = True\nprint(type(xp).__name__, type(accuracy).__name__, type(student_id).__name__)\nprint(f"{student_id} has {xp} XP ({accuracy}%)")',
    'int float str\nLMS-2026-10001 has 250 XP (92.5%)',
    '- Variable names are case-sensitive.\n- Strings are immutable in Python.\n- Use snake_case for variable names.',
    'Q1: Difference between == and is?\nA: == compares values; is compares object identity in memory.',
    'https://www.youtube.com/watch?v=kqtD5dpn9C8',
    'Memory References, Type Casting, Mutability', 1
);

INSERT INTO LMS_LESSONS (
    LESSON_ID, MODULE_ID, COURSE_ID, TITLE, LESSON_ORDER, DURATION_MIN, XP_REWARD,
    DEFINITION_TXT, EXPLANATION_TXT, FEATURES_TXT, ADVANTAGES_TXT, DISADV_TXT, TYPES_TXT,
    EXAMPLES_TXT, CODE_SNIPPET, EXPECTED_OUTPUT, IMPORTANT_PTS, INTERVIEW_QS, YOUTUBE_URL, RELATED_TOPICS, IS_PUBLISHED
) VALUES (
    3, 3, 1, 'Operators & Precedence Rules', 1, 18, 30,
    'Operators are special symbols or keywords that perform computations or logical evaluations on one or more operands.',
    'Python evaluates expressions according to strict operator precedence (PEMDAS) and short-circuiting for boolean logic.',
    'Short-circuit evaluation for and/or, chained comparisons (10 < x < 20), floor division (//), exponentiation (**).',
    'Expressive chained comparisons make range checks clean and readable.',
    'Bitwise vs logical operator confusion (& vs and) is a common beginner bug.',
    'Arithmetic (+, -, *, /, //, %, **), Comparison (==, !=, <, >), Logical (and, or, not), Membership (in, not in), Identity (is).',
    'Evaluating floor division, power, and chained range comparisons.',
    'score = 87\npassed = 60 <= score <= 100\nbonus = score // 10 * 5\nprint("Passed:", passed, "Bonus XP:", bonus)',
    'Passed: True Bonus XP: 40',
    '- / always returns float; // performs floor division.\n- Use parentheses to make complex precedence explicit.',
    'Q1: What does 7 // 2 return vs -7 // 2?\nA: 3 and -4 (floors toward negative infinity).',
    'https://www.youtube.com/watch?v=v5MR5JnKcZI',
    'Expressions, Short-Circuiting, Bitwise Math', 1
);

INSERT INTO LMS_LESSONS (
    LESSON_ID, MODULE_ID, COURSE_ID, TITLE, LESSON_ORDER, DURATION_MIN, XP_REWARD,
    DEFINITION_TXT, EXPLANATION_TXT, FEATURES_TXT, ADVANTAGES_TXT, DISADV_TXT, TYPES_TXT,
    EXAMPLES_TXT, CODE_SNIPPET, EXPECTED_OUTPUT, IMPORTANT_PTS, INTERVIEW_QS, YOUTUBE_URL, RELATED_TOPICS, IS_PUBLISHED
) VALUES (
    4, 4, 1, 'Conditional Control Flow (if/elif/else)', 1, 20, 35,
    'Conditional statements control program execution by branching based on boolean truthiness of expressions.',
    'Python evaluates conditions top-down and executes only the first matching branch. Values like 0, "", [], None are falsy.',
    'Truthiness evaluation, elif chaining, inline conditional expressions (ternary).',
    'Eliminates nested switch boilerplate; clean flat structure with guard clauses.',
    'Deeply nested conditionals reduce readability if early returns are not used.',
    'Simple if, if-else, if-elif-else ladder, nested conditionals, ternary operator.',
    'Assigning LMS achievement tier based on XP score.',
    'xp = 1450\ntier = "Gold" if xp >= 1000 else "Silver"\nif xp >= 2000:\n    badge = "Master"\nelif xp >= 1000:\n    badge = "Achiever"\nelse:\n    badge = "Starter"\nprint(f"Tier: {tier}, Badge: {badge}")',
    'Tier: Gold, Badge: Achiever',
    '- Empty collections ([], {}, "") evaluate to False.\n- Prefer early returns in functions.',
    'Q1: What is truthiness in Python?\nA: Non-boolean objects evaluated in boolean context via __bool__ or __len__.',
    'https://www.youtube.com/watch?v=DZwmZ8Usvnk',
    'Boolean Logic, Guard Clauses, Match-Case', 1
);

INSERT INTO LMS_LESSONS (
    LESSON_ID, MODULE_ID, COURSE_ID, TITLE, LESSON_ORDER, DURATION_MIN, XP_REWARD,
    DEFINITION_TXT, EXPLANATION_TXT, FEATURES_TXT, ADVANTAGES_TXT, DISADV_TXT, TYPES_TXT,
    EXAMPLES_TXT, CODE_SNIPPET, EXPECTED_OUTPUT, IMPORTANT_PTS, INTERVIEW_QS, YOUTUBE_URL, RELATED_TOPICS, IS_PUBLISHED
) VALUES (
    5, 5, 1, 'Loops, Iteration & Comprehensions', 1, 25, 40,
    'Loops repeatedly execute a block of code either over an iterable sequence (for) or while a condition holds true (while).',
    'Python for-loops iterate directly over items (iterators) rather than manual index counters, using enumerate() when indexes are needed.',
    'enumerate(), zip(), range(), loop else-clause, break and continue.',
    'Direct item iteration prevents off-by-one index bugs.',
    'Heavy pure-Python loops over millions of numbers are slower than vectorized NumPy.',
    'for loop, while loop, nested loops, list/dict comprehensions.',
    'Computing daily streak XP bonus using enumerate and list comprehension.',
    'days = ["Mon", "Tue", "Wed"]\nbonuses = [10 * (i + 1) for i, _ in enumerate(days)]\nfor day, xp in zip(days, bonuses):\n    print(f"{day}: +{xp} XP")',
    'Mon: +10 XP\nTue: +20 XP\nWed: +30 XP',
    '- Never mutate a list while iterating over it directly.\n- Loop else runs only if no break occurred.',
    'Q1: When does the else block on a for-loop execute?\nA: When the loop finishes normally without hitting break.',
    'https://www.youtube.com/watch?v=6iF8Xb7Z3wQ',
    'Iterators, Generators, Enumerate', 1
);

INSERT INTO LMS_LESSONS (
    LESSON_ID, MODULE_ID, COURSE_ID, TITLE, LESSON_ORDER, DURATION_MIN, XP_REWARD,
    DEFINITION_TXT, EXPLANATION_TXT, FEATURES_TXT, ADVANTAGES_TXT, DISADV_TXT, TYPES_TXT,
    EXAMPLES_TXT, CODE_SNIPPET, EXPECTED_OUTPUT, IMPORTANT_PTS, INTERVIEW_QS, YOUTUBE_URL, RELATED_TOPICS, IS_PUBLISHED
) VALUES (
    6, 6, 1, 'Functions, Scope & Lambda', 1, 25, 40,
    'A function is a reusable, named block of code that accepts inputs (parameters), performs logic, and optionally returns a result.',
    'Functions are first-class objects in Python: they can be passed as arguments, returned from other functions, and stored in variables.',
    '*args, **kwargs, default parameters, LEGB scope resolution, closures, type annotations.',
    'Promotes DRY architecture, testability, and modular decomposition.',
    'Mutable default arguments (like def f(x=[])) cause shared-state bugs across calls.',
    'Built-in functions, User-defined functions, Anonymous lambda functions, Recursive functions.',
    'Calculating LMS level from total XP with a reusable function.',
    'def compute_level(xp: int) -> int:\n    return max(1, (xp // 500) + 1)\n\nprint("Level for 1250 XP:", compute_level(1250))',
    'Level for 1250 XP: 3',
    '- Always use None as default instead of mutable lists/dicts.\n- Follow LEGB: Local, Enclosing, Global, Built-in.',
    'Q1: Why avoid mutable default arguments?\nA: Default values are evaluated once at function definition time, not per call.',
    'https://www.youtube.com/watch?v=9Os0o3wzS_I',
    'Closures, Decorators, Recursion', 1
);

INSERT INTO LMS_LESSONS (
    LESSON_ID, MODULE_ID, COURSE_ID, TITLE, LESSON_ORDER, DURATION_MIN, XP_REWARD,
    DEFINITION_TXT, EXPLANATION_TXT, FEATURES_TXT, ADVANTAGES_TXT, DISADV_TXT, TYPES_TXT,
    EXAMPLES_TXT, CODE_SNIPPET, EXPECTED_OUTPUT, IMPORTANT_PTS, INTERVIEW_QS, YOUTUBE_URL, RELATED_TOPICS, IS_PUBLISHED
) VALUES (
    7, 7, 1, 'Lists, Tuples, Sets & Dictionaries', 1, 25, 45,
    'Built-in collection data structures organize, store, and retrieve multiple values efficiently based on access patterns.',
    'Choosing between list (ordered mutable), tuple (ordered immutable), set (unique O(1) lookup), and dict (key-value hash map) directly impacts time complexity.',
    'O(1) hash lookups for sets/dicts, slicing on sequences, tuple unpacking.',
    'Built-in C-implemented hash tables and dynamic arrays provide great performance.',
    'Lists have O(n) membership testing; dicts require hashable keys.',
    'List [], Tuple (), Set {}, Dictionary {k: v}.',
    'Grouping student scores in a dictionary and filtering unique skills with a set.',
    'skills = {"Python", "SQL", "Python", "React"}\nscores = {"Python": 95, "SQL": 88}\nprint("Unique skills:", sorted(skills))\nprint("Python score:", scores.get("Python", 0))',
    'Unique skills: [''Python'', ''React'', ''SQL'']\nPython score: 95',
    '- Use dict.get(key, default) to avoid KeyError.\n- Sets automatically deduplicate elements.',
    'Q1: Time complexity of "x in set" vs "x in list"?\nA: O(1) average for set (hash table) vs O(n) for list.',
    'https://www.youtube.com/watch?v=W8KRzm-HUcc',
    'Hash Maps, Time Complexity, Comprehensions', 1
);

INSERT INTO LMS_LESSONS (
    LESSON_ID, MODULE_ID, COURSE_ID, TITLE, LESSON_ORDER, DURATION_MIN, XP_REWARD,
    DEFINITION_TXT, EXPLANATION_TXT, FEATURES_TXT, ADVANTAGES_TXT, DISADV_TXT, TYPES_TXT,
    EXAMPLES_TXT, CODE_SNIPPET, EXPECTED_OUTPUT, IMPORTANT_PTS, INTERVIEW_QS, YOUTUBE_URL, RELATED_TOPICS, IS_PUBLISHED
) VALUES (
    8, 8, 1, 'Classes, Objects & Inheritance (OOP)', 1, 30, 50,
    'Object-Oriented Programming models software around objects bundling state (attributes) and behavior (methods).',
    'Classes act as blueprints using __init__ to initialize instances. Inheritance and composition enable code reuse and polymorphic interfaces.',
    'Dunder methods (__init__, __repr__), @property, inheritance, super(), dataclasses.',
    'Clean domain modeling for large LMS, SaaS, and backend architectures.',
    'Over-engineering shallow inheritance hierarchies can increase coupling.',
    'Single inheritance, Multiple inheritance (MRO), Polymorphism, Encapsulation, Abstraction.',
    'Modeling an LMS Learner class with XP progression.',
    'class Learner:\n    def __init__(self, name, xp=0):\n        self.name = name\n        self.xp = xp\n    def earn(self, pts):\n        self.xp += pts\n        return f"{self.name}: {self.xp} XP"\n\ns = Learner("Aarav", 200)\nprint(s.earn(150))',
    'Aarav: 350 XP',
    '- Prefer composition over deep inheritance.\n- Use __repr__ for clear debugging output.',
    'Q1: What is MRO in Python?\nA: Method Resolution Order using C3 linearization for multiple inheritance.',
    'https://www.youtube.com/watch?v=Ej_02ICOIgs',
    'Design Patterns, Dataclasses, SOLID', 1
);

INSERT INTO LMS_LESSONS (
    LESSON_ID, MODULE_ID, COURSE_ID, TITLE, LESSON_ORDER, DURATION_MIN, XP_REWARD,
    DEFINITION_TXT, EXPLANATION_TXT, FEATURES_TXT, ADVANTAGES_TXT, DISADV_TXT, TYPES_TXT,
    EXAMPLES_TXT, CODE_SNIPPET, EXPECTED_OUTPUT, IMPORTANT_PTS, INTERVIEW_QS, YOUTUBE_URL, RELATED_TOPICS, IS_PUBLISHED
) VALUES (
    9, 9, 1, 'File Handling, Context Managers & JSON', 1, 20, 40,
    'File handling enables persistent reading and writing of text, CSV, JSON, and binary data on disk.',
    'Using the "with open(...) as f:" context manager guarantees files are closed safely even when exceptions occur.',
    'Context manager protocol (__enter__/__exit__), UTF-8 encoding, json.dumps/loads.',
    'Prevents file descriptor leaks and simplifies serialization.',
    'Loading huge files with .read() instead of line-by-line streaming exhausts RAM.',
    'Text mode (r/w/a), Binary mode (rb/wb), Structured formats (JSON, CSV).',
    'Serializing a student certificate record to JSON string.',
    'import json\ncert = {"student": "Meera", "course": "Python", "verified": True}\npayload = json.dumps(cert)\nprint(payload)',
    '{"student": "Meera", "course": "Python", "verified": true}',
    '- Always specify encoding="utf-8".\n- Never trust unvalidated file paths from users.',
    'Q1: Why use "with open(...)" instead of manual open/close?\nA: It automatically closes the file handle on block exit or exception.',
    'https://www.youtube.com/watch?v=Uh2ebFW8OYM',
    'Context Managers, Pathlib, Serialization', 1
);

INSERT INTO LMS_LESSONS (
    LESSON_ID, MODULE_ID, COURSE_ID, TITLE, LESSON_ORDER, DURATION_MIN, XP_REWARD,
    DEFINITION_TXT, EXPLANATION_TXT, FEATURES_TXT, ADVANTAGES_TXT, DISADV_TXT, TYPES_TXT,
    EXAMPLES_TXT, CODE_SNIPPET, EXPECTED_OUTPUT, IMPORTANT_PTS, INTERVIEW_QS, YOUTUBE_URL, RELATED_TOPICS, IS_PUBLISHED
) VALUES (
    10, 10, 1, 'Decorators, Generators & Error Handling', 1, 30, 60,
    'Advanced Python leverages decorators to wrap behavior, generators for lazy memory-efficient iteration, and structured exception handling.',
    'Generators yield items one at a time without materializing entire sequences in memory. Decorators wrap functions cleanly for logging, auth, and caching.',
    'yield keyword, @functools.wraps, try/except/else/finally, custom Exception subclasses.',
    'Handles gigabyte streams in constant memory and separates cross-cutting concerns.',
    'Stacked decorators can obscure stack traces unless functools.wraps is used.',
    'Function decorators, Generator functions, Generator expressions, Exception hierarchies.',
    'Creating a lazy generator for XP milestones.',
    'def xp_milestones(step, count):\n    for i in range(1, count + 1):\n        yield i * step\n\nprint(list(xp_milestones(250, 4)))',
    '[250, 500, 750, 1000]',
    '- Catch specific exceptions, never bare "except:".\n- Generators are single-pass iterators.',
    'Q1: Difference between return and yield?\nA: return terminates the function; yield pauses state and resumes on next().',
    'https://www.youtube.com/watch?v=FsAPt_9Bf3U',
    'Asyncio, Functools, Memory Optimization', 1
);

-- Lessons for Courses 2, 3, 4
INSERT INTO LMS_LESSONS (
    LESSON_ID, MODULE_ID, COURSE_ID, TITLE, LESSON_ORDER, DURATION_MIN, XP_REWARD,
    DEFINITION_TXT, EXPLANATION_TXT, FEATURES_TXT, ADVANTAGES_TXT, DISADV_TXT, TYPES_TXT,
    EXAMPLES_TXT, CODE_SNIPPET, EXPECTED_OUTPUT, IMPORTANT_PTS, INTERVIEW_QS, YOUTUBE_URL, RELATED_TOPICS, IS_PUBLISHED
) VALUES (
    11, 11, 2, 'Type-Safe React Components & Props', 1, 22, 45,
    'Type-safe React components define strict TypeScript contracts for props, events, and state.',
    'Typing component props catches missing attributes and invalid data shapes at compile time before hitting production.',
    'Interfaces, union types, generic components, FC props.',
    'Superior IDE autocomplete and fearless refactoring.',
    'Initial learning curve for complex generics.',
    'Presentational components, Container components, Compound components.',
    'Typing a reusable LMS StatCard component.',
    'interface StatProps { label: string; value: number; }\nconst Stat = ({ label, value }: StatProps) => `${label}: ${value}`;\nconsole.log(Stat({ label: "XP", value: 1200 }));',
    'XP: 1200',
    '- Avoid "any" in API response types.\n- Keep props flat and composable.',
    'Q1: Interface vs Type alias in TypeScript?\nA: Interfaces support declaration merging; types excel at unions and mapped types.',
    'https://www.youtube.com/watch?v=TPACABQTHvM',
    'TypeScript Generics, JSX, React 18', 1
);

INSERT INTO LMS_LESSONS (
    LESSON_ID, MODULE_ID, COURSE_ID, TITLE, LESSON_ORDER, DURATION_MIN, XP_REWARD,
    DEFINITION_TXT, EXPLANATION_TXT, FEATURES_TXT, ADVANTAGES_TXT, DISADV_TXT, TYPES_TXT,
    EXAMPLES_TXT, CODE_SNIPPET, EXPECTED_OUTPUT, IMPORTANT_PTS, INTERVIEW_QS, YOUTUBE_URL, RELATED_TOPICS, IS_PUBLISHED
) VALUES (
    12, 12, 2, 'Custom Hooks & API Data Fetching', 1, 25, 50,
    'Custom hooks extract reusable stateful side-effect logic such as authenticated API fetching, loading, and error handling.',
    'Prefixing a function with "use" allows calling useState and useEffect cleanly across multiple dashboard widgets.',
    'AbortController cancellation, loading/error states, memoized callbacks.',
    'Eliminates duplicated fetch boilerplate across pages.',
    'Missing dependency arrays in useEffect can trigger stale closures or infinite loops.',
    'State hooks, Effect hooks, Context hooks, Ref hooks.',
    'Fetching dashboard metrics safely with cleanup.',
    'function formatXp(xp: number): string {\n  return xp >= 1000 ? `${(xp / 1000).toFixed(1)}k XP` : `${xp} XP`;\n}\nconsole.log(formatXp(2450));',
    '2.5k XP',
    '- Always handle loading and error states in UI.\n- Clean up subscriptions on unmount.',
    'Q1: Rules of Hooks?\nA: Only call hooks at the top level and only inside React functions.',
    'https://www.youtube.com/watch?v=TNhaISOUy6Q',
    'REST APIs, React Query, AbortController', 1
);

INSERT INTO LMS_LESSONS (
    LESSON_ID, MODULE_ID, COURSE_ID, TITLE, LESSON_ORDER, DURATION_MIN, XP_REWARD,
    DEFINITION_TXT, EXPLANATION_TXT, FEATURES_TXT, ADVANTAGES_TXT, DISADV_TXT, TYPES_TXT,
    EXAMPLES_TXT, CODE_SNIPPET, EXPECTED_OUTPUT, IMPORTANT_PTS, INTERVIEW_QS, YOUTUBE_URL, RELATED_TOPICS, IS_PUBLISHED
) VALUES (
    13, 13, 3, 'Oracle Tables, Sequences & Triggers', 1, 25, 45,
    'Oracle relational schemas enforce data integrity through primary keys, foreign keys, check constraints, and sequence-backed keys.',
    'In Oracle Database (especially 11g+), sequences generate unique numeric IDs atomically, paired with BEFORE INSERT triggers or RETURNING INTO clauses.',
    'ACID transactions, NUMBER/VARCHAR2/CLOB types, referential integrity, triggers.',
    'Enterprise-grade concurrency and strict schema validation.',
    'Oracle 11g limits identifier names to 30 characters.',
    'DDL (CREATE/ALTER), DML (INSERT/UPDATE), Constraints (PK/FK/UK/CK).',
    'Querying top learners ordered by XP using Oracle ROWNUM.',
    'SELECT STUDENT_CODE, FIRST_NAME, TOTAL_XP\nFROM (\n  SELECT STUDENT_CODE, FIRST_NAME, TOTAL_XP\n  FROM LMS_USERS\n  ORDER BY TOTAL_XP DESC\n)\nWHERE ROWNUM <= 5;',
    'Top 5 LMS students by XP',
    '- Always use bind variables (:id) to prevent SQL injection and improve cursor sharing.\n- Index foreign key columns.',
    'Q1: Why use bind variables in Oracle?\nA: Prevents SQL injection and allows Oracle to reuse execution plans (soft parses).',
    'https://www.youtube.com/watch?v=HXV3zeQKqGY',
    'Normalization, Indexing, Bind Variables', 1
);

INSERT INTO LMS_LESSONS (
    LESSON_ID, MODULE_ID, COURSE_ID, TITLE, LESSON_ORDER, DURATION_MIN, XP_REWARD,
    DEFINITION_TXT, EXPLANATION_TXT, FEATURES_TXT, ADVANTAGES_TXT, DISADV_TXT, TYPES_TXT,
    EXAMPLES_TXT, CODE_SNIPPET, EXPECTED_OUTPUT, IMPORTANT_PTS, INTERVIEW_QS, YOUTUBE_URL, RELATED_TOPICS, IS_PUBLISHED
) VALUES (
    14, 14, 3, 'Oracle Analytic Functions & Rankings', 1, 25, 50,
    'Analytic functions (DENSE_RANK, ROW_NUMBER, SUM OVER) compute rankings and running totals across partitions without collapsing rows.',
    'LMS leaderboards use DENSE_RANK() OVER (ORDER BY TOTAL_XP DESC) in Oracle SQL to compute exact student rankings.',
    'OVER(), PARTITION BY, DENSE_RANK(), RANK(), ROW_NUMBER().',
    'Replaces slow self-joins with a single table scan.',
    'Cannot be used directly in WHERE clauses; wrap in a subquery or CTE.',
    'Ranking functions, Window aggregates, Lead/Lag.',
    'Computing global student leaderboard ranks in Oracle SQL.',
    'SELECT FIRST_NAME, TOTAL_XP,\n       DENSE_RANK() OVER (ORDER BY TOTAL_XP DESC) AS GLOBAL_RANK\nFROM LMS_USERS\nWHERE ROLE = ''STUDENT'';',
    'Ranked list of students with ties handled cleanly',
    '- DENSE_RANK leaves no gaps on tied scores; RANK leaves gaps.',
    'Q1: Difference between ROW_NUMBER, RANK, and DENSE_RANK?\nA: ROW_NUMBER is always unique; RANK skips numbers after ties; DENSE_RANK does not skip.',
    'https://www.youtube.com/watch?v=Ww71knvhQ-s',
    'Window Functions, CTEs, Leaderboard Queries', 1
);

INSERT INTO LMS_LESSONS (
    LESSON_ID, MODULE_ID, COURSE_ID, TITLE, LESSON_ORDER, DURATION_MIN, XP_REWARD,
    DEFINITION_TXT, EXPLANATION_TXT, FEATURES_TXT, ADVANTAGES_TXT, DISADV_TXT, TYPES_TXT,
    EXAMPLES_TXT, CODE_SNIPPET, EXPECTED_OUTPUT, IMPORTANT_PTS, INTERVIEW_QS, YOUTUBE_URL, RELATED_TOPICS, IS_PUBLISHED
) VALUES (
    15, 15, 4, 'Two Pointers & Sliding Window', 1, 28, 55,
    'Two pointers and sliding window are O(n) algorithmic patterns for solving contiguous subarray and sorted pair problems.',
    'By moving left and right indices monotonically, nested O(n^2) loops collapse into linear time with O(1) extra space.',
    'Fixed window, variable shrinking window, opposite-end pointers.',
    'Optimal linear time complexity.',
    'Variable sliding windows require monotonic properties (e.g., non-negative values for sum targets).',
    'Same-direction pointers, Opposite-direction pointers.',
    'Finding max sum of a subarray of size k in Python.',
    'nums = [4, 2, 1, 7, 8, 1, 2, 8]\nk = 3\ncur = best = sum(nums[:k])\nfor i in range(k, len(nums)):\n    cur += nums[i] - nums[i - k]\n    best = max(best, cur)\nprint("Max window sum:", best)',
    'Max window sum: 16',
    '- Always verify edge cases when array length < k.',
    'Q1: When does sliding window beat prefix sums?\nA: When O(1) space is needed for contiguous window constraints.',
    'https://www.youtube.com/watch?v=jM2dhDPYMQM',
    'Big-O, Prefix Sums, Binary Search', 1
);

INSERT INTO LMS_LESSONS (
    LESSON_ID, MODULE_ID, COURSE_ID, TITLE, LESSON_ORDER, DURATION_MIN, XP_REWARD,
    DEFINITION_TXT, EXPLANATION_TXT, FEATURES_TXT, ADVANTAGES_TXT, DISADV_TXT, TYPES_TXT,
    EXAMPLES_TXT, CODE_SNIPPET, EXPECTED_OUTPUT, IMPORTANT_PTS, INTERVIEW_QS, YOUTUBE_URL, RELATED_TOPICS, IS_PUBLISHED
) VALUES (
    16, 16, 4, 'Graph Traversal: BFS & DFS', 1, 32, 65,
    'Breadth-First Search (BFS) and Depth-First Search (DFS) systematically visit all reachable vertices in a graph in O(V + E) time.',
    'BFS uses a FIFO queue to find shortest unweighted paths; DFS uses recursion or a stack for cycle detection, topological sorting, and connected components.',
    'Visited tracking set, adjacency list representation, level-order traversal.',
    'Foundation for shortest paths, dependency resolution, and social friend graphs.',
    'BFS uses more memory on wide graphs; recursive DFS can hit recursion depth limits.',
    'BFS (Queue), Recursive DFS, Iterative DFS.',
    'Traversing LMS friend connections via BFS.',
    'from collections import deque\ngraph = {"A": ["B", "C"], "B": ["D"], "C": [], "D": []}\nq, seen, order = deque(["A"]), {"A"}, []\nwhile q:\n    node = q.popleft()\n    order.append(node)\n    for nxt in graph[node]:\n        if nxt not in seen:\n            seen.add(nxt); q.append(nxt)\nprint("BFS:", order)',
    'BFS: [''A'', ''B'', ''C'', ''D'']',
    '- Mark nodes visited when enqueueing in BFS to avoid duplicates.',
    'Q1: Why use BFS for shortest path in unweighted graphs?\nA: BFS explores nodes strictly in non-decreasing distance from source.',
    'https://www.youtube.com/watch?v=pcKY4hjDrxk',
    'Dijkstra, Topological Sort, Union-Find', 1
);

-- Question Bank
INSERT INTO LMS_QUESTIONS (QUESTION_ID, COURSE_ID, MODULE_ID, TOPIC_TAG, QUESTION_TYPE, DIFFICULTY, PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, CORRECT_ANSWER, EXPLANATION, XP_VALUE)
VALUES (1, 1, 1, 'Python Basics', 'MCQ', 'EASY', 'Which component executes Python compiled bytecode (.pyc)?', NULL, '["GCC Compiler","Python Virtual Machine (PVM)","JVM","Browser Engine"]', 'Python Virtual Machine (PVM)', 'Python compiles source into bytecode executed by the PVM.', 15);

INSERT INTO LMS_QUESTIONS (QUESTION_ID, COURSE_ID, MODULE_ID, TOPIC_TAG, QUESTION_TYPE, DIFFICULTY, PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, CORRECT_ANSWER, EXPLANATION, XP_VALUE)
VALUES (2, 1, 2, 'Data Types', 'TRUE_FALSE', 'EASY', 'In Python, strings are mutable and can be modified in place by index assignment.', NULL, '["True","False"]', 'False', 'Python strings are immutable; modifying creates a new string object.', 15);

INSERT INTO LMS_QUESTIONS (QUESTION_ID, COURSE_ID, MODULE_ID, TOPIC_TAG, QUESTION_TYPE, DIFFICULTY, PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, CORRECT_ANSWER, EXPLANATION, XP_VALUE)
VALUES (3, 1, 3, 'Operators', 'PREDICT_OUTPUT', 'EASY', 'What is the output of the following Python snippet?', 'print(7 // 2, 2 ** 3)', '["3.5 6","3 8","3 6","4 8"]', '3 8', '// is floor division (3) and ** is exponentiation (8).', 20);

INSERT INTO LMS_QUESTIONS (QUESTION_ID, COURSE_ID, MODULE_ID, TOPIC_TAG, QUESTION_TYPE, DIFFICULTY, PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, CORRECT_ANSWER, EXPLANATION, XP_VALUE)
VALUES (4, 1, 6, 'Functions', 'FIND_ERROR', 'MEDIUM', 'Identify the subtle bug in this Python function:', 'def add_item(item, bucket=[]):\n    bucket.append(item)\n    return bucket', '["SyntaxError on def","Mutable default argument shared across calls","Missing type hint","append returns None"]', 'Mutable default argument shared across calls', 'Default list [] is evaluated once at function definition, persisting across calls.', 25);

INSERT INTO LMS_QUESTIONS (QUESTION_ID, COURSE_ID, MODULE_ID, TOPIC_TAG, QUESTION_TYPE, DIFFICULTY, PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, CORRECT_ANSWER, EXPLANATION, XP_VALUE)
VALUES (5, 1, 7, 'Data Structures', 'MCQ', 'MEDIUM', 'What is the average time complexity of checking membership (x in my_set) in a Python set?', NULL, '["O(1)","O(log n)","O(n)","O(n log n)"]', 'O(1)', 'Python sets use hash tables offering O(1) average lookup.', 20);

INSERT INTO LMS_QUESTIONS (QUESTION_ID, COURSE_ID, MODULE_ID, TOPIC_TAG, QUESTION_TYPE, DIFFICULTY, PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, CORRECT_ANSWER, EXPLANATION, XP_VALUE)
VALUES (6, 1, 5, 'Loops', 'PREDICT_OUTPUT', 'MEDIUM', 'Predict the exact output:', 'for i in range(3):\n    if i == 5:\n        break\nelse:\n    print("Done")', '["Nothing printed","Done","Error","0 1 2"]', 'Done', 'The else block executes because the loop completes without hitting break.', 25);

INSERT INTO LMS_QUESTIONS (QUESTION_ID, COURSE_ID, MODULE_ID, TOPIC_TAG, QUESTION_TYPE, DIFFICULTY, PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, CORRECT_ANSWER, EXPLANATION, XP_VALUE)
VALUES (7, 1, 10, 'Advanced Python', 'CODING', 'HARD', 'Write a Python snippet that prints the sum of squares of even numbers from [1, 2, 3, 4, 5, 6]. Expected output: 56', 'nums = [1, 2, 3, 4, 5, 6]\n# print sum of squares of even numbers', NULL, '56', '2^2 + 4^2 + 6^2 = 4 + 16 + 36 = 56.', 40);

INSERT INTO LMS_QUESTIONS (QUESTION_ID, COURSE_ID, MODULE_ID, TOPIC_TAG, QUESTION_TYPE, DIFFICULTY, PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, CORRECT_ANSWER, EXPLANATION, XP_VALUE)
VALUES (8, 1, 8, 'OOP', 'MCQ', 'HARD', 'Which algorithm does Python use for Method Resolution Order (MRO) in multiple inheritance?', NULL, '["Depth-First Left-to-Right","Breadth-First","C3 Linearization","Topological Random"]', 'C3 Linearization', 'Python 3 uses C3 linearization to guarantee monotonic inheritance order.', 30);

INSERT INTO LMS_QUESTIONS (QUESTION_ID, COURSE_ID, MODULE_ID, TOPIC_TAG, QUESTION_TYPE, DIFFICULTY, PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, CORRECT_ANSWER, EXPLANATION, XP_VALUE)
VALUES (9, 2, 11, 'TypeScript', 'MCQ', 'EASY', 'Why should we avoid using "any" in TypeScript React props?', NULL, '["It crashes browsers","It disables static type checking","It slows CSS rendering","It blocks JSX"]', 'It disables static type checking', 'Using any bypasses TypeScript compile-time safety.', 15);

INSERT INTO LMS_QUESTIONS (QUESTION_ID, COURSE_ID, MODULE_ID, TOPIC_TAG, QUESTION_TYPE, DIFFICULTY, PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, CORRECT_ANSWER, EXPLANATION, XP_VALUE)
VALUES (10, 2, 12, 'Hooks', 'TRUE_FALSE', 'MEDIUM', 'React Hooks can be safely called inside conditional if-blocks as long as the condition is boolean.', NULL, '["True","False"]', 'False', 'Hooks must always be called unconditionally at the top level of a component or custom hook.', 20);

INSERT INTO LMS_QUESTIONS (QUESTION_ID, COURSE_ID, MODULE_ID, TOPIC_TAG, QUESTION_TYPE, DIFFICULTY, PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, CORRECT_ANSWER, EXPLANATION, XP_VALUE)
VALUES (11, 3, 13, 'Oracle SQL', 'MCQ', 'EASY', 'In Oracle 11g, what is the maximum allowed length for table and column identifiers?', NULL, '["16 characters","30 characters","64 characters","128 characters"]', '30 characters', 'Oracle 11g enforces a 30-byte/character identifier limit (raised to 128 in 12.2).', 15);

INSERT INTO LMS_QUESTIONS (QUESTION_ID, COURSE_ID, MODULE_ID, TOPIC_TAG, QUESTION_TYPE, DIFFICULTY, PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, CORRECT_ANSWER, EXPLANATION, XP_VALUE)
VALUES (12, 3, 14, 'Analytic Functions', 'MCQ', 'MEDIUM', 'Which Oracle ranking function assigns consecutive ranks with NO gaps when two rows tie?', NULL, '["ROW_NUMBER()","RANK()","DENSE_RANK()","NTILE()"]', 'DENSE_RANK()', 'DENSE_RANK assigns identical ranks to ties without skipping the next rank number.', 25);

INSERT INTO LMS_QUESTIONS (QUESTION_ID, COURSE_ID, MODULE_ID, TOPIC_TAG, QUESTION_TYPE, DIFFICULTY, PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, CORRECT_ANSWER, EXPLANATION, XP_VALUE)
VALUES (13, 4, 15, 'Sliding Window', 'MCQ', 'MEDIUM', 'What time complexity does the sliding window technique achieve for fixed-size subarray max sum?', NULL, '["O(1)","O(log n)","O(n)","O(n^2)"]', 'O(n)', 'Each element enters and leaves the window once in O(n) total time.', 25);

INSERT INTO LMS_QUESTIONS (QUESTION_ID, COURSE_ID, MODULE_ID, TOPIC_TAG, QUESTION_TYPE, DIFFICULTY, PROMPT_TEXT, CODE_SNIPPET, OPTIONS_JSON, CORRECT_ANSWER, EXPLANATION, XP_VALUE)
VALUES (14, 4, 16, 'Graphs', 'MCQ', 'HARD', 'Which data structure does Breadth-First Search (BFS) use to explore levels?', NULL, '["LIFO Stack","FIFO Queue","Min Heap","Union-Find"]', 'FIFO Queue', 'BFS uses a FIFO queue to process nodes in level order.', 30);

-- Assignments
INSERT INTO LMS_ASSIGNMENTS (ASSIGNMENT_ID, COURSE_ID, MODULE_ID, TITLE, DESCRIPTION, DIFFICULTY, XP_REWARD, DUE_DATE)
VALUES (1, 1, 4, 'Student Grade & Streak Calculator', 'Write a Python script that accepts XP and quiz percentage and outputs the student tier and streak bonus.', 'EASY', 80, TRUNC(SYSDATE) + 7);

INSERT INTO LMS_ASSIGNMENTS (ASSIGNMENT_ID, COURSE_ID, MODULE_ID, TITLE, DESCRIPTION, DIFFICULTY, XP_REWARD, DUE_DATE)
VALUES (2, 1, 8, 'OOP Library Book Tracker', 'Design a Book and Library class hierarchy with borrow/return methods and availability checks.', 'MEDIUM', 120, TRUNC(SYSDATE) + 10);

INSERT INTO LMS_ASSIGNMENTS (ASSIGNMENT_ID, COURSE_ID, MODULE_ID, TITLE, DESCRIPTION, DIFFICULTY, XP_REWARD, DUE_DATE)
VALUES (3, 2, 12, 'Responsive Course Filter Component', 'Build a typed React filter bar supporting category, difficulty, and search query filtering.', 'MEDIUM', 110, TRUNC(SYSDATE) + 12);

INSERT INTO LMS_ASSIGNMENTS (ASSIGNMENT_ID, COURSE_ID, MODULE_ID, TITLE, DESCRIPTION, DIFFICULTY, XP_REWARD, DUE_DATE)
VALUES (4, 3, 14, 'Oracle Leaderboard Analytic Query', 'Write an Oracle SQL query returning top 10 students ranked by XP with streak and tie handling.', 'HARD', 150, TRUNC(SYSDATE) + 14);

-- Achievements
INSERT INTO LMS_ACHIEVEMENTS (ACHIEVEMENT_ID, CODE, TITLE, DESCRIPTION, BADGE_ICON, BADGE_COLOR, XP_BONUS, CRITERIA_TYPE, CRITERIA_VALUE)
VALUES (1, 'FIRST_STEP', 'First Step', 'Complete your very first lesson on LMS.', 'Sparkles', '#2563EB', 50, 'LESSONS_COMPLETED', 1);

INSERT INTO LMS_ACHIEVEMENTS (ACHIEVEMENT_ID, CODE, TITLE, DESCRIPTION, BADGE_ICON, BADGE_COLOR, XP_BONUS, CRITERIA_TYPE, CRITERIA_VALUE)
VALUES (2, 'STREAK_7', '7-Day Flame', 'Maintain a verified 7-day learning streak.', 'Flame', '#F59E0B', 150, 'STREAK_DAYS', 7);

INSERT INTO LMS_ACHIEVEMENTS (ACHIEVEMENT_ID, CODE, TITLE, DESCRIPTION, BADGE_ICON, BADGE_COLOR, XP_BONUS, CRITERIA_TYPE, CRITERIA_VALUE)
VALUES (3, 'XP_1000', 'XP Millennium', 'Earn 1,000 total XP across courses and challenges.', 'Zap', '#16A34A', 100, 'TOTAL_XP', 1000);

INSERT INTO LMS_ACHIEVEMENTS (ACHIEVEMENT_ID, CODE, TITLE, DESCRIPTION, BADGE_ICON, BADGE_COLOR, XP_BONUS, CRITERIA_TYPE, CRITERIA_VALUE)
VALUES (4, 'QUIZ_SHARP', 'Sharp Mind', 'Score 80% or higher on a randomized course test.', 'Target', '#38BDF8', 100, 'TEST_SCORE_80', 1);

INSERT INTO LMS_ACHIEVEMENTS (ACHIEVEMENT_ID, CODE, TITLE, DESCRIPTION, BADGE_ICON, BADGE_COLOR, XP_BONUS, CRITERIA_TYPE, CRITERIA_VALUE)
VALUES (5, 'COURSE_FINISHER', 'Graduate', 'Complete 100% of any LMS course and earn a certificate.', 'Award', '#F59E0B', 300, 'COURSES_COMPLETED', 1);

INSERT INTO LMS_ACHIEVEMENTS (ACHIEVEMENT_ID, CODE, TITLE, DESCRIPTION, BADGE_ICON, BADGE_COLOR, XP_BONUS, CRITERIA_TYPE, CRITERIA_VALUE)
VALUES (6, 'COMPETITOR', 'Arena Challenger', 'Submit a verified entry in any LMS coding competition.', 'Trophy', '#DC2626', 120, 'COMPETITIONS_JOINED', 1);

-- Today's Daily Challenge
INSERT INTO LMS_DAILY_CHALLENGES (CHALLENGE_ID, CHALLENGE_DATE, TITLE, DESCRIPTION, LANGUAGE, DIFFICULTY, TIME_LIMIT_MIN, XP_REWARD, STARTER_CODE, EXPECTED_OUTPUT, HINT_TEXT)
VALUES (
    1, TRUNC(SYSDATE), 'Sum of Unique Even Squares',
    'Given the list nums = [2, 4, 2, 5, 6, 4, 7], compute and print the sum of squares of unique even numbers.',
    'python', 'MEDIUM', 15, 100,
    'nums = [2, 4, 2, 5, 6, 4, 7]\n# Write your solution below and print the integer result\n',
    '56',
    'Convert to a set first so duplicates (2 and 4) are counted only once: 2^2 + 4^2 + 6^2 = 56.'
);

-- Competitions
INSERT INTO LMS_COMPETITIONS (COMPETITION_ID, COURSE_ID, TITLE, COMP_TYPE, DIFFICULTY, DESCRIPTION, TIME_LIMIT_MIN, XP_REWARD, QUESTIONS_JSON, STARTS_AT, ENDS_AT, IS_ACTIVE)
VALUES (
    1, 1, 'LMS Python Speed Sprint', 'QUIZ', 'MEDIUM',
    'Race against peers on core Python internals, data structures, and output prediction.',
    20, 300,
    '[{"id":1,"prompt":"What does bool(\"\") evaluate to in Python?","options":["True","False","None","Error"],"answer":"False"},{"id":2,"prompt":"Output of print([1,2,3][::-1])?","options":["[1,2,3]","[3, 2, 1]","[3]","Error"],"answer":"[3, 2, 1]"},{"id":3,"prompt":"Which data structure gives O(1) average key lookup?","options":["list","tuple","dict","deque"],"answer":"dict"},{"id":4,"prompt":"What keyword creates a generator function?","options":["return","yield","async","gen"],"answer":"yield"}]',
    CURRENT_TIMESTAMP - INTERVAL '2' DAY, CURRENT_TIMESTAMP + INTERVAL '30' DAY, 1
);

INSERT INTO LMS_COMPETITIONS (COMPETITION_ID, COURSE_ID, TITLE, COMP_TYPE, DIFFICULTY, DESCRIPTION, TIME_LIMIT_MIN, XP_REWARD, QUESTIONS_JSON, STARTS_AT, ENDS_AT, IS_ACTIVE)
VALUES (
    2, 3, 'Oracle SQL Query Arena', 'OUTPUT_PREDICTION', 'HARD',
    'Test your mastery of Oracle SQL analytic functions, joins, and 11g constraints.',
    25, 400,
    '[{"id":1,"prompt":"Which function skips rank numbers after a tie?","options":["DENSE_RANK()","RANK()","ROW_NUMBER()","LAG()"],"answer":"RANK()"},{"id":2,"prompt":"Which pseudo-column limits rows in Oracle 11g?","options":["LIMIT","TOP","ROWNUM","OFFSET"],"answer":"ROWNUM"},{"id":3,"prompt":"Which clause filters aggregated groups?","options":["WHERE","HAVING","GROUP BY","ORDER BY"],"answer":"HAVING"}]',
    CURRENT_TIMESTAMP - INTERVAL '1' DAY, CURRENT_TIMESTAMP + INTERVAL '45' DAY, 1
);

-- Public Announcements
INSERT INTO LMS_ANNOUNCEMENTS (ANNOUNCEMENT_ID, TITLE, CONTENT, CATEGORY, IS_PUBLIC)
VALUES (1, 'Welcome to LMS – Learning Management System', 'Every course, coding lab, randomized assessment, and verified PDF certificate on LMS is permanently free for students worldwide.', 'PLATFORM', 1);

INSERT INTO LMS_ANNOUNCEMENTS (ANNOUNCEMENT_ID, TITLE, CONTENT, CATEGORY, IS_PUBLIC)
VALUES (2, 'Python Speed Sprint Competition Now Live!', 'Join the monthly Python Speed Sprint in the Competitions tab to earn up to 300 bonus XP and climb the global leaderboard.', 'COMPETITION', 1);

INSERT INTO LMS_ANNOUNCEMENTS (ANNOUNCEMENT_ID, TITLE, CONTENT, CATEGORY, IS_PUBLIC)
VALUES (3, 'New Oracle SQL & Database Architecture Track', 'Master relational modeling, Oracle 11g+ sequences, triggers, and analytic window functions with hands-on assessments.', 'COURSE', 1);

COMMIT;
