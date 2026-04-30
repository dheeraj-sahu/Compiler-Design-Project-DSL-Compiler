# CPGen - Quick Reference & Getting Started

##  Installation & Setup

```bash
cd CompilerProject
# No dependencies needed! Everything is pure Python
```

## 📖 5-Minute Quick Start

### Example 1: Simple Array Problem

Create `myprogram.cp`:
```
problem "Sum Queries"

constraints:
    n <= 200000
    q <= 200000

input:
    array a [n] of int

operations:
    range_query
    point_update

output:
    per_query long
```

Compile:
```bash
python compiler.py myprogram.cp -o solution.cpp
```

Output: `solution.cpp` with BIT data structure (~78 lines, ready to submit!)

---

### Example 2: Tree Problem with Visualization

```bash
# Show problem structure
python compiler.py examples/tree_path_sum.cp --ast

# Compile with verbose explanation
python compiler.py examples/tree_path_sum.cp -o solution.cpp -v

# Compile C++ (requires g++)
python compiler.py examples/tree_path_sum.cp --compile
```

---

##  CLI Commands

```bash
# Basic compilation
python compiler.py program.cp -o output.cpp

# With verbose output (shows algorithm selection reasoning)
python compiler.py program.cp -o output.cpp -v

# Show AST structure
python compiler.py program.cp --ast

# Compile generated C++ code
python compiler.py program.cp --compile

# Compile and run (with test data)
python compiler.py program.cp --run < input.txt
```

---

##  DSL Language Basics

### Structure
```
problem "Problem Name"

constraints:
    n <= 100000
    q <= 1000000

input:
    [declarations]

operations:
    [operations]

output:
    [output spec]
```

### Input Declarations
```
# Array
array a [n] of int           # int, long, float, bool, char

# Tree
tree T of n nodes            # unweighted by default
tree T of n nodes weighted   # weighted edges

# Graph
graph G of n nodes, m edges
graph G of n nodes, m edges weighted directed

# Grid
grid maze [n] [m] of char    # default is char

# Scalar
int start_node
long total
```

### Operations
```
# Tree operations
lca path_sum path_min path_max point_update

# Array operations  
range_query range_update point_update

# Graph operations
shortest_path mst scc topo_sort

# Grid operations
bfs dfs
```

### Output
```
per_query int           # output per query (typical)
per_query long          # large numbers
single int              # single answer at end
```

---

## 🔧 Common Problems & Solutions

### Problem: Tree Path Queries with Updates

```
problem "Tree Path Sum"

constraints:
    n <= 100000
    q <= 100000

input:
    tree T of n nodes weighted
    array a [n] of long

operations:
    path_sum
    point_update

output:
    per_query long
```

**Generated**: HLD + BIT (O(log² n) per query)

---

### Problem: Range Queries with Updates

```
problem "Range Sum"

constraints:
    n <= 500000
    q <= 500000

input:
    array a [n] of int

operations:
    range_query
    range_update

output:
    per_query long
```

**Generated**: Lazy Segment Tree (O(log n) per query)

---

### Problem: LCA on Large Tree

```
problem "LCA"

constraints:
    n <= 100000
    q <= 1000000

input:
    tree T of n nodes

operations:
    lca

output:
    per_query int
```

**Generated**: Binary Lifting (O(log n) per query) + fast I/O

---

### Problem: Shortest Paths

```
problem "Shortest Path"

constraints:
    n <= 5000
    q <= 100000

input:
    graph G of n nodes, m edges weighted

operations:
    shortest_path

output:
    per_query long
```

**Generated**: Dijkstra's algorithm

---

##  Testing

Run test suite:
```bash
python test_compiler.py
```

Expected output:
```
Ran 16 tests in 0.005s
OK
```

Test specific stage:
```bash
python test_compiler.py TestLexer                 # Lexer tests
python test_compiler.py TestParser                # Parser tests
python test_compiler.py TestSemantic              # Semantic analysis
python test_compiler.py TestDecisionEngine        # Algorithm selection
python test_compiler.py TestCodeGenerator         # Code generation
python test_compiler.py TestCompilerPipeline      # End-to-end
```

---

##  Decision Rules Reference

### I/O Strategy Decision

| Query Count | Strategy |
|---|---|
| q ≤ 100k | Standard cin/cout (sync_off) |
| 100k < q ≤ 500k | Fast custom readInt() |
| q > 500k | Ultra-fast char buffer |

### Data Structure Selection

| Problem | Decision |
|---------|----------|
| tree + path_sum + update | HLD + BIT |
| tree + path_sum | HLD |
| tree + lca (q > 500k) | Binary Lifting + ultra-fast I/O |
| tree + lca | Binary Lifting |
| array + range_update + query | Lazy Segment Tree |
| array + range_query + update | BIT |
| array + range_query | Sparse Table |
| graph + shortest_path | Dijkstra |
| graph + mst | Kruskal's (DSU) |
| graph + scc | Kosaraju's |
| graph + topo_sort | Kahn's algorithm |
| grid + bfs/dfs | BFS/DFS with dx/dy |

---

## 🎓 Understanding Decision Output

When you run with `-v` (verbose), you see:

```
[CPGen] Phase 4: Decision Engine (Algorithm Selection)...
  Selected data structures and algorithms:
    • q=1,000,000: using ultra-fast manual char-buffer I/O
    • Tree 'T' detected (weighted=False)
    • LCA only (no path ops): binary lifting O(n log n) prep, O(log n) query
```

This tells you:
1. **I/O Strategy**: Why fast I/O is chosen based on query count
2. **Data Structure**: Why specific algorithm (BIT, HLD, etc.) selected
3. **Complexity**: Expected time complexity per operation

---

## 🔍 Constraint Magnitude Classes

Constraints are auto-classified:

| Range | Class | Implications |
|-------|-------|--------------|
| ≤ 1,000 | small | Simple O(n²) algorithms OK |
| ≤ 100,000 | medium | O(n log n) algorithms good |
| ≤ 1,000,000 | large | O(n log n) + fast I/O needed |
| > 1,000,000 | huge | Advanced optimization required |

---

## 📝 Example: Creating a Custom Problem

### Step 1: Write DSL

`my_problem.cp`:
```
problem "Custom Competitive Problem"

constraints:
    n <= 1000000
    q <= 500000

input:
    tree T of n nodes
    array vals [n] of long

operations:
    lca
    path_sum

output:
    per_query long
```

### Step 2: Compile

```bash
python compiler.py my_problem.cp -o solution.cpp -v
```

### Step 3: Review Generated Code

```bash
cat solution.cpp | head -50
```

### Step 4: Test (if you have sample input)

```bash
python compiler.py my_problem.cp --compile
./my_problem_exec < sample_input.txt > output.txt
```

---

## 🐛 Troubleshooting

### Error: "Operation 'lca' requires a tree"
**Problem**: You used `lca` but declared only arrays
**Fix**: Add `tree T of n nodes` to input block

### Error: "Array 'a' uses size 'n' but no constraint"
**Warning**: Your constraint `n` doesn't have an upper bound
**Fix**: Add `constraints: n <= 100000`

### Generated code won't compile
**Problem**: G++ compatibility issue
**Fix**: Ensure you have G++ 9+ with C++17 support

### Code compiles but wrong output
**Check**: 
- Are your constraints accurate?
- Does your problem need multiple test cases? (specify `q`)
- Are you 0-indexing or 1-indexing your arrays?

---

## 💡 Tips & Tricks

### Tip 1: Use Realistic Constraints
```
# Wrong: constraints way too loose
constraints:
    n <= 1000000000

# Right: realistic based on problem
constraints:
    n <= 100000
```

The compiler uses these to make decisions!

### Tip 2: Declare All Operations
```
# Good: explicit about all operations
operations:
    path_sum
    point_update

# Risky: forgot an operation?
operations:
    path_sum
```

### Tip 3: Use Appropriate Types
```
# Wrong: everything as int (overflow!)
input:
    array a [n] of int

# Right: use long for sums
input:
    array a [n] of long
```

### Tip 4: Check Generated Code First
Always review the generated `.cpp` before submitting:
- Does the `main()` match your expected I/O?
- Are data structures initialized correctly?
- Is the query loop correct?

---

## 📚 Full Documentation

- **README.md** — Complete user guide with architecture
- **GRAMMAR.md** — Formal language specification
- **PROJECT_SUMMARY.md** — Technical implementation details

---

##  Next Steps

1. **Try the examples**:
   ```bash
   python compiler.py examples/tree_lca.cp -o test1.cpp
   python compiler.py examples/array_bit.cp -o test2.cpp
   python compiler.py examples/graph_mst.cp -o test3.cpp
   ```

2. **Write your own DSL**:
   - Identify your problem type (tree/array/graph/grid)
   - List the constraints
   - Declare operations
   - Run compiler!

3. **Run tests**:
   ```bash
   python test_compiler.py
   ```

4. **Read more**:
   - `README.md` for full documentation
   - `GRAMMAR.md` for formal specification
   - Generated .cpp files to understand templates

---

##  Success Indicators

You'll know CPGen is working when:
 Compilation shows "Successfully compiled!"
 Tests pass (16/16)
 Generated .cpp files compile with g++
 AST visualization shows your problem structure
 Verbose output explains algorithm selection

---

##  Support

For issues:
1. Check examples in `examples/` directory
2. Run with `-v` (verbose) for detailed output
3. Check error message for hints on what's wrong
4. Review `GRAMMAR.md` for syntax rules
5. Look at `test_compiler.py` for usage examples

---

**Happy competitive programming!** 

The compiler is ready to use. Start with an example, then write your own DSL programs!
