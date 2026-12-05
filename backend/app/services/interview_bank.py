from app.schemas.interview import InterviewQuestion

def _q(qid, question, category, aspects):
    return InterviewQuestion(id=qid, question=question, category=category, key_aspects=aspects)


QUESTION_BANK = {
    "technical": [
        _q(1, "Explain the difference between a process and a thread, and how concurrency is managed in your primary language.", "OS", ["memory space", "threads share memory", "mutex", "gil"]),
        _q(2, "How would you design a relational schema for orders and products in an e-commerce store?", "Database", ["normalization", "primary key", "foreign key", "indexes"]),
        _q(3, "Describe how hash maps work and how collisions are resolved.", "DSA", ["hash function", "chaining", "open addressing", "amortized"]),
        _q(4, "What is the difference between TCP and UDP, and when would you choose each?", "Networking", ["reliability", "handshake", "latency", "packets"]),
        _q(5, "Explain REST status codes 400, 401, 403, 404, and 500 with an API example.", "Backend", ["client error", "auth", "forbidden", "not found"]),
        _q(6, "How do you prevent SQL injection in application code?", "Security", ["parameterized", "prepared statement", "orm", "sanitize"]),
        _q(7, "Walk through time and space complexity of merge sort versus quicksort.", "Algorithms", ["n log n", "worst case", "in place", "stable"]),
        _q(8, "What happens when you type a URL into a browser and press enter?", "Systems", ["dns", "tcp", "tls", "http", "render"]),
    ],
    "behavioral": [
        _q(101, "Tell me about a challenging technical project. What was your role and how did you resolve blockers?", "STAR", ["situation", "task", "action", "result"]),
        _q(102, "Describe a time you had to learn a new technology under a deadline.", "Adaptability", ["deadline", "documentation", "outcome"]),
        _q(103, "Give an example of receiving critical feedback and what you changed.", "Growth", ["feedback", "change", "result"]),
        _q(104, "Describe a disagreement with a teammate and how you reached a decision.", "Collaboration", ["conflict", "listen", "compromise"]),
        _q(105, "When did you miss a deadline, and what would you do differently?", "Accountability", ["missed", "root cause", "process"]),
    ],
    "hr": [
        _q(501, "Why this role, and what do you want to learn in the next 2-3 years?", "Career", ["role", "learning", "impact"]),
        _q(502, "Walk me through your resume as if I have 90 seconds.", "Resume", ["education", "projects", "skills"]),
        _q(503, "What are your salary or internship expectations at this stage?", "Compensation", ["research", "flexibility", "learning"]),
        _q(504, "Do you prefer internships, full-time, or higher studies, and why?", "Goals", ["timeline", "reason", "plan"]),
        _q(505, "Tell me about a strength and a genuine weakness you are working on.", "Self-awareness", ["strength", "weakness", "action"]),
    ],
    "sql": [
        _q(201, "When do you use INNER JOIN versus LEFT JOIN, and how do NULLs affect COUNT()?", "SQL", ["inner join", "left join", "null", "count"]),
        _q(202, "How would you use ROW_NUMBER() to remove duplicates?", "Windows", ["partition by", "order by", "row_number"]),
        _q(203, "Explain primary keys, foreign keys, and why indexes help SELECT but can slow writes.", "DBMS", ["index", "write", "lookup"]),
        _q(204, "Write the idea of a query that returns the second highest salary.", "Query", ["distinct", "order", "limit", "subquery"]),
        _q(205, "What is a transaction, and what do ACID properties mean?", "Transactions", ["atomicity", "consistency", "isolation", "durability"]),
    ],
    "programming": [
        _q(301, "How would you detect a cycle in a linked list with O(1) extra memory?", "Algorithms", ["floyd", "slow", "fast"]),
        _q(302, "Explain garbage collection in Python or the JVM.", "Memory", ["reference counting", "mark and sweep", "gc"]),
        _q(303, "Compare arrays, linked lists, and hash tables for lookup and insert.", "Collections", ["index", "pointer", "average o(1)"]),
        _q(304, "How does recursion differ from iteration, and when does a stack overflow happen?", "Recursion", ["call stack", "base case", "overflow"]),
        _q(305, "What is OOP encapsulation, and how do you apply it in Java or Python?", "OOP", ["private", "interface", "invariant"]),
    ],
    "java": [
        _q(601, "What is the difference between JDK, JRE, and JVM?", "Java", ["compiler", "runtime", "bytecode"]),
        _q(602, "Explain checked versus unchecked exceptions with an example.", "Java", ["compile time", "runtime", "try catch"]),
        _q(603, "How does HashMap handle collisions in Java?", "Java", ["bucket", "equals", "hashcode"]),
        _q(604, "What is the difference between ArrayList and LinkedList?", "Java", ["array", "node", "random access"]),
        _q(605, "How would you make a class immutable in Java?", "Java", ["final", "no setters", "copy"]),
    ],
    "python": [
        _q(701, "What are Python lists versus tuples, and when is each appropriate?", "Python", ["mutable", "immutable", "hashable"]),
        _q(702, "Explain the GIL and what it means for CPU-bound threads.", "Python", ["gil", "thread", "process"]),
        _q(703, "How do list comprehensions differ from generator expressions?", "Python", ["memory", "lazy", "iterator"]),
        _q(704, "What is a virtual environment and why should you use one?", "Python", ["venv", "dependencies", "isolation"]),
        _q(705, "How does exception handling with try/except/finally work?", "Python", ["except", "finally", "raise"]),
    ],
    "dsa": [
        _q(801, "Explain BFS versus DFS and a problem that fits each.", "Graphs", ["queue", "stack", "shortest"]),
        _q(802, "How does a heap support priority queues?", "Heaps", ["sift", "log n", "priority"]),
        _q(803, "What is dynamic programming, and how do you identify overlapping subproblems?", "DP", ["memo", "tabulation", "optimal"]),
        _q(804, "Describe time complexity of binary search and its requirement.", "Search", ["sorted", "log n", "mid"]),
        _q(805, "How would you detect if a binary tree is height-balanced?", "Trees", ["height", "dfs", "balanced"]),
    ],
    "ml": [
        _q(901, "Explain train/validation/test splits and why leakage is a problem.", "ML", ["split", "leakage", "generalize"]),
        _q(902, "Compare precision, recall, and when you would optimize each.", "Metrics", ["precision", "recall", "false positive"]),
        _q(903, "What is overfitting, and name two ways to reduce it?", "ML", ["overfit", "regularization", "dropout"]),
        _q(904, "How does a decision tree choose a split?", "ML", ["gini", "entropy", "information gain"]),
        _q(905, "What is the difference between supervised and unsupervised learning?", "ML", ["label", "cluster", "regression"]),
    ],
    "project": [
        _q(401, "Explain the architecture of your most recent project and one tradeoff you made.", "Architecture", ["frontend", "backend", "tradeoff"]),
        _q(402, "How did you test the riskiest part of that project?", "Quality", ["test", "edge case", "bug"]),
        _q(403, "If usage grew 10x, which component would fail first?", "Scale", ["bottleneck", "database", "cache"]),
        _q(404, "How did you store secrets and configuration?", "Security", ["env", "gitignore", "secret"]),
        _q(405, "Walk through your Git workflow for that project.", "Process", ["commit", "branch", "readme"]),
    ],
    "resume": [
        _q(1001, "Pick one project on your resume and defend why a recruiter should care.", "Resume", ["impact", "metric", "role"]),
        _q(1002, "Which skill on your resume is weakest, and how are you closing the gap?", "Resume", ["gap", "practice", "evidence"]),
        _q(1003, "Describe an internship or academic project in STAR format.", "Resume", ["situation", "action", "result"]),
        _q(1004, "What would you remove from your resume if you had to cut 30%?", "Resume", ["priority", "signal", "clutter"]),
    ],
}

TYPE_ALIASES = {
    "technical": "technical",
    "behavioral": "behavioral",
    "hr": "hr",
    "sql": "sql",
    "dbms": "sql",
    "programming": "programming",
    "java": "java",
    "python": "python",
    "dsa": "dsa",
    "data structures and algorithms": "dsa",
    "ml": "ml",
    "data science": "ml",
    "machine learning": "ml",
    "project": "project",
    "project-based": "project",
    "resume": "resume",
    "resume-based": "resume",
}


def normalize_type(interview_type: str) -> str:
    key = (interview_type or "technical").strip().lower()
    return TYPE_ALIASES.get(key, "technical")
