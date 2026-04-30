# CPGen: Competitive Programming DSL Compiler

**A constraint-aware compiler that auto-generates optimized C++ boilerplate for competitive programming.**

## Overview

CPGen is a Domain-Specific Language (DSL) compiler designed to eliminate boilerplate code in competitive programming. You describe your problem's constraints and operations declaratively (e.g., "n ≤ 1e5, queries ≤ 1e6, tree path_sum + point_update"), and CPGen automatically:

1. **Selects optimal algorithms** — HLD for tree paths, BIT for range queries, Dijkstra for shortest paths, etc.
2. **Generates fast I/O** — Custom char-buffer I/O for high query counts
3. **Emits production-ready C++** — Fully functional code that compiles and runs immediately

### Key Features

 **Constraint-Aware Algorithm Selection** — Decision engine applies 20+ rules based on problem parameters  
 **Full Pipeline** — Lexer → Parser → Semantic Analysis → Decision Engine → Code Generator  
 **Multiple Data Structures** — HLD, BIT, Segment Trees, Binary Lifting, Dijkstra, Kosaraju, MST, DSU, etc.  
 **AST Visualization** — Render problem structure with Graphviz  
 **Error Reporting** — Clear diagnostics with line numbers  
 **Test Suite** — 20+ unit tests covering all stages  

---

## Quick Start

### Installation

```bash
# Clone or download the project
cd CompilerProject

# No external dependencies for the compiler itself!
# (Optional: graphviz for AST visualization, g++ for testing generated code)
```

### Usage

```bash
# Compile a .cp DSL file to C++
python3 compiler.py program.cp -o program.cpp

# Show AST visualization
python3 compiler.py program.cp --ast

# Compile and test the generated C++
python3 compiler.py program.cp --compile

# Verbose output during compilation
python3 compiler.py program.cp -v
```

### Example: Tree Path Sum Queries

**Input DSL** (`tree_path_sum.cp`):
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

**Generated C++** (250+ lines of optimized boilerplate):
```cpp
#pragma GCC optimize("O2,unroll-loops")
#pragma GCC target("avx2")
#include <bits/stdc++.h>
using namespace std;

// ── Binary Indexed Tree (Fenwick) ──
struct BIT { ... };

// ── Heavy-Light Decomposition ──
struct HLD { ... };

int main() {
    ios_base::sync_with_stdio(false);
    int n, q;
    readInt(); readInt();
    
    // Build tree + HLD + BIT
    HLD hld(n);
    for (int i = 0; i < n-1; i++) {
        int u = readInt()-1, v = readInt()-1, w = readInt();
        hld.add_edge(u, v, w);
    }
    hld.build(0);
    
    // Query loop
    for (int i = 0; i < q; i++) {
        int type = readInt();
        if (type == 1) {
            int u = readInt()-1, val = readInt();
            hld.update(u, val);
        } else {
            int u = readInt()-1, v = readInt()-1;
            ll ans = hld.query_path(u, v);
            cout << ans << '\n';
        }
    }
    return 0;
}
```

---

## Language Specification

### Grammar (EBNF)

```ebnf
program     ::= 'problem' STRING block+

block       ::= constraints_block
              | input_block
              | operations_block
              | output_block

constraints_block ::= 'constraints' ':' INDENT constraint+ DEDENT
constraint        ::= IDENT ('<=' | '>=' | '=') NUMBER

input_block ::= 'input' ':' INDENT input_decl+ DEDENT
input_decl  ::= array_decl | tree_decl | graph_decl | grid_decl | scalar_decl

array_decl   ::= 'array' IDENT '[' IDENT ']' 'of' TYPE
tree_decl    ::= 'tree' IDENT 'of' IDENT 'nodes' modifier*
graph_decl   ::= 'graph' IDENT 'of' IDENT 'nodes' (',' IDENT 'edges')? modifier*
grid_decl    ::= 'grid' IDENT '[' IDENT ']' '[' IDENT ']' ('of' TYPE)?
scalar_decl  ::= TYPE IDENT

modifier  ::= 'weighted' | 'directed' | 'rooted'
TYPE      ::= 'int' | 'long' | 'float' | 'bool' | 'char'

operations_block ::= 'operations' ':' INDENT operation+ DEDENT
operation        ::= 'lca' | 'path_sum' | 'path_min' | 'path_max'
                   | 'point_update' | 'range_query' | 'range_update'
                   | 'shortest_path' | 'mst' | 'scc' | 'bfs' | 'dfs' | 'topo_sort'

output_block ::= 'output' ':' INDENT output_spec+ DEDENT
output_spec  ::= ('per_query' | 'single') TYPE?
```

### Data Structure Selection Rules

| Condition | Decision |
|-----------|----------|
| tree + path_sum + point_update | HLD + BIT |
| tree + path_sum (no updates) | HLD |
| tree + lca (q > 500k) | Binary Lifting (O(log n) per query) |
| tree + lca only | Binary Lifting |
| array + range_query + point_update | BIT |
| array + range_query + range_update | Lazy Segment Tree |
| array + range_query (no updates) | Sparse Table (O(1) queries) |
| graph + shortest_path + weighted | Dijkstra |
| graph + mst | Kruskal's (DSU) |
| graph + scc | Kosaraju's Algorithm |
| graph + topo_sort | Kahn's Algorithm |
| grid + (bfs \| dfs) | BFS/DFS with dx/dy arrays |

### I/O Optimization

- **q ≤ 100k**: Standard `cin`/`cout` with sync_off
- **100k < q ≤ 500k**: Custom fast I/O (`readInt()`, `readLL()`)
- **q > 500k**: Ultra-fast manual char-buffer I/O

---

## Architecture

### Compiler Stages

```
┌─────────────────────────────────────────────────────────────┐
│ 1. LEXER (lexer.py)                                         │
│    • Tokenizes .cp source                                   │
│    • Handles indentation (INDENT/DEDENT)                    │
│    • Normalizes scientific notation (1e5 → 100000)          │
└────────────────┬────────────────────────────────────────────┘
                 ↓
┌─────────────────────────────────────────────────────────────┐
│ 2. PARSER (parser.py)                                       │
│    • Recursive descent parser                               │
│    • Builds Abstract Syntax Tree (AST)                      │
│    • Error recovery and diagnostics                         │
└────────────────┬────────────────────────────────────────────┘
                 ↓
┌─────────────────────────────────────────────────────────────┐
│ 3. SEMANTIC ANALYZER (semantic.py)                          │
│    • Validates constraints and declarations                 │
│    • Cross-checks operations (e.g., LCA needs tree)         │
│    • Builds constraint table with magnitude info            │
│    • Reports errors and hints                               │
└────────────────┬────────────────────────────────────────────┘
                 ↓
┌─────────────────────────────────────────────────────────────┐
│ 4. DECISION ENGINE (decision.py) — CORE INNOVATION          │
│    • Applies 20+ rules to select optimal algorithms         │
│    • Considers constraint magnitudes                        │
│    • Generates "ProblemProfile" (recipe for codegen)        │
│    • Reasoning log explains all decisions                   │
└────────────────┬────────────────────────────────────────────┘
                 ↓
┌─────────────────────────────────────────────────────────────┐
│ 5. CODE GENERATOR (codegen.py)                              │
│    • Template-based C++ generation                          │
│    • Parameterized snippets for BIT, HLD, SegTree, etc.     │
│    • Assembles main() with I/O, DS initialization, queries  │
│    • Emits ~200-500 LOC of ready-to-submit code             │
└─────────────────────────────────────────────────────────────┘
```

### AST Node Hierarchy

```
ProgramNode
├── ConstraintsBlock
│   └── Constraint* (var, op, value)
├── InputBlock
│   ├── ArrayDecl
│   ├── TreeDecl
│   ├── GraphDecl
│   ├── GridDecl
│   └── ScalarDecl
├── OperationsBlock
│   └── Operation* (name)
└── OutputBlock (mode, type)
```

---

## Examples

### 1. Tree LCA (1M queries, binary lifting)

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

**Generated strategy**: Binary Lifting (O(n log n) preprocessing, O(log n) query)

---

### 2. Array Range Sum with Updates (BIT)

```
problem "Range Sum"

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

**Generated strategy**: Binary Indexed Tree (Fenwick) — O(log n) per operation

---

### 3. Array Range Updates + Queries (Lazy Segtree)

```
problem "Range Update Query"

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

**Generated strategy**: Lazy Segment Tree — O(log n) per operation, handles both

---

### 4. Weighted Graph Shortest Path

```
problem "Dijkstra"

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

**Generated strategy**: Dijkstra's with priority queue

---

### 5. Tree Path Sum (HLD + BIT)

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

**Generated strategy**: HLD (Heavy-Light Decomposition) + BIT — O(log² n) per query

---

## Running the Compiler

### Basic Compilation

```bash
python3 compiler.py examples/tree_lca.cp -o out.cpp
```

**Output**:
```
======================================================================
Compiling: examples/tree_lca.cp
======================================================================

[CPGen] Phase 1: Lexical Analysis...
  Tokenized 45 tokens
[CPGen] Phase 2: Parsing...
  AST built successfully
[CPGen] Phase 3: Semantic Analysis...
  Constraints validated:
    n ≤ 100,000 (large)
    q ≤ 1,000,000 (huge)
[CPGen] Phase 4: Decision Engine (Algorithm Selection)...
  Selected data structures and algorithms:
    • q=1,000,000: using ultra-fast manual char-buffer I/O
    • Tree 'T' detected (weighted=False)
    • LCA only (no path ops): binary lifting O(n log n) prep, O(log n) query
[CPGen] Phase 5: Code Generation...
  Generated C++ code (8234 bytes)

 Successfully compiled!
 Output: out.cpp
 Size: 8234 bytes, 187 lines
```

### AST Visualization

```bash
python3 compiler.py examples/tree_path_sum.cp --ast
```

**Output**:
```
Program: "Tree Path Sum"
├── constraints
│   ├── n <= 100000
│   └── q <= 100000
├── input
│   ├── Tree: T of n nodes (weighted, rooted)
│   └── Array: a[n] of long
├── operations
│   ├── path_sum
│   └── point_update
└── output
    └── Output: per_query long
```

### Running Tests

```bash
python3 -m pytest test_compiler.py -v
```

**Example output**:
```
test_compiler.py::TestDecisionEngine::test_decide_tree_path_sum PASSED
test_compiler.py::TestDecisionEngine::test_decide_array_bit PASSED
test_compiler.py::TestDecisionEngine::test_decide_segtree_lazy PASSED
test_compiler.py::TestCodeGenerator::test_generate_tree_hld PASSED
...
=============== 20 passed in 1.23s ===============
```

---

## How the Decision Engine Works

The Decision Engine is the **core novelty** of this compiler. It implements a rule-based inference system:

### Rule Engine Flow

```python
# Example from decision.py
if has_tree:
    path_ops = operations & {'path_sum', 'path_min', 'path_max'}
    has_update = 'point_update' in operations
    
    if path_ops:
        use_hld = True
        log("Tree + {path_ops}: emitting HLD")
        
        if has_update:
            use_bit = True  # Store edge weights in BIT
            log("point_update detected: BIT under HLD for O(log²n)")
        else:
            use_bit = True  # Store cumulative sums
            log("No updates: BIT for path sums (simpler)")
```

### Key Rules

1. **I/O Optimization**
   - `q > 500k` → ultra-fast char buffer
   - `q > 100k` → custom `readInt()`
   - else → standard `cin`/`cout`

2. **Tree Operations**
   - `path_* + point_update` → HLD + BIT
   - `path_*` alone → HLD
   - `lca` alone → Binary Lifting
   - `lca + path_*` → HLD handles LCA implicitly

3. **Array Operations**
   - `range_update + range_query` → Lazy SegTree
   - `range_query + point_update` → BIT
   - `range_query` alone → Sparse Table

4. **Graph Operations**
   - `shortest_path + weighted` → Dijkstra
   - `mst` → Kruskal's (DSU)
   - `scc` → Kosaraju's
   - `topo_sort` → Kahn's BFS

---

## Project Structure

```
CompilerProject/
├── lexer.py              # Tokenization + indent handling
├── ast_nodes.py          # AST node definitions
├── parser.py             # Recursive descent parser
├── semantic.py           # Type checking + constraint validation
├── decision.py           # Rule-based algorithm selection
├── codegen.py            # C++ template-based code generation
├── ast_viz.py            # Graphviz AST visualization
├── compiler.py           # Main CLI driver
├── test_compiler.py      # Unit tests (20+ test cases)
├── examples/
│   ├── tree_path_sum.cp  # HLD + BIT example
│   ├── tree_lca.cp       # Binary lifting example
│   ├── array_bit.cp      # BIT example
│   ├── array_segtree.cp  # Lazy segtree example
│   ├── graph_shortest_path.cp
│   ├── graph_mst.cp
│   └── grid_bfs.cp
└── README.md             # This file
```

---

## Extending the Compiler

### Adding a New Data Structure

1. **Define template** in `codegen.py`:
   ```python
   MY_NEW_DS_TEMPLATE = """
   struct MyDS { ... };
   """
   ```

2. **Add rule** in `decision.py`:
   ```python
   if some_condition_on_operations:
       profile.use_my_ds = True
       profile.log("Using MyDS for ...")
   ```

3. **Generate code** in `codegen.py`:
   ```python
   if p.use_my_ds:
       parts.append(MY_NEW_DS_TEMPLATE)
   ```

### Adding a New Operation

1. Add token type to `lexer.py` KEYWORDS
2. Add parsing rule to `parser.py`
3. Add semantic checks to `semantic.py`
4. Add decision rule to `decision.py`
5. Add codegen template to `codegen.py`

---

## Limitations & Future Work

### Current Limitations
- Single test case only (batch processing not yet)
- No offline query batching optimizations
- Limited error messages for malformed input
- No optimization hints to user (e.g., "consider offline LCA")

### Future Enhancements
- **Offline algorithm detection** — batch queries before outputting
- **Custom templates** — allow users to define their own templates
- **Optimization hints** — suggest better approaches based on constraints
- **Multi-file support** — modularize generated code
- **Performance profiling** — estimate runtime of generated code
- **Visualization** — interactive AST explorer
- **Format autodetection** — infer problem type from sample I/O

---

## Testing

### Unit Tests

```bash
python3 -m pytest test_compiler.py -v
```

20 test cases covering:
- Lexer (tokenization, scientific notation)
- Parser (all DSL constructs)
- Semantic analyzer (constraint validation, error detection)
- Decision engine (all major rule combinations)
- Code generator (C++ output correctness)
- End-to-end compilation (full pipeline)

### Integration Testing

```bash
# Compile and check generated C++ syntax
python3 compiler.py examples/tree_lca.cp --compile

# Run generated binary (requires test data)
python3 compiler.py examples/tree_lca.cp --run < test_input.txt
```

---

## Performance Characteristics

| Data Structure | Build Time | Update | Query | Memory |
|---|---|---|---|---|
| BIT | O(n) | O(log n) | O(log n) | O(n) |
| Segment Tree (lazy) | O(n) | O(log n) | O(log n) | O(n) |
| HLD | O(n log n) | O(log² n) | O(log² n) | O(n) |
| Binary Lifting | O(n log n) | — | O(log n) | O(n log n) |
| Sparse Table | O(n log n) | — | O(1) | O(n log n) |
| Dijkstra | — | — | O((n+m) log n) | O(n) |
| Kosaraju | O(n+m) | — | — | O(n) |

---

## Contributing

Want to extend CPGen?

1. Fork or clone the repository
2. Add new templates to `codegen.py`
3. Add decision rules to `decision.py`
4. Add test cases to `test_compiler.py`
5. Submit examples!

---

## License

Open source — use freely in contests and projects.

---

## Contact & Attribution

**CPGen** — A competitive programming DSL compiler demonstrating:
- Full compiler pipeline (lexing, parsing, semantic analysis, IR generation, codegen)
- Constraint-aware algorithm selection (novel decision engine)
- Real-world problem solving (eliminates hundreds of lines of boilerplate)

**Why this is "novel"**:
1. **Constraint-aware algorithm selection** is not in textbooks
2. **Targets real pain point** (CP boilerplate elimination)
3. **Complete pipeline** demonstrates compiler architecture
4. **Easily extensible** with clear rules and templates

---

## Quick Reference

### Constraint Magnitude Classes

| Range | Class |
|-------|-------|
| ≤ 1e3 | small |
| ≤ 1e5 | medium |
| ≤ 1e6 | large |
| > 1e6 | huge |

### Supported Operations

**Tree**: `lca`, `path_sum`, `path_min`, `path_max`  
**Array**: `point_update`, `range_query`, `range_update`  
**Graph**: `shortest_path`, `mst`, `scc`, `topo_sort`  
**Grid**: `bfs`, `dfs`  

### Output Modes

- `per_query int` — Output per query (typical)
- `per_query long` — Large values
- `single int` — Single answer at end

---


